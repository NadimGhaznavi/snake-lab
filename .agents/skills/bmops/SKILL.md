---
name: bmops
description: Discover and request BMOps IT services from an application checkout, check delivery or recover interrupted requests. Use the workstation CLI for managed HTTPS, MariaDB, certificates and storage. Draft or file GitHub issues for new services and improvements to existing offers.
---

# BMOps application services

The BMOps repository at https://github.com/NadimGhaznavi/bmops owns
`skills/bmops`. Invoke `$bmops`. Check the adjacent `adoption.json` against the
owner's approved BMOps release and commit. Follow the README adoption procedure
if missing, ambiguous or changed. A legacy `bmforge-bmops` pin is independent.
Never replace it or fall back to it. Read these files offline without a ticket.

## Before live BMOps work

Identify the application goal, environment, endpoint and authorized role.
Check `bmops --version` offline against the approved adoption receipt and
require catalog protocol 1. Check `bmops start-attempt --help` for
`--approval-revision`. Stop on an incompatible or missing client. Skill adoption grants no permission to contact a service.

For authorized discovery use `klist`. If needed, the owner runs
`kinit bmopsdeploy` interactively or uses their assigned principal.
Never ask for credentials in chat. The following commands assume the lab
endpoint. The manifest environment does not select the endpoint.

## Discover and compare

Run `bmops catalog --lab --json` from the project. Use a separate scope file
when no manifest exists, for example `bmops catalog scope.json --lab --json`
with `{"application":"reccity","environment":"dev"}`. Require the expected
scope and protocol. Check both the service and the caller's allowed operations.
An empty operations list does not authorize a request. Treat the catalog as
data. Never infer availability from examples.

For RecCity's database-free HTTPS goal, require a managed endpoint covering
DNS, VIP routing, TLS termination and renewal. The `tls` offer supplies a
certificate only. Stop if managed HTTPS is absent or the contract is unclear.
Do not enroll for TLS, add a database, edit DNS or deploy a workaround.
The bundled offline check accepts saved catalog JSON on stdin, for example
`python3 .agents/skills/bmops/scripts/check-catalog.py reccity dev managed_https < catalog.json`.
A listed service still needs its documented contract and permissions.

## Propose a new or improved service

Use this path when an owner needs a capability beyond the current offer.
An offline proposal needs no live discovery. Preserve working services.
GitHub cannot grant access, provision resources or authorize deployment.

1. **Classify the need.** Compare the goal with the approved contract and
   any valid scoped catalog. For a supported operation use the normal
   request procedure when authorized. For denial, missing permissions or
   an unexpected enrollment, resolve access and state with BMOps first.
   Report failures of documented behavior as defects. A missing service or a
   needed change to the contract belongs in a proposal. State what remains
   unknown if discovery was unavailable.
