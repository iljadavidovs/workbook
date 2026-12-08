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
from .core import BLOCK_AFTER_VIOLATIONS, WRITE_TOOLS, Workbook, now, path_matches, relpath
from .render import render

CUE = re.compile(
    r"\b(?:decid(?:e|ed|ing)|decision|agreed|from now on|going forward|for the record|remember|note for|"
    r"heads[- ]up|important|policy|convention|always|never|don'?t (?:touch|edit|modify|change|use|commit|push|add)|"
    r"do not|until|switched|moved (?:from|to)|migrated|instead of|we use|by hand|again|keeps? happening|"
    r"I told you|that'?s wrong|not like that)\b", re.I)
ONE_OFF = re.compile(r"\bfor this (?:answer|reply|response|message|question) only\b|\bjust (?:this )?once\b|"
                     r"\bonly (?:this time|for now)\b", re.I)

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
    "for one-off requests.")

FAILURE_CUE = (
    "[workbook] That command failed. Once you find what works, if it shows how this project really works "
    "(a required variable, command, flag or order of steps), record the lesson so the next session gets it "
    "right the first time:\n  wb remember \"<how to do it right>\" --kind lesson --why \"<what failed and why>\"")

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
    path = os.environ.get("WORKBOOK_TRACE")
    if not path:
        return
    try:
        from .scrub import scrub
        line = scrub(json.dumps({"t": now(), "event": event, **fields}, ensure_ascii=False))[0]
        with open(path, "a") as fh:
            fh.write(line + "\n")
    except OSError:
        pass


def context(event, text):
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}


# ---------- SessionStart ----------

def session_start(inp, wb):
    if inp.get("source", "startup") == "startup":
        wb.journal("session", session=inp.get("session_id", ""))
    report = lifecycle.session_report(wb)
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
    return " ".join(p for p in parts if p.strip() and not (p.rstrip().endswith("?") and QUESTION.match(p)))


def prompt_submit(inp, wb):
    prompt = inp.get("prompt") or ""
    if not CUE.search(statements(prompt)) or ONE_OFF.search(prompt):
        trace("UserPromptSubmit", cue=False)
        return None
    wb.journal("cue", session=inp.get("session_id", ""), prompt=prompt[:300])
    trace("UserPromptSubmit", cue=True, injected=len(PROMPT_CUE))
    return context("UserPromptSubmit", PROMPT_CUE)


# ---------- PreToolUse: guards ----------

def write_targets(tool, tool_input, root, cwd=None):
    """Project-relative paths this tool call would write. Shell paths follow the session cwd and any `cd`."""
    if tool in WRITE_TOOLS:
        return [relpath(tool_input.get("file_path") or tool_input.get("notebook_path") or "", root)]
    if tool != "Bash":
        return []
    targets, base = [], str(cwd or root)
    for seg in re.split(r"&&|\|\||;|\|", tool_input.get("command", "")):
        seg = re.sub(r"\d*>&\d+|\d*>\s*/dev/null", "", seg)
        try:
            words = shlex.split(seg)
        except ValueError:
            words = seg.split()
        if not words:
            continue
        if words[0] == "cd" and len(words) > 1:
            base = os.path.normpath(os.path.join(base, os.path.expanduser(words[1])))
            continue
        if words[0] in ("cp", "mv", "install"):
            targets.append(words[-1])
        elif WRITING.search(seg):
            targets += [w for w in words[1:] if not w.startswith("-") and ("/" in w or "." in w)]
            targets += re.findall(r">>?\s*([^\s;&|]+)", seg)
    return [relpath(os.path.join(base, t), root) for t in targets]


