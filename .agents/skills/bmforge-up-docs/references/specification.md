---
title: Unified Process Documentation
lang: en
locale: en-US
language_name: English
translation_key: bmforge-component-up-docs
component_id: "bmforge.up-docs"
spec_version: "0.10.0"
spec_status: "draft"
---

**Start with the outcome someone depends on.** A reviewer should be able to
follow one use case to the files and checks that realize it. Starting with a
changed file, a developer should be able to recover the same intended outcome
and see which decisions are still open.

`bmforge-up-docs` is a core skill for new applications. The project owns
its Markdown and editable diagrams. The skill supplies a convention, starter
pages and a worked example. All are available offline.

## USDP for agents

The human architect and the agent use the project's own artifacts to
reason together. A request can start anywhere, from a new goal to a
line of code. A trace shows how a change there could affect another
decision. An agent should be able to explain the relationship while
the choice is still open.

Generated `AGENTS.md` introduces this way of working. Each project skill
links to the local orientation at `references/usdp.md`. Short explanations
and original illustrations in `references/usdp/` connect the models with
one another and show how work overlaps during an iteration. The same ideas
are available in prose. The guide and its editable diagrams stay inside
the pin.

Use the guide in the selected pin. It works in an application with a
single optional skill, without a documentation scaffold or source checkout.
An update to shared guidance reaches a project through deliberate pin
adoption. Keep application decisions and observations in the project.

## One scenario per review

Before assigning an ID, name the system under review. Exclude interactions
that take place entirely between an actor and an external system. For an
interaction involving our system, identify what the actor contributes,
what the system delivers and where its responsibility ends. Ask whether
the actor gets independent value, even from reading information alone.
Keep a response that only completes another goal in that flow. Mark inferred
responsibilities as proposals for the architect.

Choose a goal or risk for the iteration. The Unified Software Development
Process (USDP) describes the work by role. A role can pass between a human
and an agent without changing the required outcome. The project decides
who has authority to approve intent, accept risk or authorize an operation.
Hand over the scenario ID, decision source, evidence and next open question.
Cover the relevant parts of the following views together. The headings
help the reader navigate a scenario without adding approval stages.

| View | What the reviewer needs | Where to go next |
| --- | --- | --- |
| Use case | A stable ID, actor, boundary, trigger, success outcome and important alternate or failure flow. Cite the decision or mark the goal proposed or inferred. | The responsibilities that realize this outcome. |
| Analysis | Domain concepts, rules, participants and their collaboration, independent of implementation technology. | The design decisions that assign those responsibilities. |
| Design | Activities, interfaces, entities, state ownership, interactions and failure semantics. Explain consequential choices with an editable UML sequence or class diagram. | The actual program, configuration or deployment files. |
| Implementation | Relative links to the owning files, with stable symbols where useful. Mark missing work explicitly. | Where those artifacts run or are installed. |
| Deployment | The versioned artifact, its destination, configuration source and evidence of the active version. Distinguish planned and observed state. | The checks for each outcome in that environment. |
| Acceptance | Inputs, expected observations, tests or procedures and the actual result against a named revision or working tree. | The use case and remaining discrepancies. |

Use a short section or shared page for common behaviour. Several use cases
can rely on one component. A small fix may need only a corrected link and
a test result. Avoid a page per class, line-number dependencies or a second
copy of the source. Keep each diagram scoped to the decision under review.
Retain a readable text account so reviewing a scenario needs no renderer.
Group implementation and deployment links under **Artifacts**. For a large
system, use a subsystem index and the project's namespaces to drill down.
Show an external library at its interface unless an internal decision or
risk matters to the scenario.

## Editable diagrams

Use one BMUml view object per Markdown fence marked `json bmuml`. Keep the
title, participants and messages or flows together. Give each occurrence a
unique ID within its view. Describe the outcome in prose and give distinct
paths their own names. The scenario starter shows acceptance and refusal.
The guide also uses an activity to trace a rule to evidence.

Use `alt` for different outcomes of a single request and `loop` for a
repeated exchange. Keep messages in display order. Each operand names
its `guard` without brackets and lists consecutive `messageIds`. Leave
one-time work outside the loop. Authors check the definitions against
the scenario. BMUml owns rendering and keyboard navigation. Applications
that display diagrams check the integration in their own environment.

Python applications include `bmuml==1.2.0` from PyPI in their own
`requirements.txt`. Install with `python -m pip install -r requirements.txt`
in the application environment. For a local HTML view use the package paths.

