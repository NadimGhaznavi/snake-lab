# UC-CHECKPOINT · Review completed work before release

[Project scenarios](../README.md) · [bmforge-checkpoint](../../../.agents/skills/bmforge-checkpoint/references/specification.md) `__SPEC_VERSION__` · [Pin](../../../.agents/bmforge/lock.json)

**Starter · unverified.** Confirm the scope, expected behaviour and release owner.

## Use case

A maintainer wants the simplest verified implementation of the agreed
outcome. After an iteration they may request a quick review. Before release
they need evidence for the complete candidate.

## Analysis

The reviewer distinguishes abandoned work from required entry points and
independent implementations. The owner decides changes beyond scope. A
tester checks preserved outcomes and any corrected failures.

## Design

Review from the agreed baseline. Apply authorized cleanup, rerun the checks
and compare the final candidate with the work reviewed. A later commit
invalidates the release review.

## Artifacts

Link the baseline, affected scenarios, code, verification procedures and
project release tooling. Keep the review with the project.

## Acceptance

- Identify an obsolete implementation and a live callback. Remove only the
  obsolete path and demonstrate that the callback still works.
- Challenge a passing test for a retired feature. Verify its disposition,
  remove exclusive dependencies, preserve shared fixtures and demonstrate
  the remaining failure check in the reduced environment.
- Verify a corrected shortcut with a failing case and its passing rerun.
- An iteration or a failed check leaves release blocked. A completed
  checkpoint applies only to its reviewed commit.

**Evidence** — Not run. Record findings, dispositions and results here or
link the project's review record.
