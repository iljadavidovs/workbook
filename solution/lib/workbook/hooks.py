"""Hook handlers. Each reads the hook's JSON on stdin and prints at most one JSON answer.

Design: hooks are deterministic and cheap. They never call a model. They notice moments (a prompt that
sounds durable, a failed command, an edit under a guarded path) and either hand Claude a short cue or
enforce a recorded rule. Claude, with the full conversation in view, does the remembering via `wb`.
Nothing is injected when nothing is relevant. Any internal error is swallowed: a memory plugin must
never break the session.
"""
import json
import os
import re
import shlex
import sys

from . import lifecycle
from pathlib import Path

from .core import BLOCK_AFTER_VIOLATIONS, WRITE_TOOLS, Workbook, now, path_matches, relpath
from .render import render
from .scrub import command_template, scrub_tree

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
    """Optional debugging trace (only when WORKBOOK_TRACE names a file): scrubbed with the project's own secrets."""
    path = os.environ.get("WORKBOOK_TRACE")
    if not path:
        return
    try:
        from .core import project_root
        from .scrub import scrub
        line = scrub(json.dumps({"t": now(), "event": event, **fields}, ensure_ascii=False), project_root())[0]
        with open(path, "a") as fh:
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


def session_start(inp, wb):
    expose_wb()
    if inp.get("source", "startup") == "startup":
        wb.journal("session", session=inp.get("session_id", ""))
    report = lifecycle.session_report(wb, journal_offers=True)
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
    idx = Index(wb.entries)
    if not idx.entries:
        return ""
    surfaced = {ev.get("id") for ev in wb.read_journal() if ev.get("kind") == "surfaced" and ev.get("session") == session}
    candidates = [e for e in idx.entries if e.get("kind") != "family" and e["id"] not in surfaced
                  and (folded(e, idx.families) or e.get("paths"))]
    hits = idx.rank(prompt, candidates, limit=DISCOVER_MAX)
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
    cue = cue_in(prompt)
    if cue:
        wb.journal("cue", session=inp.get("session_id", ""), prompt=prompt)  # scrubbed whole, then clipped
    text = "\n\n".join(x for x in (found, PROMPT_CUE if cue else "") if x)
    trace("UserPromptSubmit", cue=cue, discovered=bool(found), injected=len(text))
    return context("UserPromptSubmit", text) if text else None


# ---------- PreToolUse: guards ----------

# What a shell command writes. Only destinations count: reading a protected file to write a report elsewhere is
# fine. Supported: redirections, cp/mv/install/rsync/ln, rm/touch/truncate/tee/dd, sed -i, perl/ruby -i, git
# mv/rm/checkout/restore, common formatters. Scripts and interpreters that write files are not visible to a hook:
# the native permission system and sandbox are the security boundary, this guard keeps recorded rules.
WRAPPERS = {"sudo", "command", "env", "nice", "time", "nohup", "xargs", "npx", "uvx", "pnpm", "yarn", "bunx"}
ALL_ARGS = {"rm", "rmdir", "unlink", "shred", "truncate", "touch", "tee", "chmod", "chown"}
FORMATTERS = {"black", "isort", "autopep8", "yapf", "prettier", "eslint", "gofmt", "goimports", "rustfmt",
              "clang-format", "ruff", "autoflake", "dos2unix", "standard"}
REDIRECT = re.compile(r"^(?:\d|&)?>>?\|?(.*)$")


def _segment_targets(words):
    """(path, is_dir_hint) pairs a single shell command writes."""
    out, rest = [], []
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
    while rest and (re.match(r"^[A-Za-z_]\w*=", rest[0]) or os.path.basename(rest[0]) in WRAPPERS):
        rest = rest[1:]
    if rest[:2] in (["python", "-m"], ["python3", "-m"]):
        rest = rest[2:]
    if not rest:
        return out
    prog, args = os.path.basename(rest[0]), rest[1:]
    flags = [w for w in args if w.startswith("-")]
    plain = [w for w in args if not w.startswith("-")]
    if prog in ("cp", "install", "rsync", "ln"):
        tdir = next((args[k + 1] for k, w in enumerate(args[:-1]) if w in ("-t", "--target-directory")), None)
        out += [tdir] if tdir else plain[-1:]
    elif prog == "mv":
        tdir = next((args[k + 1] for k, w in enumerate(args[:-1]) if w in ("-t", "--target-directory")), None)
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
        rel = relpath(tool_input.get("file_path") or tool_input.get("notebook_path") or "", root)
        return [(rel, False)] if rel else []
    if tool != "Bash":
        return []
    targets, base = [], str(cwd or root)
    for seg in re.split(r"&&|\|\||;|\||\n", tool_input.get("command", "")):
        try:
            words = shlex.split(seg, comments=True)
        except ValueError:
            words = seg.split()
        if not words:
            continue
        if words[0] == "cd" and len(words) > 1:
            base = os.path.normpath(os.path.join(base, os.path.expanduser(words[1])))
            continue
        for t in _segment_targets(words):
            full = os.path.normpath(os.path.join(base, os.path.expanduser(t)))
            if not os.path.isabs(full):
                continue
            rel = relpath(full, root)
            rel = "" if rel == "." else rel
            inside = rel or os.path.realpath(full) == os.path.realpath(str(root))
            if inside:
                targets.append((rel, t.endswith("/") or os.path.isdir(full)))
    return targets


