---
title: Creating a Release
lang: en
locale: en-US
language_name: English
translation_key: bmforge-creating-a-release
---

Publish a completed feature branch using the tooling from [Release Setup]({{ site.baseurl }}{% link pages/release-setup.md %}). The project owner chooses the release version and message.

Every release requires a full [checkpoint]({{ site.baseurl }}{% link pages/component-checkpoint.md %}).
For projects using `bmforge-up-docs`, include the results in the release
review before publication. Follow **Release review** in that skill's
local `references/specification.md`. Record the candidate results and keep actual deployments open
until each target has been checked.

## Prepare the Release

Confirm the release script’s `distribution` setting matches the supported
native or container lifecycle, or both. Preflight checks the selected
entry points without executing them.

If the project has a `pyproject.toml` with `[project]` package metadata, keep its literal `version` aligned with the application's canonical `D<Name>.VERSION` before releasing. The release script checks that agreement before merging, updates both to the new release version, and commits both files. Dynamic or ambiguous `[project].version` declarations fail clearly rather than being silently skipped. Tool-only `pyproject.toml` files without `[project]` are unaffected.

Finish the relevant verification and documentation, confirm **every completed change** already has an entry accumulated through [Changelog Maintenance]({{ site.baseurl }}{% link pages/changelog-maintenance.md %}), and commit all work. Meaningful work should already have one current `### Summary` in `Unreleased`, even for a single feature or fix; add or refresh it before release if needed. The release script does not write that explanation. Run from a feature branch with a clean working tree. Incorporate any changes from `main` into `dev`, then from `dev` into the feature branch, before releasing.

If deployment tracking is enabled, regenerate and commit a changed dependency map before releasing. See [Deployment Impact Tracking]({{ site.baseurl }}{% link pages/deployment-impact-tracking.md %}).

With `bmforge-dl`, an explicit `dl publish` request includes the required
candidate commits and pushes. Before each `dl commit`, review every path
and the destination. Stop for unrelated changes. Skip clean trees. Run
`dl start` after each commit before verifying the new candidate.

## Verify and record the candidate

Capture the full candidate ID with `git rev-parse --verify HEAD` at the
start of the review. Use `$bmforge-checkpoint` in release mode. Review the
whole change since the previous release, or the approved scope of the
first release. Resolve blockers and rerun required tests. If any work
changes, finish it and review the final committed candidate again.

After a pass, supply the saved ID and a single line of actual findings and
test results. For example, with the reviewed ID stored in `reviewed_commit`
and the evidence in `evidence`, run the following command.

```sh
scripts/new-release.sh --record-checkpoint "$reviewed_commit" "$evidence"
```

Recording requires a clean feature branch. It writes only local Git
metadata at `git rev-parse --git-path bmforge-release-checkpoint`. It
does not execute the review or authorize publication. Never substitute
a newly resolved tip for the ID reviewed. A missing, malformed or stale
record stops release before the remote fetch. Each clone needs its own
record. After confirmation the script rechecks the candidate and record,
then verifies that `dev` still contains `main` and that the reviewed
commit still contains `dev`. If either check fails, it stops before merging.

## Run the Script

If the project pins [`bmforge-dl`]({{ site.baseurl }}{% link pages/component-dl.md %}),
the agent uses `dl publish` in place of `scripts/new-release.sh` for
publication below. Keep the same arguments, checkpoint and interactive
confirmation. Run the release only once. Verify published refs and DevLog
tag recording. Describe the result with `dl close "$description"`.
If the client cannot record a description, preserve the release, pause
when work stops and report the pending task.

From an interactive terminal:

```sh
scripts/new-release.sh 0.1.0 "Pioneer"
```

Supply the semantic version without a leading `v`. Prereleases and build metadata are supported. The message becomes `CMDB_CODENAME`, so use a nonempty message of at most 255 characters without control characters.

The optional third argument selects the next feature branch. Otherwise the script increments the released patch number, for example `0.1.0` produces `feat/maint-0.1.1`.

```sh
scripts/new-release.sh 0.1.0 "Pioneer" feat/next-feature
```

Review the source branch, candidate commit, checkpoint evidence, tag, codename, next branch and remote in the summary. Answer `y` to create and push the release. Cancellation leaves the working branch and release files unchanged. The preflight fetch may have refreshed remote-tracking refs and tags.

## What the Script Publishes

After local and remote checks and confirmation, the script:

1. Merges the feature branch into `dev` with a merge commit.
2. Updates `VERSION`, `CMDB_CODENAME`, the changelog's release version and local timestamp, and any static PEP 621 `[project].version` in `pyproject.toml`. When enabled, it also records deployment impact.
3. Commits the release metadata and merges `dev` into `main`.
4. Creates an annotated `v<version>` tag and advances `dev` to `main`.
5. Atomically pushes `main`, `dev`, and the tag to `origin`.
6. Creates the next local feature branch. It does not push that branch.

This publishes Git refs. Application installation or upgrades use the project's deployment scripts. A push to `main` may also trigger the configured documentation publishing workflow.

## Verify or Recover

After success, confirm the released constants, changelog, annotated tag, matching `main` and `dev` tips, remote refs, and clean next feature branch. Verify CMDB discovery after deployment using [CMDB Compliance]({{ site.baseurl }}{% link pages/cmdb-compliance.md %}).

On failure, the script stops and reports its active step. Inspect `git status`, branch history, tags, remote refs, and changed release files before deciding how to recover. Local merges, commits, and tags are not rolled back automatically. An atomic push updates all requested remote refs together or none; a rejected push can still leave local release commits and the tag in place. A failure creating the next branch may occur after the release was already published. Do not blindly rerun the release command.

---

[Back]({{ site.baseurl }}{% link index.md %})
