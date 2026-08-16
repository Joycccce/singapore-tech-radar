---
name: singapore-tech-radar
description: Discover, verify, deduplicate, rank, and track high-quality AI, technology, design, startup, and builder events in Singapore. Use for Singapore event searches, student-budget recommendations, price/value comparisons, provenance-aware event shortlists, schedule-conflict checks, or optional Feishu/Lark event-table synchronization.
---

# Singapore Tech Radar

Build a decision-ready shortlist, not an event directory. Prefer 5–10 strong events unless the user asks for more.

## Defaults

- Search the next 14 days when no date range is given.
- Prioritize AI builders/agents/coding, AI entrepreneurship, design × AI/creative technology, and high-value technical networking.
- Assume the user is price-sensitive and student-aware: hunt actively for free and student-affordable options, while retaining exceptional paid events when their value justifies the price.
- Treat Singapore time as `Asia/Singapore` and show exact dates, including the year.
- Apply a user-provided schedule or local `references/personal-schedule.md` when available. Use [references/personal-schedule.example.md](references/personal-schedule.example.md) as the setup format. Treat availability as a conflict overlay, never as an exclusion filter.
- When running on a schedule, follow [references/monitoring.md](references/monitoring.md).

## Workflow

1. Search across multiple source families from [references/source-catalog.md](references/source-catalog.md). Always run a focused Eventbrite Singapore search for the requested dates and themes, alongside the other relevant source families. Use aggregators for discovery, then seek the organizer's or host's official page.
2. Extract event facts and keep the URL supporting each fact. Prefer the primary source for date/time, venue, price, speakers, registration deadline, and registration status.
3. Corroborate high-ranked or ambiguous events with an independent secondary source when available. Never delay the result solely because a secondary source is unavailable; label it clearly.
4. Normalize names, times, locations, prices, ticket conditions, and URLs. Remove tracking parameters where safe.
5. Deduplicate cross-postings by organizer + normalized title + start time + venue. Merge records without discarding source URLs or conflicting claims.
6. Assign the price-verification state and score using [references/scoring.md](references/scoring.md). Never infer that an event is free from a missing price.
7. Detect schedule conflicts against other shortlisted events, the personal schedule, and any available calendar commitments. Use exact start/end times; flag a conflict if intervals overlap. If an end time is absent, label the check incomplete rather than inventing one.
8. Rank by quality, personal relevance, student value, and opportunity cost versus free alternatives. Suppress weak or overpriced events.
9. Present the shortlist and source provenance. For overlapping events, explicitly recommend which one to choose and why.
10. Offer optional Feishu/Lark sync only after producing the result. Follow [references/feishu-lark-sync.md](references/feishu-lark-sync.md).

## Source rules

- Set `Primary Source` to the most authoritative page for the event facts, normally the organizer, venue host, university, government body, or official event site.
- Set `Secondary Source` to an independent corroborating page when available. Use `None found` when absent.
- Set `Source Type` to both the source role and platform/category, for example `Primary — official organizer page; Secondary — Luma`.
- If a registration platform is the organizer's canonical page, it may be primary; still distinguish its platform type (`Luma`, `Eventbrite`, `Meetup`, etc.).
- Treat Eventbrite as a required discovery channel, not automatic proof. Retain an Eventbrite-discovered event only after checking the organizer identity, Singapore location, current date, registration status, and price. Prefer an official organizer, government, university, venue, or official event page as `Primary Source`; use Eventbrite as `Secondary Source` when it is not canonical.
- Cite each source with a direct link. Do not cite search-result pages.
- When sources disagree, show the discrepancy in `Notes`, prefer the most authoritative and recently updated source, and mark affected facts `CONFLICTING — verify before registering`.
- Treat social posts as discovery or corroboration unless they are the organizer's only official announcement.

## Required event record

Create these fields for every retained event, in this order:

1. `Event`
2. `Organizer`
3. `Date/Time`
4. `Location`
5. `Price`
6. `Student Price/Discount`
7. `Registration Deadline`
8. `Registration Link`
9. `Primary Source`
10. `Secondary Source`
11. `Source Type`
12. `Score`
13. `Why Recommended`
14. `Worth Paying`
15. `Status` (`Want to go`, `Maybe`, or `Skip`)
16. `Conflict`
17. `Notes`

Use `Not stated`, `None found`, or `Not applicable` instead of silently leaving facts blank.

## Price verification states

Begin the `Price` field with exactly one state:

- `FREE — VERIFIED`: an authoritative source explicitly says free, complimentary, or S$0. Record application, membership, deposit, or capacity conditions.
- `PAID — VERIFIED: S$X`: an authoritative source explicitly states the amount. Record fees, ticket tier, and currency.
- `PRICE UNVERIFIED`: no reliable public price is visible, the price appears only after login/checkout, or sources conflict.

Record `Free but application required`, `Free with refundable deposit`, and `Waitlist` in `Notes`; do not collapse them into unconditional free admission.

## Conflict detection

- Normalize all times to `Asia/Singapore` before comparison.
- Preserve every otherwise-qualified event even when it conflicts. Never hide, suppress, or delete an event solely because of the user's schedule.
- Keep the event quality/value score independent from availability. Show the conflict separately so the user makes the final choice.
- Treat touching boundaries as non-overlapping unless travel time makes attendance impractical.
- When locations differ, consider travel time if it is available; otherwise mention the tight transition.
- Use `FREE TIME — no known conflict`, `PARTIAL CONFLICT — <commitment>`, `CONFLICT — <commitment>`, `TIGHT TRANSITION — <details>`, or `CHECK INCOMPLETE — missing time/calendar access`.
- For conflicts, compare score, uniqueness, hands-on depth, attendee access, price, registration scarcity, and fit. State `Choose: <event>` with a concise reason.

## Output

Start with a compact ranked table containing `Score`, `Event`, `Date/Time`, `Price`, `Status`, and `Conflict`. Then give a concise detail block for each event with all required fields and clickable primary/secondary links.

For paid events, `Worth Paying` must be `Yes`, `Maybe`, or `No`, followed by a reason and comparison with free alternatives. For verified-free events, use `Not applicable — verified free`. For unverified prices, use `Cannot judge — price unverified`, optionally followed by a threshold such as `Yes if ≤ S$20`.

State the date range searched, source families checked, important coverage gaps, and the time of verification. Never claim exhaustive coverage.

## Feishu/Lark behavior

Treat Feishu/Lark as the default database and sync destination, but never make it a prerequisite for discovery or recommendations. If no connector, API credentials, webhook, or authorized browser session is available, return a paste-ready table or CSV-shaped data and concise setup guidance. Do not fabricate a successful sync.

When `scripts/feishu_sync.py` and a local `.env.local` are available, run `python scripts/feishu_sync.py check` before the first sync. Prepare events as a JSON array using the required field names, run `sync --input <file>` as a dry-run, then use `sync --input <file> --apply` only with explicit sync intent. Never print or package `.env.local`.

Keep past events out of the main decision view through a Feishu date filter. Use the bundled `cleanup` command only after explicit deletion opt-in; preview first, retain at least 30 days, back up eligible rows, and verify every deletion. See [references/feishu-lark-sync.md](references/feishu-lark-sync.md).