def applies(e, targets):
    """The first target under the entry's paths, or None."""
    return next((t for t, d in targets if path_matches(t, e.get("paths"), is_dir=d)), None)


def wb_runs(command, sub):
    """Is `wb <sub>` run by this command (at a command position, not merely mentioned in text)?"""
    return [seg for seg in re.split(r"&&|\|\||;|\||\n|\$\(", command)
            if re.match(r"\s*(?:[\w./-]*/)?wb\s+" + sub + r"\b", seg)]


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
    both the session and the output). It lasts the minutes it was granted for, at most 60."""
    from datetime import datetime, timedelta, timezone
    out = {}
    for ev in wb.read_journal():
        if ev.get("kind") != "granted" or not session or ev.get("session") != session:
            continue
        try:
            start = datetime.fromisoformat(ev["t"])
            minutes = min(int(ev.get("minutes", 10)), 60)
        except (KeyError, ValueError, TypeError):
            continue
        if datetime.now(timezone.utc) < start + timedelta(minutes=minutes):
            out[ev.get("id")] = ev.get("why", "")
    return out


def guards_hit(wb, targets, allowed=()):
    return [(e, t) for e in wb.active() if e.get("no_edit") and e.get("paths") and e["id"] not in allowed
            for t in [applies(e, targets)] if t is not None]


def briefing(inp, wb, targets):
    """First write this session under a scoped rule's paths: show the rule at the moment it matters. Native path
    rules only load on reads; a heredoc or a new file can miss them.
    - A rule that forbids touching the files (--no-edit): stop once, before anything is written.
    - A rule about how to write there: let the write through and ask Claude to check it (field trial: stopping
      every first write, even an unrelated docstring, taught Claude to retry blindly)."""
    session = inp.get("session_id", "")
    briefed = {ev.get("id") for ev in wb.read_journal() if ev.get("kind") == "briefed" and ev.get("session") == session}
    allowed = allowed_ids(wb, session)
    due = [(e, t) for e in wb.active() if e.get("paths") and e["id"] not in briefed and e.get("enforce") != "block"
           and e["id"] not in allowed for t in [applies(e, targets)] if t is not None]
    if not due:
        return None
    seen, lines, stop = set(), [], False
    for e, t in due:
        if e["id"] in seen:
            continue
        seen.add(e["id"])
        stop = stop or bool(e.get("no_edit"))
        wb.journal("briefed", session=session, id=e["id"])
        lines.append(f"- {e['text']}" + (f" Why: {e['why']}" if e.get("why") else "")
                     + f" (`{e['id']}`, {', '.join(e['paths'])})")
    where = due[0][1] or "the project folder"
    exception = (f"If they explicitly ask for an exception, run `wb allow {due[0][0]['id']} --why \"<their words>\"`; "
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


def note_applied(inp, wb, targets):
    """Journal, once per session, each scoped rule that this write falls under (usage is review evidence only)."""
    session = inp.get("session_id", "")
    done = {ev.get("id") for ev in wb.read_journal() if ev.get("kind") == "applied" and ev.get("session") == session}
    for e in wb.active():
        if e.get("paths") and e["id"] not in done and applies(e, targets) is not None:
            wb.journal("applied", session=session, id=e["id"])


def pre_tool(inp, wb):
    """Guards. Nothing here writes the store, so a damaged store (read from its last good copy) still guards."""
    targets = write_targets(inp.get("tool_name", ""), inp.get("tool_input") or {}, wb.root, inp.get("cwd"))
    if not targets:
        return None
    # A condition may have been met mid-session (a merge, a deleted file): check the rules this call touches.
    touched = [e for e in wb.active() if e.get("until") and e.get("paths") and applies(e, targets) is not None]
    if touched and not wb.damaged:
        try:
            lifecycle.expire(wb, touched)
        except Exception as exc:  # the guard decision below must still be made (fail closed, not open)
            trace("error", handler="pre-tool expire", error=repr(exc)[:200])
    note_applied(inp, wb, targets)
    session = inp.get("session_id", "")
    allowed = allowed_ids(wb, session)
    for e in wb.active():
        if e["id"] in allowed and e.get("paths") and applies(e, targets) is not None:
            wb.journal("exception-used", id=e["id"], target=applies(e, targets), session=session)
            trace("PreToolUse", decision="allowed-exception", id=e["id"])
    hits = guards_hit(wb, targets, allowed)
    if not any(e.get("enforce") == "block" for e, _ in hits):
        brief = briefing(inp, wb, targets)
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
    import hashlib
    raw = json.dumps([inp.get("session_id"), inp.get("tool_name"), inp.get("tool_input")], sort_keys=True)
    return hashlib.sha1(raw.encode()).hexdigest()[:16]


def count_violations(inp, wb):
    """After a write actually ran: count it once per rule and tool call against inform-level no-edit rules it broke;
    the second one turns the rule into a block. Denied or cancelled calls never get here."""
    targets = write_targets(inp.get("tool_name", ""), inp.get("tool_input") or {}, wb.root, inp.get("cwd"))
    if not targets or wb.damaged:
        return None
    session, key = inp.get("session_id", ""), call_key(inp)
    hits = [(e, t) for e, t in guards_hit(wb, targets, allowed_ids(wb, session)) if e.get("enforce") != "block"]
    if not hits:
        return None
    counted = {(ev.get("id"), ev.get("call")) for ev in wb.read_journal() if ev.get("kind") == "violation"}
    notes = []
    with wb.transaction():
        for e0, t in hits:
            e = wb.get(e0["id"], active=True)
            if not e or (e["id"], key) in counted or e.get("enforce") == "block":
                continue
            e["violations"] = e.get("violations", 0) + 1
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
    return ""


# ---------- failures ----------

def signature(error_text):
    """The line that says what went wrong (an error line, else the last line), not the whole output."""
    lines = [x.strip() for x in str(error_text).splitlines() if x.strip()]
    hits = [x for x in lines if FAILED_OUTPUT.search(x)]
    return ((hits or lines or [""])[-1])[:200]


def on_failure(inp, wb, error_text):
    """Journal a sanitized template of the command (program, subcommands, flags, paths; values as placeholders) and
    the error's signature line, never the raw command or output. Same template twice in a session: one cue."""
    session = inp.get("session_id", "")
    # Scrubbed together: a value the command marks as secret (`--token abc...`) is removed from the error too.
    command, error_text = scrub_tree([(inp.get("tool_input") or {}).get("command", ""), str(error_text)], wb.root)[0]
    template = command_template(command, wb.root)
    first_time = not any(ev.get("kind") == "failure" and ev.get("session") == session and ev.get("command") == template
                         for ev in wb.read_journal())
    wb.journal("failure", session=session, command=template, error=signature(error_text))
    trace("ToolFailure", command=template, injected=len(FAILURE_CUE) if first_time else 0)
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


