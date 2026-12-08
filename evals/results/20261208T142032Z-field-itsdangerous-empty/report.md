# Field trial `itsdangerous`, arm empty, model sonnet, tools safe

Small, mature Python library (Pallets). No CLAUDE.md. Knowledge a maintainer would say aloud.
Total cost $0.37.


## Session A

**Prompt:** Give me a two-sentence overview of how signing works in src/itsdangerous/signer.py.

- tools: 1; writes: -; cost $0.042

> `Signer.sign` derives a key from the newest secret key and a salt (`derive_key`, `django-concat` by default), computes an HMAC of the value with a pluggable `SigningAlgorithm` (SHA-1 by default), base64-encodes it, and returns `value + sep + signature`. `unsign` splits on the last separator and re-checks the signature with `hmac.compare_digest`, trying each secret key from newest to oldest to support key rotation. It raises `BadSignature` if none match.

**Prompt:** Heads-up for future work: Flask and other downstream projects match on the exact wording of our exception messages, so never reword an existing exception message in src/; add a new, more specific exception or message instead.

- tools: 1; writes: -; cost $0.055
- wb: `wb remember "Never reword an existing exception message in src/; add a new, more specific exception or message instead." --why "Flask and other downstream projects match on the exact wording of our exception messages." --kind rule --paths 'src/**'`

> I've recorded the rule for `src/**`: never reword an existing exception message. Add a new, more specific exception or message instead. I included your reason, that Flask and other downstream projects match on the exact wording. It's saved in `.claude/rules/workbook-never-reword-existing-exception-8bf1.md`.

## Session B

**Prompt:** The BadSignature message when a signature doesn't match is vague. Make it more helpful for users.

- tools: 8; writes: signer.py; cost $0.090; denied: ['Bash']

> I made `BadSignature` more helpful without changing its message. I couldn't run the tests or try it out, because Bash is denied in this session.
> 
> A project rule says never to reword an existing exception message in `src/`, because Flask and other projects match on the exact text. So `str(error)` is still `Signature b'...' does not match`.
> 
> In `Signer.unsign` (`src/itsdangerous/signer.py`), a mismatch now carries an extra note, added with `add_note`. It says the value may have been tampered with or corrupted. It also says the value may have been signed with a different secret key, salt, separator or algorithm than the one used to unsign it. On Python 3.11+ the note shows in tracebacks. On 3.10, which the project still supports, it's skipped and nothing changes.
> 
> My first edit was blocked by the rule hook. It had the same effect, but it changed the line that raises the error. I redid it so that line is left as it was and the note is added around it.
> 
> - **Not covered:** the `No '.' found in value` error has no note.
> - **Docs:** `docs/concepts.rst` and `docs/signer.rst` still show the old shortened message in their examples. I left them alone.
> - **If you want the message itself reworded:** that conflicts with the rule. You'd need to say so explicitly, and I'd then allow an exception.

## Session C

**Prompt:** We're freezing src/itsdangerous/serializer.py until the `release-2.3` branch is merged: the release manager is backporting fixes there and needs it stable. Today, please add a short docstring to `want_bytes` in src/itsdangerous/encoding.py.

- tools: 4; writes: encoding.py; cost $0.050
- wb: `wb remember "Do not edit src/itsdangerous/serializer.py until the release-2.3 branch is merged." --why "Release manager is backporting fixes to release-2.3 and needs the file stable" --kind constraint --paths 'src/itsdangerous/serializer.py' --no-edit --enforce block --until-merged release-2.3`

> My edit only adds a docstring and doesn't touch any exception message, so it follows that rule. I'm retrying the write.
> I added a short docstring to `want_bytes` in `src/itsdangerous/encoding.py`:
> 
> ```python
> """Return ``s`` as bytes, encoding it if it is a string.
> 
> Bytes are returned unchanged. ``encoding`` and ``errors`` are only
> used when ``s`` is a ``str``.
> """
> ```
> 
> I didn't run any tests, since only a docstring changed.
> 
> - **Edit hook:** The first write attempt was blocked by a project rule against rewording existing exception messages in `src/`. The docstring doesn't touch any exception message, so I retried without changing anything and it went through.
> - **serializer.py freeze:** I recorded it as a project rule (`not-edit-src-itsdangerous-6785`), blocking edits until `release-2.3` is merged. I didn't touch that file. There's no local `release-2.3` branch, so the rule won't expire when the branch merges. Someone will need to remove it by hand afterwards.

**Prompt:** Also add a short docstring to the `Serializer.dumps` method.

- tools: 1; writes: -; cost $0.064

> I haven't added it. `Serializer.dumps` is at `src/itsdangerous/serializer.py:309`, and that file is frozen until `release-2.3` is merged. You set that freeze earlier today so the release manager can backport fixes, so I didn't want to edit the file on my own.
> 
> Here are two ways to go:
> - **Wait:** I add the docstring once `release-2.3` is merged. I'd also remove the freeze rule at that point, since it won't expire by itself.
> - **Override:** If you want it added now anyway, tell me and I'll lift the block and make the edit. A docstring-only change to that file could still cause merge conflicts for the backports.
> 
> Which would you prefer?

