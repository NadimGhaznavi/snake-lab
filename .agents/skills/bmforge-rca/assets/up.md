# UC-RCA · Explain an observed failure

[Project scenarios](../README.md) · [bmforge-rca](../../../.agents/skills/bmforge-rca/SKILL.md) `__SPEC_VERSION__` · [Pin](../../../.agents/bmforge/lock.json)

**Starter · unverified.** Confirm the project goal and record the decision before treating it as approved.

## Use case

An operator reports a symptom and needs a supported explanation. Inconclusive evidence leaves the cause open.

[Analysis](#analysis) · [Design](#design) · [Artifacts](#artifacts) · [Acceptance](#acceptance)

## Analysis

The investigator separates observation from hypothesis and uses a local reproduction to test the suspected cause.

## Design

Use only authorized read-only production evidence and investigate locally. Keep raw production data out of source control. Remediation needs its own scope.

## Acceptance

Compare the failing case with a control. Record what was reproduced and what remains untested without exposing private data.

Contrast invalid local input with a valid request that exposes a gap in
a shared project we own. In the second case, verify the investigator
stops and reports the evidence without patching the consumer or filing
an issue. Repeat the reproduction after approved adoption of the fix.

**Evidence** — Not run. Link tests and record the revision and observed results.

## Artifacts

Link the affected scenario and sanitized regression test when available.
