import json, os, re, time, unicodedata
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.parse import urlencode

def request(url, data, headers={}):
    with urlopen(Request(url, data=data, headers=headers), timeout=45) as r:
        return json.load(r)

def norm(s):
    s = s.replace("™","").replace("®","")
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFKC",s).casefold()))

cid = os.environ["IGDB_CLIENT_ID"]
secret = os.environ["IGDB_CLIENT_SECRET"]
token = request("https://id.twitch.tv/oauth2/token", urlencode({"client_id":cid,"client_secret":secret,"grant_type":"client_credentials"}).encode())["access_token"]
headers = {"Client-ID":cid,"Authorization":"Bearer "+token,"Content-Type":"text/plain"}
with open("games_index.json",encoding="utf-8") as f:
    games=json.load(f)["games"]
path="igdb_metadata.json"
old={}
if os.path.exists(path):
    with open(path,encoding="utf-8") as f:
        old={g["id"]:g for g in json.load(f)["games"]}
out=[]
errors=0
for g in games:
    prev=old.get(g["id"])
    if prev and prev.get("status")=="matched":
        out.append(prev)
        continue
    name=g["name"].strip().replace("™","").replace("®","")
    entry={"id":g["id"],"name":g["name"],"status":"unmatched"}
    try:
        query="search "+json.dumps(name,ensure_ascii=False)+"; fields name,alternative_names.name,genres.name,themes.name,game_modes.name,platforms.name,first_release_date,involved_companies.company.name,involved_companies.developer,involved_companies.publisher,url; limit 50;"
        results=request("https://api.igdb.com/v4/games",query.encode(),headers)
        matches=[x for x in results if norm(x["name"])==norm(name) or any(norm(a["name"])==norm(name) for a in x.get("alternative_names",[]))]
        if len(matches)==1:
            entry.update(status="matched",source="IGDB",metadata=matches[0])
        elif len(matches)>1:
            entry.update(status="ambiguous",candidates=[{"id":x["id"],"name":x["name"]} for x in matches])
    except Exception as e:
        errors+=1
        entry["status"]="error"
        print(type(e).__name__,flush=True)
    out.append(entry)
    print(g["name"],entry["status"],flush=True)
    time.sleep(.35)
with open(path+".tmp","w",encoding="utf-8") as f:
    json.dump({"generated_at":datetime.now(timezone.utc).isoformat(),"source":"IGDB","errors":errors,"games":out},f,ensure_ascii=False,indent=1)
os.replace(path+".tmp",path)
if errors:
    raise SystemExit(2)
