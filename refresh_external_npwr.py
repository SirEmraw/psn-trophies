import json
import re
import unicodedata
from pathlib import Path
from urllib.request import urlopen, Request
from datetime import datetime, timezone

games=json.loads(Path("games_index.json").read_text(encoding="utf-8"))["games"]
path=Path("external_npwr_audit.json")
old=json.loads(path.read_text(encoding="utf-8"))
previous={x["id"]:x for x in old["games"]}
def reusable(g):
    e=previous.get(g["id"],{})
    return g["progress"]==100 and e.get("status")=="id_and_title_match" and e.get("name")==g["name"]
if all(reusable(g) for g in games):
    print("All completed identity matches cached; no external request")
    raise SystemExit(0)
url="https://raw.githubusercontent.com/Lacro59/playnite-successstory-plugin/master/source/Models/PSN/PSN_NPWR_LIST.cs"
with urlopen(Request(url,headers={"User-Agent":"PSN-identity-validator"}),timeout=45) as response:
    source=response.read(2000000).decode("utf-8-sig")
records={}
for key,name in re.findall(r'NPWR\s*=\s*"(NPWR\d+_00)",\s*Name\s*=\s*"([^"]+)"',source):
    records.setdefault(key,set()).add(name)
if len(records)<5000:
    raise RuntimeError("External catalogue unexpectedly small; previous evidence preserved")
def norm(s):
    return "".join(c for c in unicodedata.normalize("NFKC",s).casefold() if c.isalnum())
games=json.loads(Path("games_index.json").read_text(encoding="utf-8"))["games"]
rows=[]
for g in games:
    if reusable(g):
        rows.append(previous[g["id"]])
        continue
    names=sorted(records.get(g["id"],set()))
    status="not_found" if not names else "id_and_title_match" if len(names)==1 and norm(names[0])==norm(g["name"]) else "title_review_required"
    rows.append({"id":g["id"],"name":g["name"],"external_name":names[0] if len(names)==1 else None,"status":status})
path=Path("external_npwr_audit.json")
old=json.loads(path.read_text(encoding="utf-8"))
old.update(source=url,source_records=len(records),source_checked_at=datetime.now(timezone.utc).isoformat(),games=rows,scope="NPWR and title only; no edition or platform confirmation")
old["cached_completed_identity_matches"]=sum(reusable(g) for g in games)
tmp=path.with_suffix(".tmp")
tmp.write_text(json.dumps(old,ensure_ascii=False,indent=2),encoding="utf-8")
tmp.replace(path)
print("External identity matches:",sum(x["status"]=="id_and_title_match" for x in rows))
