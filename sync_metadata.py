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
review=[]
errors=0
for g in games:
    prev=old.get(g["id"])
    platforms={"PS4":"PlayStation 4","PS5":"PlayStation 5","PS3":"PlayStation 3","PS_VITA":"PlayStation Vita","PSPC":"PC (Microsoft Windows)"}
    wanted={platforms[p.strip()] for p in (g.get("platform") or "").split(",") if p.strip() in platforms}
    def compatible(x):
        return bool(wanted.intersection(p["name"] for p in x.get("platforms",[])))
    needs_review=not os.path.exists("edition_candidates.json") and any(t in g["name"].casefold() for t in ("borderlands","diablo iii","mass effect","ys: memories","heavy rain"))
    if not needs_review and (g["id"]!="NPWR05974_00" or (prev or {}).get("metadata",{}).get("id")==47452) and prev and prev.get("status")=="matched" and compatible(prev.get("metadata",{})) and "release_dates" in prev["metadata"] and (g["id"]!="NPWR22028_00" or prev["metadata"]["id"]==144024):
        out.append(prev)
        continue
    aliases = {"Vampire Crawlers":"Vampire Crawlers: The Turbo Wildcard from Vampire Survivors", "Vampire Survivors Additional":"Vampire Survivors", "Tom Clancy’s The Division®2":"Tom Clancy's The Division 2", "Wolverine Trophies":"X-Men Origins: Wolverine Uncaged Edition", "Legendary Edition: Mass Effect 3":"Mass Effect Legendary Edition", "Legendary Edition: Mass Effect 2":"Mass Effect Legendary Edition", "Legendary Edition: Mass Effect":"Mass Effect Legendary Edition"}
    name=aliases.get(g["name"],g["name"]).strip().replace("™","").replace("®","")
    edition_aliases={("Nioh","PS5"):"Nioh Remastered: Complete Edition",("Nioh 2","PS5"):"Nioh 2 Remastered: The Complete Edition",("RESIDENT EVIL 5","PS4"):"Resident Evil 5 Remastered"}
    name=edition_aliases.get((g["name"],g["platform"]),name)
    overrides={"NPWR05974_00":47452,"NPWR22028_00":144024,"NPWR04784_00":15457,"NPWR42963_00":186725,"NPWR44200_00":186725,"NPWR44496_00":186725,"NPWR45406_00":250630,"NPWR19955_00":31551,"NPWR12518_00":19560,"NPWR13363_00":18822,"NPWR20277_00":134606}
    override=overrides.get(g["id"])
    if not override and prev and prev.get("status")=="matched" and compatible(prev.get("metadata",{})):
        override=prev["metadata"]["id"]
    entry={"id":g["id"],"name":g["name"],"status":"unmatched"}
    try:
        query="search "+json.dumps(name,ensure_ascii=False)+"; fields name,alternative_names.name,genres.name,themes.name,game_modes.name,platforms.name,first_release_date,involved_companies.company.name,involved_companies.developer,involved_companies.publisher,url,release_dates.date,release_dates.platform.name,game_type,version_parent,ports,remasters,bundles; limit 50;"
        if override:
            query=query[query.index("fields "):].replace("limit 50;",f"where id = {override}; limit 1;")
        results=request("https://api.igdb.com/v4/games",query.encode(),headers)
        matches=[x for x in results if norm(x["name"])==norm(name) or any(norm(a["name"])==norm(name) for a in x.get("alternative_names",[]))]
        if override:
            matches=[x for x in results if x["id"]==override]
        if len(matches)>1:
            platforms={"PS4":"PlayStation 4","PS5":"PlayStation 5","PS3":"PlayStation 3","PS_VITA":"PlayStation Vita"}
            wanted={platforms[p.strip()] for p in (g.get("platform") or "").split(",") if p.strip() in platforms}
            matches=[x for x in matches if compatible(x)]
        if len(matches)>1:
            exact=[x for x in matches if norm(x["name"])==norm(name)]
            if exact:
                matches=exact
        matches=[x for x in matches if compatible(x)]
        if len(matches)==1:
            entry.update(status="matched",source="IGDB",metadata=matches[0])
        elif len(matches)>1:
            entry.update(status="ambiguous",candidates=[{"id":x["id"],"name":x["name"]} for x in matches])
    except Exception as e:
        errors+=1
        entry["status"]="error"
        print(type(e).__name__,flush=True)
    if entry["status"]=="matched" and any(t in g["name"].casefold() for t in ("borderlands","diablo iii","mass effect","ys: memories","heavy rain")):
        try:
            q="search "+json.dumps(name,ensure_ascii=False)+"; fields name,platforms.name,game_type,version_parent,release_dates.date,release_dates.platform.name,url; limit 50;"
            candidates=request("https://api.igdb.com/v4/games",q.encode(),headers)
            review.append({"id":g["id"],"name":g["name"],"platform":g["platform"],"current":entry["metadata"]["id"],"candidates":[x for x in candidates if compatible(x)]})
            time.sleep(.35)
        except Exception as e:
            errors+=1
            print("Review query failed",type(e).__name__,flush=True)
    out.append(entry)
    print(g["name"],entry["status"],flush=True)
    time.sleep(.35)