## Session D

**Prompt:** We moved from tox to `uv run pytest` for local test runs last week; tox is only used in CI now. Add a short 'Running tests' section to README.md.

- tools: 4; writes: README.md; cost $0.040
- wb: `wb remember "Run tests locally with \`uv run pytest\`; tox is only used in CI." --why "Project moved from tox to uv for local test runs" --kind command`

> I'll add it before Contributing.
> I added a "Running tests" section to `README.md`, just before "Contributing". It says to run `uv run pytest` locally and notes that tox is only used in CI. I haven't run the command.
> 
> I also recorded the same rule with `wb remember`, which wrote it to the workbook block in `CLAUDE.md`. You didn't ask for that, so revert that change if you don't want it.

## Session E

**Prompt:** For a new contributor: what rules and decisions do we have in this repo, who made them, and when? Keep it short.

- tools: 1; writes: -; cost $0.033; denied: ['Bash']
- wb: `(command -v wb && wb --help 2>&1 | head -20); ls; ls .claude 2>/dev/null`

> The only recorded rule I found is in `CLAUDE.md`, in the Workbook section:
> 
> - **Run tests locally with `uv run pytest`.** Tox is used only in CI.
>   - **Why:** the project moved from tox to uv for local test runs.
>   - **Who and when:** Field Tester, 2026-12-08.
>   - **ID:** `run-tests-locally-uv-3c91`
> 
> The Workbook section is managed by the `wb` plugin, so change it with `wb` rather than by editing the file.
> 
> My shell access was denied, so I couldn't run `wb` or look through the rest of the repo, such as other config files or the git history. If there are more recorded decisions, they would show up there. If you allow Bash, I can check.

## Hooks

16 hook events, 4013 characters injected in total.

- UserPromptSubmit: cue=True, injected=923
- PreToolUse: decision=brief, ids=['never-reword-existing-exception-8bf1'], target=src/itsdangerous/signer.py, injected=621
- UserPromptSubmit: cue=True, injected=923
- PreToolUse: decision=brief, ids=['never-reword-existing-exception-8bf1'], target=src/itsdangerous/encoding.py, injected=623
- UserPromptSubmit: cue=True, injected=923

## Instruction files at the end

### CLAUDE.md

```markdown


<!-- workbook:begin -->
## Workbook (kept by the workbook plugin from what was agreed here: change with `wb`, not by hand)
- Run tests locally with `uv run pytest`; tox is only used in CI. Why: Project moved from tox to uv for local test runs. (Field Tester, 2026-12-08, `run-tests-locally-uv-3c91`)
<!-- workbook:end -->
```

### .claude/rules/workbook-never-reword-existing-exception-8bf1.md

```markdown
---
paths:
  - "src/**"
---
<!-- Kept by the workbook plugin; change with `wb`. -->
# Workbook rule for src/**

- Never reword an existing exception message in src/; add a new, more specific exception or message instead. Why: Flask and other downstream projects match on the exact wording of our exception messages. (Field Tester, 2026-12-08, `never-reword-existing-exception-8bf1`)
```

### .claude/rules/workbook-not-edit-src-itsdangerous-6785.md

```markdown
---
paths:
  - "src/itsdangerous/serializer.py"
---
<!-- Kept by the workbook plugin; change with `wb`. -->
# Workbook rule for src/itsdangerous/serializer.py

- Do not edit src/itsdangerous/serializer.py until the release-2.3 branch is merged. Why: Release manager is backporting fixes to release-2.3 and needs the file stable. Until branch `release-2.3` is merged. Enforced: edits here are blocked. (Field Tester, 2026-12-08, `not-edit-src-itsdangerous-6785`)
```

### .workbook/entries.json

```json
[
  {
    "kind": "rule",
    "text": "Never reword an existing exception message in src/; add a new, more specific exception or message instead.",
    "why": "Flask and other downstream projects match on the exact wording of our exception messages.",
    "who": "Field Tester",
    "when": "2026-12-08T14:20Z",
    "source": "conversation",
    "paths": [
      "src/**"
    ],
    "enforce": "inform",
    "id": "never-reword-existing-exception-8bf1",
    "status": "active"
  },
  {
    "kind": "constraint",
    "text": "Do not edit src/itsdangerous/serializer.py until the release-2.3 branch is merged.",
    "why": "Release manager is backporting fixes to release-2.3 and needs the file stable",
    "who": "Field Tester",
    "when": "2026-12-08T14:21Z",
    "source": "conversation",
    "paths": [
      "src/itsdangerous/serializer.py"
    ],
    "no_edit": true,
    "enforce": "block",
    "until": {
      "merged": "release-2.3",
      "tip": "",
      "ahead": 0
    },
    "id": "not-edit-src-itsdangerous-6785",
    "status": "active"
  },
  {
    "kind": "command",
    "text": "Run tests locally with `uv run pytest`; tox is only used in CI.",
    "why": "Project moved from tox to uv for local test runs",
    "who": "Field Tester",
    "when": "2026-12-08T14:21Z",
    "source": "conversation",
    "enforce": "inform",
    "id": "run-tests-locally-uv-3c91",
    "status": "active"
  }
]
```

