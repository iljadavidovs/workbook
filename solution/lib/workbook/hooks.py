"""Hook handlers. Each reads the hook's JSON on stdin and prints at most one JSON answer.

Design: hooks are deterministic and cheap. They never call a model. They notice moments (a prompt that
sounds durable, a failed command, an edit under a guarded path) and either hand Claude a short cue or
enforce a recorded rule. Claude, with the full conversation in view, does the remembering via `wb`.
Nothing is injected when nothing is relevant. Any internal error is swallowed: a memory plugin must
never break the session.
"""
import hashlib
import json
import os
import re
import shlex
import sys

from . import lifecycle
from pathlib import Path

from .core import BLOCK_AFTER_VIOLATIONS, WRITE_TOOLS, Workbook, case_insensitive, now, path_matches, relpath
from .render import render
from .scrub import command_template, error_category, scrub_tree

CUE = re.compile(
    r"\b(?:decid(?:e|ed|ing)|decision|agreed|from now on|going forward|for the record|remember|note for|"
    r"heads[- ]up|important|policy|convention|always|never|don'?t (?:touch|edit|modify|change|use|commit|push|add)|"
    r"do not|until|switched|moved (?:from|to)|migrated|instead of|we use|by hand|again|keeps? happening|"
    r"I told you|that'?s wrong|not like that)\b", re.I)
ONE_OFF = re.compile(r"\bfor this (?:answer|reply|response|message|question) only\b|\bjust (?:this )?once\b|"
                     r"\bonly (?:this time|for now)\b", re.I)

WB_FALLBACK = f" (If `wb` is not found: {Path(__file__).resolve().parents[2] / 'bin' / 'wb'})"

RECORD_HOWTO = (
    'wb remember "<the rule as it stands now, one line, as an instruction>" --why "<their reason>" '
    "[--kind decision|rule|constraint|lesson|command] [--paths 'dir/**'] [--no-edit] [--enforce block] "
    "[--until-merged BRANCH | --until-date YYYY-MM-DD | --until-gone PATH] [--replaces <id|FILE:LINE>]")

PROMPT_CUE = (
    "[workbook] This message may state something durable about this project: a decision, rule, constraint, "
    "convention change or correction. If it does, record it with `wb` before you finish (not by editing "
    "CLAUDE.md yourself):\n  " + RECORD_HOWTO + "\n"
    "Keep the person's reason. Scope it: --paths when it only applies to some folders; --until-* when it is "
    "temporary; --no-edit --enforce block when they forbid touching files. If `wb` lists related lines, replace "
    "the outdated one with --replaces instead of adding a contradiction (the old line is kept in history, so "
    "don't restate it in the new one). Never record secret values. Ignore this "
    "for one-off requests." + WB_FALLBACK)

FAILURE_CUE = (
    "[workbook] That command failed. Once you find what works, if it shows how this project really works "
    "(a required variable, command, flag or order of steps), record the lesson so the next session gets it "
    "right the first time:\n  wb remember \"<how to do it right>\" --kind lesson --why \"<what failed and why>\"" + WB_FALLBACK)

WRITING = re.compile(r"sed\s+-i|>>?\s*\S|\btee\b|\brm\b|\btruncate\b|\bperl\s+-p?i")
FAILED_OUTPUT = re.compile(r"Traceback \(most recent call last\)|^FAILED\b|^\w*Error: |command not found|"
                           r"No such file or directory|npm ERR!|^error(?:\[\w+\])?: |^fatal: ", re.M)
READ_ONLY = {"cat", "head", "tail", "less", "grep", "rg", "ls", "find", "echo", "sed", "wc", "which", "wb", "cd",
             "pwd", "sort", "uniq", "cut", "awk", "jq", "true"}


def only_reads(command):
    """True if every segment of a shell command just reads (cat, grep, ls, git log...)."""
    for seg in re.split(r"&&|\|\||;|\|", command):
        words = seg.split()
        while words and "=" in words[0] and not words[0].startswith("-"):
            words = words[1:]  # VAR=value prefixes
        if not words:
            continue
        if words[0] == "git" and len(words) > 1 and words[1] in ("log", "show", "diff", "status", "branch"):
            continue
        if words[0] not in READ_ONLY:
            return False
    return True


def trace(event, **fields):
    """Optional debugging trace (only when WORKBOOK_TRACE names a file): scrubbed as a Python structure
    before JSON serialization so escaped quotes cannot hide secrets."""
    path = os.environ.get("WORKBOOK_TRACE")
    if not path:
        return
    try:
        from .core import project_root
        p = Path(path)
        if p.is_symlink():
            return
        record, _ = scrub_tree({"t": now(), "event": event, **fields}, project_root())
        line = json.dumps(record, ensure_ascii=False)
        with open(p, "a") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def context(event, text):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


def wb_path():
    return str(Path(__file__).resolve().parents[2] / "bin" / "wb")


# ---------- SessionStart ----------