```python
import bmuml

stylesheet = bmuml.STYLESHEET.as_uri()
scripts = [path.as_uri() for path in bmuml.SCRIPTS]
```

Load the stylesheet and all scripts in the supplied order before calling
`bmuml.render(host, view)` with an empty, visible host and the parsed JSON.
A web application can serve the packaged files through its own static routes.
Report unsupported notation and rendering defects to BMUml with the smallest
reproducing view. The pin supplies source and prose for offline readers.

## Where the documentation lives

| Path in a project | Ownership and purpose |
| --- | --- |
| `docs/up/README.md` | Project index of actor goals and a link to the component directory. |
| `docs/up/components/<slug>.md` | Editable scenario for a selected capability, including its pin and local references. |
| `docs/up/<stable-id>.md` | Project-specific use case and realization. Retain established IDs when present. |
| `.agents/skills/<skill>/assets/up.md` | Pinned starter owned by that skill. Links are relative to the destination under `docs/up/components/`. |
| `.agents/skills/bmforge-up-docs/` | Pinned specification, index, application scenario template and worked example. |

`init` copies only the selected scenarios, including the core set. It links
the release and credential files it creates. Installation stubs and selected
skills are **unverified**. On a bootstrapped project, `add` creates pages
for new selections and refuses collisions. A new skill needs its own
`assets/up.md` describing a real scenario, collaborators, decisions,
acceptance cases and the artifacts to locate. The manager substitutes
`__SPEC_VERSION__` from that skill's pin.

Existing applications may explicitly attach or add `bmforge-up-docs`.
In attached repositories, `attach` and `add` change only the selected pins
and management files. With authorization to create documentation, run
the following from the project root.

```sh
python3 .agents/bmforge/manage.py docs --project .
```

This reads the installed bundles and creates only missing pages. It needs
no upstream checkout. Review existing files before integrating changes.
Pin upgrades require separate approval. The offline checks cover the
templates, while project-owned copies remain editable. Keep documentation
in source control independently of release, site publication and deployment.

## How to run an iteration

**Choose the first question.** Find the actor's goal in the project index
and name the decision behind it. What assumption would cost most if wrong?
Agree what observable result would settle it. For example, a dispatcher
opens an editor before departure. Can it still change the driver's time
after departure? Inspecting the write path may expose a missing guard.
Proving the guard works may need two clients and one schedule. Investigate
read-only until authorized. Even a throwaway prototype needs permission
to implement it.

**Decide what to model.** Reuse the scenario ID and link to the owner of
each decision. A validation fix under an existing rule may need only a
new input in the existing case and a link to the corrected boundary.
For new notation, establish what the symbols mean in analysis, then show
how selection works in design. Add a collaboration or sequence diagram
where it clarifies a distinct interaction or tradeoff. The pinned
`references/example.md` works through both sizes of change.