def post_tool(inp, wb):
    """After a tool call ran: count violations, bind `wb allow` grants to this session, notice settled moments and
    failures hidden behind a pipe (`cmd | tail` exits 0)."""
    notes = count_violations(inp, wb)
    if inp.get("tool_name") != "Bash":
        return notes
    command = (inp.get("tool_input") or {}).get("command", "").strip()
    output = _output(inp)
    session = inp.get("session_id", "")
    for eid in allow_ids_in(command):
        m = re.search(r"Exception for `" + re.escape(eid) + r"` in this session for the next (\d+) minutes", output)
        if m and session:
            wb.journal("granted", id=eid, session=session, minutes=int(m.group(1)), call=call_key(inp))
    if is_wb_record(inp):
        wb.journal("settled", session=session)
        return notes
    if "|" not in command or only_reads(command):
        return notes
    failed = FAILED_OUTPUT.search(output) or re.search(r"\b\d+ (?:failed|errors?)\b", output)
    passed_only = re.search(r"(^|\n)OK\b|\b\d+ passed\b", output) and not re.search(r"\b\d+ (?:failed|errors?)\b", output)
    if failed and not passed_only:
        return on_failure(inp, wb, output) or notes
    return notes


# ---------- Stop: finalize the session's draft ----------

def stop(inp, wb):
    if inp.get("stop_hook_active"):
        return None
    session = inp.get("session_id", "")
    events = wb.read_journal()
    last_settled = max([ev["t"] for ev in events if ev.get("kind") in ("settled", "reviewed")
                        and ev.get("session") == session] or [""])
    pending = [ev for ev in events if ev.get("session") == session and ev.get("kind") in ("cue", "failure")
               and ev["t"] > last_settled]
    if not pending:
        return None
    wb.journal("reviewed", session=session)
    items = []
    for ev in pending[-5:]:
        if ev["kind"] == "cue":
            items.append(f"- The user said: \"{ev.get('prompt', '')[:200]}\"")
        else:
            items.append(f"- This failed: `{ev.get('command', '')[:150]}` ({ev.get('error', '')[:120]})")
    reason = ("[workbook] Before you finish: this turn had moments worth keeping for future sessions, and nothing "
              "was recorded yet.\n" + "\n".join(items) + "\nIf one of them is a durable decision, rule, constraint or "
              "lesson about how this project works, record it now:\n  " + RECORD_HOWTO +
              "\nIf none is worth keeping, end your turn now without writing anything more; your answer above stands.")
    trace("Stop", decision="block", pending=len(pending), injected=len(reason))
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