def expose_wb():
    """Put `wb` on PATH for the session's shell commands (some shells, e.g. zsh on macOS, do not see plugin bin/
    folders): Claude Code sources $CLAUDE_ENV_FILE before each Bash command. Local to this session."""
    env_file = os.environ.get("CLAUDE_ENV_FILE")
    if not env_file:
        return
    line = f'export PATH={shlex.quote(str(Path(wb_path()).parent))}:"$PATH"\n'
    try:
        current = Path(env_file).read_text() if Path(env_file).exists() else ""
        if line not in current:
            with open(env_file, "a") as fh:
                fh.write(line)
    except OSError:
        pass


MAP_OFFER = ("[workbook] This project has no WORKBOOK.md project map yet. Once you know the project, you can start a "
             "slim one: `wb map set \"Purpose\" \"<what it is, for whom>\"`, then sections it needs (current state, "
             "where things live, workflow), with pointers to the files that hold the detail. Rules and decisions "
             "go to `wb remember`, not the map. Don't interrupt the user's request for this.")


def map_context(wb, session):
    """Orientation from the project map at session start ('' when there is nothing to say)."""
    from . import projectmap as pm
    st = pm.state(wb.root)
    if st == "absent":
        if any(ev.get("kind") == "map-offered" for ev in wb.read_journal()):
            return ""
        wb.journal("map-offered", session=session)
        return MAP_OFFER
    text = pm.orientation(wb.root)
    if st == "owned":
        broken = pm.broken_pointers(wb.root)
        if broken:
            text += ("\n" if text else "") + ("[workbook] WORKBOOK.md names paths that do not exist: " +
                                              ", ".join(f"`{b}`" for b in broken[:8]) +
                                              ". Fix the pointers with `wb map set` when you touch that section.")
    return text


def session_start(inp, wb):
    expose_wb()
    session = inp.get("session_id", "")
    if inp.get("source", "startup") == "startup":
        wb.journal("session", session=session)
        from . import projectmap as pm
        base = pm.snapshot(wb.root)
        if base:
            wb.journal("map-base", session=session, head=base["head"], files=base["files"][:200])
    report = lifecycle.session_report(wb, journal_offers=True)
    try:
        orientation = "" if wb.damaged else map_context(wb, session)
    except (OSError, ValueError):  # the map is optional: it never takes the session start down
        orientation = ""
    report = "\n\n".join(x for x in (orientation, report) if x)
    with wb.lock():
        wb._load()  # what other sessions recorded meanwhile
        changed = render(wb)
    trace("SessionStart", source=inp.get("source"), injected=len(report), rendered=changed)
    return context("SessionStart", report) if report else None


# ---------- UserPromptSubmit ----------

QUESTION = re.compile(r"^\W*(?:how|why|who|what|when|where|which|whose|is|are|was|were|do|does|did|can|could|"
                      r"should|would|will|have|has)\b", re.I)


def statements(text):
    """The sentences of a prompt that are not questions: asking about a rule is not stating one.
    'Never edit generated/, ok?' is still a statement."""
    parts = re.split(r"(?<=[.!?])\s+|\n+", text)
    return [p for p in parts if p.strip() and not (p.rstrip().endswith("?") and QUESTION.match(p))]


def cue_in(prompt):
    """A durable-sounding statement that is not itself marked as a one-off. 'Just this once, skip the tests. From now
    on we use ruff.' still holds a rule: the one-off covers only its own sentence."""
    return any(CUE.search(s) and not ONE_OFF.search(s) for s in statements(prompt))


DISCOVER_MAX = 3  # references per prompt


def discover(inp, wb, prompt):
    """Knowledge that bears on this prompt but is not in context: family members (CLAUDE.md shows only their family's
    summary) and folder rules (they load when a matching file is read, which may come too late). Ranked by the
    relevance index; each entry is named at most once per session. Nothing relevant: ''."""
    from .index import Index, folded
    session = inp.get("session_id", "")
    idx = Index(wb.entries, wb.root)
    if not idx.entries:
        return ""
    surfaced = {ev.get("id") for ev in wb.read_journal() if ev.get("kind") == "surfaced" and ev.get("session") == session}
    candidates = [e for e in idx.entries if e.get("kind") != "family" and e["id"] not in surfaced
                  and (folded(e, idx.families) or e.get("paths"))]
    hits = idx.rank(prompt, candidates, limit=DISCOVER_MAX, mode="discover")
    if not hits:
        return ""
    lines = []
    for _, e, matched in hits:
        wb.journal("surfaced", session=session, id=e["id"], matched=matched)
        where = f" (family `{e['part_of']}`)" if e.get("part_of") else f" (for {', '.join(e['paths'])})"
        text = e["text"] if len(e["text"]) <= 160 else e["text"][:157] + "..."
        lines.append(f"- `{e['id']}`{where}: {text}")
    return ("[workbook] Kept knowledge that may bear on this request, not yet in context (`wb show <id>` gives the "
            "reason and the rest of its family; ignore what does not apply):\n" + "\n".join(lines))


def prompt_submit(inp, wb):
    prompt = inp.get("prompt") or ""
    found = discover(inp, wb, prompt)
    cue = not wb.damaged and cue_in(prompt)  # a read-only (damaged) store can be searched, not recorded to
    if cue:
        # Data minimization: never persist raw user prompts to disk; Claude already holds the turn in context.
        wb.journal("cue", session=inp.get("session_id", ""))
    text = "\n\n".join(x for x in (found, PROMPT_CUE if cue else "") if x)
    trace("UserPromptSubmit", cue=cue, discovered=bool(found), injected=len(text))
    return context("UserPromptSubmit", text) if text else None


