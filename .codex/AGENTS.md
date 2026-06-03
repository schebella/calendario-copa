# ECC for Codex in calendario-copa

This file supplements root `AGENTS.md` with Codex-specific project guidance.

## Skill Discovery

Use repo-local skills from `.agents/skills/` when relevant:

- `fastapi-patterns`
- `python-patterns`
- `python-testing`
- `tdd-workflow`
- `verification-loop`
- `coding-standards`
- `security-review`

These are copied or adapted from `affaan-m/ECC` and intentionally scoped to this Python/FastAPI repo.

## Codex Roles

Project-local role configs live under `.codex/agents/`:

- `explorer`: read-only evidence gathering.
- `reviewer`: correctness/security/missing-test review.
- `docs-researcher`: official documentation verification.

Keep external actions read-only by default. Ask before posting, pushing, merging, changing credentials, or mutating third-party resources.
