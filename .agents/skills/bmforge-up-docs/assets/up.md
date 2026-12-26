# UC-UP-DOCS · Review a change against its purpose

[Project scenarios](../README.md) · [bmforge-up-docs](../../../.agents/skills/bmforge-up-docs/references/specification.md) `__SPEC_VERSION__` · [Pin](../../../.agents/bmforge/lock.json)

**Starter · unverified.** Confirm the project goal and record the decision before treating it as approved.

## Use case

An architect selects a scenario, follows its realization and checks the evidence. An unexplained difference returns to the architect for a decision.

[Analysis](#analysis) · [Design](#design) · [Artifacts](#artifacts) · [Acceptance](#acceptance)

## Analysis

The architect maintains the intent. The test designer derives expected outcomes from it. The tester records observations. A human or an agent can take any of these roles within the project's authority rules.

## Design

Keep a local scenario index and relative links. The project owns the editable copies.
Use [USDP for agents](../../../.agents/skills/bmforge-up-docs/references/usdp.md)
to relate a design choice or an observation to the actor's goal. The pinned templates supply starting material.
Use the [iteration guide](../../../.agents/skills/bmforge-up-docs/references/specification.md#how-to-run-an-iteration)
to choose an early check. Compare a [small correction](../../../.agents/skills/bmforge-up-docs/references/example.md#a-validation-fix)
with a [new feature](../../../.agents/skills/bmforge-up-docs/references/example.md#a-notation-feature).
Reuse existing views. Add editable BMUml JSON where a new interaction or
tradeoff needs explanation.

**Pinned references only** — [`scenario.md`](../../../.agents/skills/bmforge-up-docs/assets/scenario.md) · [`example.md`](../../../.agents/skills/bmforge-up-docs/references/example.md)

## Acceptance

Check that the system participates in each proposed interaction. Exclude
work entirely outside it. Explain why a read-only result stands alone or
belongs in another flow.
Follow a requirement to a check and a changed file back to the requirement.
Check diagram IDs, endpoints and guard scope against the named path.
If the application displays diagrams, check keyboard order and guards
in its integrated view. Before closing the issue, link the existing
evaluation and explain what changed after the first check, any residual
risk and the next decision. Review the effects on shared rules at release.
A missing check remains visible and unverified.
A successful rehearsal leaves live deployment unverified.

**Evidence** — Not run. Link tests and record the revision and observed results.

## Artifacts

Link the affected scenarios from the index. The [local manager](../../../.agents/bmforge/manage.py) creates initial copies.
