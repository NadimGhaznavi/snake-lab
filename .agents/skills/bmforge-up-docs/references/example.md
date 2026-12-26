# UC-07 · Reschedule a collection

Worked example for a fictional dispatch application. The sample paths
illustrate links from `docs/up/UC-07.md`. Replace them with real project paths.
The [design workflow](usdp/design.md) shows the order of events when the
driver leaves while the editor is open.

**Intent** — The dispatcher may change a collection time until the driver
starts the route. Assume the architect approved this rule in decision D-04.
The interaction below is a proposed design.

## Use case

A dispatcher opens a scheduled collection and chooses a new time. The
dispatcher and driver should then see the same new time. If the driver
has already left, the old time must remain and the dispatcher must see why.

## Analysis

The dispatch boundary receives the proposal. Rescheduling coordinates
the change to a Collection with the state of its Route. The driver and
dispatcher both depend on the accepted time. An import offers another
way to propose a time, so it shares D-04.

## Design

The editor submits the proposed time through the application's HTTP boundary.
The scheduling activity requests a conditional update through the schedule
interface. It checks route state at write time, so a stale view cannot
overwrite a departure recorded while the editor was open.

An open route allows the schedule to commit 10:00. If the driver
has left, the schedule refuses the write. The editor restores 09:00
and tells the dispatcher why the proposed change failed.

<details>
<summary>Change the collection time · BMUml sequence</summary>

```json bmuml
{
  "type": "sequence",
  "title": "Change the collection time",
  "lifelines": [
    {"id": "dispatcher", "name": "Dispatcher"},
    {"id": "editor", "name": "Editor"},
    {"id": "scheduling", "name": "Scheduling"},
    {"id": "schedule", "name": "Schedule"}
  ],
  "messages": [
    {"id": "m1", "from": "dispatcher", "to": "editor", "label": "Move collection to 10:00"},
    {"id": "m2", "from": "editor", "to": "scheduling", "label": "Submit time and collection ID"},
    {"id": "m3", "from": "scheduling", "to": "schedule", "label": "Change time if route is open"},
    {"id": "m4", "from": "schedule", "to": "scheduling", "label": "Committed 10:00", "kind": "reply"},
    {"id": "m5", "from": "scheduling", "to": "editor", "label": "Confirm 10:00", "kind": "reply"},
    {"id": "m6", "from": "editor", "to": "dispatcher", "label": "Show saved time", "kind": "reply"},
    {"id": "m7", "from": "schedule", "to": "scheduling", "label": "Route started, still 09:00", "kind": "reply"},
    {"id": "m8", "from": "scheduling", "to": "editor", "label": "Return refusal", "kind": "reply"},
    {"id": "m9", "from": "editor", "to": "dispatcher", "label": "Restore 09:00 and explain", "kind": "reply"}
  ],
  "fragments": [
    {"operator": "alt", "operands": [
      {"guard": "route open", "messageIds": ["m4", "m5", "m6"]},
      {"guard": "route started", "messageIds": ["m7", "m8", "m9"]}
    ]}
  ]
}
```

</details>

## Artifacts

In the application page, write actual links such as the following.

```markdown
- [Timeline editing](components/timeline.md) owns the displayed result.
- [Scheduling activity](../../dispatch/activity/Reschedule.py) decides the response.
- [Schedule interface](../../dispatch/interface/ScheduleDb.py) owns the conditional write.
- [Scenario tests](../../tests/test_reschedule.py) exercise both route states.
```

The timeline page links back with `[UC-07](../UC-07.md)`. Searching for
`ScheduleDb.py` finds the decision even when the source file has no comments.

## Acceptance and gap

- Before departure, move a collection from 09:00 to 10:00. Reload both views.
  Both must show 10:00. Planned, not run.
- Open the editor at 09:00, record departure, then submit an edit to 10:00.
  Both views must retain 09:00 and the editor must explain the rejection.
  Planned, not run.

Suppose inspection finds only a browser-side check. Record the missing
write-time guard as a gap against D-04. Keep the approved rule intact.
A documentation-only iteration ends with that finding.

## A validation fix

Suppose UC-07 already requires a valid 24-hour time. A dispatcher enters
`24:15` and the editor accepts it. Does the HTTP boundary also accept it?
Inspect the existing validator and callers first. With authorization, send
`23:15` and `24:15` directly on separate open collections initially at 09:00.
Expect the second request to return a validation error. Reload both
collections and check for 23:15 and 09:00 respectively. An already
departed route would hide the fault by refusing either edit.

If the boundary accepts both, correct the validator within scope and
recheck any importer that shares it. If it correctly refuses `24:15`
and retains 09:00, leave the validator alone. Repeat the edit through
the editor. Inspect what it sends and whether it shows the refusal and
restores 09:00. A success message after rejection points to the editor.

Extend the [existing case](#acceptance-and-gap) with the failing path,
link the responsible code and record the retest. Recheck departure using
a valid time. Reuse the [sequence](#design) for that decision. The input
check needs no new actor, interaction diagram or deployment decision.

## A notation feature

This separate fictional viewer illustrates an iteration. All results
below are sample observations.

**V-2 · Follow Holding.** An architect selects *Holding* between a holder
and a bin type in analysis, then follows it to find `quantity` in design.
If the destination names a missing class, explain the refusal and keep
the prior view and selection usable.

**Meaning.** In UML an association class is one element. Its association
path and class box depict the same thing. The dashed line connects the
two parts. The architect must be able to tell which path belongs to the
box even when another association runs beside it.

**Product decision V-2a.** The architect chose one keyboard stop for
the occurrence and separate stops for members such as `quantity`. The
renderer maps path and box to one occurrence ID. The host uses the
record key to offer a destination and changes selection only after a
successful open. Reuse the host's navigation sequence. Add the refusal
branch there if it doesn't yet show who retains selection. A second
sequence for selecting the box would repeat the same exchange.

**Early question.** Can the viewer keep the attachment clear of a long
label at a narrow width? Before building host navigation, propose a
single rendering trial with a nearby parallel association. Get approval
to build the prototype.
Compare the same drawing at 1280 and 360 pixels. Sketch where a detached
line would mislead the reader. Follow V-2a to the
[renderer evidence](#renderer-evidence).

### Renderer evidence

**R-2 · Attachment.** In the prototype the box moved across the path
at 360 pixels to clear the label. A check for a box below the path
failed. [V-2 and decision V-2a](#a-notation-feature) require an identifiable
relationship on either side. The test had turned a sketch into a rule.
Keep the layout freedom. Check that the dashed line meets the box border
and the interior of the correct visible path after clipping. Check that
neither the box nor the line overlaps the long label. Challenge the check
with two separate faults. Move one endpoint to the parallel path, then
restore it and place the label across the line.

**Sample run · build 18, local browser.** At both widths the line joined
the correct path and box border, and the label stayed clear of both the
box and line. R-2 detected each injected fault. Keyboard selection reached
the occurrence once and its member separately. Ordinary association
selection still passed.

**Demo host · same build.** With *Holding* selected in analysis, opening
a destination with a missing class produced an error. The analysis view
remained open with *Holding* selected. Without reloading or reselecting,
the architect used the keyboard to choose a valid destination and saw
*Holding* selected in design with `quantity` visible. See the
[iteration assessment](#iteration-assessment).

### Iteration assessment

The [build 18 results](#renderer-evidence) support accepting V-2 in the
demo host, including refusal and the ordinary association regression.
The desktop owner still needs to check focus in the embedded viewer before
adoption. The build is unreleased and no installation changed. Next time,
try the crowded layout before fixing any position in a test.
