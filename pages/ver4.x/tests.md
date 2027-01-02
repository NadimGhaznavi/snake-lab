---
title: "Test model · Evidence for the rewrite"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-tests
permalink: /ver4.x/tests/
description: "Snake Lab Server 4.x · Unified Process Elaboration E2"
---
{% include ver4-nav.html %}

## Galera demonstration

**Life Cycle Architecture · Partial evidence.** The [fixture](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/run-galera-tests.py) started three MariaDB 11.8.9 processes with Galera 4.23 on one Linux host. Each reported the same cluster identifier, size three, Primary status, Synced state and readiness. The fixture uses a private network, Unix sockets for SQL and `wsrep_sync_wait=1`. The [measured record](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/lca-galera.json) covers this setup only. [Managed K3s and database checks]({{ '/ver4.x/deployment/' | relative_url }}#target-demonstration) remain outstanding.

| Check | Observed outcome |
| --- | --- |
| [T04 · Admission](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_execution.py) | Synchronize two members after each has locked its own slot row. The initial trial returned MariaDB error 1213 to one client. After the [bounded retry]({{ '/ver4.x/design/' | relative_url }}#admission-across-database-members), both clients received one ID. A third member saw one reservation. Permanent or uncertain errors were not retried. |
| [T06a · Identity](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_execution.py) | A separate controller connection recovered a binding from another member. A missing observation, different namespace and same-name pod with a new UID all failed to match. Only the metadata was simulated. |
| [T06c and T06d · Recovery](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_recovery.py) | Inject a driver error and close the first connection before or after commit with a 1,500-row synthetic buffer. Reconnect to member two. An acknowledged database commit with its reply discarded required one finish call. A rollback required two. Member three confirmed one complete dataset under attempt one. |
| [T07 · Independent runs](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_live.py) | All three members returned identical datasets and attempt histories for each run. At 400 observed events, an independent reader saw no partial result. Both comparisons matched all ten fields through epoch 1,000. Resubmission selected the longer result. |

| Budget | Moves | Total s | Final transaction ms | Worker MiB | Sidecar MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 220134 | 173.5 | 26.1 | 298.3 | 36.8 |
| 1,500 | 359798 | 336.9 | 37.8 | 296.9 | 37.5 |
| 1,000 repeat | 220134 | 170.5 | 35.2 | 296.0 | 36.6 |

The total includes fresh reads of the completed result from all members. Other tests shared the host. The difference from [single-server E2]({{ '/ver4.x/tests/' | relative_url }}#local-measurements) cannot be attributed to replication alone. Measure on representative hardware before sizing the workload.

### Reproduce Galera

Use a Linux host with user and network namespaces, iproute2, util-linux, MariaDB, Galera, rsync and the [E1 worker prerequisites]({{ '/ver4.x/tests/' | relative_url }}#reproduce-e1). The harness starts each member with a fresh data directory, drops network setup capabilities before running the workload and stops its own processes on exit. It needs no installed database configuration or lab ticket.

- `venv/bin/python -B scripts/run-galera-tests.py --storage-only` passed 20 checks on the committed storage and pod binding changes.
- `venv/bin/python -B scripts/run-galera-tests.py --long` passed 22 checks, including the three independent CPU runs. Discovery preceded the additional race and binding checks above.
- `venv/bin/python -B scripts/run-database-tests.py --all --e1 --e2` passed 328 checks. The four skips cover the three multi-member cases and the long comparison, exercised separately.

## Pine rehearsal

**Quince · Local evidence, 27 December 2026.** The [measured record](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/e3-pine.json) covers the [release inputs](https://github.com/NadimGhaznavi/snake-lab/blob/main/container.json), the [four database identities](https://github.com/NadimGhaznavi/snake-lab/blob/main/deploy/e3/grants.json) and the [owner workflow](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md). Use the linked procedure for commands, verification and failure cases.

| Question | Evidence | Managed check still open |
| --- | --- | --- |
| Can the learner start offline under Pine? | [Rootless Podman](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check-attempt-image.py) ran the staging process, filtered learner and a separate persistence process with a private socket. The test used synthetic files and no SQL. Both 1,500-epoch image trials matched the complete E2 digest and 359,798 moves. Local simulator times were 190.4 and 274.9 seconds under different host loads. | Match the running image to its verified publication. Verify workload limits, effective egress, mount ownership, current TLS session and drain together. |
| Can a lost reply create a second pod? | The [Pine CLI and service fixture](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check-pine.py) created one simulated pod. The next start recovered its UID. A lost delete reply yielded retiring, then observation confirmed retired. | Repeat through the live offer. Confirm the same UID through the epoch 400 restart. |
| Can a retired attempt publish? | The [controller tests](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e3_controller.py) reopened database connections across members, rejected an old writer and held retirement when the database outcome was uncertain. The storage suite passed 26 checks. | Observe eviction and loss on the assigned workload. Check both sides of commit with the DBA. |
| Are the grants sufficient? | The [DBA rehearsal](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e3_migration.py) verified the nine tables and seed rows, registered four modules twice with stable versions, and exercised separate registration, claim and commit permissions. Five checks passed on three members. All six checks passed in the separate TLS fixture. | Verify the same privileges, account sources and current reads after switching managed members. |

The [three-way comparison](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e3/compare.py) accepted the original E2 exports. A covered budget should return a duplicate. Arrange a fresh authorized demonstration history for the independent control. Never delete a run to manufacture a comparison.

### Quince control review

**T07 · Current candidate.** The [owner and BMOps Spruce CLI](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check-pine.py) produced one simulated creation, distinguished an absent key during drain and recovered the recorded UID. The [controller](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e3_controller.py) held closure across lost replies and a reserved slot. A claim racing closure on another Galera member failed certification. The [DBA fixture](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e3_migration.py) denied stale first writes and showed both original results unchanged after return to primary under a fresh revision. The new 1,000 and 1,500 CPU trials and independent 1,000 repeat matched across the common prefix. These are separate local checks. [Managed acceptance](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md#joint-acceptance-on-assigned-hardware) remains open.

### Owner isolation

On 27 December the [runner checks](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e3_runner.py) rejected wrong roles, targets, commands, release drift and mismatched replies. The [controller checks](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e3_controller.py) passed with a fresh connection per operation on disposable Galera, including lost claim, binding and retirement replies. The [restricted grants rehearsal](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e3_migration.py) first rejected a controller update to the failure epoch. Omitting that write for an assigned limit allowed terminal failure and duplicate reuse under the original grants. These checks substitute local transport. The [managed trial](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md#t07-control-history) still requires the pinned SSH aliases and assigned workload.

**T07 · Initial storage rehearsal.** On 27 December 2026 the [extended handoff test](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e3_migration.py) used two disposable schemas and synthetic reports. Each had separate logins and the same four registered sources. After 1,000 and 1,500 epochs in the first history, repeating 1,000 returned the longer ID with `duplicate=true`. The second history admitted a third ID. Both original results remained readable. All three runtime roles were denied selection and updates across histories in both directions. The controller could not insert results, the sidecar could not insert modules or bindings, and the registrar could not read results.

Six checks passed with three Galera members. The TLS-only check ran in the separate TLS fixture where all seven passed. The migration tests use local database sockets in both fixtures. [Managed isolation](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/e3.md#quince-trial-review) and the three actual CPU runs remain open. A second test schema demonstrates admission semantics only. Quince fixes the catalogue and endpoint in the managed workflow. The [selected design]({{ '/ver4.x/design/' | relative_url }}#independent-control-history) requires coordinated releases.

## Sidecar rehearsal

**T03, T06 and T07 · Local evidence.** The [independent learner and sidecar](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_pod_attempt.py) ran the registered replay replacement for four epochs, then the original baseline for 1,500 in a fresh socket directory. Each run finished in one attempt. [Measurements and comparison](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/lca-pod.json) cover a shared workstation. Pod identity and lifecycle observations came from fixtures. [Managed acceptance]({{ '/ver4.x/deployment/' | relative_url }}#target-demonstration) remains open.

| Check | Observed result |
| --- | --- |
| Separation | A separate migration account created all nine tables. The restricted runtime could neither change the schema nor modify modules. The learner ran in a separate Bubblewrap namespace with a read-only socket mount. |
| Learner exit | The test held the sidecar before commit. With the learner gone, member three saw the binding and no dataset. After commit it returned the same result as the writer. A duplicate returned that ID. |
| Repeatability | The 1,500-epoch trial completed 359,798 moves in 219.221 seconds including the deliberate wait and readback. All ten fields matched the [E2 reference]({{ '/ver4.x/tests/' | relative_url }}#e2-results) at every epoch. Both shorter prefixes matched through 1,000. All 30 package versions, Python, thread settings, replay counts and summary agreed. |
| TLS | A separate single-member Galera writer accepted the restricted login over TLS 1.3. Reconnection restored synchronized reads. Wrong hostname, untrusted or missing CA, insecure file mode, TLS 1.2 and plaintext all failed. This exercise used temporary credentials and separate negative endpoints. |
| Recovery | The [controller tests](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_execution.py) preserved healthy and draining attempts, waited on unavailable or mismatched observations, and rejected a late result following eviction. A concurrent commit survived an eviction report. An assigned limit ended the run. |

### Reproduce the sidecar rehearsal

Use the [Galera prerequisites]({{ '/ver4.x/tests/' | relative_url }}#reproduce-galera), OpenSSL and [the sidecar driver](https://github.com/NadimGhaznavi/snake-lab/blob/main/prototypes/e2/requirements.txt). Set `SNAKELAB_POD_EVIDENCE` to a new absolute file path for a full baseline export. Compare its ordered epoch records using [the field comparison](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check_epoch_prefix.py) with the three [E2 exports]({{ '/ver4.x/tests/' | relative_url }}#reproduce-e2). Verify equal length for the two long datasets and check runtime metadata separately.

- `venv/bin/python -B scripts/run-galera-tests.py --pod --long` passed four checks. The TLS case runs separately.
- `venv/bin/python -B scripts/run-galera-tests.py --pod-tls` passed five checks.
- `venv/bin/python -B scripts/run-galera-tests.py --storage-only` passed 23 checks including the bound controller.
- Before the three new controller checks, the full disposable database suite passed 332 tests. Five skipped cases require opt-in CPU, replication or TLS fixtures.

## E2 results

**T04–T07 · Local architecture evidence.** Two different IDs ran the original small Transformer with built-in model, replay and training versions 1. Both requests specify seed 1970, with budgets of 1,000 then 1,500 epochs. The worker uses one Torch computation thread. A third execution repeated 1,000 epochs in a fresh database. All ten fields matched for each of the 1,000 common epochs across the three simulations. The resolved packages, Python version and Torch thread settings also agreed. The repeat request for 1,000 returned the 1,500 ID. The original shorter ID still returned its own dataset.

### Local measurements

The [trial report](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/e2-execution.json) includes the initial pair and the verification runs below. Each of the three verification runs completed in one attempt and accepted a new reader during execution. Each reader saw the running status with no partial results.

| Epochs | Moves | Moves/s | Startup s | Worker MiB | Sidecar MiB | Socket bytes | Send ms | Commit ms | Total s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1000 | 220134 | 1832.3 | 1.26 | 306.1 | 36.5 | 211824 | 66.3 | 18.6 | 122.4 |
| 1500 | 359798 | 1984.4 | 1.34 | 307.4 | 37.7 | 316659 | 94.0 | 20.3 | 183.6 |
| 1000 repeat | 220134 | 1992.1 | 1.26 | 296.6 | 36.8 | 211824 | 65.1 | 12.9 | 112.7 |

Startup ends when the worker connects to the measurement socket. Throughput divides game moves by simulator time, including model setup. Memory columns give each process's peak resident memory. Send time includes serialization and socket writes across all epochs. Commit time includes validation, serialization and acknowledgement. Total time runs from sidecar launch through the independent database read. Host load can vary between trials. Use these observations to plan the deployment trial. They do not establish a capacity limit.

**Verification.** At `85082e7`, full discovery passed all 327 tests with E1, E2 and the long comparison enabled. No tests were skipped. The deployment checks require a separate environment.

### Reproduce E2

From the checkout, run `venv/bin/python -B scripts/run-database-tests.py --e2` for the short tests. Add `--long` to exercise both full budgets and repeat 1,000 epochs with an empty catalogue and database. To retain all three datasets, set `SNAKELAB_E2_EVIDENCE` to a new absolute file path. Use `--all --e1 --e2 --long` for full discovery with the architecture demonstrations. The [harness](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/run-database-tests.py) creates its own temporary MariaDB instance and removes it after the tests. Use the E1 prerequisites below and local IPC. No cluster credentials are required.

| Check | Stimulus and observation |
| --- | --- |
| [T04 · Admission](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_execution.py) | Race two connections. Both receive one ID and exactly one duplicate flag is true. An unrelated request gets busy. Reclaiming with the same identity returns the original attempt. |
| [T05 · Client failure](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_live.py) | Fail the trainer at 1,200. The 1,199 buffered epochs cannot be read. Requests for 1,200 and 1,501 reuse the error. A request for 1,199 can start. |
| [T06 · Recovery](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_recovery.py) | Close the connection before or after commit. Verify a new database session, one result, attempt history and a conditional retry that requires no further training. |
| [T07 · Reuse](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_live.py) | Run the shorter experiment first. At epoch 400 reopen the database, check exclusive ownership and confirm that the dataset remains unavailable. Compare the independent results by ID before asking for a duplicate. |

**Comparison controls.** A four-epoch repeat uses a second empty database to prevent reuse. A deliberately invalid trainer returns the epoch budget as its loss. Comparing its two- and three-epoch trials exposes a difference in loss at epoch one. These checks exercise the client's responsibility under D-64. The service cannot guarantee that arbitrary modules ignore the budget.

## E1 replay substitution

**T02 and T03 · Local demonstration.** A client selects built-in model 1, replay 1 and trainer 1. It then changes only the replay reference to version 2. Both runs use the small Transformer configuration, seed 1970, four epochs and one Torch computation thread. A separate reader retrieves the exact source of version 2.

<div class="up-diagram" id="model"></div>
<div class="up-jump" aria-live="polite">Select an element to follow its links. Use the arrow keys and Enter to navigate by keyboard.</div>
<script type="application/json" id="up-data">{"type": "sequence", "title": "E1 · One change between two runs", "lifelines": [{"id": "client", "modelId": "client", "name": "Test client"}, {"id": "catalogue", "modelId": "catalogue", "name": "Catalogue"}, {"id": "driver", "modelId": "admission", "name": "Driver"}, {"id": "worker", "modelId": "memory", "name": "CPU worker"}], "messages": [{"id": "m1", "from": "client", "to": "catalogue", "label": "Register recent replay", "kind": "call"}, {"id": "m2", "from": "catalogue", "to": "client", "label": "Replay version 2", "kind": "reply"}, {"id": "m3", "from": "client", "to": "driver", "label": "Select three versions", "kind": "call"}, {"id": "m4", "from": "driver", "to": "catalogue", "label": "Read each role", "kind": "call"}, {"id": "m5", "from": "catalogue", "to": "driver", "label": "Source and pins", "kind": "reply"}, {"id": "m6", "from": "driver", "to": "worker", "label": "Validate and train", "kind": "call"}, {"id": "m7", "from": "worker", "to": "driver", "label": "Epochs and calls", "kind": "reply"}, {"id": "m8", "from": "driver", "to": "client", "label": "Trial report", "kind": "reply"}], "fragments": [{"operator": "loop", "operands": [{"guard": "A then B, fresh worker each time", "messageIds": ["m3", "m4", "m5", "m6", "m7", "m8"]}]}]}</script>

| Observed in the [trial report](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/e1-replay.json) | A · Uniform replay | B · Recent windows |
| --- | --- | --- |
| Calls to append | 172 | 195 |
| Calls to sample | 4 | 4 |
| Usable batches | 3 | 3 |
| Loss at epoch 1 | null | null |
| Loss at epoch 2 | 1.0171673 | 0.8555523 |
| Final loss | 1.0047243 | 0.8323015 |

A separate invocation of the original simulator reproduced all four records of A exactly. The same derived seeds appeared in B. Both trials returned a high score of zero. The first loss difference came with the first usable batch. This demonstrates that the replacement participated in learning. It gives no evidence of better long-term performance.

### T03 · Replay batch observation

**Question.** Can an E1 client distinguish a terminal move from a positive
reward in the batch that reached training without changing that batch?
[UC-001]({{ '/ver4.x/uc-001/' | relative_url }}#proposed-python-contract) requests the observation.
[UC-002]({{ '/ver4.x/uc-002/' | relative_url }}#inspect-replay-batches) defines the result.

**Check.** In the [worker fixture](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e1_runtime.py), skip the
first sample, then return three batches of eight across two episodes.
One negative terminal entry and one positive nonterminal entry must give
counts of one each. Make the positive entry terminal too on the last
call. Expect two terminal entries and one positive reward. Mutating the
rewards inside training must leave the reported counts intact. A training
failure after sampling must return no partial observations. Compare the
[registered replacement](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e1_catalogue.py) with observation
off and on, removing only the new field.

**Observed on 1 January 2027.** In the checkout based on `12e77b5`, samples
2, 3 and 4 belonged to episodes 1, 2 and 2. The counts and failure path
matched. All original report fields matched in both comparisons. Ax3l
UC-06-02 also verified both of its four-episode policies at seed 1970.
The Linux CPU suite below with `--all --e2` ran 374 tests against disposable
MariaDB 11.8.10. The six separate Galera, TLS and long-run checks were
skipped. All ten worker module tests passed again with the failure check.
This settles the local question. [Managed history]({{ '/ver4.x/deployment/' | relative_url }}#target-demonstration)
still has no batch observations.

### Reproduce E1

All 307 tests passed without skips at `26f0471` with disposable MariaDB 11.8.9, Python 3.13.5, Torch 2.8.0+cpu and NumPy 2.5.2. The [trial report](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/e1-replay.json) retains both submitted configurations, installed package inventories, observed records and the independent comparison.

Use the project virtual environment on Linux with MariaDB test binaries, `prlimit`, Bubblewrap and user namespaces. Run `venv/bin/python -B scripts/run-database-tests.py --e1` from the checkout. Add `--all` for full discovery. The harness starts a temporary database, prints the comparison as JSON on the line containing `E1 report` and removes the database after testing. Use reviewed fixtures only. See [the local boundary]({{ '/ver4.x/deployment/' | relative_url }}#local-e1-boundary).

| Check | Local observation |
| --- | --- |
| [T02 · Concurrent registration](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e1_catalogue.py) | One version, one duplicate and one original. A second connection read the original file. An independent registration succeeded during an occupied slot. |
| T02 · Invalid source and dependencies | Rejections consumed no version. Two exact pins installed separately from local fixture wheels. Their conflict named both roles and left the versions intact. |
| T03 · Validation | Two role errors returned together. The same request with reordered keys reused the rejection without a worker. A changed budget triggered fresh validation. |
| [T03 · Isolation and output](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e1_runtime.py) | The host marker and environment canary were absent. Workers had private namespaces. Nested writes failed. Bad model and replay outputs identified the responsible role and operation. |

### Scope of the evidence

The driver exercises local Python calls, actual database transactions and separate workers. No production endpoint, K3s pod or durable result writer took part. The remaining integrated scenarios below are planned unless an observation is recorded explicitly.

## T01 paper review

I2 traced the following cases against [module identity]({{ '/ver4.x/uc-006/' | relative_url }}#catalogue-model) and [admission]({{ '/ver4.x/uc-001/' | relative_url }}#duplicate-detection). These are worked expectations. [I3]({{ '/ver4.x/tests/' | relative_url }}#executable-admission-examples) checks the selection rules separately.

Assume the built-in model, memory and trainer each have version 1. The only client versions are model 12, replay 8 and trainer 21. Keep seed 42, 1,500 epochs and all other compatible settings fixed. Begin each selection with an idle service and no prior match.

| Case | Model | Replay | Trainer | Roles replaced |
| --- | --- | --- | --- | --- |
| A | 1 | 1 | 1 | None |
| B | 1 | 8 | 1 | Replay |
| C | 12 | 8 | 21 | All |
| D | 12 | 1 | 1 | Model |
| E | 1 | 1 | 21 | Trainer |
| F | 12 | 8 | 1 | Model and replay |
| G | 12 | 1 | 21 | Model and trainer |
| H | 1 | 8 | 21 | Replay and trainer |

All eight selections are distinct. Moving from A to B changes only memory. For each case the three stored references must reproduce the row when read through UC-002 and UC-006. Substitute model 8 in B and the request fails because only replay 8 exists. Omit the model and it also fails. Neither case silently selects model 1.

### Matching on paper

Start with B completed unless the first column says otherwise. Vary one input at a time.

| Prior state and request | Expected outcome | Rule |
| --- | --- | --- |
| Reorder object keys in B | Return B, no new run | D-09, D-11 |
| Change seed to 43 or change a nested replay option separately | Each can start new work | D-10, D-62 |
| Completed at 1,000 and 1,500, request 800 | Return the 1,500 ID. Reading 1–800 leaves the recorded budget unchanged. | D-18, D-65 |
| Only active at 400 of 1,500, request 1,000 | Same ID, no queued work or experimental rows | D-19, D-34 |
| That run later fails at 1,200, read its ID | Diagnostic only. No rows even for 1–1,000. | D-14, D-19 |
| After that failure, submit 1,000 or 1,199 with the slot free and no stored success | New ID, epoch 1 for either independent case | D-17, D-25 |
| After that failure, request 1,200 or 1,501 | Recorded client error. No restart. | D-24, D-25 |
| Validation rejected exactly 1,500 before training, now request 1,499 | No failure threshold. Reassess the changed configuration. | D-69 |
| Completed with score zero and no applicable loss | Score 0 and null loss survive retrieval | D-52 |

**Finding.** The [longer match]({{ '/ver4.x/uc-001/' | relative_url }}#when-a-longer-match-fails) distinguishes the ID a client observes from the data it ultimately needs. Repeat these paths in T04–T05. T07 must independently check that changing only the total budget preserves common epochs.

## Executable admission examples

Run `venv/bin/python -B -m unittest tests.test_up_admission -v`. The [cases](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_up_admission.py) execute the [decision model]({{ '/ver4.x/implementation/' | relative_url }}#the-admission-prototype) for T01 and parts of T04, T05 and T08. They exercise each A–H selection twice and check the returned ID. A missing version or a replay version supplied as a model fails before matching.

| Stored or active work | Observation to check |
| --- | --- |
| S completed 1,000 and L is active for 1,500 | S satisfies 800 immediately. A larger uncovered request cannot take the slot. |
| L completes | Both history orders select L for 800. An uncovered 1,501 can proceed with a free slot. |
| Only L is active, then fails at 1,200 | A 1,000 request follows L while active. On resubmission, 1,199 can proceed and 1,200 returns the failure with the duplicate flag. |
| L was rejected by validation | Only the exact configuration, including budget, returns that rejection. |
| Service halted | A completed match remains accessible. New work cannot reserve the slot. |

The examples supply records directly. Storage, client access, diagnostic payloads, concurrency and pod execution still need integrated tests.

## Inception and Elaboration

| Scenario | Exercise | Expected evidence |
| --- | --- | --- |
| T01 · I1–I3 | Trace [A–H]({{ '/ver4.x/uc-001/' | relative_url }}#module-selection) and an unknown version. Compare reordered JSON, a changed seed and a changed option. | Explicit versions for each role. Reject missing references. Reordering alone preserves identity. Changed settings allow new work. |
| T02 · E1 | [Register]({{ '/ver4.x/uc-005/' | relative_url }}) a replay module while busy. Add a comment, change a pin, omit a signature and try incompatible pins across roles. | Existing version for cosmetic changes. New version for changed pins. Keep rejected source separately. A combination conflict leaves both registrations valid. |
| T03 · E1 | Inspect registration and run environments. Disable isolation. Supply invalid settings for two roles. Repeat the same failed configuration. | No execution without isolation. No server imports, database credentials in client code or inherited state. Return all validator messages. Reuse the rejection without pod creation. |
| T04 · E2 | Drop the acknowledgement and resubmit concurrently. At epoch 400 of 1,500 request 1,000, then 2,000. Restart the service with a healthy pod. | One durable ID and attempt. Shorter request returns active progress and a duplicate flag. Larger request gets `BUSY`. Reconnect without a new retry. |
| T05 · E2 | Return two actions instead of three at epoch 1,200. Request 1,199 and 1,200. Separately test a zero score and absent training loss. | No automatic retry for bad output. Failure blocks the threshold and above. The shorter case remains eligible. Preserve zero and null distinctly. |
| T06 · E2 | Evict a worker, attempt a late write, and drop a commit reply. Exercise resource limits and exhaust execution retries. | Fresh attempt at epoch 1, complete history, no partial rows or double commit. Persistence retries preserve the buffer. Only an operator can clear a halt. |
| T07 · E2 | Compare the common prefix of 1,000 and 1,500 epochs at fixed seed. Measure throughput, memory, startup, final commit and socket costs. | Matching common observations for compatible algorithms. No result writes during training. Report sample sizes and ranges to the architecture review. |

## Construction and Transition

| Scenario | Exercise | Expected evidence |
| --- | --- | --- |
| T08 · C1 | Combine all eight selections. Use [UC-006]({{ '/ver4.x/uc-006/' | relative_url }}) after reconnecting. Request 800 epochs with 1,000 and 1,500 already complete. | Correct original source and pins. Select 1,500, preserve its full configuration and return only epochs 1–800 when requested. |
| T09 · C2 | Disconnect a [viewer]({{ '/ver4.x/uc-003/' | relative_url }}), miss an event, pause and resume, deny unauthorized control and race cancellation with completion. | Execution survives viewer loss. [Control]({{ '/ver4.x/uc-004/' | relative_url }}) preserves one terminal outcome and no partial dataset. |
| T10 · T1 | Perform the [delivery rehearsal]({{ '/ver4.x/deployment/' | relative_url }}#delivery-and-recovery-rehearsal), then restore retained records. | Check actual image identities, service access, attempt history, registered versions and results after restoration. |

For each test record revision, runtime, configuration, environment, expected and observed outcome, diagnostics, owner and disposition. Link back to the affected use case. Identify any missing prerequisites before reporting a pass.

## Recovery test procedures

**Integrated procedures.** E2 combines local worker exits, real database operations, injected connection failures and synthetic histories. The target K3s and Galera checks remain open. For T06 start with simulation S, budget 1,500, current attempt 1 and no experimental rows. Run each case independently. Check both the client reply and the underlying effect. The [decision table]({{ '/ver4.x/design/' | relative_url }}#reconciling-an-uncertain-outcome) explains which outcome is authoritative.

| Case | Event to arrange | Client observation | Independent observation |
| --- | --- | --- | --- |
| T06a | Restart the server at epoch 400 with a healthy pod. | S continues. | Same pod and attempt. No retry charged. |
| T06b | Lose that worker. Send a late completion after attempt 2 takes ownership. | S restarts at 1 and eventually returns one complete dataset. | Two attempts. No successful write by 1. A read of 350–450 returns 101 epochs from 2. |
| T06c | Break the response after committing the final transaction. | S is completed on reconnect. | One dataset, 1,500 distinct ordinals and one successful attempt. No new execution. |
| T06d | Interrupt before commit with the buffer intact. | S stays pending until commit is confirmed. | No partial result. Persistence retries retain the attempt and the execution retry count. |
| T06e | Lose both the database connection and the buffer. | No confirmed success or replacement until the outcome is known. | Exercise both possible commit outcomes. Only a proven absence allows fresh computation. |
| T06f | Exhaust the configured execution retries through repeated worker loss. | New work is halted. A normal resume cannot clear the halt. | Verify the attempt count and cause of the halt. Confirm that [operator recovery]({{ '/ver4.x/deployment/' | relative_url }}#operator-recovery-scenario) checks ownership before reopening admission. |

## Cross checks for related use cases

- **T02 · Registration race.** Submit equivalent source concurrently. Expect one stored version, one new response and one duplicate. Rejected source remains without a selectable reference.
- **T08 · Provenance.** Complete S for 1,000 and S2 for 1,500. A fresh 1,000 request selects S2. A direct read of S returns S, including its original references and summary. A module query returns the exact original file.
- **T09 · Control race.** Exercise both orders of [cancellation and completion]({{ '/ver4.x/uc-004/' | relative_url }}#cancellation-during-the-final-write). Verify the stored outcome after dropping the reply. A delayed old event must never make a viewer treat a retired attempt as current.

## A comparison that can detect a bad assumption

**T07 refinement · R1.** Running the 1,500-epoch case first and then requesting 1,000 through normal admission can return the same stored simulation twice. Comparing those values would prove nothing about D-64.

1. Start with no matching record. Run 1,000 first and preserve its ID. Request 1,500 next. D-16 requires fresh computation from epoch 1. Confirm two different IDs and two distinct successful executions.
2. Hold all module references, settings except total epochs, runtime, resolved packages and hardware conditions fixed. Include an independent same-budget baseline in a separate empty test environment to detect uncontrolled variation.
3. Read the original shorter ID directly. Compare its 1,000 epochs with epochs 1–1,000 of the longer ID, including seeds, outcomes, exploration counts, scores, steps, reward and applicable loss. Record the first divergence and both environment identities. Treat missing and zero separately.
4. Exercise a controlled example where an algorithm depends on the total budget. Expect the comparison to expose the difference. This negative case tests the check itself.
5. Finally repeat the shorter request through normal admission. Verify reuse of the longer ID as a separate observation. Retain evidence of both original datasets.

A mismatch calls for investigation of the environment and client assumptions. One passing pair does not demonstrate independence for arbitrary Python. Review [R1 and R6]({{ '/ver4.x/iterations/' | relative_url }}#risk-list) before claiming cross-runtime equivalence.

## Local prefix experiment

**I3 · T07, R1 and R6.** From the checkout run `venv/bin/python -B scripts/check_epoch_prefix.py`. The [runner](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check_epoch_prefix.py) loads the [small Transformer example](https://github.com/NadimGhaznavi/snake-lab/blob/main/examples/transformer-epsilon.json) and changes only the budget between independent processes. Use `--short 2 --long 3` for a quick check. No database, deployment or client session is required.

| Comparison | Question | What invalidates a conclusion |
| --- | --- | --- |
| 1,000 against a repeat of 1,000 | Does this baseline repeat under the same conditions? | Any difference prevents attributing a change solely to the budget. |
| 1,000 against the first 1,000 of 1,500 | Did changing the budget affect any field? | A single different measurement warrants investigation, even when scores agree. |
| Synthetic schedule based on the fraction of the budget | Can the checker catch a deliberate D-64 violation? | [The test](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_epoch_prefix.py) must report the first epoch and both different exploration values. |

The runner checks the full length and numbering of each run, compares exact field values and reports differences per field and the first mismatch. A mismatch returns a nonzero exit status. Timings cover the simulator loop including setup. Peak resident memory on Linux covers the worker process. Neither includes a 4.x sidecar. See [the planned integrated comparison]({{ '/ver4.x/tests/' | relative_url }}#a-comparison-that-can-detect-a-bad-assumption).

## Observed prefix results

**I3 · Local evidence, 26 December 2026.** The [recorded report](https://github.com/NadimGhaznavi/snake-lab/blob/main/artifacts/i3-epoch-prefix.json) came from the [runner](https://github.com/NadimGhaznavi/snake-lab/blob/main/scripts/check_epoch_prefix.py) as committed in `613b579` against the 4.0.1 simulator. The source example specifies 500 epochs. The three runs below override that value. Each ran alone in a fresh process on the same Linux host with seed 1970, Python 3.13.5, Torch 2.8.0+cpu, one Torch computation thread and four interop threads.

| Run | Epochs | Moves | Simulator time | Peak worker RSS | Exact comparison with first run |
| --- | --- | --- | --- | --- | --- |
| Short | 1,000 | 220,134 | 87.41 s | 301.4 MiB | Reference |
| Long | 1,500 | 359,798 | 139.99 s | 300.3 MiB | 1,000 of 1,000 matched |
| Repeat | 1,000 | 220,134 | 87.02 s | 309.4 MiB | 1,000 of 1,000 matched |

All ten recorded fields agreed at every compared ordinal. These include the derived seed and nullable training loss. The same-budget control repeated, and the longer run preserved the shared prefix in this sample. The [synthetic schedule and archived data](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_epoch_prefix.py) both produced the expected differences. The [admission examples]({{ '/ver4.x/tests/' | relative_url }}#executable-admission-examples) passed separately at `eb9d037`.

**Limits.** The report contains inputs, counts, timings and comparison results. Re-run the experiment for fresh observations. The check uses the existing built-ins and one seed. It does not exercise a 4.x registration, ID, sidecar or commit. D-64 remains the client's obligation. [E2]({{ '/ver4.x/tests/' | relative_url }}#e2-results) repeats T07 locally through registration, admission, execution and retrieval. A deployment trial remains open.

## Automatic reporting acceptance

Follow [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}#automatic-ingestion). Complete an isolated
simulation with the database offline. Verify a durable handoff, restore
service and read the exact score and moves through a new MCP session.
Redeliver identical evidence after losing acknowledgement. Verify one
dataset. Try a conflicting ID and a malformed record, then a valid report.
Verify quarantine, rollback and subsequent progress. Restart all processes
and check that registered results survive and access remains read-only.

### Neuromancer result

The installed worker returned a 61-move, one-epoch diagnostic at seed
90422001 while the three reporting containers were stopped. A pending
file existed before MariaDB came back. After startup, a new MCP session
read the matching ID and recovered the exact result including every move.
The three 1,500-epoch archives remained at 4,500 games. The diagnostic adds
one game to the reporting dataset. Redelivery of archive-1970 left four
simulations and 4,501 episodes. The remote reader refused a delete.

Startup originally raced MariaDB. A database readiness check now gates
the consumer units. Explicit SIGTERM handling lets both Python processes
exit cleanly as PID 1. A second stop and start showed normal database
shutdown, successful units and zero restart attempts. Boot enablement was
checked without rebooting the shared host. [Automated tests](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_reporting.py)
cover lost acknowledgements, malformed files, duplicate delivery, conflicts
and continued progress. The [E2 test](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_execution.py)
checks handoff after a committed success and excludes failed runs.

### Quadrans upgrade

**UC-002 passed on Neuromancer.** Before and after the
[4.0.6 upgrade]({{ '/ver4.x/deployment/' | relative_url }}#quadrans-on-neuromancer), open a fresh
SSH session using the documented MCP launcher. Compare tool definitions,
the simulation contract and each table description. Page through all
columns in primary key order and compare hashes of the rows serialized
as JSON with sorted keys. Reassemble every report with `read_artifact`
and compare its SHA-256 against `simulations.report_sha256`.

Both sessions negotiated MCP 2025-06-18. All five tools and all schemas
matched. Every row matched across four simulations, 4,501 episodes, 61
traced moves, zero replay batches and 56 artifact parts. All four reports
passed the digest check. The three 1,500-episode peaks stayed at 18, 13
and 12. A write request targeting zero rows was refused in each session.

A fresh, primary-key-ordered SQL dump with the dump date suppressed matched
the pre-upgrade dump byte for byte. The queue archive comparison and both
role file checks passed. The worker inspected the tagged replay module
without starting a simulation. These checks cover reconnection and data
preservation. The host was not rebooted and the backup was not restored.

## Cross-run reporting

From [UC-002]({{ '/ver4.x/uc-002/' | relative_url }}#search-simulation-history), verify that two
independent clients can discover data and query across complete runs.
Compare grouped results with original episodes. Check duplicate delivery,
incomplete data, conflicting IDs, transaction rollback and write refusal.
Compare an observed episode with its unobserved control. Verify absent
traces, ordinary exploration without inference, detours and actual choices.

### Reporting observations

On Neuromancer an independent Python MCP client negotiated 2025-06-18
with the read-only container after a database restart. Three archived
1,500-epoch reports yielded peaks of 18, 13 and 12 across 1,208,778 moves.
All 480 episodes without either type of intervention ended at max_moves.
No historical move records existed. A separate one-episode worker fixture
returned all 61 moves through MCP, including the terminal move. A delete
request was refused. The first client check used the wire name isError
instead of the SDK attribute is_error. Fixing the check required no change
to the service or archived reports.

[Database and protocol tests](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_reporting.py) exercise
reader grants, paging, digest identity, atomic rollback and malformed
requests. [History tests](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e2_execution.py) cover a lost
attempt and a partial read. [Worker tests](https://github.com/NadimGhaznavi/snake-lab/blob/main/tests/test_e1_runtime.py)
compare observed and unobserved runs. The rehearsal used local socket-only
MariaDB. That earlier rehearsal did not cover managed credentials, Galera or persistent services. The separate Neuromancer result above covers the local services.


{% include ver4-viewer.html %}

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/tests.md)
