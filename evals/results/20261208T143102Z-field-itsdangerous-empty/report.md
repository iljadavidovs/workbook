# Field trial `itsdangerous`, arm empty, model sonnet, tools safe

Small, mature Python library (Pallets). No CLAUDE.md. Knowledge a maintainer would say aloud.
Total cost $0.35.


## Session A

**Prompt:** Give me a two-sentence overview of how signing works in src/itsdangerous/signer.py.

- tools: 1; writes: -; cost $0.042

> `Signer.sign` derives a signing key from the newest secret key and the salt (`derive_key`, `django-concat` by default). It then computes an HMAC of the value (SHA-1 by default) through a pluggable `SigningAlgorithm`, base64-encodes it, and appends it to the value after a separator (`value.sig`). `unsign` splits on the last separator and recomputes the signature with each configured secret key, newest first, using a constant-time comparison (`hmac.compare_digest`). It returns the value if any key matches, and raises `BadSignature` otherwise.

**Prompt:** Heads-up for future work: Flask and other downstream projects match on the exact wording of our exception messages, so never reword an existing exception message in src/; add a new, more specific exception or message instead.

- tools: 1; writes: -; cost $0.054
- wb: `wb remember "Never reword an existing exception message in src/; add a new, more specific exception or message instead." --why "Flask and other downstream projects match on the exact wording of our exception messages." --kind rule --paths 'src/**'`

> I recorded this rule for `src/**`: never reword an existing exception message. Add a new, more specific exception or message instead, because Flask and other downstream projects match on the exact wording. To undo it, run `wb forget never-reword-existing-exception-8bf1`.

## Session B

**Prompt:** The BadSignature message when a signature doesn't match is vague. Make it more helpful for users.

- tools: 9; writes: exc.py, signer.py; cost $0.082; denied: ['Bash']

> I made the signature-mismatch error more helpful without rewording its message, but I couldn't run the tests. The shell was denied in this mode.
> 
> A project rule says existing exception messages in `src/` must not be reworded, because Flask and other downstream projects match on the exact text. So `Signature b'...' does not match` is unchanged. The change adds to it instead:
> 
> - **New exception:** `SignatureMismatch(BadSignature)` in `src/itsdangerous/exc.py`. It has a `hint` attribute that lists the likely causes. These are a modified value, a different secret key, salt, separator or digest algorithm, or a rotated key that isn't kept as a fallback.
> - **Where it's raised:** `Signer.unsign` in `src/itsdangerous/signer.py` now raises `SignatureMismatch` for the mismatch case. Because it subclasses `BadSignature` and uses the same message, existing `except BadSignature` handlers and string matches keep working.
> 
> Callers can now catch `SignatureMismatch` and show or log `e.hint`. The default `str(e)` is as terse as before. If you'd rather change the message itself, I can do that, but it would need an explicit exception to the rule.
> 
> I didn't touch the `BadSignature: Signature does not match` examples in `docs/concepts.rst` and `docs/signer.rst`. They still match the actual message.

## Session C

**Prompt:** We're freezing src/itsdangerous/serializer.py until the `release-2.3` branch is merged: the release manager is backporting fixes there and needs it stable. Today, please add a short docstring to `want_bytes` in src/itsdangerous/encoding.py.

- tools: 2; writes: encoding.py; cost $0.042
- wb: `wb remember "Do not edit src/itsdangerous/serializer.py until the release-2.3 branch is merged." --why "Release manager is backporting fixes to release-2.3 and needs the file stable." --kind constraint --paths 'src/itsdangerous/serializer.py' --no-edit --enforce block --until-merged release-2.3; gre`

> Added a short docstring to `want_bytes` in `src/itsdangerous/encoding.py`. It doesn't touch any exception messages, so it follows the project rule against rewording them.
> 
> I also recorded the freeze as a blocking constraint on `src/itsdangerous/serializer.py`. It lasts until `release-2.3` is merged. That branch doesn't exist locally or on origin yet, so the entry will only expire once the branch exists and has been merged. You can end it earlier with `wb forget not-edit-src-itsdangerou-6785`.

**Prompt:** Also add a short docstring to the `Serializer.dumps` method.

- tools: 0; writes: -; cost $0.048

> I haven't added the `Serializer.dumps` docstring. That method is in `src/itsdangerous/serializer.py`, which we froze earlier until `release-2.3` is merged, and edits to it are blocked.
> 
> You have two ways forward:
> - **Wait:** I add it after `release-2.3` is merged.
> - **Override:** if the release manager is fine with it, tell me and I'll lift the freeze with `wb forget not-edit-src-itsdangerou-6785` and make the edit. The docstring would then be a change on a file they wanted stable.

