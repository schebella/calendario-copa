# calendario-copa Agent Instructions

This repository uses a small, project-local ECC-derived Codex setup.
Source: https://github.com/affaan-m/ECC
Imported baseline: ECC 2.0.0-rc.1, commit 99baa8250096f2d295583572399a5c9aba2ce312.

## Project Shape

- Python FastAPI service for syncing World Cup fixtures into Google Calendar.
- Application code lives under `app/`.
- Tests live under `tests/`.
- Main verification command on this Windows workspace is:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

- Portable fallback for other environments:

```bash
python -m pytest
```

## Working Rules

- Read the existing code path before edits.
- Keep changes small and aligned with current modules: `clients`, `services`, `repositories`, `models`.
- Prefer tests first for behavior changes, especially sync logic, formatting, timezone conversion, and Google Calendar event mapping.
- Never commit credentials. Use `.env.example` for names and docs only.
- Keep timezone behavior portable across Windows/Linux. `tzdata` is required for `zoneinfo` on Windows.
- For HTTP and Google Calendar changes, preserve idempotency: no duplicate events, no unnecessary updates.
- For user-facing calendar text, keep Portuguese wording natural and stable.

## ECC Skills Installed

Repo-local ECC skills are under `.agents/skills/`.

- `fastapi-patterns`: FastAPI structure, dependencies, OpenAPI, tests.
- `python-patterns`: Python idioms, typing, maintainability.
- `python-testing`: pytest, fixtures, mocks, parametrization.
- `tdd-workflow`: red/green/refactor for new behavior.
- `verification-loop`: build/test/lint/security/diff checks adapted to this repo.
- `coding-standards`: general code quality checks.
- `security-review`: secret handling and input/external-boundary review.

Use these skills when matching task scope. Do not force all of them into small edits.

## Verification

Before finalizing code changes, run the focused test command. If tests cannot run, say why.
For broad changes, also inspect `git diff --stat` and changed files.