# ---------- PreToolUse: guards ----------

# What a shell command writes. Only destinations count: reading a protected file to write a report elsewhere is
# fine. Supported: redirections, cp/mv/install/rsync/ln, rm/touch/truncate/tee/dd, sed -i, perl/ruby -i, git
# mv/rm/checkout/restore, common formatters. Scripts and interpreters that write files are not visible to a hook:
# the native permission system and sandbox are the security boundary, this guard keeps recorded rules.
WRAPPERS = {"sudo", "command", "env", "nice", "time", "nohup", "xargs", "npx", "uvx", "pnpm", "yarn", "bunx"}
WRAPPER_OPTS = {
    "sudo": {"-u", "--user", "-g", "--group", "-p", "--prompt", "-C", "--close-from", "-D", "--chdir",
             "-h", "--host", "-r", "--role", "-t", "--type"},
    "env": {"-u", "--unset", "-C", "--chdir", "-S", "--split-string"},
    "nice": {"-n", "--adjustment"},
    "time": {"-f", "--format", "-o", "--output"},
    "xargs": {"-n", "--max-args", "-I", "--replace", "-P", "--max-procs", "-d", "--delimiter", "-L", "--max-lines",
              "-s", "--max-chars", "-a", "--arg-file"},
    "command": set(), "builtin": set(), "exec": set(), "nohup": set(),
}
KEYWORDS = {"then", "else", "do", "elif", "if", "while", "until", "!", "{", "}", "(", ")", "fi", "done", "esac"}
TARGET_OPTS = ("-t", "--target-directory")
ALL_ARGS = {"rm", "rmdir", "unlink", "shred", "truncate", "touch", "tee", "chmod", "chown"}
FORMATTERS = {"black", "isort", "autopep8", "yapf", "prettier", "eslint", "gofmt", "goimports", "rustfmt",
              "clang-format", "ruff", "autoflake", "dos2unix", "standard"}
REDIRECT = re.compile(r"^(?:\d|&)?>>?\|?(.*)$")


def _strip_parens(words):
    """Drop unmatched or whole-command subshell parens left by splitting `(cd x && cp a b)` or `(cmd ...)`."""
    words = list(words)
    opens = sum(w.count("(") for w in words)
    closes = sum(w.count(")") for w in words)
    whole = (opens == closes and opens > 0 and words and words[0].startswith("(") and words[-1].endswith(")"))
    if words and words[0].startswith("(") and (opens > closes or whole):
        while words and words[0].startswith("("):
            words[0] = words[0][1:]
            if not words[0]:
                words.pop(0)
    if words and words[-1].endswith(")") and (closes > opens or whole):
        while words and words[-1].endswith(")"):
            words[-1] = words[-1][:-1]
            if not words[-1]:
                words.pop()
    return words


def _program_index(words):
    """Index of the executed program in a shell segment: skips `VAR=val`, shell keywords, wrappers with
    their flags (`env -i`, `env -u FOO`, `nice -n 5`, `sudo -u root`), and `python3 .../wb`.
    Query invocations like `command -v wb` stop at `command` so they are not treated as running `wb`."""
    i, n = 0, len(words)
    while i < n:
        w = words[i]
        base = os.path.basename(w)
        if re.match(r"^[A-Za-z_]\w*=", w) or w in KEYWORDS:
            i += 1
        elif (base in ("python", "python3", "py") and i + 1 < n
              and re.fullmatch(r"wb(?:\.py)?", os.path.basename(words[i + 1]))):
            i += 1
        elif base == "command" and i + 1 < n and words[i + 1] in ("-v", "-V"):
            break
        elif base in WRAPPERS:
            i += 1
            opts = WRAPPER_OPTS.get(base, set())
            while i < n and (words[i].startswith("-") or re.match(r"^[A-Za-z_]\w*=", words[i])):
                if words[i] == "--":
                    i += 1
                    break
                if re.match(r"^[A-Za-z_]\w*=", words[i]):
                    i += 1
                else:
                    i += 2 if words[i] in opts else 1
        else:
            break
    return i


def _target_dir(args, short_t=True):
    """Directory passed via `-t DIR`, `--target-directory=DIR`, `-t=DIR`, or `-tDIR`.
    Set `short_t=False` for `rsync`, where `-t` means preserve modification times."""
    for k, w in enumerate(args):
        if w == "--target-directory" or (short_t and w == "-t"):
            return args[k + 1] if k + 1 < len(args) else None
        if w.startswith("--target-directory=") or (short_t and w.startswith("-t=")):
            return w.split("=", 1)[1] or None
        if short_t and w.startswith("-t") and not w.startswith("--") and len(w) > 2:
            return w[2:] or None
    return None