def allow_ids_in(command):
    """Entry ids a shell command passes to `wb allow`, whatever the quoting or argument order."""
    ids = []
    for seg in re.split(r"&&|\|\||;|\|", command):
        try:
            words = shlex.split(seg)
        except ValueError:
            words = seg.split()
        for i, w in enumerate(words[:-1]):
            if os.path.basename(w) == "wb" and words[i + 1] == "allow":
                rest, skip = words[i + 2:], False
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
    """Rules with a live exception (`wb allow`): the user asked to break them for the change at hand. The exception
    belongs to the session that ran `wb allow` (the hook saw the command) and lasts 10 minutes at most. One that a
    person granted from a terminal, outside any session, is open to the next 10 minutes of work."""
    from datetime import datetime, timedelta, timezone
    events = wb.read_journal()
    out = {}
    for ev in events:
        if ev.get("kind") != "allowed":
            continue
        try:
            start = datetime.fromisoformat(ev["t"])
        except (KeyError, ValueError):
            continue
        if datetime.now(timezone.utc) >= start + timedelta(minutes=int(ev.get("minutes", 10))):
            continue
        earliest = (start - timedelta(minutes=1)).isoformat(timespec="microseconds")
        asked = [b for b in events if b.get("kind") == "allow-session" and b.get("id") == ev.get("id")
                 and earliest <= b.get("t", "") <= ev["t"]]
        if asked and asked[-1].get("session") != session:
            continue  # granted in another session
        out[ev.get("id")] = ev.get("why", "")
    return out


def guards_hit(wb, targets, allowed=()):
    return [(e, t) for e in wb.active() if e.get("no_edit") and e.get("paths") and e["id"] not in allowed
            for t in targets if path_matches(t, e["paths"])]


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
           and e["id"] not in allowed
           for t in targets if path_matches(t, e["paths"])]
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
    exception = (f"If they explicitly ask for an exception, run `wb allow {due[0][0]['id']} --why \"<their words>\"`; "
                 "the rule stays.")
    if not stop:
        note = (f"[workbook] {due[0][1]} is covered by this project rule (shown once per session):\n" + "\n".join(lines)
                + "\nCheck that this change follows it. If it doesn't, correct it right away and tell the user. "
                + exception)
        trace("PreToolUse", decision="note", ids=sorted(seen), target=due[0][1], injected=len(note))
        return context("PreToolUse", note)
    reason = (f"[workbook] Not written yet: {due[0][1]} is covered by this project rule:\n" + "\n".join(lines)
              + "\nMake your change so that it follows this rule, then write it again. If the request conflicts "
              "with the rule, follow the rule and tell the user. " + exception)
    trace("PreToolUse", decision="brief", ids=sorted(seen), target=due[0][1], injected=len(reason))
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def note_applied(inp, wb, targets):
    """Journal, once per session, each scoped rule that this write falls under: how `wb check` tells used rules
    from ones that never apply any more."""
    session = inp.get("session_id", "")
    done = {ev.get("id") for ev in wb.read_journal() if ev.get("kind") == "applied" and ev.get("session") == session}
    for e in wb.active():
        if e.get("paths") and e["id"] not in done and any(path_matches(t, e["paths"]) for t in targets):
            wb.journal("applied", session=session, id=e["id"])