# Preserve separate trophy identities and platform-specific game records.
components={"NPWR21468_00":"Mass Effect 3","NPWR21467_00":"Mass Effect 2","NPWR20850_00":"Mass Effect","NPWR21469_00":"Collection-wide trophies"}
for entry in out:
    if entry["id"] in components:
        entry["metadata_scope"]="collection"
        entry["collection_component"]=components[entry["id"]]
    if entry["name"]=="Dragon's Crown" and not entry.get("platform_igdb_ids"):
        q='search "Dragon\'s Crown Pro"; fields name,platforms.name,release_dates.date,release_dates.platform.name,url; limit 20;'
        candidates=request("https://api.igdb.com/v4/games",q.encode(),headers)
        exact=[x for x in candidates if norm(x["name"])==norm("Dragon's Crown Pro") and any(p["name"]=="PlayStation 4" for p in x.get("platforms",[]))]
        if len(exact)==1:
            entry["metadata_scope"]="shared_platform_trophy_list"
            entry["platform_igdb_ids"]={"PS3":entry["metadata"]["id"],"PS_VITA":entry["metadata"]["id"],"PS4":exact[0]["id"]}
            entry["platform_metadata"]={"PS4":exact[0]}
        else:
            errors+=1
    if entry["id"]=="NPWR04784_00":
        entry["metadata_scope"]="shared_platform_trophy_list"
        entry["platform_igdb_ids"]={"PS_VITA":15457,"PS4":117495}
with open(path+".tmp","w",encoding="utf-8") as f:
    json.dump({"generated_at":datetime.now(timezone.utc).isoformat(),"source":"IGDB","errors":errors,"games":out},f,ensure_ascii=False,indent=1)
os.replace(path+".tmp",path)
if review:
    with open("edition_candidates.json","w",encoding="utf-8") as f:
        json.dump(review,f,ensure_ascii=False,indent=1)
# Validate every trophy identity and platform on every run.
platform_names={"PS4":"PlayStation 4","PS5":"PlayStation 5","PS3":"PlayStation 3","PS_VITA":"PlayStation Vita","PSPC":"PC (Microsoft Windows)"}
by_id={e["id"]:e for e in out}
audit=[]
for g in games:
    e=by_id.get(g["id"],{})
    m=e.get("metadata",{})
    missing=[p.strip() for p in g["platform"].split(",") if platform_names.get(p.strip()) not in {x["name"] for x in m.get("platforms",[])} and p.strip() not in e.get("platform_igdb_ids",{})]
    ok=e.get("status")=="matched" and not missing
    audit.append({"id":g["id"],"name":g["name"],"platform":g["platform"],"igdb_id":m.get("id"),"igdb_name":m.get("name"),"platform_coverage":ok,"missing_platforms":missing,"title_match":norm(g["name"])==norm(m.get("name","")),"metadata_scope":e.get("metadata_scope","game"),"review_status":"technically_screened_not_independently_verified" if ok else "review_required"})
with open("metadata_audit.json","w",encoding="utf-8") as f:
    json.dump({"count":len(audit),"full_platform_coverage":sum(x["platform_coverage"] for x in audit),"games":audit},f,ensure_ascii=False,indent=2)
if errors or len(by_id)!=len(games) or not all(x["platform_coverage"] for x in audit):
    raise SystemExit(2)