def _segment_targets(words):
    """(path, is_dir_hint) pairs a single shell command writes."""
    out, rest = [], []
    words = _strip_parens(words)
    i = 0
    while i < len(words):  # redirections first: `> file`, `>>file`, `2> log`
        m = REDIRECT.match(words[i])
        if m and words[i] not in ("<", "<<"):
            dest = m.group(1) or (words[i + 1] if i + 1 < len(words) else "")
            i += 1 if m.group(1) else 2
            if dest and not dest.startswith("&") and dest not in ("/dev/null", "/dev/stdout", "/dev/stderr"):
                out.append(dest)
            continue
        rest.append(words[i])
        i += 1
    rest = rest[_program_index(rest):]
    if not rest:
        return out
    if rest[:2] in (["python", "-m"], ["python3", "-m"]):
        rest = rest[2:]
    if not rest:
        return out
    prog, args = os.path.basename(rest[0]), rest[1:]
    flags = [w for w in args if w.startswith("-")]
    plain = [w for w in args if not w.startswith("-")]
    if prog in ("cp", "install", "rsync", "ln"):
        tdir = _target_dir(args, short_t=(prog != "rsync"))
        out += [tdir] if tdir else plain[-1:]
    elif prog == "mv":
        tdir = _target_dir(args)
        out += plain + ([tdir] if tdir else [])  # a move changes its sources too
    elif prog in ALL_ARGS:
        out += plain
    elif prog == "dd":
        out += [w[3:] for w in args if w.startswith("of=")]
    elif prog in ("sed", "gsed") and any(f.startswith("-i") or f.startswith("--in-place") for f in flags):
        scripted = any(f in ("-e", "-f", "--expression", "--file") for f in flags)
        files = plain if scripted else plain[1:]
        if scripted:  # drop the expressions themselves
            files = [w for k, w in enumerate(args) if not w.startswith("-") and (k == 0 or args[k - 1] not in ("-e", "-f", "--expression", "--file"))]
        out += files
    elif prog in ("perl", "ruby") and any(re.match(r"^-\w*i", f) for f in flags):
        out += [w for k, w in enumerate(args) if not w.startswith("-") and (k == 0 or not re.match(r"^-\w*e$", args[k - 1]))]
    elif prog == "git" and plain:
        sub, paths = plain[0], [w for w in args[1:] if not w.startswith("-")]
        if sub in ("mv", "rm", "restore", "checkout") and (sub != "checkout" or "--" in args):
            out += [w for w in (args[args.index("--") + 1:] if "--" in args else paths)]
    elif prog in FORMATTERS:
        writes = (prog not in ("prettier", "eslint", "ruff", "autopep8", "clang-format", "gofmt", "goimports")
                  or any(f in ("--write", "-w", "--fix", "-i", "--in-place") for f in flags)
                  or (prog == "ruff" and plain[:1] == ["format"]))
        if writes:
            out += [w for w in plain if w not in ("format", "check")]
    return out


def write_targets(tool, tool_input, root, cwd=None):
    """[(project-relative path, is_dir)] this tool call would write. Shell paths follow the session cwd and `cd`;
    links are resolved (a link into a protected folder writes there)."""
    if tool in WRITE_TOOLS:
        raw = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        rel = relpath(raw, root, cwd)
        return [(rel, False)] if rel else []
    if tool != "Bash":
        return []
    targets, base = [], str(cwd or root)
    for seg in re.split(r"&&|\|\||;|\||\n|\$\(|`", tool_input.get("command", "") or ""):
        try:
            words = shlex.split(seg, comments=True)
        except ValueError:
            words = seg.split()
        words = _strip_parens(words)
        if not words:
            continue
        pidx = _program_index(words)
        if pidx < len(words) and words[pidx] == "cd" and len(words) > pidx + 1:
            base = os.path.normpath(os.path.join(base, os.path.expanduser(words[pidx + 1])))
            continue
        for t in _segment_targets(words):
            full = os.path.normpath(os.path.join(base, os.path.expanduser(t)))
            if not os.path.isabs(full):
                continue
            rel = relpath(full, root, base)
            rel = "" if rel == "." else rel
            in_proj = rel or os.path.realpath(full) == os.path.realpath(str(root))
            if in_proj:
                targets.append((rel, t.endswith("/") or os.path.isdir(full)))
    return targets


def applies(e, targets, ci=False):
    """The first target under the entry's paths, or None."""
    return next((t for t, d in targets if path_matches(t, e.get("paths"), is_dir=d, ci=ci)), None)


def wb_runs(command, sub):
    """Normalized `wb <sub> ...` invocations in command position (wrappers, `VAR=val`, shell keywords
    `then`/`else`/`do`/`elif`, quoted paths and `python3 .../wb` are folded; echoed text never matches)."""
    out = []
    for seg in re.split(r"&&|\|\||;|\||\n|\$\(|`", command or ""):
        try:
            words = shlex.split(seg.strip())
        except ValueError:
            words = seg.split()
        words = _strip_parens(words)
        i = _program_index(words)
        if i >= len(words) or not re.fullmatch(r"wb(?:\.py)?", os.path.basename(words[i])):
            continue
        if len(words) > i + 1 and re.fullmatch(sub, words[i + 1]):
            out.append(" ".join(shlex.quote(w) for w in words[i:]))
    return out


