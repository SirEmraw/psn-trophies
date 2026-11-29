import json
from pathlib import Path
from datetime import datetime, timezone

def load(name):
    return json.loads(Path(name).read_text(encoding="utf-8"))

games=load("games_index.json")["games"]
external={x["id"]:x for x in load("external_npwr_audit.json")["games"]}
evidence=load("edition_evidence.json")["entries"]
previous={x["id"]:x for x in load("edition_validation.json")["games"]} if Path("edition_validation.json").exists() else {}
confirmed={x['id']:x for x in load('confirmed_editions.json')['games']}
metadata={x['id']:x for x in load('igdb_metadata.json')['games']}
rows=[]
for g in games:
    cached=previous.get(g["id"],{})
    if g["progress"]==100 and cached.get("edition_confirmed") and confirmed.get(g["id"],{}).get("igdb_id")==metadata.get(g["id"],{}).get("metadata",{}).get("id") and cached.get("name")==g["name"] and cached.get("platform")==g["platform"]:
        rows.append(cached)
        continue
    confirmation=confirmed.get(g["id"],{})
    verified=confirmation.get("status")=="confirmed" and confirmation.get("platform")==g["platform"] and confirmation.get("name")==g["name"] and confirmation.get("igdb_id")==metadata.get(g["id"],{}).get("metadata",{}).get("id")
    e=external.get(g["id"],{})
    matches=[x for x in evidence if x["id"]==g["id"]]
    counts=[x for x in matches if x.get("counts")]
    consistent=[x for x in counts if x["counts"]==g["defined"] and x.get("platform")==g["platform"]]
    rows.append({"id":g["id"],"name":g["name"],"platform":g["platform"],
        "external_identity_match":e.get("status")=="id_and_title_match" and e.get("name")==g["name"],
        "stored_grade_evidence_consistent":bool(consistent),
        "stored_grade_evidence_conflict":len(consistent)!=len(counts),
        "edition_independently_verified":False,
        "edition_confirmed":verified,
        "confirmation_basis":confirmation.get("confirmation") if verified else None,
        "sources_rechecked_live":False})
report={"generated_at":datetime.now(timezone.utc).isoformat(),"count":len(rows),
        "identity_matches":sum(x["external_identity_match"] for x in rows),
        "consistent_grade_records":sum(x["stored_grade_evidence_consistent"] for x in rows),
        "conflicts":sum(x["stored_grade_evidence_conflict"] for x in rows),"games":rows}
Path("edition_validation.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
print({k:v for k,v in report.items() if k!="games"})
if report["conflicts"]:
    raise SystemExit("Stored edition evidence conflicts with current PSN data")