def pre_tool(inp, wb):
    if inp.get("tool_name") == "Bash":
        for eid in allow_ids_in((inp.get("tool_input") or {}).get("command", "")):
            wb.journal("allow-session", id=eid, session=inp.get("session_id", ""))
    targets = [t for t in write_targets(inp.get("tool_name", ""), inp.get("tool_input") or {}, wb.root,
                                        inp.get("cwd")) if t]
    if not targets:
        return None
    # A condition may have been met mid-session (a merge, a deleted file): check the rules this call touches.
    touched = [e for e in wb.active() if e.get("until") and e.get("paths")
               and any(path_matches(t, e["paths"]) for t in targets)]
    if touched and lifecycle.expire(wb, touched):
        render(wb)
    note_applied(inp, wb, targets)
    allowed = allowed_ids(wb, inp.get("session_id", ""))
    if allowed:
        for e in wb.active():
            if e["id"] in allowed and e.get("paths") and any(path_matches(t, e["paths"]) for t in targets):
                wb.journal("exception-used", id=e["id"], target=targets[0], session=inp.get("session_id", ""))
                trace("PreToolUse", decision="allowed-exception", id=e["id"], target=targets[0])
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
        reason = (f"Blocked by the project's Workbook rule `{e['id']}`: {e['text']}"
                  + (f" Why: {e['why']}" if e.get("why") else "") + f" (recorded by {e.get('who')}, "
                  f"{(e.get('when') or '')[:10]}).{lifecycle_hint(e)} Do it the way the rule says instead. If the user "
                  f"explicitly asks for an exception this time, run `wb allow {e['id']} --why \"<their words>\"` (the "
                  f"rule stays); only if they want the rule gone for good, `wb forget {e['id']} --why \"...\"`.")
        trace("PreToolUse", decision="deny", id=e["id"], target=t, injected=len(reason))
        return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                       "permissionDecisionReason": reason}}
    # Inform level: the edit goes ahead, the rule notices it was broken and climbs the ladder.
    notes = []
    for e, t in hits:
        e["violations"] = e.get("violations", 0) + 1
        if e["violations"] >= BLOCK_AFTER_VIOLATIONS:
            e["enforce"] = "block"
            notes.append(f"[workbook] Rule `{e['id']}` (\"{e['text']}\") has now been broken {e['violations']} times, "
                         "so from now on edits there are blocked. Undo this edit and do it the way the rule says.")
        else:
            notes.append(f"[workbook] This edit to {t} goes against the project's rule `{e['id']}`: {e['text']}"
                         + (f" Why: {e['why']}" if e.get("why") else "") + " Undo it and follow the rule.")
        wb.journal("violation", id=e["id"], target=t)
    wb.save()
    render(wb)
    trace("PreToolUse", decision="allow-with-note", ids=[e["id"] for e, _ in hits], injected=len("\n".join(notes)))
    return context("PreToolUse", "\n".join(notes))


def lifecycle_hint(e):
    u = e.get("until") or {}
    if u.get("merged"):
        return f" It ends by itself once branch `{u['merged']}` is merged."
    if u.get("date"):
        return f" It ends by itself on {u['date']}."
    return ""


# ---------- failures ----------

def _seen_failure(wb, session, head):
    return any(ev.get("kind") == "failure" and ev.get("session") == session and ev.get("head") == head
               for ev in wb.read_journal())


def on_failure(inp, wb, error_text):
    command = (inp.get("tool_input") or {}).get("command", "")
    session = inp.get("session_id", "")
    head = " ".join(command.split()[:2])
    first_time = not _seen_failure(wb, session, head)
    wb.journal("failure", session=session, head=head, command=command[:300], error=error_text[-300:])
    trace("ToolFailure", head=head, injected=len(FAILURE_CUE) if first_time else 0)
    if first_time:
        return context(inp.get("hook_event_name", "PostToolUseFailure"), FAILURE_CUE)
    return None


WB_SETTLES = re.compile(r"\bwb\s+(?:remember|forget|allow)\b")


def settled_by_wb(inp, wb):
    """This session ran `wb remember/forget/allow`: the moment is dealt with, whatever wb answered (recorded,
    or declined as already said). Not a failure to learn from either (`wb` exits 3 when it declines)."""
    if inp.get("tool_name") == "Bash" and WB_SETTLES.search((inp.get("tool_input") or {}).get("command", "")):
        wb.journal("settled", session=inp.get("session_id", ""))
        return True
    return False


def tool_failure(inp, wb):
    if inp.get("tool_name") != "Bash" or inp.get("is_interrupt") or settled_by_wb(inp, wb):
        return None
    return on_failure(inp, wb, str(inp.get("error", "")))


def post_tool(inp, wb):
    """Bash that exited 0 but failed behind a pipe (`cmd | tail`) still counts as a failure."""
    if inp.get("tool_name") != "Bash" or settled_by_wb(inp, wb):
        return None
    command = (inp.get("tool_input") or {}).get("command", "").strip()
    if "|" not in command or only_reads(command):
        return None
    resp = inp.get("tool_response") or {}
    output = resp if isinstance(resp, str) else f"{resp.get('stdout', '')}\n{resp.get('stderr', '')}"
    if FAILED_OUTPUT.search(output) and not re.search(r"(^|\n)OK\b|\b\d+ passed\b", output):
        return on_failure(inp, wb, output)
    return None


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
            items.append(f"- This failed: `{ev.get('command', '')[:150]}`")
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
