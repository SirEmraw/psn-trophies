"""Maintain guide research queue from authoritative PSN index."""
import json
from pathlib import Path
from datetime import datetime, timezone, timedelta

def reconcile(index, guide, now):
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
            if any(e.get(k) != g[k] for k in ("defined", "platform", "name")):
                e.update(status="pending_research", review_reason="PSN list changed")
            elif e.get("status") in ("no_guide_found", "source_unavailable") and e.get("checked_at"):
                try:
                    checked = datetime.fromisoformat(e["checked_at"].replace("Z", "+00:00"))
                    days = 90 if e["status"] == "no_guide_found" else 7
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
    result = reconcile(index, guide, datetime.now(timezone.utc))
    if result != guide:
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
        tmp.replace(path)
    print("Active guide entries:", sum(g["active"] for g in result["games"]))

if __name__ == "__main__":
    main()
