#!/usr/bin/env python3
"""Validate and upsert Singapore Tech Radar events into Feishu Bitable."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo


API_ROOT = "https://open.feishu.cn/open-apis"
EXPECTED_FIELDS = [
    "Event",
    "Organizer",
    "Date/Time",
    "Location",
    "Price",
    "Student Price/Discount",
    "Registration Deadline",
    "Registration Link",
    "Primary Source",
    "Secondary Source",
    "Source Type",
    "Score",
    "Why Recommended",
    "Worth Paying",
    "Status",
    "Conflict",
    "Notes",
]
SINGAPORE = ZoneInfo("Asia/Singapore")


class FeishuError(RuntimeError):
    pass


def load_env(path: Path) -> None:
    if not path.exists():
        raise FeishuError(f"Configuration file not found: {path}")
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def require_config() -> dict[str, str]:
    keys = ("FEISHU_APP_ID", "FEISHU_APP_SECRET", "FEISHU_BASE_TOKEN", "FEISHU_TABLE_ID")
    missing = [key for key in keys if not os.environ.get(key)]
    if missing:
        raise FeishuError("Missing configuration: " + ", ".join(missing))
    return {key: os.environ[key] for key in keys}


def request_json(
    method: str,
    path: str,
    *,
    token: str | None = None,
    payload: dict[str, Any] | None = None,
    query: dict[str, Any] | None = None,
) -> dict[str, Any]:
    url = API_ROOT + path
    if query:
        url += "?" + urllib.parse.urlencode(query)
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {"Content-Type": "application/json; charset=utf-8"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    request = urllib.request.Request(url, data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            result = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise FeishuError(f"Feishu HTTP {exc.code}: {detail[:500]}") from exc
    except urllib.error.URLError as exc:
        raise FeishuError(f"Cannot reach Feishu API: {exc.reason}") from exc
    if result.get("code", 0) != 0:
        raise FeishuError(f"Feishu API error {result.get('code')}: {result.get('msg', 'unknown error')}")
    return result


def tenant_token(config: dict[str, str]) -> str:
    result = request_json(
        "POST",
        "/auth/v3/tenant_access_token/internal",
        payload={"app_id": config["FEISHU_APP_ID"], "app_secret": config["FEISHU_APP_SECRET"]},
    )
    token = result.get("tenant_access_token")
    if not token:
        raise FeishuError("Feishu returned no tenant_access_token")
    return str(token)


def paged_items(token: str, path: str, page_size: int) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    page_token: str | None = None
    while True:
        query: dict[str, Any] = {"page_size": page_size}
        if page_token:
            query["page_token"] = page_token
        data = request_json("GET", path, token=token, query=query).get("data", {})
        items.extend(data.get("items", []))
        if not data.get("has_more"):
            return items
        page_token = data.get("page_token")
        if not page_token:
            raise FeishuError("Feishu pagination response omitted page_token")


def list_fields(token: str, config: dict[str, str]) -> list[dict[str, Any]]:
    path = f"/bitable/v1/apps/{config['FEISHU_BASE_TOKEN']}/tables/{config['FEISHU_TABLE_ID']}/fields"
    return paged_items(token, path, 100)


def list_records(token: str, config: dict[str, str]) -> list[dict[str, Any]]:
    path = f"/bitable/v1/apps/{config['FEISHU_BASE_TOKEN']}/tables/{config['FEISHU_TABLE_ID']}/records"
    return paged_items(token, path, 500)


def delete_record_ids(token: str, config: dict[str, str], record_ids: list[str]) -> int:
    path = (
        f"/bitable/v1/apps/{config['FEISHU_BASE_TOKEN']}"
        f"/tables/{config['FEISHU_TABLE_ID']}/records/batch_delete"
    )
    for start in range(0, len(record_ids), 500):
        request_json(
            "POST",
            path,
            token=token,
            payload={"records": record_ids[start : start + 500]},
        )
    return len(record_ids)


def text_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, dict):
        return str(value.get("text") or value.get("name") or value.get("link") or "")
    if isinstance(value, list):
        return "".join(text_value(item) for item in value)
    return str(value)


def normalize_text(value: Any) -> str:
    return re.sub(r"\s+", " ", text_value(value).strip().casefold())


def timestamp_ms(value: Any) -> int:
    if isinstance(value, bool):
        raise FeishuError("Boolean is not a valid date/time")
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip()
    if text.isdigit():
        return int(text)
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError as exc:
        raise FeishuError(f"Use ISO 8601 for date/time values, got: {text}") from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=SINGAPORE)
    return int(parsed.timestamp() * 1000)


def format_value(field: dict[str, Any], value: Any) -> Any:
    field_type = int(field.get("type", 1))
    name = field.get("field_name", "field")
    if value is None or value == "":
        return None
    if field_type == 1:
        return str(value)
    if field_type == 2:
        try:
            return float(value)
        except (TypeError, ValueError) as exc:
            raise FeishuError(f"{name} must be numeric") from exc
    if field_type in (3, 13):
        return str(value)
    if field_type == 4:
        return value if isinstance(value, list) else [str(value)]
    if field_type == 5:
        return timestamp_ms(value)
    if field_type == 7:
        return bool(value)
    if field_type == 15:
        if isinstance(value, dict) and value.get("link"):
            return {"link": str(value["link"]), "text": str(value.get("text") or value["link"])}
        url = str(value).strip()
        if not re.match(r"^https?://", url, flags=re.IGNORECASE):
            raise FeishuError(f"{name} must be an http(s) URL, got: {url}")
        return {"link": url, "text": url}
    return value


def prepare_event(event: dict[str, Any], field_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    unknown = sorted(set(event) - set(field_map))
    if unknown:
        raise FeishuError("Unknown field(s): " + ", ".join(unknown))
    if not event.get("Event") or not event.get("Organizer") or not event.get("Date/Time"):
        raise FeishuError("Every event requires Event, Organizer, and Date/Time")
    prepared: dict[str, Any] = {}
    for name, value in event.items():
        converted = format_value(field_map[name], value)
        if converted is not None:
            prepared[name] = converted
    return prepared


def event_key(fields: dict[str, Any]) -> tuple[str, str, str]:
    date_value = fields.get("Date/Time", "")
    try:
        date_key = str(timestamp_ms(date_value))
    except FeishuError:
        date_key = normalize_text(date_value)
    return (normalize_text(fields.get("Event")), normalize_text(fields.get("Organizer")), date_key)


def sync_events(
    token: str,
    config: dict[str, str],
    events: list[dict[str, Any]],
    field_map: dict[str, dict[str, Any]],
    *,
    apply: bool,
    overwrite_status: bool,
    overwrite_notes: bool,
) -> dict[str, Any]:
    existing = list_records(token, config)
    by_key = {event_key(record.get("fields", {})): record for record in existing}
    actions: list[dict[str, str]] = []
    base_path = f"/bitable/v1/apps/{config['FEISHU_BASE_TOKEN']}/tables/{config['FEISHU_TABLE_ID']}/records"
    for raw_event in events:
        fields = prepare_event(raw_event, field_map)
        key = event_key(fields)
        found = by_key.get(key)
        event_name = text_value(fields.get("Event"))
        if found:
            if not overwrite_status:
                fields.pop("Status", None)
            if not overwrite_notes:
                fields.pop("Notes", None)
            action = "update"
            if apply:
                request_json("PUT", f"{base_path}/{found['record_id']}", token=token, payload={"fields": fields})
        else:
            action = "create"
            if apply:
                result = request_json("POST", base_path, token=token, payload={"fields": fields})
                created = result.get("data", {}).get("record", {})
                if created:
                    by_key[key] = created
        actions.append({"event": event_name, "action": action})
    return {
        "mode": "apply" if apply else "dry-run",
        "created": sum(item["action"] == "create" for item in actions),
        "updated": sum(item["action"] == "update" for item in actions),
        "actions": actions,
    }


def read_events(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(data, dict):
        data = data.get("events")
    if not isinstance(data, list) or not all(isinstance(item, dict) for item in data):
        raise FeishuError("Input must be a JSON array of event objects, or an object with an events array")
    return data


def cleanup_past_events(
    token: str,
    config: dict[str, str],
    *,
    older_than_days: int,
    apply: bool,
    confirm_delete: bool,
    backup_dir: Path,
    now: datetime | None = None,
) -> dict[str, Any]:
    if older_than_days < 30:
        raise FeishuError("Cleanup retention must be at least 30 days")
    if apply and not confirm_delete:
        raise FeishuError("Use --confirm-delete-past-events with --apply")

    checked_at = now or datetime.now(tz=SINGAPORE)
    if checked_at.tzinfo is None:
        checked_at = checked_at.replace(tzinfo=SINGAPORE)
    cutoff = checked_at.astimezone(SINGAPORE) - timedelta(days=older_than_days)
    cutoff_ms = int(cutoff.timestamp() * 1000)
    records = list_records(token, config)
    eligible: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []

    for record in records:
        fields = record.get("fields", {})
        event_name = text_value(fields.get("Event")) or "Unnamed event"
        raw_date = fields.get("Date/Time")
        try:
            event_ms = timestamp_ms(raw_date)
        except FeishuError:
            skipped.append({"event": event_name, "reason": "missing or invalid Date/Time"})
            continue
        if event_ms < cutoff_ms:
            eligible.append({
                "record_id": str(record.get("record_id", "")),
                "event": event_name,
                "event_timestamp_ms": event_ms,
                "record": record,
            })

    record_ids = [item["record_id"] for item in eligible if item["record_id"]]
    backup_path: Path | None = None
    deleted = 0
    if apply and record_ids:
        backup_dir.mkdir(parents=True, exist_ok=True)
        timestamp = checked_at.astimezone(SINGAPORE).strftime("%Y%m%d-%H%M%S")
        backup_path = backup_dir / f"feishu-past-events-{timestamp}.json"
        backup_path.write_text(
            json.dumps({
                "created_at": checked_at.isoformat(),
                "cutoff": cutoff.isoformat(),
                "older_than_days": older_than_days,
                "records": [item["record"] for item in eligible],
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        deleted = delete_record_ids(token, config, record_ids)
        remaining_ids = {str(record.get("record_id", "")) for record in list_records(token, config)}
        not_deleted = sorted(set(record_ids) & remaining_ids)
        if not_deleted:
            raise FeishuError("Deletion verification failed for record IDs: " + ", ".join(not_deleted))

    return {
        "mode": "apply" if apply else "dry-run",
        "checked_at": checked_at.astimezone(SINGAPORE).isoformat(),
        "cutoff": cutoff.isoformat(),
        "older_than_days": older_than_days,
        "eligible_count": len(record_ids),
        "deleted_count": deleted,
        "backup": str(backup_path) if backup_path else None,
        "eligible": [
            {
                "record_id": item["record_id"],
                "event": item["event"],
                "event_timestamp_ms": item["event_timestamp_ms"],
            }
            for item in eligible
        ],
        "skipped": skipped,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", type=Path, default=Path(__file__).resolve().parents[1] / ".env.local")
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("check", help="Authenticate and verify the table schema without writing")
    sync = subparsers.add_parser("sync", help="Dry-run or apply event upserts")
    sync.add_argument("--input", type=Path, required=True)
    sync.add_argument("--apply", action="store_true", help="Write changes; omitted means dry-run")
    sync.add_argument("--overwrite-status", action="store_true")
    sync.add_argument("--overwrite-notes", action="store_true")
    cleanup = subparsers.add_parser(
        "cleanup",
        help="Preview or delete events whose Date/Time is older than the retention period",
    )
    cleanup.add_argument("--older-than-days", type=int, default=30)
    cleanup.add_argument("--apply", action="store_true", help="Delete eligible records; omitted means dry-run")
    cleanup.add_argument(
        "--confirm-delete-past-events",
        action="store_true",
        help="Required safety acknowledgement when --apply is used",
    )
    cleanup.add_argument(
        "--backup-dir",
        type=Path,
        default=Path.cwd() / ".singapore-tech-radar-backups",
    )
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        load_env(args.env)
        config = require_config()
        token = tenant_token(config)
        fields = list_fields(token, config)
        field_map = {str(field.get("field_name")): field for field in fields}
        missing = [name for name in EXPECTED_FIELDS if name not in field_map]
        if args.command == "check":
            print(json.dumps({
                "authenticated": True,
                "table_access": True,
                "field_count": len(fields),
                "expected_fields_present": not missing,
                "missing_fields": missing,
            }, ensure_ascii=False, indent=2))
            return 0 if not missing else 2
        if args.command == "cleanup":
            if "Date/Time" in missing:
                raise FeishuError("Cleanup requires the Date/Time field")
            if int(field_map["Date/Time"].get("type", 0)) != 5:
                raise FeishuError("Cleanup requires Date/Time to be a Feishu DateTime field")
            result = cleanup_past_events(
                token,
                config,
                older_than_days=args.older_than_days,
                apply=args.apply,
                confirm_delete=args.confirm_delete_past_events,
                backup_dir=args.backup_dir,
            )
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        events = read_events(args.input)
        result = sync_events(
            token,
            config,
            events,
            field_map,
            apply=args.apply,
            overwrite_status=args.overwrite_status,
            overwrite_notes=args.overwrite_notes,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (FeishuError, OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