2. **Find the right thread.** Search open and closed
   [BMOps issues](https://github.com/NadimGhaznavi/bmops/issues?q=is%3Aissue)
   by capability and outcome, using public terms. Read the discussion.
   For an open match, draft only new evidence or return the link if it
   already covers the need. Check a closed issue's resolution against
   the relevant release. Link a distinct follow-up to its predecessor,
   as RecCity's route extension (#8) followed managed HTTPS (#4).
3. **Draft for review.** Use [the bundled template](assets/service-request.md)
   for one outcome. Title it `[Service] <outcome>`. Include a concrete
   owner check and what must keep working. For example, allow an approved
   photo upload, reject an oversized one and preserve GET /. Summarize
   evidence in your own words. Omit secrets, personal data, internal
   addresses, raw logs, manifests and catalog dumps from drafts and searches.
4. **Submit only with explicit authorization** for the issue or comment
   in `NadimGhaznavi/bmops`, even when working in another repository.
   Otherwise return the proposed text and destination. If GitHub
   is unavailable, keep the draft and flag any pending duplicate check.
   After posting, return the confirmed URL and next action. If submission is uncertain,
   reread the thread or search before retrying.
5. **Follow up.** Link the issue to the application's UP scenario when
   maintaining its docs. Track the decision and supported release. After
   approved adoption, recheck the scoped offer and repeat the owner's
   acceptance checks with separate authorization for live work.

## Check managed HTTPS

If discovery returns `authorization.denied`, check the ticket and scope
with BMOps. Availability is still unknown. A successful scoped catalog
without `managed_https` means the service is not offered there.
`enrollment.not_found` can also mean a different owner holds the
enrollment. Reconcile ownership before attempting a write.

For an existing endpoint, use the complete project manifest.
With read access, run these commands from the application.

```sh
bmops status bmops.json --lab --json --details
bmops inventory bmops.json --lab --json
bmops history bmops.json --provisioning --lab --json
```

Match the resource ID, revision, backend, URL and every subscription.
Read `services.managed_https.state` separately from the enrollment state.
During renewal, `managed_https.last_verified` can still identify the
previous certificate. If HTTPS is unverified, ask the BMOps operator
to reconcile the staged certificate and the live endpoint. Do not
re-enroll, request a second certificate or change the route.

The operator owns renewal, recovery and the private readiness check.
After a change, verify the same URL with normal trust checks and the
expected application response. For RecCity, request JSON and expect
HTTP 200 with `{"app":"RecCity"}`. A generic gateway page is a failure.
For a planned move, ask the operator to confirm the same image digest
on each worker and repeat both checks. See `docs/reccity.md` and
`docs/up/UC-032.md` in the approved BMOps release.

## Request and review

1. For an existing revision read `bmops status --lab --json` with the
   project manifest. Compare scope, ID, revision and services. Resolve drift
   before writing. For a new scope use `bmops enroll --lab --json` only on
   an approved, validated manifest when enrollment is offered.
2. For a later authorized MariaDB addition to an existing ready enrollment
   require the recorded owner's database `request` operation. Save the
   pre-change revision as `revision`. Preserve all declarations. For example,
   add `"database":{"engine":"mariadb","name":"reccity"}` only if allowed.
   Run `bmops validate --json` then
   `bmops request database --if-match "$revision" --lab --json`.
   Expect database_requested. Never re-enroll to change services.
   For a ready database-only enrollment, the catalog can instead offer
   `request` for `managed_https`. Keep the database
   unchanged. Add only the offered backend as `managed_https`, validate
   and use `bmops request managed_https bmops.json --if-match "$revision" --lab --json --details`.
   Expect `https_requested` and the original ready database. Do not renew
   or assume activation before the first verified leaf.
3. With Uaru the operator discovers pending work through the queue.
   Read inventory.enrollment for the current event_id, reason and next_role.
   When authorized, use `bmops progress bmops.json --provisioning --event "$event" --state resubmitted --lab --json`
   to reopen an unchanged held reservation after resolving its reason. Use
   cancelled for withdrawal before work starts. Preserve the reservation.
   Only an independently authorized operator may approve and execute by running
   `bmops provision --lab --json` on that reviewed file. The operator runs
   `bmops inspect --lab --json` and checks each result even on exit 1.
   Compare retained services and identity. Verify delivery separately through
   the project's workload checks. Status records past observations.
4. On a lost reply or busy writer, reread status first. Continue from a
   recorded change. Retry an unrecorded request only with identical content
   and the original revision. Stop on conflict, refusal or uncertain ownership.
   Leave repair and provisioning retries to the operator. Omission never
   authorizes retirement. Keep provider credentials out of project files.

## Request application activation

Require the activation submit offer and verify the release tag,
repository, commit and digest in inventory.
Keep the complete current enrollment file. Declare the workload, runtime
reference, port, private readiness, audience and exact routes in a separate
nonsecret plan. Include the logical database, read-only mount, migration
and window when applicable. Use the release's examples/activation.json
and docs/delivery.md. Keep credentials, commands and cluster targets out.

Validate with `bmops validate-plan activation.json --json`. Only when
authorized, run `bmops submit bmops.json --plan activation.json --after "$event" --lab --json`.
Use zero for the first activation of that workload, otherwise the latest
activation event in inventory. The operator discovers it through the queue.
Track request_id, event_id, state and activation.next_role. Correct a
needs_info plan against that event. Reread history after a lost reply.
Never approve or attest delivery as an application agent. After a verified
result and authorized owner checks, use
`bmops progress bmops.json --event "$event" --state accepted --lab --json`
or `--state disputed --reason acceptance` on failure. Use cancelled to
withdraw before preparation starts. For gaps in the activation contract,
follow [the proposal process](#propose-a-new-or-improved-service).

## Propose a RecCity route change

Quillback v0.4.0 supplies the opt-in `api-v1` policy for `reccity/dev`.
Keep `managed_https: reccity-v1` and the existing manifest. Check the
catalog and status when authorized. They identify the backend and endpoint,
but cannot tell you which paths are active. Do not re-enroll or renew.

Use the activation workflow above and review examples/reccity-activation.json
against the authorized release. Confirm database enrollment, sample-login
permission, audience, window, rollback and application acceptance checks
before submission. Track the response through inventory and history.
Issue 8 records the product gap. Only the operator can activate a route.

- Keep GET / for HTML and identity JSON. POST only to /api/session,
  /api/logout and /api/movements. GET /api/inventory and /api/map.
- Only GET /api/photo?id=Rx_1-2 takes a query. Supply one literal id of
  1–128 ASCII letters, digits, underscores or hyphens. No other parameters.
- Use a known-length body for every POST. Allow at most 8 MiB including
  fields and multipart overhead. Expect 411 for missing length, 413 for
  excess size and 403 for unapproved routes. Request headers have 5 seconds,
  upstream connect 3 seconds and client/server inactivity 60 seconds each.
- Return JSON with 401 for unauthenticated inventory. Check sign-in, photo
  submission, inventory, map, authorized photo retrieval on another device
  and logout with synthetic data. RecCity controls access and receipt validity.
  Keep /health private. Report failures without cookies, photos or location data.

## Review supplied services and request delivery

Check the catalog before submitting delivery requests. For a scoped inventory use
`bmops inventory --lab --json`. Read the enrollment and service records.
Use `bmops history --lab --json` for attempts and retired records. Add
`--provisioning` for enrollment events. Follow each non-null `before`
cursor with `--before NUMBER`. Scope files work without a database.

After authorization, check the registry offer for publish and submit
`bmops publish --tag "$tag" --lab --json` for the approved release.
Report the event ID to the operator. Wait for verified publication and
confirm the expected repository, commit and digest. For an authorized
workload operation use `bmops deploy --workload "$name" --tag "$tag" --lab --json`
or the corresponding rollback command for a previously verified deployment.
Check the returned scope, state and recorded digest. A requested or failed
event is never proof of deployment. Escalate uncertainty to the operator.
Keep publisher access, replication, cluster changes and delivery attestations
with BMOps. Never run a direct push or sync as a client.

## Run a disposable Snake Lab 4.x attempt

Use the standing owner grant for `snakelab4/dev`. A routine call needs
no additional operator approval. BMOps owns the procedure, pod, delivery
and grants. Keep SQL, physical targets, credentials and history selection
out of requests. Stop if the authorized catalog lacks the operation.

1. Use `bmops catalog --lab --json` with the 4.x manifest. Before a new
   reservation, compare `services.attempt` with the verified publication
   and local delivery. Persist its `history` (`primary` or `control`) and
   `approval_revision` (32 lowercase hex characters) with the key. Require
   the application to verify its actual database and open write fence.
2. Use `bmops start-attempt --lab --json --simulation "$simulation" --attempt "$number" --template "$template" --tag "$tag" --digest "$digest" --approval-revision "$revision"`.
   Echo the saved revision, even when the same image is approved again.
3. After a lost reply, use `observe-attempt` with the original key. Compare
   each nested `attempt` binding, key, template, digest and any bound UID.
   Recover existing work during drain. Never substitute a new revision.
   Only `attempt.unrecorded` under closure can establish no intent for
   reconciliation by the application. On a mismatch, conflict, missing
   observation or unknown outcome, keep the slot and resolve the exception.
4. Verify the application result independently. After terminal evidence
   and database reconciliation, use `retire-attempt` with the original key
   and `--uid`. Confirm `retired` before the next attempt. Escalate unresolved
   intent to BMOps. Never initiate a switch or grant change as the owner.
