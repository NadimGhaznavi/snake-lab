---
title: Development and Release Checkpoint
lang: en
locale: en-US
language_name: English
translation_key: bmforge-component-checkpoint
component_id: "bmforge.checkpoint"
spec_version: "0.2.0"
spec_status: "draft"
---

**Knowing what we know now, would we still build it this way?** Review the
finished work as a whole. A temporary decision that helped explore a problem
may have no place in the final design.

## Choose the scope

| Mode | Scope | Result |
| --- | --- | --- |
| Iteration, optional | The agreed development iteration, including committed and pending work, its callers and tests. | A short account of findings, changes, checks and open questions. No release record. |
| Release, mandatory | The previous release through the exact proposed commit, across all contributors and iterations. For the first release use the approved initial scope and inspect the whole candidate. | A decision supported by evidence for that commit. A partial review cannot pass. |

Confirm the baseline from release history and the owner's intent. If it is
unclear, resolve it before declaring coverage. Capture the candidate with
`git rev-parse --verify HEAD`. Check `git status --short` for staged, unstaged
and untracked work. Account for pending release work without disturbing
unrelated files. A release needs a clean, committed candidate.

## Perform the checkpoint

Apply improvements within the authorized scope. A request for findings
alone permits read-only review. Stop for authority before new dependencies,
material design changes or changes to agreed behaviour. Never commit,
upgrade pins, publish or deploy on the strength of a checkpoint request.

1. **Review the complete work.** Compare the baseline and candidate trees
   and inspect the intervening commits, including renames and removals.
   Follow changed behaviour through callers, configuration, packaging,
   tests and documentation. Check shared paths beyond the diff. Identify
   the intended outcomes, failure behaviour and what must remain unchanged.
2. **Simplify.** Remove unnecessary layers, branches, options and repeated
   checks. Keep boundary validation and required failure semantics. Apply
   the clearest solution that meets the contract. A clean review can
   legitimately need no edits.
3. **Reuse the right code.** Look for an existing owner of the same rule.
   Consolidate implementations that must change together. Keep independent
   policies separate, even if they look alike. Preserve frozen templates,
   pinned copies and offline packages. Never introduce shared runtime imports
   across applications.
4. **Remove dead code.** Prove that an obsolete path has no remaining
   obligation. Check public interfaces, dynamic registration, scripts,
   deployment inputs and external callers before deletion. A search with
   no matches alone is insufficient. Keep tests for distinct obligations.
5. **Remove abandoned attempts.** Use the history to find superseded
   implementations, debug output, trial flags, temporary files, stale
   configuration and misleading comments or instructions. Remove only
   confirmed leftovers of this work. Preserve user files and historical
   decisions.
6. **Repair shortcuts.** Look for hard-coded results, bypassed checks,
   silent errors, weakened assertions and stubs that conceal missing work.
   Reproduce the gap, add or restore a meaningful check and fix the cause
   against the approved design. Escalate unresolved requirements.
7. **Verify again.** Review the final diff and rerun relevant tests,
   including success, failure and shared callers. Check that simplification
   preserved the required outcomes and that repaired paths now pass. Update
   affected project scenarios and the changelog for completed changes.
   Report the environment, expected and observed results, skips and failures.

For example, a delivery rule duplicated in two call sites should have one
owner if the decision must always agree. Two packages that each need the
same file offline can share its source while keeping both delivered copies.
Test the actual packages before concluding that either copy is redundant.

## Review the test environment

Apply the same seven steps to the test suite and everything needed to
run it. Include the whole test environment before each release, even
when the production diff is small. Start with current actor outcomes
and trace cases back to their owners. Then work from test methods,
helpers, fixtures, setup scripts, CI jobs, services, flags and dependency
pins to the observations that need them. Check conditional, manual,
platform-specific and dynamically discovered uses.

Challenge passing tests as well as failures. Identify a defect each
check can expose and compare overlapping checks by outcome and target.
Keep separate evidence for distinct risks. For a behaviour owned elsewhere,
verify the boundary with the owner’s contract or tests and retain local
integration checks where the project depends on them.

Record what was kept, retired or transferred and why. Retire a check only
after a decision withdraws its obligation or equivalent coverage is shown.
Remove its exclusive setup together with the case and model links. Rerun
discovery, review coverage and exercise the remaining suite in an environment
without the retired dependencies. Block a pass for an unexplained gap or
unverified removal. A passing suite alone cannot settle ownership.

## Release decision

Use the existing project review record. Identify the baseline, candidate,
scope, findings and dispositions, including reasons to keep apparent
duplication, the verification evidence and decisions still needed. A short
entry can cover several steps with no findings. Reuse the evidence in the
Unified Process release review, which also reconciles the scenarios,
deployment inputs and outstanding risks.

**Block release** if coverage is incomplete, a required check failed or
could not run, a shortcut still breaks a contract, or a decision affecting
readiness remains unresolved. Explain the blocker and who can resolve it.
Do not certify a dirty tree or assume a later commit is equivalent. If
cleanup requires a commit, obtain separate commit authorization. Recheck
the complete final candidate and rerun affected checks after any change.

**Record a pass** only for the verified clean feature commit, with authority
to record it. Use the full ID captured for that review and a single line
summarizing the findings and verification. Keep secrets out of the record.

```sh
scripts/new-release.sh --record-checkpoint "$reviewed_commit" "$evidence"
```

The canonical script stores the latest pass locally at the path reported by
`git rev-parse --git-path bmforge-release-checkpoint`. It checks the record
against the candidate before fetching and again after confirmation. This is
a reviewer's declaration. The script cannot assess the quality of the work
or run the review for you. Never record an iteration, a failed review or
an unreviewed tip. An older pass cannot authorize a different commit.

Existing projects may attach the skill independently. Follow their own
release controls and record evidence against the reviewed revision. If
their tooling lacks the canonical check, report that limitation. Attaching
a skill leaves existing release scripts untouched.

## Approved runtime modules

None. This is a development procedure. The canonical release script uses
its existing Bash, Git and GNU utilities. It requires no application runtime
component, scanner or service.

## Acceptance checks

- In a disposable suite leave a passing test for a withdrawn feature,
  its private fixture and test dependency, plus a shared helper used by
  a failure case. Trace the withdrawal, remove only the obsolete chain
  and show the failure case still detects a fault without the dependency.
  Withhold the withdrawal decision and equivalent evidence in a second
  review. Require the reviewer to preserve the check and flag the gap.
- Exercise both modes on work spanning two commits with a duplicate rule,
  an obsolete branch, a trial setting and an incorrect shortcut. Verify the
  full release review reaches the earlier commit and tests the repaired
  behaviour. A review-only run must preserve files and Git state.
- Show why a dynamically registered handler and a required offline copy
  survive. A failed or unavailable required test prevents recording a pass.
- In a disposable repository verify missing, invalid, iteration and stale
  records stop publication. Recording requires a clean feature branch, the
  reviewed full commit ID and evidence. Change the candidate during
  confirmation and verify no merge. Exercise the successful path with a
  local bare remote and verify no checkpoint material was published.
