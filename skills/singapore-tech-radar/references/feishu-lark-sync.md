# Optional Feishu/Lark sync

Sync only when the environment exposes an authorized Feishu/Lark connector, official API access, an approved webhook, or an authenticated browser workflow. Discovery, verification, scoring, and output must succeed without any of them.

## Table schema

Create or map these columns in order:

| Field | Suggested type |
|---|---|
| Event | Single-line text / primary field |
| Organizer | Single-line text |
| Date/Time | Date-time or text range |
| Location | Single-line text |
| Price | Single-line text |
| Student Price/Discount | Single-line text |
| Registration Deadline | Date-time or text |
| Registration Link | URL |
| Primary Source | URL |
| Secondary Source | URL or text |
| Source Type | Multi-select or text |
| Score | Number |
| Why Recommended | Long text |
| Worth Paying | Single select or text |
| Status | Single select: Want to go / Maybe / Skip |
| Conflict | Long text |
| Notes | Long text |

Keep the full price-verification state in `Price` and any restrictions in `Notes`.

## Sync sequence

1. Ask for or discover the target Base/Bitable and table only when a sync is requested.
2. Inspect existing field names and types; preserve compatible user fields.
3. Use a stable deduplication key derived from normalized event name + organizer + start date/time. Do not add this as a visible field unless useful.
4. Upsert rather than append blindly. Merge newly verified facts and provenance; do not overwrite user-authored `Status` or `Notes` without permission.
5. Write source URLs as clickable links and preserve both primary and secondary sources.
6. Report created, updated, skipped, and failed row counts. Surface per-row errors without blocking the remaining rows.

## Bundled API script

Use `scripts/feishu_sync.py` when local official API credentials are configured. It reads `.env.local` from the skill root by default and requires `FEISHU_APP_ID`, `FEISHU_APP_SECRET`, `FEISHU_BASE_TOKEN`, and `FEISHU_TABLE_ID`.

1. Run `python scripts/feishu_sync.py check` to authenticate and verify all 17 fields without writing.
2. Save shortlisted events as a JSON array keyed by the exact table field names.
3. Run `python scripts/feishu_sync.py sync --input <events.json>` for a dry-run.
4. Review the proposed create/update counts.
5. Run the same command with `--apply` only when the user explicitly requests sync.

The script preserves existing `Status` and `Notes` during updates unless `--overwrite-status` or `--overwrite-notes` is explicitly supplied.

## Past-event lifecycle

Keep the main decision view filtered to `Date/Time` on or after today so past events are hidden, not immediately destroyed. Keep a separate `Past Events` view filtered to dates before today when the Feishu UI or connector supports view filters.

Preview records whose event date is more than 30 days old:

```bash
python scripts/feishu_sync.py cleanup --older-than-days 30
```

Delete only the previewed records after explicit opt-in:

```bash
python scripts/feishu_sync.py cleanup --older-than-days 30 --apply --confirm-delete-past-events
```

Cleanup requires `Date/Time` to be a real Feishu DateTime field, refuses retention periods shorter than 30 days, writes a JSON backup before deleting, deletes in batches of at most 500, and reads the table back to verify deletion. Records with missing or invalid dates are skipped. Report the cutoff, eligible count, deleted count, skipped records, and backup path.

## Integration choices

- Prefer a native authorized connector when present.
- Otherwise use the official Feishu/Lark Open Platform APIs with credentials supplied through the environment's secret mechanism. Never place secrets in the skill or output.
- Use a webhook only if its allowed payload and destination are known; webhooks may not support record upserts or schema inspection.
- Use browser automation only with an authenticated session and explicit sync intent; confirm visible results.
- If none is available, output a UTF-8 CSV-compatible table with the exact schema above and explain that it is ready to import. This is a successful radar run with sync deferred, not a task failure.
