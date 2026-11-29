"""Haalt je PSN trophy-data op en schrijft die naar trophies.json.

Het token komt uit de omgevingsvariabele PSN_NPSSO (GitHub Secret).
Niets in dit bestand bevat geheime gegevens.
"""
import json
import os
import sys
import time
from datetime import datetime, timezone
from enum import Enum

from psnawp_api import PSNAWP

OUT = "trophies.json"
PAUSE = 0.6  # seconden tussen API-calls, om Sony niet te overbelasten


def clean(v):
    """Maak waarden geschikt voor JSON."""
    if v is None or isinstance(v, (str, int, float, bool)):
        return v
    if isinstance(v, datetime):
        return v.isoformat()
    if isinstance(v, Enum):
        return v.name
    return str(v)


def trophy_set(ts):
    if ts is None:
        return None
    return {k: getattr(ts, k, 0) for k in ("bronze", "silver", "gold", "platinum")}


def platform_name(title):
    plat = getattr(title, "title_platform", None)
    if not plat:
        return None
    return ", ".join(sorted(clean(p) for p in plat))


def load_previous():
    if not os.path.exists(OUT):
        return {}
    try:
        with open(OUT, encoding="utf-8") as f:
            data = json.load(f)
        return {g["id"]: g for g in data.get("games", [])}
    except Exception:
        return {}


def fetch_trophies(client, title):
    """Haal alle trophies (incl. DLC-groepen) van één game op."""
    platform = next(iter(title.title_platform))
    last_err = None
    for group in ("all",):
        try:
            result = []
            for t in client.trophies(
                np_communication_id=title.np_communication_id,
                platform=platform,
                include_progress=True,
                trophy_group_id=group,
            ):
                result.append(
                    {
                        "id": getattr(t, "trophy_id", None),
                        "group_id": clean(getattr(t, "trophy_group_id", None)),
                        "name": clean(getattr(t, "trophy_name", None)),
                        "description": clean(getattr(t, "trophy_detail", None)),
                        "type": clean(getattr(t, "trophy_type", None)),
                        "rarity": clean(getattr(t, "trophy_rarity", None)),
                        "earn_rate": clean(getattr(t, "trophy_earn_rate", None)),
                        "hidden": clean(getattr(t, "trophy_hidden", None)),
                        "earned": bool(getattr(t, "earned", False)),
                        "earned_at": clean(getattr(t, "earned_date_time", None)),
                    }
                )
            expected = sum(trophy_set(title.defined_trophies).values())
            if len(result) != expected or len({t["id"] for t in result}) != expected:
                raise ValueError(f"Expected {expected} unique trophies, got {len(result)}")
            return result
        except Exception as e:  # probeer de volgende groep
            last_err = e
            time.sleep(PAUSE)
    raise last_err


def main():
    npsso = os.environ.get("PSN_NPSSO", "").strip()
    if not npsso:
        sys.exit("PSN_NPSSO ontbreekt. Controleer je GitHub Secret.")

    psn = PSNAWP(npsso)
    client = psn.me()
    previous = load_previous()

    profile = {}
    try:
        summary = client.trophy_summary()
        profile = {
            "online_id": clean(getattr(client, "online_id", None)),
            "trophy_level": clean(getattr(summary, "trophy_level", None)),
            "level_progress": clean(getattr(summary, "progress", None)),
            "total_earned": trophy_set(getattr(summary, "earned_trophies", None)),
        }
    except Exception as e:
        raise RuntimeError("Profielsamenvatting mislukt") from e

    games = []
    errors = 0
    for title in client.trophy_titles():
        game = {
            "id": title.np_communication_id,
            "name": clean(title.title_name),
            "platform": platform_name(title),
            "progress": clean(title.progress),
            "earned": trophy_set(title.earned_trophies),
            "defined": trophy_set(title.defined_trophies),
            "has_platinum": bool((title.defined_trophies.platinum or 0) > 0),
            "platinum_earned": bool((title.earned_trophies.platinum or 0) > 0),
            "last_updated": clean(getattr(title, "last_updated_datetime", None)),
            "trophies": None,
        }

        # Include every title, including 0% and 100%.
        needs_detail = True
        old = previous.get(game["id"])
        unchanged = (
            old
            and old.get("last_updated") == game["last_updated"]
            and old.get("progress") == game["progress"]
            and old.get("defined") == game["defined"]
            and old.get("detail_status") == "complete"
            and old.get("trophies")
        )
        if needs_detail:
            if unchanged:
                game["trophies"] = old["trophies"]
                game["detail_status"] = "complete"
            else:
                try:
                    game["trophies"] = fetch_trophies(client, title)
                    game["detail_status"] = "complete"
                except Exception as e:
                    errors += 1
                    game["detail_status"] = "stale" if old and old.get("trophies") else "missing"
                    print(f"Details mislukt voor {game['name']}: {e}")
                    if old and old.get("trophies"):
                        game["trophies"] = old["trophies"]
                time.sleep(PAUSE)
        games.append(game)

    if previous.keys() - {g["id"] for g in games}:
        raise RuntimeError("Previously known titles missing; preserving previous export")
    out = {
        "detail_errors": errors,
        "details_complete": sum(g.get("detail_status") == "complete" for g in games),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "profile": profile,
        "game_count": len(games),
        "platinum_count": sum(1 for g in games if g["platinum_earned"]),
        "games": games,
    }
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print(f"Klaar: {len(games)} games, {errors} fouten bij details.")
    if errors:
        sys.exit(2)


if __name__ == "__main__":
    main()
