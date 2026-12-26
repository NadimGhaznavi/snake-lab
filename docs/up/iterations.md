# Iteration plan · From review to evidence

[Use cases](README.md) · [Decisions](decisions.md) · [Design](design.md) · [Test scenarios](tests.md)

**Inception I1.** The contract review established [D-01 through D-75](decisions.md). The next priority is an executable demonstration of version selection, isolation and recovery. The Life Cycle Objectives milestone remains open pending architectural assessment of risks and resource assumptions.

## Inception

Trace the eight [module combinations](UC-001.md#module-selection) using explicit versions. Exercise the duplicate rules on paper. A client can distinguish registration rejection, configuration errors, failed execution, pending work and a genuine score of zero. [T01](tests.md) describes that review. The shipped implementation supplies baseline evidence only.

## Elaboration

| Iteration | Increment | Evidence for review |
| --- | --- | --- |
| E1 · Register and run | Register one replay replacement in isolation. Compare it with an explicitly selected built-in baseline. Refuse a bad signature, conflicting requirements and a bad configuration. | T02–T03. Verify the exact versions, isolated imports, resource limits and separation of sidecar credentials. |
| E2 · Recover and read | Join asynchronous admission to a disposable attempt and one durable completion. Recover after lost replies, pod loss, service restart and storage outage. | T04–T07. Verify one dataset and complete attempt history. Measure startup, throughput, memory and commit latency over 1,500 epochs. |

The Life Cycle Architecture milestone requires an integrated demonstration on representative hardware. Review whether isolation is enforceable, whether common epochs match under different budgets, and whether sidecar memory and throughput are acceptable. Record the platform assumptions, observations and revised estimate.

## Construction

C1 integrates all eight combinations, the version catalogue and result retrieval. C2 exercises conflicting clients, control and telemetry under load. T08 and T09 verify the outcomes. The single execution slot stays in force. Review migration, support and recovery procedures before Initial Operational Capability.

## Transition

T1 rehearses delivery and restoration with BMOps. An independent client checks the restored configuration, registered source and full results. Product release requires operational evidence and acceptance. See [T10](tests.md).

## Review record

The earlier draft assumed inline Python, automatic defaults, queued work and partial historical reads. The reviewed contract replaces those assumptions with [registration](UC-005.md), explicit versions, immediate admission decisions and complete results. Ax3l owns experiment selection and the 1,500-epoch convention. Catalogue discovery, historical replay and detailed timing remain deferred. Freeze the standard metrics before the campaign. [Control](UC-004.md) details remain proposed.