def allow_ids_in(command):
    """Entry ids a shell command passes to `wb allow`, whatever the quoting or argument order."""
    ids = []
    for seg in wb_runs(command, "allow"):
        try:
            words = shlex.split(seg)
        except ValueError:
            words = seg.split()
        rest, skip = words[2:], False
        for x in rest:
            if skip:
                skip = False
            elif x in ("--why", "--minutes"):
                skip = True
            elif not x.startswith("-"):
                ids.append(x)
                break
    return ids


def allowed_ids(wb, session=""):
    """Rules with a live exception: `wb allow` ran in *this* session and printed its grant (the PostToolUse hook saw
    both the session and the output), for the rule as it reads now. It lasts the minutes granted, at most 60."""
    from datetime import datetime, timedelta, timezone
    out = {}
    for ev in wb.read_journal():
        if ev.get("kind") != "granted" or not session or ev.get("session") != session:
            continue
        rule = wb.get(ev.get("id"), active=True)
        if not rule or ev.get("rev") != wb.revision(rule):
            continue  # granted for another wording of the rule: a revised rule needs a new exception
        try:
            start = datetime.fromisoformat(ev["t"])
            minutes = min(int(ev.get("minutes", 10)), 60)
        except (KeyError, ValueError, TypeError):
            continue
        if datetime.now(timezone.utc) < start + timedelta(minutes=minutes):
            out[ev.get("id")] = ev.get("why", "")
    return out


def guards_hit(wb, targets, allowed=(), ci=False):
    hits = []
    for e in wb.active():
        try:
            if e.get("no_edit") and e.get("paths") and e.get("id") not in allowed:
                t = applies(e, targets, ci)
                if t is not None:
                    hits.append((e, t))
        except Exception as exc:
            trace("error", handler="guards_hit", id=str(e.get("id"))[:80], error=repr(exc)[:200])
    return hits


def briefing(inp, wb, targets, ci=False):
    """First write this session under a scoped rule's paths: show the rule at the moment it matters. Native path
    rules only load on reads; a heredoc or a new file can miss them.
    - A rule that forbids touching the files (--no-edit): stop once, before anything is written.
    - A rule about how to write there: let the write through and ask Claude to check it (field trial: stopping
      every first write, even an unrelated docstring, taught Claude to retry blindly)."""
    session = inp.get("session_id", "")
    briefed = {ev.get("id") for ev in wb.read_journal() if ev.get("kind") == "briefed" and ev.get("session") == session}
    allowed = allowed_ids(wb, session)
    due = []
    for e in wb.active():
        try:
            if (e.get("paths") and e.get("id") not in briefed and e.get("enforce") != "block"
                    and e.get("id") not in allowed):
                t = applies(e, targets, ci)
                if t is not None:
                    due.append((e, t))
        except Exception as exc:
            trace("error", handler="briefing", id=str(e.get("id"))[:80], error=repr(exc)[:200])
    if not due:
        return None
    seen, lines, stop = set(), [], False
    for e, t in due:
        if e.get("id") in seen:
            continue
        seen.add(e.get("id"))
        stop = stop or bool(e.get("no_edit"))
        wb.journal("briefed", session=session, id=e.get("id"))
        try:
            lines.append(f"- {e.get('text', '')}" + (f" Why: {e['why']}" if e.get("why") else "")
                         + f" (`{e.get('id')}`, {', '.join(e.get('paths') or [])})")
        except Exception as exc:
            trace("error", handler="briefing-line", id=str(e.get("id"))[:80], error=repr(exc)[:200])
    if not lines:
        return None
    where = due[0][1] or "the project folder"
    exception = (f"If they explicitly ask for an exception, run `wb allow {due[0][0].get('id')} --why \"<their words>\"`; "
                 "the rule stays.")
    if not stop:
        note = (f"[workbook] {where} is covered by this project rule (shown once per session):\n" + "\n".join(lines)
                + "\nCheck that this change follows it. If it doesn't, correct it right away and tell the user. "
                + exception)
        trace("PreToolUse", decision="note", ids=sorted(seen), target=where, injected=len(note))
        return context("PreToolUse", note)
    reason = (f"[workbook] Not written yet: {where} is covered by this project rule:\n" + "\n".join(lines)
              + "\nMake your change so that it follows this rule, then write it again. If the request conflicts "
              "with the rule, follow the rule and tell the user. " + exception)
    trace("PreToolUse", decision="brief", ids=sorted(seen), target=where, injected=len(reason))
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def note_applied(inp, wb, targets, ci=False):
    """Journal, once per session, each scoped rule that this write falls under (usage is review evidence only)."""
    session = inp.get("session_id", "")
    done = {ev.get("id") for ev in wb.read_journal() if ev.get("kind") == "applied" and ev.get("session") == session}
    for e in wb.active():
        try:
            if e.get("paths") and e.get("id") not in done and applies(e, targets, ci) is not None:
                wb.journal("applied", session=session, id=e.get("id"))
        except Exception as exc:
            trace("error", handler="note_applied", id=str(e.get("id"))[:80], error=repr(exc)[:200])


