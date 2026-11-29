"""Maintain guide research queue from authoritative PSN index."""
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta

def retry_days(release, now):
    if not release:
        return 7
    age = (now - datetime.fromtimestamp(release, timezone.utc)).days
    return 3 if age < 30 else 7 if age < 90 else 14 if age < 365 else 30

def reconcile(index, guide, now, releases=None):
    releases = releases or {}
    old = {g["id"]: g for g in guide["games"]}
    rows = []
    for g in index["games"]:
        e = old.get(g["id"])
        if g["progress"] == 100:
            if e:
                rows.append(dict(e, active=False))
            continue
        if not e:
            e = dict(id=g["id"], name=g["name"], platform=g["platform"], defined=g["defined"], status="pending_research", sources=[])
        else:
            e = dict(e)
            if not e.get("active", True) or any(e.get(k) != g[k] for k in ("defined", "platform", "name")):
                e.update(status="pending_research", review_reason="PSN list changed or reopened")
            elif e.get("status") in ("no_guide_found", "source_unavailable", "partial_coverage"):
                try:
                    checked = datetime.fromisoformat(e.get("checked_at", "").replace("Z", "+00:00"))
                    if checked.tzinfo is None:
                        checked = checked.replace(tzinfo=timezone.utc)
                    days = retry_days(releases.get(g["id"]), now) if e["status"] != "source_unavailable" else 7
                    if now - checked >= timedelta(days=days):
                        e.update(status="pending_research", review_reason="Scheduled retry")
                except (ValueError, TypeError):
                    e.update(status="pending_research", review_reason="Invalid check date")
        e.update(active=True, name=g["name"], platform=g["platform"], defined=g["defined"])
        rows.append(e)
    return dict(guide, games=rows)

def main():
    index = json.loads(Path("games_index.json").read_text(encoding="utf-8"))
    path = Path("guide_index.json")
    guide = json.loads(path.read_text(encoding="utf-8"))
    metadata = json.loads(Path("igdb_metadata.json").read_text(encoding="utf-8"))
    releases = {}
    for entry in metadata["games"]:
        m = entry.get("metadata", {})
        dates = [d["date"] for d in m.get("release_dates", []) if isinstance(d.get("date"), int) and d.get("platform", {}).get("name") in ("PlayStation 4", "PlayStation 5", "PlayStation 3", "PlayStation Vita")]
        releases[entry["id"]] = max(dates, default=m.get("first_release_date"))
    result = reconcile(index, guide, datetime.now(timezone.utc), releases)
    if result != guide:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        tmp.replace(path)
    print("Active guide entries:", sum(g["active"] for g in result["games"]))

if __name__ == "__main__":
    main()
