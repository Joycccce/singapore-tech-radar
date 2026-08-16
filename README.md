# Singapore Tech Radar

A Codex skill that turns scattered Singapore event listings into a small, decision-ready shortlist of AI, technology, design, startup, and builder events.

It verifies prices and registration details, records source provenance, scores student value, detects schedule conflicts without hiding events, and can optionally sync results to Feishu/Lark Bitable.

## Why I built it

Event discovery is easy; deciding what is genuinely worth attending is harder. Listings are duplicated across platforms, prices may appear only during checkout, and a strong event may still overlap with class or work.

Singapore Tech Radar combines discovery, verification, ranking, and personal availability in one repeatable workflow.

```mermaid
flowchart LR
    A[Discover across sources] --> B[Verify official facts]
    B --> C[Deduplicate listings]
    C --> D[Score quality and value]
    D --> E[Overlay schedule conflicts]
    E --> F[Shortlist 5–10 events]
    F --> G[Optional Feishu/Lark sync]
```

## Highlights

- Searches official organizer calendars, government and university pages, Luma, Eventbrite, Meetup, and other relevant sources.
- Prefers official sources for dates, venues, prices, speakers, and registration status.
- Records a primary source, an optional corroborating source, and the source type for every event.
- Uses explicit price states: `FREE — VERIFIED`, `PAID — VERIFIED`, or `PRICE UNVERIFIED`.
- Prioritizes free and student-affordable events while retaining exceptional paid options.
- Scores event quality and answers whether a paid event is worth the money.
- Flags class, work, calendar, and event-to-event conflicts without removing conflicting events.
- Deduplicates cross-posted listings.
- Supports optional, non-blocking Feishu/Lark Bitable synchronization.
- Keeps the main Feishu view focused on upcoming events and supports guarded cleanup of events older than 30 days.

## Output schema

Each retained event contains 17 decision fields:

`Event`, `Organizer`, `Date/Time`, `Location`, `Price`, `Student Price/Discount`, `Registration Deadline`, `Registration Link`, `Primary Source`, `Secondary Source`, `Source Type`, `Score`, `Why Recommended`, `Worth Paying`, `Status`, `Conflict`, and `Notes`.

## Repository layout

```text
.
├── README.md
├── LICENSE
├── .gitignore
└── skills/
    └── singapore-tech-radar/
        ├── SKILL.md
        ├── agents/openai.yaml
        ├── references/
        ├── scripts/feishu_sync.py
        └── .env.example
```

The reusable skill is intentionally self-contained under `skills/singapore-tech-radar`. Repository documentation stays outside the skill package.

## Install

Copy `skills/singapore-tech-radar` into your Codex personal skills directory:

```text
~/.codex/skills/singapore-tech-radar
```

Restart or begin a new Codex task so the skill is discovered.

## Use

Example prompt:

```text
Use $singapore-tech-radar to find the best AI, technology, design, and startup
events in Singapore for the next 14 days. Prioritize free and student-affordable
events, verify every price and source, and show schedule conflicts without
removing conflicting events.
```

The default result is a ranked shortlist of 5–10 strong options rather than a long directory of weak listings.

## Add a private schedule

Copy:

```text
skills/singapore-tech-radar/references/personal-schedule.example.md
```

to:

```text
skills/singapore-tech-radar/references/personal-schedule.md
```

Then replace the examples with your own recurring commitments. The personalized file is ignored by Git and should not be committed.

Schedule conflicts are annotations only. A conflicting event remains in the shortlist so the user can decide which commitment matters more.

## Optional Feishu/Lark sync

Event discovery and ranking work without Feishu/Lark access. To enable the bundled official-API sync:

1. Copy `.env.example` to `.env.local` inside the skill directory.
2. Add `FEISHU_APP_ID`, `FEISHU_APP_SECRET`, `FEISHU_BASE_TOKEN`, and `FEISHU_TABLE_ID`.
3. Give the Feishu app the required Bitable permissions and table access.
4. Run a read-only connection check:

```bash
python skills/singapore-tech-radar/scripts/feishu_sync.py check
```

5. Prepare event records as JSON and preview the upsert:

```bash
python skills/singapore-tech-radar/scripts/feishu_sync.py sync --input events.json
```

6. Apply only after reviewing the preview:

```bash
python skills/singapore-tech-radar/scripts/feishu_sync.py sync --input events.json --apply
```

The sync operation preserves existing `Status` and `Notes` values during updates unless explicit overwrite options are supplied. It never deletes records; deletion is isolated in the separate opt-in cleanup command below.

### Optional past-event cleanup

Preview events whose verified `Date/Time` is more than 30 days old:

```bash
python skills/singapore-tech-radar/scripts/feishu_sync.py cleanup --older-than-days 30
```

After reviewing the preview and explicitly opting into deletion:

```bash
python skills/singapore-tech-radar/scripts/feishu_sync.py cleanup --older-than-days 30 --apply --confirm-delete-past-events
```

The cleanup command refuses retention periods shorter than 30 days, backs up eligible records before deletion, and verifies that deleted record IDs are gone. Configure the normal Feishu view to show dates after yesterday so past events stay hidden while the most recent 30 days remain recoverable from an all-records view.

## Privacy and security

- Never commit `.env.local`, API secrets, personal schedules, event exports, or Feishu backups.
- Use `.env.example` only as a key-name template; it contains no credentials.
- Review screenshots for account names, Base URLs, tokens, class schedules, and personal notes before publishing.
- Verify any fork or contribution before running its synchronization script against a real table.

## License

[MIT](LICENSE)