def pre_tool(inp, wb):
    """Guards. Nothing here writes the store, so a damaged store (read from its last good copy) still guards."""
    targets = write_targets(inp.get("tool_name", ""), inp.get("tool_input") or {}, wb.root, inp.get("cwd"))
    if not targets:
        return None
    ci = case_insensitive(wb.root)
    # A condition may have been met mid-session (a merge, a deleted file): check the rules this call touches.
    touched = []
    for e in wb.active():
        try:
            if e.get("until") and e.get("paths") and applies(e, targets, ci) is not None:
                touched.append(e)
        except Exception as exc:
            trace("error", handler="pre-tool touch", id=str(e.get("id"))[:80], error=repr(exc)[:200])
    if touched and not wb.damaged:
        try:
            lifecycle.expire(wb, touched)
        except Exception as exc:  # the guard decision below must still be made (fail closed, not open)
            trace("error", handler="pre-tool expire", error=repr(exc)[:200])
    note_applied(inp, wb, targets, ci)
    session = inp.get("session_id", "")
    allowed = allowed_ids(wb, session)
    for e in wb.active():
        try:
            t = applies(e, targets, ci) if e.get("paths") else None
            if e.get("id") in allowed and t is not None:
                wb.journal("exception-used", id=e.get("id"), target=t, session=session)
                trace("PreToolUse", decision="allowed-exception", id=e.get("id"))
        except Exception as exc:
            trace("error", handler="pre-tool exception", id=str(e.get("id"))[:80], error=repr(exc)[:200])
    hits = guards_hit(wb, targets, allowed, ci)
    if not any(e.get("enforce") == "block" for e, _ in hits):
        brief = briefing(inp, wb, targets, ci)
        if brief:
            return brief
    if not hits:
        return None
    blocking = [(e, t) for e, t in hits if e.get("enforce") == "block"]
    if blocking:
        e, t = blocking[0]
        wb.journal("denied", id=e["id"], target=t, session=session)
        reason = (f"Blocked by the project's Workbook rule `{e['id']}`: {e['text']}"
                  + (f" Why: {e['why']}" if e.get("why") else "") + f" (recorded by {e.get('who')}, "
                  f"{(e.get('when') or '')[:10]}).{lifecycle_hint(e)} Do it the way the rule says instead. If the user "
                  f"explicitly asks for an exception this time, run `wb allow {e['id']} --why \"<their words>\"` (the "
                  f"rule stays); only if they want the rule gone for good, `wb forget {e['id']} --why \"...\"`.")
        trace("PreToolUse", decision="deny", id=e["id"], target=t, injected=len(reason))
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}
    # Inform level: the edit goes ahead; it is counted as a violation once it has actually run (PostToolUse).
    notes = [f"[workbook] This edit to {t or 'the project'} goes against the project's rule `{e['id']}`: {e['text']}"
             + (f" Why: {e['why']}" if e.get("why") else "") + " Undo it and follow the rule." for e, t in hits]
    trace("PreToolUse", decision="allow-with-note", ids=[e["id"] for e, _ in hits], injected=len("\n".join(notes)))
    return context("PreToolUse", "\n".join(notes))


def call_key(inp):
    """One tool call, however many hooks see it: its tool_use_id, else a hash of what it does."""
    if inp.get("tool_use_id"):
        return inp["tool_use_id"]
    raw = json.dumps([inp.get("session_id"), inp.get("tool_name"), inp.get("tool_input")], sort_keys=True)
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def count_violations(inp, wb):
    """After a write actually ran: count it once per rule and tool call against inform-level no-edit rules it broke;
    the second one turns the rule into a block. Denied or cancelled calls never get here."""
    targets = write_targets(inp.get("tool_name", ""), inp.get("tool_input") or {}, wb.root, inp.get("cwd"))
    if not targets or wb.damaged:
        return None
    ci = case_insensitive(wb.root)
    session, key = inp.get("session_id", ""), call_key(inp)
    hits = [(e, t) for e, t in guards_hit(wb, targets, allowed_ids(wb, session), ci) if e.get("enforce") != "block"]
    if not hits:
        return None
    counted = {(ev.get("id"), ev.get("call")) for ev in wb.read_journal() if ev.get("kind") == "violation"}
    notes = []
    with wb.transaction():
        for e0, t in hits:
            e = wb.get(e0["id"], active=True)
            if not e or (e["id"], key) in counted or e.get("enforce") == "block":
                continue
            n = e.get("violations", 0)
            e["violations"] = (n if isinstance(n, int) and not isinstance(n, bool) else 0) + 1
            wb.journal("violation", id=e["id"], target=t, call=key, session=session)
            if e["violations"] >= BLOCK_AFTER_VIOLATIONS:
                e["enforce"] = "block"
                notes.append(f"[workbook] Rule `{e['id']}` (\"{e['text']}\") has now been broken {e['violations']} "
                             "times, so from now on edits there are blocked. Undo this edit and do it the way the rule says.")
    trace("PostToolUse", decision="violation", ids=[e["id"] for e, _ in hits], injected=len("\n".join(notes)))
    return context("PostToolUse", "\n".join(notes)) if notes else None


def lifecycle_hint(e):
    u = e.get("until") or {}
    if u.get("merged"):
        return f" It ends by itself once branch `{u['merged']}` is merged."
    if u.get("date"):
        return f" It ends by itself on {u['date']}."
    if u.get("gone"):
        return f" It ends by itself once `{u['gone']}` is gone."
    return ""


