---
name: bmforge-checkpoint
description: Run the mandatory cleanup and verification checkpoint before a release, or a lightweight checkpoint after a development iteration. Review the whole change, simplify it, remove dead code and abandoned work, repair shortcuts and retest.
---

# Review the finished work

Apply [our Unified Process](references/usdp.md).
Use [traceability](references/usdp/testing.md#traceability) to connect each changed artifact to its callers and evidence.

Read the pinned `references/specification.md`. When working in BMForge
itself, use `pages/component-checkpoint.md`. Follow the project's scope
and authorization rules. A review-only request leaves the tree and
checkpoint record untouched.

- **Iteration** is optional. Review the agreed iteration, including
  unfinished changes in scope. Report the improvements and test results
  briefly. Never create a release record for an iteration.
- **Release** is required before every release. Review everything since
  the previous release, or the full approved scope for the first release.
  Capture the full candidate commit ID before verification. A prior
  iteration review cannot satisfy this requirement.

Carry out all seven steps in the specification. Work from the actual files,
history and agreed outcomes, including work by other contributors. Apply
authorized simplifications and repairs. Verify real callers before deleting
code. Preserve unrelated edits and intentionally independent copies.

Before release review the entire test environment with the same rigor.
Trace even passing tests and their fixtures, helpers, services, setup and
dependencies to current obligations. Follow **Review the test environment**
in the specification. Record retirement evidence and verify the reduced
environment before passing the candidate.

Report what changed, what you retained and why, the checks run and any open
decisions. Stop release preparation on missing evidence, unresolved blockers
or failed required checks. After the full review passes, record the reviewed
commit and evidence as specified. A changed candidate needs a new review.
Never use recording as a substitute for review or as permission to commit,
publish or deploy.
