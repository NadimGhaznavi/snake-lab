# Decision register · D-01 to D-77

[Use cases](README.md) · [Decisions](decisions.md) · [Design](design.md) · [Test scenarios](tests.md)

The I1 review established the following requirements for the 4.x rewrite. Later choices refine earlier ones in place. Deferred features and working defaults remain distinct from accepted behaviour.

[Identity](decisions.md#service-and-identity) · [Recovery](decisions.md#recovery-and-data-integrity) · [Registration](decisions.md#registration-and-admission) · [Execution](decisions.md#execution-and-evidence) · [Python](decisions.md#python-contract-and-validation) · [Operations](decisions.md#lifecycle-and-operations)

## Service and identity

[UC-001](UC-001.md) · [UC-005](UC-005.md)

| ID | Decision |
| --- | --- |
| D-01 | Snake Lab is an independent service. Clients own experiments, sequencing and comparison. Ax3l acts on its researcher’s choices. |
| D-02 | Each role can use built-in or client Python. D-36 and D-37 replace inline code and implicit defaults with explicit references. |
| D-03 | Automatically run accepted work in isolation. Structural validation does not assess learning quality. |
| D-04 | Target disposable execution on K3s through BMOps. |
| D-05 | Clients rank results and resolve ties according to their own criteria. |
| D-06 | Assign each unique registered module a version and allow lookup by version. |
| D-07 | Prevent duplicate simulations by comparing the three implementations and configuration, subject to D-16. |
| D-08 | Compare parsed Python syntax trees. Cosmetic edits with identical trees do not create a new version. See D-58 for dependencies. |
| D-09 | Require complete JSON. Object key order and formatting are immaterial. No silent defaults. |
| D-10 | The client supplies a mandatory seed. It participates in simulation identity. |
| D-11 | A matching simulation returns its ID and status with an explicit duplicate flag. |

## Recovery and data integrity

[Design](design.md) · [UC-002](UC-002.md)

| ID | Decision |
| --- | --- |
| D-12 | Automatically recover interrupted work in a fresh environment when the original attempt is lost. See D-72 for a surviving pod. |
| D-13 | The server configures the retry limit. Waiting for infrastructure consumes no execution retry. |
| D-14 | A client implementation error terminates execution and returns diagnostics without infrastructure retries. |
| D-15 | Exceeding an assigned limit is terminal. Infrastructure exhaustion is recoverable. |
| D-16 | The client supplies the epoch count. No scoring budget is assumed. A longer run covers a shorter request. A larger uncovered request starts a new simulation. |
| D-17 | No checkpoints. A replacement attempt starts at epoch 1 with the original ID, configuration, versions and seed. Never mix attempts. |
| D-18 | UC-002 supports all epochs or a selected range. |
| D-19 | Only successful, complete datasets enter the experimental results tables. Operational records are separate. |
| D-20 | Exhausted infrastructure retries halt execution pending operator intervention. Keep diagnostics and historical reads available when possible. |
| D-21 | Retain failed modules, their source and associated errors. |
| D-22 | A changed configuration permits reconsideration of a failed module, subject to D-25. |
| D-23 | Attribute a failure to the full combination of versions and settings. Identify the offending operation where known. |
| D-24 | A known client failure returns recorded diagnostics with `duplicate: true`. |
| D-25 | A failure at epoch N blocks otherwise identical requests for N or more epochs. |

## Registration and admission

[UC-005](UC-005.md) · [UC-001](UC-001.md)

| ID | Decision |
| --- | --- |
| D-26 | Duplicate registration resolves to the existing version with a duplicate flag. |
| D-27 | Model, replay and trainer versions increment independently. |
| D-28 | Built-ins share the catalogue and version sequences. Preserve origin and earlier versions. |
| D-29 | One shared catalogue serves the initial client population. |
| D-30 | Execute one simulation at a time. |
| D-31 | Return `BUSY` for new work when occupied. The client handles scheduling. |
| D-32 | Check completed matches and known failures before applying the busy rule. |
| D-33 | A matching active request recovers the existing ID and progress. |
| D-34 | Compare against the active run's configured epoch budget, even before it reaches the requested count. |
| D-35 | Independent registration remains available while a simulation runs. |
| D-36 | Register source separately under UC-005. UC-001 accepts configuration only. |
| D-37 | All three version references are mandatory, including for built-ins. |
| D-38 | Validate structure and interfaces at registration. Check actual output types and dimensions during execution. |
| D-39 | Preserve rejected source and diagnostics separately. No runnable reference is issued. |
| D-40 | Build the baseline from the working implementation and configuration. The client owns import screening. Keep execution isolated. |
| D-41 | Accept an optional `requirements.txt` during registration. Install dependencies in isolation. |

## Execution and evidence

[Implementation](implementation.md) · [Deployment](deployment.md)

| ID | Decision |
| --- | --- |
| D-42 | Use a disposable K3s pod per execution attempt. |
| D-43 | MariaDB is authoritative. ZeroMQ telemetry is best effort. D-45 removes incremental database staging. |
| D-44 | A dedicated sidecar handles persistence, credentials, instrumentation and publication. |
| D-45 | Keep database writes out of the learning loop. Persist the whole dataset at completion. |
| D-46 | Buffer results in sidecar memory. Losing the buffer before commit requires recovery. |
| D-47 | Use Unix domain sockets over a shared volume for local communication. |
| D-48 | Run the game and all learning modules in one process. Client code can affect scoring. The sidecar cannot independently establish game integrity. |
| D-49 | Preserve numerical run, configuration and epoch data. D-50 narrows replay scope. |
| D-50 | Defer historical game replay and selection of a best game. Live board telemetry remains available. |
| D-51 | Snake Lab defines a stable measurement contract. D-76 extends access to all clients while preserving the meanings of previously recorded fields. |
| D-52 | Use null for inapplicable algorithm measurements. Preserve real zeros. Game measurements remain mandatory. |
| D-53 | Persist each epoch's actual derived seed alongside the master seed. |
| D-54 | Retain run timestamps. Defer detailed game and training timing to Ax3l development. |
| D-55 | Retain successful datasets indefinitely until explicit administrative deletion. |
| D-56 | Retrieve a registered implementation independently through UC-006. |
| D-57 | Defer catalogue discovery, listing and filtering. |

## Python contract and validation

[UC-005](UC-005.md) · [UC-006](UC-006.md)

| ID | Decision |
| --- | --- |
| D-58 | Module identity includes role, syntax tree and normalized dependency requirements. |
| D-59 | Reject incompatible combined requirements before execution and report conflicting versions. Individual registrations remain valid. |
| D-60 | Require exact direct dependency pins and record resolved transitive versions. |
| D-61 | One Python file per module. No additional helper files or cross-role source bundles. |
| D-62 | Support arbitrary JSON options per role in addition to the mandatory standard settings. Include all options in identity and storage. |
| D-63 | Provide each module with the entire configuration, read-only throughout nested objects. |
| D-64 | The client must ensure a change to the total epoch budget leaves the shared prefix unchanged. Algorithms may use the current epoch. |
| D-65 | Return the longest qualifying completed simulation. |
| D-66 | Every module implements configuration validation. Verify its interface at registration and run it inside the isolated environment before training. |
| D-67 | Collect errors across all three validators and identify their originating versions. |
| D-68 | `validate_config(config) -> list[str]` returns an empty list on success. Unexpected exceptions are implementation errors. |
| D-69 | Cache configuration rejection diagnostics against the exact configuration, including the epoch count, and all three versions. |

## Lifecycle and operations

[Design](design.md) · [Tests](tests.md)

| ID | Decision |
| --- | --- |
| D-70 | Reserve the execution slot and acknowledge receipt before asynchronous provisioning. An ID does not guarantee successful validation. |
| D-71 | Persist execution state in MariaDB before acknowledging the ID. Update it at operational transitions outside the hot loop. |
| D-72 | On restart, reconcile committed results and reconnect to a healthy matching pod. Only replace an attempt once its loss is confirmed. |
| D-73 | Assume Galera, FreeIPA and K3s are available. A site outage is outside Snake Lab’s scope. If a connection drops during persistence, retain the live buffer, resolve the commit outcome and retry persistence separately from execution when needed. |
| D-74 | Commit configuration, summary, all epoch measurements and completed execution state atomically. Publish completion only after confirmation. |
| D-75 | Retain every execution attempt, including infrastructure failures, with its outcome and timings. Only the successful attempt contributes experimental results. |
| D-76 | Snake Lab owns generic reporting across completed runs. Publish discoverable read-only relations and artifacts through MCP. Clients own grouping, ranking, analysis and budgets. |
| D-77 | A client can opt into recording selected episodes for diagnosis. Preserve actual decisions and outcomes without extra policy calls. Missing traces stay unknown. D-50 still defers best-game selection and replay. |


## Elaboration decisions

**E3 · T07, 27 December 2026.** The architect selected a [second DBA-owned catalogue on the existing Galera cluster](design.md#independent-control-history) for the independent control. Preserve the original history and normal duplicate decisions. The selection is operator-controlled and scoped to the demonstration. Managed rollout remains subject to DBA and BMOps review.

## Engineering defaults for Elaboration

Use one-based inclusive epoch ranges, retain an attempt number per simulation and test three automatic retries as an initial server default. Enforce one result per simulation and confirm uncertain commits before replacement. Keep [control semantics](UC-004.md) provisional. Test the [evidence plan](tests.md) before fixing operational limits. The [iteration plan](iterations.md) records deferred work.

## Supplementary requirements

These constraints cut across several use cases. The table traces existing decisions to the evidence needed for acceptance. It introduces no new decision numbers.

| Quality | Constraint | Evidence |
| --- | --- | --- |
| Reproducibility | Keep the selected versions, complete settings, seeds and resolved environment. D-10, D-37, D-53, D-60 and D-64. | [T07 and T08](tests.md) compare common epochs and reconstruct provenance. |
| Integrity | No partial experimental rows, cross-attempt mixing or silent substitution. D-17, D-19, D-52 and D-74. | [T06](tests.md#recovery-test-procedures) checks the stored effects separately from replies. |
| Availability | Assume the platform services are available. Distinguish worker loss from a lost commit reply. Exhausted execution retries require operator intervention. D-12–D-15, D-20 and D-72–D-75. | [Failure boundaries](deployment.md#failure-boundaries) identify the surviving evidence. |
| Isolation | Keep registration and execution isolated from the trusted service. Client code shares the game process. D-40, D-42, D-44 and D-48. | T03 checks credential separation. This cannot establish that client code preserved scoring. |
| Performance | No result writes in the learning loop. The sidecar buffers the dataset in memory. D-43–D-47. | Compare baseline and candidate elapsed time, moves per second, memory and commit time in T07. |
| Retention | Retain completed data until administrative deletion and preserve the history of execution attempts. D-55 and D-75. | T10 verifies restoration of data, references and history. |

### Workload assumptions

Ax3l expects one simulation at a time and normally 1,500 epochs. That is a representative workload, not a server maximum. The minimum memory estimate must include the application, training state, buffered measurements and any extra copies needed to commit. Durable capacity must account for accumulated completed datasets and unsuccessful attempt history. A numerical performance target remains open. See the [risk list](iterations.md#risk-list).
