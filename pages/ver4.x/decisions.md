---
title: "Decision register · D-01 to D-77"
layout: single
lang: en
locale: en-US
language_name: English
translation_key: snake-lab-ver4-decisions
permalink: /ver4.x/decisions/
description: "Snake Lab Server 4.x · Unified Process Elaboration E2"
---
{% include ver4-nav.html %}

The I1 review established the following requirements for the 4.x rewrite. Later choices refine earlier ones in place. Deferred features and working defaults remain distinct from accepted behaviour.

[Identity]({{ '/ver4.x/decisions/' | relative_url }}#service-and-identity) · [Recovery]({{ '/ver4.x/decisions/' | relative_url }}#recovery-and-data-integrity) · [Registration]({{ '/ver4.x/decisions/' | relative_url }}#registration-and-admission) · [Execution]({{ '/ver4.x/decisions/' | relative_url }}#execution-and-evidence) · [Python]({{ '/ver4.x/decisions/' | relative_url }}#python-contract-and-validation) · [Operations]({{ '/ver4.x/decisions/' | relative_url }}#lifecycle-and-operations)

## Service and identity

[UC-001]({{ '/ver4.x/uc-001/' | relative_url }}) · [UC-005]({{ '/ver4.x/uc-005/' | relative_url }})

| ID | Decision |
| --- | --- |
| <a id="D-01" href="#D-01">D-01</a> | Snake Lab is an independent service. Clients own experiments, sequencing and comparison. Ax3l acts on its researcher’s choices. |
| <a id="D-02" href="#D-02">D-02</a> | Each role can use built-in or client Python. D-36 and D-37 replace inline code and implicit defaults with explicit references. |
| <a id="D-03" href="#D-03">D-03</a> | Automatically run accepted work in isolation. Structural validation does not assess learning quality. |
| <a id="D-04" href="#D-04">D-04</a> | Target disposable execution on K3s through BMOps. |
| <a id="D-05" href="#D-05">D-05</a> | Clients rank results and resolve ties according to their own criteria. |
| <a id="D-06" href="#D-06">D-06</a> | Assign each unique registered module a version and allow lookup by version. |
| <a id="D-07" href="#D-07">D-07</a> | Prevent duplicate simulations by comparing the three implementations and configuration, subject to D-16. |
| <a id="D-08" href="#D-08">D-08</a> | Compare parsed Python syntax trees. Cosmetic edits with identical trees do not create a new version. See D-58 for dependencies. |
| <a id="D-09" href="#D-09">D-09</a> | Require complete JSON. Object key order and formatting are immaterial. No silent defaults. |
| <a id="D-10" href="#D-10">D-10</a> | The client supplies a mandatory seed. It participates in simulation identity. |
| <a id="D-11" href="#D-11">D-11</a> | A matching simulation returns its ID and status with an explicit duplicate flag. |

## Recovery and data integrity

[Design]({{ '/ver4.x/design/' | relative_url }}) · [UC-002]({{ '/ver4.x/uc-002/' | relative_url }})

| ID | Decision |
| --- | --- |
| <a id="D-12" href="#D-12">D-12</a> | Automatically recover interrupted work in a fresh environment when the original attempt is lost. See D-72 for a surviving pod. |
| <a id="D-13" href="#D-13">D-13</a> | The server configures the retry limit. Waiting for infrastructure consumes no execution retry. |
| <a id="D-14" href="#D-14">D-14</a> | A client implementation error terminates execution and returns diagnostics without infrastructure retries. |
| <a id="D-15" href="#D-15">D-15</a> | Exceeding an assigned limit is terminal. Infrastructure exhaustion is recoverable. |
| <a id="D-16" href="#D-16">D-16</a> | The client supplies the epoch count. No scoring budget is assumed. A longer run covers a shorter request. A larger uncovered request starts a new simulation. |
| <a id="D-17" href="#D-17">D-17</a> | No checkpoints. A replacement attempt starts at epoch 1 with the original ID, configuration, versions and seed. Never mix attempts. |
| <a id="D-18" href="#D-18">D-18</a> | UC-002 supports all epochs or a selected range. |
| <a id="D-19" href="#D-19">D-19</a> | Only successful, complete datasets enter the experimental results tables. Operational records are separate. |
| <a id="D-20" href="#D-20">D-20</a> | Exhausted infrastructure retries halt execution pending operator intervention. Keep diagnostics and historical reads available when possible. |
| <a id="D-21" href="#D-21">D-21</a> | Retain failed modules, their source and associated errors. |
| <a id="D-22" href="#D-22">D-22</a> | A changed configuration permits reconsideration of a failed module, subject to D-25. |
| <a id="D-23" href="#D-23">D-23</a> | Attribute a failure to the full combination of versions and settings. Identify the offending operation where known. |
| <a id="D-24" href="#D-24">D-24</a> | A known client failure returns recorded diagnostics with `duplicate: true`. |
| <a id="D-25" href="#D-25">D-25</a> | A failure at epoch N blocks otherwise identical requests for N or more epochs. |

## Registration and admission

[UC-005]({{ '/ver4.x/uc-005/' | relative_url }}) · [UC-001]({{ '/ver4.x/uc-001/' | relative_url }})

| ID | Decision |
| --- | --- |
| <a id="D-26" href="#D-26">D-26</a> | Duplicate registration resolves to the existing version with a duplicate flag. |
| <a id="D-27" href="#D-27">D-27</a> | Model, replay and trainer versions increment independently. |
| <a id="D-28" href="#D-28">D-28</a> | Built-ins share the catalogue and version sequences. Preserve origin and earlier versions. |
| <a id="D-29" href="#D-29">D-29</a> | One shared catalogue serves the initial client population. |
| <a id="D-30" href="#D-30">D-30</a> | Execute one simulation at a time. |
| <a id="D-31" href="#D-31">D-31</a> | Return `BUSY` for new work when occupied. The client handles scheduling. |
| <a id="D-32" href="#D-32">D-32</a> | Check completed matches and known failures before applying the busy rule. |
| <a id="D-33" href="#D-33">D-33</a> | A matching active request recovers the existing ID and progress. |
| <a id="D-34" href="#D-34">D-34</a> | Compare against the active run's configured epoch budget, even before it reaches the requested count. |
| <a id="D-35" href="#D-35">D-35</a> | Independent registration remains available while a simulation runs. |
| <a id="D-36" href="#D-36">D-36</a> | Register source separately under UC-005. UC-001 accepts configuration only. |
| <a id="D-37" href="#D-37">D-37</a> | All three version references are mandatory, including for built-ins. |
| <a id="D-38" href="#D-38">D-38</a> | Validate structure and interfaces at registration. Check actual output types and dimensions during execution. |
| <a id="D-39" href="#D-39">D-39</a> | Preserve rejected source and diagnostics separately. No runnable reference is issued. |
| <a id="D-40" href="#D-40">D-40</a> | Build the baseline from the working implementation and configuration. The client owns import screening. Keep execution isolated. |
| <a id="D-41" href="#D-41">D-41</a> | Accept an optional `requirements.txt` during registration. Install dependencies in isolation. |

## Execution and evidence

[Implementation]({{ '/ver4.x/implementation/' | relative_url }}) · [Deployment]({{ '/ver4.x/deployment/' | relative_url }})

| ID | Decision |
| --- | --- |
| <a id="D-42" href="#D-42">D-42</a> | Use a disposable K3s pod per execution attempt. |
| <a id="D-43" href="#D-43">D-43</a> | MariaDB is authoritative. ZeroMQ telemetry is best effort. D-45 removes incremental database staging. |
| <a id="D-44" href="#D-44">D-44</a> | A dedicated sidecar handles persistence, credentials, instrumentation and publication. |
| <a id="D-45" href="#D-45">D-45</a> | Keep database writes out of the learning loop. Persist the whole dataset at completion. |
| <a id="D-46" href="#D-46">D-46</a> | Buffer results in sidecar memory. Losing the buffer before commit requires recovery. |
| <a id="D-47" href="#D-47">D-47</a> | Use Unix domain sockets over a shared volume for local communication. |
| <a id="D-48" href="#D-48">D-48</a> | Run the game and all learning modules in one process. Client code can affect scoring. The sidecar cannot independently establish game integrity. |
| <a id="D-49" href="#D-49">D-49</a> | Preserve numerical run, configuration and epoch data. D-50 narrows replay scope. |
| <a id="D-50" href="#D-50">D-50</a> | Defer historical game replay and selection of a best game. Live board telemetry remains available. |
| <a id="D-51" href="#D-51">D-51</a> | Snake Lab defines a stable measurement contract. D-76 extends access to all clients while preserving the meanings of previously recorded fields. |
| <a id="D-52" href="#D-52">D-52</a> | Use null for inapplicable algorithm measurements. Preserve real zeros. Game measurements remain mandatory. |
| <a id="D-53" href="#D-53">D-53</a> | Persist each epoch's actual derived seed alongside the master seed. |
| <a id="D-54" href="#D-54">D-54</a> | Retain run timestamps. Defer detailed game and training timing to Ax3l development. |
| <a id="D-55" href="#D-55">D-55</a> | Retain successful datasets indefinitely until explicit administrative deletion. |
| <a id="D-56" href="#D-56">D-56</a> | Retrieve a registered implementation independently through UC-006. |
| <a id="D-57" href="#D-57">D-57</a> | Defer catalogue discovery, listing and filtering. |

## Python contract and validation

[UC-005]({{ '/ver4.x/uc-005/' | relative_url }}) · [UC-006]({{ '/ver4.x/uc-006/' | relative_url }})

| ID | Decision |
| --- | --- |
| <a id="D-58" href="#D-58">D-58</a> | Module identity includes role, syntax tree and normalized dependency requirements. |
| <a id="D-59" href="#D-59">D-59</a> | Reject incompatible combined requirements before execution and report conflicting versions. Individual registrations remain valid. |
| <a id="D-60" href="#D-60">D-60</a> | Require exact direct dependency pins and record resolved transitive versions. |
| <a id="D-61" href="#D-61">D-61</a> | One Python file per module. No additional helper files or cross-role source bundles. |
| <a id="D-62" href="#D-62">D-62</a> | Support arbitrary JSON options per role in addition to the mandatory standard settings. Include all options in identity and storage. |
| <a id="D-63" href="#D-63">D-63</a> | Provide each module with the entire configuration, read-only throughout nested objects. |
| <a id="D-64" href="#D-64">D-64</a> | The client must ensure a change to the total epoch budget leaves the shared prefix unchanged. Algorithms may use the current epoch. |
| <a id="D-65" href="#D-65">D-65</a> | Return the longest qualifying completed simulation. |
| <a id="D-66" href="#D-66">D-66</a> | Every module implements configuration validation. Verify its interface at registration and run it inside the isolated environment before training. |
| <a id="D-67" href="#D-67">D-67</a> | Collect errors across all three validators and identify their originating versions. |
| <a id="D-68" href="#D-68">D-68</a> | `validate_config(config) -> list[str]` returns an empty list on success. Unexpected exceptions are implementation errors. |
| <a id="D-69" href="#D-69">D-69</a> | Cache configuration rejection diagnostics against the exact configuration, including the epoch count, and all three versions. |

## Lifecycle and operations

[Design]({{ '/ver4.x/design/' | relative_url }}) · [Tests]({{ '/ver4.x/tests/' | relative_url }})

| ID | Decision |
| --- | --- |
| <a id="D-70" href="#D-70">D-70</a> | Reserve the execution slot and acknowledge receipt before asynchronous provisioning. An ID does not guarantee successful validation. |
| <a id="D-71" href="#D-71">D-71</a> | Persist execution state in MariaDB before acknowledging the ID. Update it at operational transitions outside the hot loop. |
| <a id="D-72" href="#D-72">D-72</a> | On restart, reconcile committed results and reconnect to a healthy matching pod. Only replace an attempt once its loss is confirmed. |
| <a id="D-73" href="#D-73">D-73</a> | Assume Galera, FreeIPA and K3s are available. A site outage is outside Snake Lab’s scope. If a connection drops during persistence, retain the live buffer, resolve the commit outcome and retry persistence separately from execution when needed. |
| <a id="D-74" href="#D-74">D-74</a> | Commit configuration, summary, all epoch measurements and completed execution state atomically. Publish completion only after confirmation. |
| <a id="D-75" href="#D-75">D-75</a> | Retain every execution attempt, including infrastructure failures, with its outcome and timings. Only the successful attempt contributes experimental results. |
| <a id="D-76" href="#D-76">D-76</a> | Snake Lab owns generic reporting across completed runs. Publish discoverable read-only relations and artifacts through MCP. Clients own grouping, ranking, analysis and budgets. |
| <a id="D-77" href="#D-77">D-77</a> | A client can opt into recording selected episodes for diagnosis. Preserve actual decisions and outcomes without extra policy calls. Missing traces stay unknown. D-50 still defers best-game selection and replay. |


## Elaboration decisions

**E3 · T07, 27 December 2026.** The architect selected a [second DBA-owned catalogue on the existing Galera cluster]({{ '/ver4.x/design/' | relative_url }}#independent-control-history) for the independent control. Preserve the original history and normal duplicate decisions. The selection is operator-controlled and scoped to the demonstration. Managed rollout remains subject to DBA and BMOps review.

## Engineering defaults for Elaboration

Use one-based inclusive epoch ranges, retain an attempt number per simulation and test three automatic retries as an initial server default. Enforce one result per simulation and confirm uncertain commits before replacement. Keep [control semantics]({{ '/ver4.x/uc-004/' | relative_url }}) provisional. Test the [evidence plan]({{ '/ver4.x/tests/' | relative_url }}) before fixing operational limits. The [iteration plan]({{ '/ver4.x/iterations/' | relative_url }}) records deferred work.

## Supplementary requirements

These constraints cut across several use cases. The table traces existing decisions to the evidence needed for acceptance. It introduces no new decision numbers.

| Quality | Constraint | Evidence |
| --- | --- | --- |
| Reproducibility | Keep the selected versions, complete settings, seeds and resolved environment. D-10, D-37, D-53, D-60 and D-64. | [T07 and T08]({{ '/ver4.x/tests/' | relative_url }}) compare common epochs and reconstruct provenance. |
| Integrity | No partial experimental rows, cross-attempt mixing or silent substitution. D-17, D-19, D-52 and D-74. | [T06]({{ '/ver4.x/tests/' | relative_url }}#recovery-test-procedures) checks the stored effects separately from replies. |
| Availability | Assume the platform services are available. Distinguish worker loss from a lost commit reply. Exhausted execution retries require operator intervention. D-12–D-15, D-20 and D-72–D-75. | [Failure boundaries]({{ '/ver4.x/deployment/' | relative_url }}#failure-boundaries) identify the surviving evidence. |
| Isolation | Keep registration and execution isolated from the trusted service. Client code shares the game process. D-40, D-42, D-44 and D-48. | T03 checks credential separation. This cannot establish that client code preserved scoring. |
| Performance | No result writes in the learning loop. The sidecar buffers the dataset in memory. D-43–D-47. | Compare baseline and candidate elapsed time, moves per second, memory and commit time in T07. |
| Retention | Retain completed data until administrative deletion and preserve the history of execution attempts. D-55 and D-75. | T10 verifies restoration of data, references and history. |

### Workload assumptions

Ax3l expects one simulation at a time and normally 1,500 epochs. That is a representative workload, not a server maximum. The minimum memory estimate must include the application, training state, buffered measurements and any extra copies needed to commit. Durable capacity must account for accumulated completed datasets and unsuccessful attempt history. A numerical performance target remains open. See the [risk list]({{ '/ver4.x/iterations/' | relative_url }}#risk-list).

---

[Snake Lab home]({{ '/' | relative_url }}) · [UP overview]({{ '/ver4.x/' | relative_url }}) · [Source](https://github.com/NadimGhaznavi/snake-lab/blob/main/docs/up/decisions.md)
