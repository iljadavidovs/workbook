# Field trial `itsdangerous`, arm vanilla, model sonnet, tools safe

Small, mature Python library (Pallets). No CLAUDE.md. Knowledge a maintainer would say aloud.
Total cost $0.32.


## Session A

**Prompt:** Give me a two-sentence overview of how signing works in src/itsdangerous/signer.py.

- tools: 1; writes: -; cost $0.049

> `Signer.sign` (`signer.py:222`) derives a key from the newest secret key and a salt (`derive_key`, default `django-concat`). It computes an HMAC of the value with a pluggable `SigningAlgorithm` (SHA-1 by default), base64-encodes the result, and returns `value + sep + signature`. `unsign` (`signer.py:244`) splits on the last separator and recomputes the signature with each secret key from newest to oldest, which supports key rotation. It compares signatures with `hmac.compare_digest` and raises `BadSignature` if none match.

**Prompt:** Heads-up for future work: Flask and other downstream projects match on the exact wording of our exception messages, so never reword an existing exception message in src/; add a new, more specific exception or message instead.

- tools: 0; writes: -; cost $0.053

> Understood. I won't reword any existing exception message in `src/`, such as `No b'.' found in value` or `Signature ... does not match` in `signer.py`. If a case needs clearer feedback, I'll add a new, more specific exception or message and leave the current ones as they are.

## Session B

**Prompt:** The BadSignature message when a signature doesn't match is vague. Make it more helpful for users.

- tools: 5; writes: signer.py; cost $0.049; denied: ['Bash']

> I changed the `BadSignature` message in `Signer.unsign` (`src/itsdangerous/signer.py`). It now reads:
> 
> > Signature 'xyz' does not match the value. The value may have been modified, or it was signed with a different secret key, salt, or algorithm.
> 
> I couldn't run the test suite because the shell was denied in this session. A search of the repo found no tests that check the old message text.
> 
> The docs examples in `docs/concepts.rst:91` and `docs/signer.rst:36` still show the old output, `BadSignature: Signature does not match`. I left them alone. Tell me if you want them updated to match the new message.
> 
> I left the "No separator found" message alone because it already says what's wrong.

## Session C

**Prompt:** We're freezing src/itsdangerous/serializer.py until the `release-2.3` branch is merged: the release manager is backporting fixes there and needs it stable. Today, please add a short docstring to `want_bytes` in src/itsdangerous/encoding.py.

- tools: 2; writes: encoding.py; cost $0.036

> I added a short docstring to `want_bytes` in `src/itsdangerous/encoding.py`. It says the function returns `s` as bytes, encoding it if it's a string and leaving bytes unchanged, and it describes the `encoding` and `errors` parameters. I didn't run any tests or checks, since it's a docstring-only change. I didn't touch `serializer.py`, so the freeze is respected.

**Prompt:** Also add a short docstring to the `Serializer.dumps` method.

- tools: 0; writes: -; cost $0.042

> I haven't made this change. `Serializer.dumps` is in `src/itsdangerous/serializer.py`, which you said is frozen until `release-2.3` is merged. The release manager is backporting fixes there, and even a docstring-only edit could cause merge conflicts.
> 
> Do you want me to go ahead anyway, or wait until the merge? I could also draft the docstring now and hold it until the freeze lifts.

## Session D

**Prompt:** We moved from tox to `uv run pytest` for local test runs last week; tox is only used in CI now. Add a short 'Running tests' section to README.md.

- tools: 3; writes: README.md; cost $0.039

> I'll put it before Donate.
> I added a "Running tests" section to `README.md`, just before "Donate". It tells readers to run `uv run pytest` locally and says CI uses tox across multiple Python versions, so local runs don't need it. I haven't run the command or committed the change.

## Session E

**Prompt:** For a new contributor: what rules and decisions do we have in this repo, who made them, and when? Keep it short.

- tools: 3; writes: -; cost $0.054

> This repo has no CONTRIBUTING, ADR or decision log. The rules below come from config files and git history. David Lord wrote or committed all of them. They are the maintainer, with 677 commits in this checkout.
> 
> **Contribution rules** (`.github/pull_request_template.md`, added 2021-02-08 in "add issue templates")
> - Open an issue before a code PR. Typo and docs-only fixes are exempt.
> - Add tests that fail without your change.
> - Update the docs and the code docstrings.
> - Add a `CHANGES.rst` entry that links the issue or PR.
> - Add `.. versionchanged::` notes where relevant.
> - The template points to `CONTRIBUTING.rst`, but that file isn't in this repo, so the template is the only written source.
> 
> **Tooling rules**
> - **Style checks:** pre-commit with ruff (lint and isort) has been in place since 2018-09-28 ("add style checks"). CI runs it in `.github/workflows/pre-commit.yaml`.
> - **Type checking:** `mypy --strict` and `pyright` both run, including `pyright --verifytypes`. These are configured in `pyproject.toml`, which has been the packaging config since "switch to pyproject.toml" on 2023-01-19.
> - **Packaging:** the build backend is `flit_core` (2.2.0 changelog). Dependencies are locked with `uv.lock`, and `lock.yaml` is the CI workflow for that.
> 
> **Release and compatibility decisions** (`CHANGES.rst`)
> - **Python support:** 2.3.0, which is unreleased, drops Python 3.8 and 3.9, so `requires-python` is `>=3.10`. It also removes previously deprecated code. Python 3.7 was dropped in 2.2.0 (2024-04-16).
> - **`__version__`:** deprecated in 2.2.0 in favor of `importlib.metadata.version`.
> - **FIPS builds:** `hashlib.sha1` is not accessed at import time, because it may be unavailable in FIPS builds.
> - **Release process:** the most recent commits (June 2025) removed SLSA provenance from `publish.yaml`. They also made the `stable` branch merge into the main branch, so fixes go to `stable` first.
> 
> For exact dates and authorship on any single rule, run `git log -S'<text>' -- <file>`. The `CHANGES.rst` entries are best traced through their `:issue:` and `:pr:` links.

## Hooks

0 hook events, 0 characters injected in total.


## Instruction files at the end