# ---------- failures ----------

def on_failure(inp, wb, error_text):
    """Journal only a strict allowlisted command skeleton, its hash and a fixed error category: never raw
    commands, arbitrary arguments or raw error output. Same template twice in a session: one cue."""
    if wb.damaged:
        return None  # never ask to record into a read-only store
    session = inp.get("session_id", "")
    raw_cmd = (inp.get("tool_input") or {}).get("command", "")
    template = command_template(raw_cmd, wb.root)
    cmd_hash = hashlib.sha256(template.encode()).hexdigest()[:12]
    err_cat = error_category(error_text)
    first_time = not any(ev.get("kind") == "failure" and ev.get("session") == session
                         and (ev.get("cmd_hash") == cmd_hash or ev.get("command") == template)
                         for ev in wb.read_journal())
    wb.journal("failure", session=session, command=template, cmd_hash=cmd_hash, error=err_cat)
    trace("ToolFailure", command=template, error=err_cat, injected=len(FAILURE_CUE) if first_time else 0)
    if first_time:
        return context(inp.get("hook_event_name", "PostToolUseFailure"), FAILURE_CUE)
    return None


def is_wb_record(inp):
    command = (inp.get("tool_input") or {}).get("command", "") if inp.get("tool_name") == "Bash" else ""
    return bool(wb_runs(command, "(?:remember|forget|allow)"))


def tool_failure(inp, wb):
    if inp.get("tool_name") != "Bash" or inp.get("is_interrupt"):
        return None
    if is_wb_record(inp):
        # `wb` declining (exit 3: "already said there") is an answer, not a failure: the moment is dealt with.
        if re.search(r"not recorded yet|[Ee]xit code 3\b", str(inp.get("error", ""))):
            wb.journal("settled", session=inp.get("session_id", ""))
        return None
    return on_failure(inp, wb, str(inp.get("error", "")))


def _output(inp):
    resp = inp.get("tool_response") or {}
    return resp if isinstance(resp, str) else f"{resp.get('stdout', '')}\n{resp.get('stderr', '')}"


GRANT_NONCE = re.compile(r"\[grant:([0-9a-f]{16})\]")
PENDING_SECONDS = 60


def _pending_grant(wb, output, eid):
    """Unconsumed `pending-grant` written by `wb allow` for `eid` within PENDING_SECONDS whose nonce
    also appears in the command's own stdout. Spoofed echo text without a matching pending-grant fails."""
    from datetime import datetime, timedelta, timezone
    nonces = set(GRANT_NONCE.findall(output or ""))
    if not nonces:
        return None
    events = wb.read_journal()
    consumed = {ev.get("nonce") for ev in events if ev.get("kind") == "granted" and ev.get("nonce")}
    now_dt, best = datetime.now(timezone.utc), None
    for ev in events:
        if (ev.get("kind") != "pending-grant" or ev.get("id") != eid
                or ev.get("nonce") not in nonces or ev.get("nonce") in consumed):
            continue
        try:
            ts = datetime.fromisoformat(str(ev.get("t", "")).replace("Z", "+00:00"))
            if ts.tzinfo is None:
                ts = ts.replace(tzinfo=timezone.utc)
            age = now_dt - ts
        except (TypeError, ValueError):
            continue
        if age < timedelta(seconds=-5) or age > timedelta(seconds=PENDING_SECONDS):
            continue
        if best is None or ev.get("t", "") > best.get("t", ""):
            best = ev
    return best


ECHOED_STATUS = re.compile(r"\becho\b[^;&|\n]*\$\?")  # the command prints its own exit status


def post_tool(inp, wb):
    """After a tool call ran: count violations, bind `wb allow` grants to this session, notice settled moments and
    failures hidden behind a pipe (`cmd | tail` exits 0)."""
    notes = count_violations(inp, wb)
    if inp.get("tool_name") != "Bash":
        return notes
    command = (inp.get("tool_input") or {}).get("command", "").strip()
    output = _output(inp)
    session = inp.get("session_id", "")
    for eid in dict.fromkeys(allow_ids_in(command)):
        m = re.search(r"Exception for `" + re.escape(eid) + r"` in this session for the next (\d+) minutes", output)
        pending = _pending_grant(wb, output, eid) if (m and session) else None
        if pending and session:
            wb.journal("granted", id=eid, session=session, minutes=pending.get("minutes") or int(m.group(1)),
                       why=pending.get("why", ""), nonce=pending.get("nonce"), call=call_key(inp),
                       rev=pending.get("rev", ""))
    if is_wb_record(inp):
        wb.journal("settled", session=session)
        return notes
    statuses = re.findall(r"(?im)^\W*(?:exit(?:ed)?(?:[ _]?(?:code|status))?|status|rc)\W{0,3}(\d{1,3})\W*$", output)
    if ECHOED_STATUS.search(command) and statuses and statuses[-1] != "0" and not only_reads(command):
        return on_failure(inp, wb, output) or notes  # `cmd; echo "exit $?"` exits 0 but printed a failing status
    if "|" not in command or only_reads(command):
        return notes
    failed = FAILED_OUTPUT.search(output) or re.search(r"\b\d+ (?:failed|errors?)\b", output)
    passed_only = re.search(r"(^|\n)OK\b|\b\d+ passed\b", output) and not re.search(r"\b\d+ (?:failed|errors?)\b", output)
    if failed and not passed_only:
        return on_failure(inp, wb, output) or notes
    return notes


