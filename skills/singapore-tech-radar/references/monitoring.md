# Monitoring cadence and change handling

A skill defines the workflow; it runs only when invoked manually or by a separate scheduled task.

## Recommended cadence

- Run a complete discovery scan every Monday at 08:00 `Asia/Singapore` over a rolling 14-day horizon and produce the ranked digest.
- Run an incremental scan every Thursday at 08:00 `Asia/Singapore` to catch late-posted events and meaningful changes: registration opened/closed, waitlist, cancellation, changed date/venue/price, newly verified price, deadline within 48 hours, or limited-capacity urgency.
- Run manually at any time when the user asks for a fresh scan.

## Late-posted events

- Discover an event published after a prior scan on the next Monday or Thursday run; do not wait for the next complete digest.
- Label it `NEW SINCE LAST SCAN` and record the first-seen time when persistent state is available.
- If it occurs within seven days, elevate its visibility. If registration closes within 48 hours or capacity is scarce, mark `URGENT`.
- Re-run source and price verification even when an aggregator says the event is new.

## State and deduplication

- When Feishu/Lark or another persistent table is available, upsert using normalized event name + organizer + start date/time and preserve first-seen/last-checked information in `Notes`.
- When persistent state is unavailable, compare with records in the current conversation or supplied prior export. State that new-versus-existing detection may be incomplete.
- Never duplicate an event merely because it appears on a new platform. Merge the new source and update changed facts.
- Never remove a conflicting event. Add or update its `Conflict` value and leave the decision to the user.

## Past-event lifecycle

- Keep the normal Feishu decision view filtered to today and future dates. Keep a separate past-events view when supported.
- Treat hiding as a view concern; do not rewrite scores, status, or notes merely because an event has passed.
- Delete records only when their Feishu `Date/Time` is strictly older than 30 days and the user has opted into recurring deletion.
- Run cleanup as a dry-run first, then apply it with the explicit confirmation flag. Back up eligible records before deletion and verify that the deleted IDs are absent afterward.
- Skip records with missing or invalid dates instead of guessing.
