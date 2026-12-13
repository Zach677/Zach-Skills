READ @README.md

Repository documentation lives in [README.md](README.md). Follow the constraints below even if your agent runtime does not expand `@README.md` automatically.

## Ownership and Exposure

- Keep project-specific runtime contracts and executable workflows in the consuming repository; keep only reusable or independently executable skills here.
- When changing skill exposure, report repository source/symlinks, global facades, and fresh-session discovery as separate states.

## Structure and Hygiene

- Place every active skill at `skills/<domain>/<skill-name>/SKILL.md` with lowercase kebab-case `name` matching `<skill-name>` and a non-empty `description`.
- Keep the `Skills` table in `README.md` and flat symlinks under `.agents/skills/` and `.claude/skills/` in bidirectional sync with active skills.
- Leave no empty directories under `skills/`.
- This is a public repository: never commit secrets, tokens, private personal data, or hardcoded machine-specific user paths.

## Verification

Run these checks before completing repository changes:

```bash
python3 scripts/validate_repo.py
python3 -m unittest discover -s tests -v
bash .githooks/pre-commit
```