# ---------- Stop: finalize the session's draft ----------

def map_review(wb, session, events):
    """One line for the Stop review when this session changed the project meaningfully (a new commit, or several
    files) and the project map was not updated in it. At most once per session; an absent map is suggested once per
    project. A map kept by hand is never touched. '' otherwise."""
    from . import projectmap as pm
    try:
        st = pm.state(wb.root)
        mine = [ev for ev in events if ev.get("session") == session]
        if st == "human" or any(ev.get("kind") == "map-reviewed" for ev in mine):
            return ""
        if st == "absent" and any(ev.get("kind") == "map-suggested" for ev in events):
            return ""
        base = next((ev for ev in reversed(mine) if ev.get("kind") == "map-base"), None)
        if not base:
            return ""
        if st == "owned" and pm.path(wb.root).stat().st_mtime > _epoch(base.get("t", "")):
            return ""  # edited in this session already (by hand or by Claude)
        change = pm.meaningful_change(wb.root, base)
        if not change:
            return ""
    except (OSError, ValueError):
        return ""
    wb.journal("map-reviewed", session=session)
    if st == "absent":
        wb.journal("map-suggested", session=session)
        return (f"- This session changed the project ({change}) and it has no project map. If a short orientation "
                "page would help the next session, create WORKBOOK.md section by section: `wb map set \"Purpose\" "
                "\"...\"`, `wb map set \"Current state\" \"...\"`, `wb map set \"Map\" \"...\"` (pointers to where "
                "things live). Keep rules and decisions in `wb remember`.")
    return (f"- This session changed the project ({change}). If that changes what WORKBOOK.md says (current state, "
            "where things live, workflow, next steps), update only the affected section: `wb map set \"<Section>\" "
            "\"<text>\"`. Slim, with pointers; no rules (those are entries).")


def _epoch(stamp):
    from datetime import datetime
    try:
        return datetime.fromisoformat(stamp).timestamp()
    except ValueError:
        return 0.0


def stop(inp, wb):
    if wb.damaged or inp.get("stop_hook_active"):
        return None
    session = inp.get("session_id", "")
    events = wb.read_journal()
    last_settled = max([ev["t"] for ev in events if ev.get("kind") in ("settled", "reviewed")
                        and ev.get("session") == session] or [""])
    pending = [ev for ev in events if ev.get("session") == session and ev.get("kind") in ("cue", "failure")
               and ev["t"] > last_settled]
    map_note = map_review(wb, session, events)
    if not pending:
        if not map_note:
            return None
        reason = ("[workbook] Before you finish:\n" + map_note + "\nIf the map still describes the project, change nothing. Either way, your next "
                  "message replaces your previous answer as the one the user reads: give the complete answer to their "
                  "request again, including the outcome and warnings, with no commentary about this review.")
        trace("Stop", decision="block", pending=0, map=True, injected=len(reason))
        return {"decision": "block", "reason": reason}
    wb.journal("reviewed", session=session)
    items = []
    cue_count = sum(1 for ev in pending if ev["kind"] == "cue")
    if cue_count:
        items.append("- A user message in this turn sounded like a durable decision, rule, constraint or correction.")
    for ev in [x for x in pending if x["kind"] == "failure"][-4:]:
        items.append(f"- A command failed: `{ev.get('command', '')[:150]}` ({ev.get('error', 'nonzero_exit')})")
    reason = ("[workbook] Before you finish: this turn had moments worth keeping for future sessions, and nothing "
              "was recorded yet.\n" + "\n".join(items) + "\nLook back at this turn in our conversation. If something "
              "is a durable decision, rule, constraint or lesson about how this project works, record it now (using "
              "symbolic references like `$VAR_NAME` instead of secret values):\n  " + RECORD_HOWTO +
              "\nIf nothing is worth keeping, record nothing. Either way, your next message replaces your previous "
              "answer as the one the user reads: give the complete answer to their request again, including the "
              "outcome, warnings and blocked actions, with no commentary about this review.")
    if map_note:
        reason += "\n" + map_note
    trace("Stop", decision="block", pending=len(pending), map=bool(map_note), injected=len(reason))
    return {"decision": "block", "reason": reason}


HANDLERS = {"session-start": session_start, "prompt": prompt_submit, "pre-tool": pre_tool,
            "post-tool": post_tool, "tool-failure": tool_failure, "stop": stop}


def main(argv=None):
    name = (argv or sys.argv[1:] or [""])[0]
    try:
        inp = json.load(sys.stdin)
    except ValueError:
        return 0
    try:
        wb = Workbook()
        out = HANDLERS[name](inp, wb)
    except Exception as exc:  # never break the session
        trace("error", handler=name, error=repr(exc)[:300])
        return 0
    if out:
        sys.stdout.write(json.dumps(out))
    return 0
