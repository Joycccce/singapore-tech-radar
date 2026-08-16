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
