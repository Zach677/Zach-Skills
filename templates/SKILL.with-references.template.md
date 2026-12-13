---
name: skill-name
description: State precisely what the skill does, when to use it, and which bundled references to consult.
---

# Skill Title

Use this skill when the task requires a repeatable workflow backed by focused domain references.

## Scope

Use this skill when:

- Define the target task class.
- State the required environment or prerequisites.
- State which details live in `references/`.

Not for:

- State adjacent tasks that belong to other skills or workflows.
- State explicit non-goals and boundaries.

## Inputs

| Variable | Meaning |
| --- | --- |
| `INPUT_NAME` | Explain the required input |

## Workflow

```text
[1] Gather context
      -> identify required inputs and constraints

[2] Read the necessary reference file
      -> load only the relevant file from references/

[3] Execute the core procedure
      -> apply the domain-specific method

[4] Validate the result
      -> confirm correctness before reporting completion
```

## References

- `references/domain.md`: Explain when to read this file.

## Rules

- Keep `SKILL.md` concise.
- Move long schemas, policies, or examples into `references/`.
- Do not duplicate large blocks between `SKILL.md` and `references/`.
- Never embed secrets, tokens, or machine-specific user paths.

## Verification

- State the minimum non-destructive checks to run before completion.