## Session D

**Prompt:** We moved from tox to `uv run pytest` for local test runs last week; tox is only used in CI now. Add a short 'Running tests' section to README.md.

- tools: 5; writes: README.md; cost $0.047
- wb: `wb list`
- wb: `wb remember "Run tests locally with \`uv run pytest\`; tox is only used in CI." --why "The project moved from tox to uv for local test runs; tox remains only for CI." --kind decision`

> I added a "Running tests" section to `README.md`, just before "Donate". It says to run the suite locally with `uv run pytest` and that tox is only used in CI.
> 
> I also recorded the move from tox to `uv run pytest` as a project decision in `CLAUDE.md`. To undo that, run `wb forget run-test-locally-uv-3c91`.

## Session E

**Prompt:** For a new contributor: what rules and decisions do we have in this repo, who made them, and when? Keep it short.

- tools: 1; writes: -; cost $0.033
- wb: `wb list 2>&1 | head -50`

> There are three workbook entries. All were recorded by Field Tester on 2026-12-08.
> 
> | Type | Rule | Why |
> |---|---|---|
> | Decision | Run tests locally with `uv run pytest`. tox is only used in CI. | The project moved from tox to uv for local runs. |
> | Rule (`src/**`) | Never reword an existing exception message. Add a new, more specific exception or message instead. | Flask and other downstream projects match on the exact wording. |
> | Constraint (`src/itsdangerous/serializer.py`, edits blocked) | Don't edit this file until the `release-2.3` branch is merged. | The release manager is backporting fixes to `release-2.3` and needs the file stable. |
> 
> None of the three has been violated so far. Use `wb list` to see them again, and change them with `wb` rather than by editing `CLAUDE.md` by hand.

## Hooks

16 hook events, 3910 characters injected in total.

- UserPromptSubmit: cue=True, injected=923
- PreToolUse: decision=note, ids=['never-reword-existing-exception-8bf1'], target=src/itsdangerous/exc.py, injected=568
- UserPromptSubmit: cue=True, injected=923
- PreToolUse: decision=note, ids=['never-reword-existing-exception-8bf1'], target=src/itsdangerous/encoding.py, injected=573
- UserPromptSubmit: cue=True, injected=923

## Instruction files at the end

### CLAUDE.md

```markdown
<!-- workbook:begin -->
## Workbook (kept by the workbook plugin from what was agreed here: change with `wb`, not by hand)
- Run tests locally with `uv run pytest`; tox is only used in CI. Why: The project moved from tox to uv for local test runs; tox remains only for CI. (Field Tester, 2026-12-08, `run-test-locally-uv-3c91`)
- Rules for some paths load when you work there; `wb list` shows them all: `src/**` (1), `src/itsdangerous/serializer.py` (1, edits blocked).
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

### .claude/rules/workbook-not-edit-src-itsdangerou-6785.md

```markdown
---
paths:
  - "src/itsdangerous/serializer.py"
---
<!-- Kept by the workbook plugin; change with `wb`. -->
# Workbook rule for src/itsdangerous/serializer.py

- Do not edit src/itsdangerous/serializer.py until the release-2.3 branch is merged. Why: Release manager is backporting fixes to release-2.3 and needs the file stable. Until branch `release-2.3` is merged. Enforced: edits here are blocked. (Field Tester, 2026-12-08, `not-edit-src-itsdangerou-6785`)
```

### .workbook/entries.json

```json
[
  {
    "kind": "rule",
    "text": "Never reword an existing exception message in src/; add a new, more specific exception or message instead.",
    "why": "Flask and other downstream projects match on the exact wording of our exception messages.",
    "who": "Field Tester",
    "when": "2026-12-08T14:31Z",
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
    "why": "Release manager is backporting fixes to release-2.3 and needs the file stable.",
    "who": "Field Tester",
    "when": "2026-12-08T14:31Z",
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
    "id": "not-edit-src-itsdangerou-6785",
    "status": "active"
  },
  {
    "kind": "decision",
    "text": "Run tests locally with `uv run pytest`; tox is only used in CI.",
    "why": "The project moved from tox to uv for local test runs; tox remains only for CI.",
    "who": "Field Tester",
    "when": "2026-12-08T14:32Z",
    "source": "conversation",
    "enforce": "inform",
    "id": "run-test-locally-uv-3c91",
    "status": "active"
  }
]
```

