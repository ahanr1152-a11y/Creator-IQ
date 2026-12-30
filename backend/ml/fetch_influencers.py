"""Fetch and aggregate the openly published Horan Instagram snapshot from Zenodo.

No raw identifiers or post-level rows are written to disk. The API license is
checked at download time and must be CC-BY-4.0.
"""
import csv, hashlib, io, json, urllib.request
from urllib.error import URLError
from collections import defaultdict
from pathlib import Path

RECORD="https://zenodo.org/api/records/5082114"
OUT=Path(__file__).resolve().parents[2]/"data"/"processed"/"creator_engagement_snapshot.csv"

def get(url):
    request=urllib.request.Request(url,headers={"User-Agent":"CreatorIQ-AI/1.0 (dataset attribution and research reproduction)"})
    with urllib.request.urlopen(request,timeout=60) as response: return response.read()

def main():
    try: record=json.loads(get(RECORD))
    except (URLError,TimeoutError) as exc: raise SystemExit(f"Could not reach Zenodo ({exc}). No dataset files were written; retry when network access is available.")
    license_id=(record.get("metadata",{}).get("license") or {}).get("id","").lower()
    if license_id not in {"cc-by-4.0","cc-by"}:
        raise SystemExit(f"Expected CC BY 4.0 reuse terms, Zenodo reports {license_id!r}; no file was written.")
    files={x["key"]:x["links"]["self"] for x in record.get("files",[]) if x.get("key") in {"sponsored_posts.csv","unsponsored_posts.csv"}}
    if set(files)!={"sponsored_posts.csv","unsponsored_posts.csv"}: raise SystemExit("Zenodo record did not contain the two documented CSV files.")
    grouped=defaultdict(lambda:{"followers":[],"likes":[],"comments":[],"sponsored":0,"unsponsored":0})
    for filename,url in files.items():
        label="sponsored" if filename.startswith("sponsored") else "unsponsored"
        stream=io.StringIO(get(url).decode("utf-8-sig"),newline="")
        reader=csv.DictReader(stream)
        required={"user_id","user_followers","likes","comments"}
        if not required.issubset(reader.fieldnames or []): raise SystemExit(f"Unexpected {filename} columns: {reader.fieldnames}")
        for row in reader:
            try:
                uid=str(row["user_id"]).strip(); followers=int(float(row["user_followers"])); likes=int(float(row["likes"])); comments=int(float(row["comments"]))
                if not uid or followers<0 or likes<0 or comments<0: continue
            except (ValueError,TypeError): continue
            x=grouped[uid]; x["followers"].append(followers); x["likes"].append(likes); x["comments"].append(comments); x[label]+=1
    OUT.parent.mkdir(parents=True,exist_ok=True)
    with OUT.open("w",newline="",encoding="utf-8") as handle:
        fields=["creator_id","followers","post_count","sponsored_posts","unsponsored_posts","avg_likes","avg_comments","engagement_rate","data_period","source_doi"]
        writer=csv.DictWriter(handle,fieldnames=fields); writer.writeheader()
        for user_id,x in sorted(grouped.items()):
            n=len(x["likes"]); followers=round(sum(x["followers"])/max(len(x["followers"]),1)); avg_likes=sum(x["likes"])/n; avg_comments=sum(x["comments"])/n
            # Only anonymous stable IDs leave this script. Engagement is observed likes+comments per recorded follower.
            anonymized="pub-"+hashlib.sha256(user_id.encode()).hexdigest()[:12]
            writer.writerow({"creator_id":anonymized,"followers":followers,"post_count":n,"sponsored_posts":x["sponsored"],"unsponsored_posts":x["unsponsored"],"avg_likes":round(avg_likes,2),"avg_comments":round(avg_comments,2),"engagement_rate":round((avg_likes+avg_comments)/max(followers,1),6),"data_period":"2020-04-15/2020-05-15","source_doi":"10.5281/zenodo.5082114"})
    print(f"Wrote {len(grouped)} anonymized creator summaries to {OUT}")

if __name__=="__main__": main()