**Design the check with the use case.** Describe success, a significant
failure and what must survive it. As the design takes shape, choose inputs
that distinguish competing explanations. Try the smallest authorized
check early. A renderer can demonstrate a single keyboard choice. Only
the host can demonstrate that choosing it opens the intended record.
Link the existing [test record](#test-from-the-use-case) from acceptance.

**Follow surprises back.** Compare the result with the agreed outcome.
An unexpected choice may expose a mistaken reading of a symbol, a design
that assigns two identities, an implementation defect or a test that
assumes a particular layout. Revisit the first disagreement, revise the
affected views and repeat the check and relevant regressions. Take unclear
intent to the architect and record an explicit decision before changing it.
Workflows overlap. Separate commits for each are optional.

During authorized implementation link the actual code, configuration,
schema, deployment inputs and tests. Search for the changed path or
symbol and trace it back through design and analysis to the goal. Label
reconstructed intent as inferred. Link shared pages in both directions.
Leave application code alone when only a documentation link is missing.
Keep credentials and private production evidence out of the record.

### Assess the iteration

Before closing an issue, use the existing scenario, test evaluation or
issue discussion to say whether the goal was met and why. Link the build
and environment, outcomes and regressions. Identify untested paths,
remaining risks and who can accept them, deployment implications and what
to try earlier next time. Keep an unmet acceptance condition open for its
owner. A few sentences can suffice. Issue acceptance needs no new form
or release checkpoint. [Release review](#release-review), publication
and verification on a deployed target each need their own evidence.

## Test from the use case

The test designer states the input, initial state, expected outcome and
what must stay unchanged. Derive these from the actor's goal and the
exception flow. An existing test may encode the very defect under review.
Choose a procedure that can distinguish the outcomes. Link the executable
test and fixtures when automated. One procedure can serve several cases.

The tester records what happened, on which revision and in which environment.
Keep the expectation independent of the run. A skipped or unavailable check
leaves an open question. When tests overlap, identify the distinct outcome
or risk each protects before proposing consolidation. Retire a case only
when its obligation is removed by decision or demonstrably covered elsewhere.

## Release review

Review the candidate against the previous release or the initial approved
scope. Use the project's existing review record or link a short note from
the affected scenarios. Keep the record with the project.

Require the full release checkpoint from `bmforge-checkpoint`
for the same candidate. Reuse its findings, repairs and rerun results.
An optional iteration checkpoint cannot satisfy this requirement. If the
checkpoint is missing or blocked, report the gap and withhold readiness.
In an attached project obtain permission before adding any missing skill.

1. Start from the release goals and follow each changed outcome to its test.
   Walk the change set back through implementation, deployment inputs and
   shared components. Include removed paths and changes to tests themselves.
   Identify other scenarios that use the same rule or artifact.
2. Reconcile each affected view. Update stale links and decisions. Group
   unchanged views with a reason. Flag unexplained code, missing coverage
   and competing implementations of a shared rule for review. Record
   which evidence is current, contradicted or still unknown.
3. Compare observed results to the original expectations. Route a gap to
   the responsible role for clarification, a design or implementation fix,
   or a test correction. Recheck after a change. Identify any unresolved
   risk, the decision required and who may accept it. Never claim readiness
   from an incomplete review.
4. Separate the candidate, the published revision and each deployment.
   After authorized deployment, compare the intended target with the
   observed version and configuration identity. Link operational evidence
   such as a CMDB record where available. A rehearsal proves only the
   environment exercised. Feed discrepancies back to the same scenario.

For a small change a single row can capture the goal, revision, affected
views, expected and actual observations, and disposition. Avoid copying
unchanged pages into a release report.

## Approved runtime modules

The Python application owns `bmuml==1.2.0` and its bundled browser assets.
Reading a skill or editing Markdown needs no application runtime. Keep the
skill revision in the lock and the package version in application requirements.

## Acceptance checks

- With only the UP pin, have a reviewer plan a validation correction and
  a new notation feature. Ask what to reuse or omit, which uncertainty
  to investigate first and where authorization is needed. Follow a trial
  finding back to a decision and forward to the revised check. Assess
  the iteration from the existing evidence without implying a release.
- Follow the workflow and glossary links in every delivered skill. Check
  the guide after attaching a single optional skill and disconnecting the
  source. Local verification must detect edits to that copy.
- Parse the shared guide, worked example and starter. Check titles, unique
  IDs, endpoints, ordered message references and guards against the named
  paths. In a viewer application also check keyboard selection and guard
  announcements in the integrated view. Confirm that a reader without
  a viewer can recover the decision and the exception from the prose.
- With one ordinary pin offline, ask a fresh reviewer to distinguish an
  external interaction, an independently useful inquiry and a receipt
  within another flow. Require observable success and failure checks.
  Evaluate the reasoning separately from package integrity.
- Give a reviewer a new scenario using only the project and its pin.
  Recover the agreed outcome, explain a design consequence and identify
  the observation still needed. Check that the example stays fictional.
- Bootstrap with and without optional components. Confirm the index, selected
  pages, correct versions and resolvable links. Check new selections separately.
- Attach to an existing project. Verify that only explicit documentation
  adoption creates pages and repeating it preserves local decisions.
- Change an upstream starter. The manager should report the change without
  replacing a pin or project page. Editing the project copy must leave pin
  verification clean. Reject a modified pinned template.
- For a real iteration, follow one success and one exception to the evidence
  and trace a changed artifact back to intent. Report missing links or gaps.
  A passing installation test cannot validate an application's specification.
- Review a shared artifact change. Identify all affected scenarios, explain
  unchanged views and trace a failed or unavailable check to a decision.
  Confirm that a successful rehearsal leaves live deployment unverified.
- Review a candidate with only an iteration checkpoint or a pass from an
  earlier commit. Keep release readiness open until the full review and
  required checks cover the actual candidate.

## Method

BMForge adapts USDP for collaboration between an architect and agents.
The [local guide](#usdp-for-agents) illustrates that collaboration. The file
layout, class responsibilities and starter format are BMForge conventions.
