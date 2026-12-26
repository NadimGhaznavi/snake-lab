---
name: bmforge-up-docs
description: Apply the Unified Software Development Process (USDP) to a project change, design discussion, incident, test plan or release review. Trace a goal to implementation and deployment, or work back from observed behaviour to intent.
---

# Use the process

Work with the architect through [our Unified Process](references/usdp.md).
Use the project's language and its own scenarios in `docs/up/README.md`
when present. A proposal about a screen, a report of missing data and
a new use case can all lead to the same design decision.

The useful connection is the one that lets the architect reason with you.
Which actor depends on this behaviour? Who owns the decision? What would
change if we chose another design? What would we expect to observe?
Show the relevant trace while discussing the work. A sketch or a pair
of contrasting examples can resolve a question before any code changes.

The architect decides intent. Where the record runs out, distinguish
**inferred** intent from a decision and observations from expectations.
Use the [dispatch example](references/example.md) to see how a realization
and its evidence fit together. Keep the example's assumptions local to it.

## Plan and assess an iteration

Use [How to run an iteration](references/specification.md#how-to-run-an-iteration).
Which uncertainty most threatens the actor's goal? Name the smallest
observation that would change your plan. Start with read-only evidence.
Obtain implementation authorization before building a prototype.

Compare [a validation fix](references/example.md#a-validation-fix) with
[a notation feature](references/example.md#a-notation-feature). Reuse
the existing case when the rule stands. Model new responsibilities when
they explain a decision. Derive success and refusal with the actor, then
refine inputs during design. Let a surprising result send you back to
the first mistaken assumption. Separate workflow commits are optional.

Before issue closure, [assess the iteration](references/specification.md#assess-the-iteration)
using the existing evidence. State what passed, what remains at risk and
what the next iteration should change. For [release review](references/specification.md#release-review)
reconcile the mandatory `bmforge-checkpoint` findings with affected
scenarios and shared dependencies.

## Keep the project model useful

- When the project selects `bmforge-testing`, use its cases, procedures
  and evaluation directly. Link them from acceptance. Avoid copying
  expectations or run results into a second record.
- Discuss proposals read-only until authorized. Documentation permission
  covers documentation alone. Leave implementation, publication and
  deployment under the project's own authorization rules.
- [Check the boundary](references/usdp/requirements.md#which-interactions-belong)
  before creating a scenario. Exclude work entirely outside the system.
  Keep a response within its existing flow unless it serves a separate goal.
- Reuse existing IDs and pages. For a new goal adapt `assets/scenario.md`
  under `docs/up/<stable-id>.md` and link it from the index. Link component
  pages where they contribute to the goal. Preserve the pinned originals.
- Write editable diagrams as BMUml JSON in `json bmuml` fences. Give each
  view a title. Use `alt` for guarded replies and `loop` for repetition.
  Check IDs, endpoints, message order and guards against the named paths.
  Keep renderer tests with BMUml and viewer integration tests in the app.
  Explain the outcome in prose for offline readers. Python applications
  include `bmuml==1.2.0` from PyPI. Follow **Editable diagrams** in the
  specification for the asset API. Report defects to the library owner.
- New projects have starters in `docs/up/components/`. For attached projects
  with this skill, create missing starters only when authorized using
  `python3 .agents/bmforge/manage.py docs --project .`. Preserve local edits.
- Check both directions after a change. Surface missing, extra or conflicting
  behaviour. Never revise approved intent merely to make a test pass.
  Record a decision before changing it. Keep secrets and private logs out.
