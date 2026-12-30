import logging, re, uuid
from dotenv import load_dotenv
load_dotenv()
from datetime import datetime, timedelta
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database.db import SessionLocal, init_db
from database.models import Creator, Post, Campaign, CampaignAllocation
from schemas.api import GenerateRequest, ModifyRequest, ImportRequest
from agents.trend_scout import analyze
from agents.campaign_auditor import audit
from services.optimizer import optimize
from services.gemini_service import understand, available
from ml.predict import predict

logging.basicConfig(level=logging.INFO)
log=logging.getLogger("creatoriq")
app=FastAPI(title="CreatorIQ AI",version="1.0.0",description="Creator campaign planning API. Forecasts require a trained model; demo records are marked simulated.")
origins=[x.strip() for x in __import__("os").getenv("CORS_ORIGINS","http://localhost:5173,http://127.0.0.1:5173").split(",") if x.strip()]
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=True,allow_methods=["GET","POST"],allow_headers=["*"])
@app.on_event("startup")
def startup(): init_db()
def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()

def posts_for(s,c): return [{"views":p.views,"likes":p.likes,"comments":p.comments,"followers":p.followers,"category":p.category,"published_at":p.published_at} for p in s.query(Post).filter_by(creator_id=c.id).order_by(Post.published_at).all()]
def creator_info(s,c,category):
    posts=posts_for(s,c); a=audit(posts,category); avg=sum(p["views"] for p in posts)/len(posts) if posts else None
    engagement=sum(p["likes"]+p["comments"] for p in posts)/max(sum(p["followers"] for p in posts),1) if posts else 0
    forecast=None; lower=upper=None; label="Historical data; no trained model"
    if len(posts)>=2:
        hist=posts[-5:]; feat={"platform":c.platform,"content_category":category or c.category,"followers":hist[-1]["followers"],"hist_avg_views":sum(x["views"] for x in hist)/len(hist),"hist_engagement":sum((x["likes"]+x["comments"])/max(x["followers"],1) for x in hist)/len(hist),"history_n":len(posts),"weekday":datetime.utcnow().weekday()}
        try:
            p=predict(feat); forecast,lower,upper=p["prediction"],p["lower"],p["upper"]; label="Trained ML forecast"
        except RuntimeError: pass
    if forecast is None and c.id.startswith("demo-") and avg is not None:
        forecast=avg; lower=min(p["views"] for p in posts); upper=max(p["views"] for p in posts); label="Demo historical proxy; not an ML forecast"
    return {"id":c.id,"category":c.category,"followers":c.followers,"price_inr":c.price_inr,"simulated_price":c.simulated_price,"historical_avg_views":avg,"predicted_views":forecast,"lower":lower,"upper":upper,"engagement_rate":engagement,"suitability":a["brand_suitability"],"warnings":a["warnings"],"reliability":a["reliability"],"data_label":"Demo data" if c.id.startswith("demo-") else "Imported data","forecast_label":label,"predicted_engagement":(forecast or avg or 0)*engagement}

def public_snapshot_rows():
    here=Path(__file__).resolve().parent
    candidates=(here/"data"/"processed"/"creator_engagement_snapshot.csv",here.parent/"data"/"processed"/"creator_engagement_snapshot.csv")
    path=next((candidate for candidate in candidates if candidate.exists()),candidates[0])
    if not path.exists(): return []
    import csv
    with path.open(encoding="utf-8",newline="") as f: rows=list(csv.DictReader(f))
    result=[]
    for x in rows:
        result.append({"id":x["creator_id"],"category":"unclassified","followers":int(x["followers"]),"price_inr":0,"simulated_price":False,
            "historical_avg_views":None,"predicted_views":None,"lower":None,"upper":None,"engagement_rate":float(x["engagement_rate"]),
            "avg_likes":float(x["avg_likes"]),"avg_comments":float(x["avg_comments"]),"post_count":int(x["post_count"]),"sponsored_posts":int(x["sponsored_posts"]),"unsponsored_posts":int(x["unsponsored_posts"]),
            "suitability":None,"warnings":["Dataset has no creator category, per-post date, video views, or rate data"],"reliability":"historical snapshot",
            "data_label":"Public historical snapshot · Apr–May 2020","forecast_label":"No ML forecast: source has no view target","predicted_engagement":None})
    return result

@app.get("/api/health")
def health(): return {"status":"ok","database":"connected","gemini_available":available()}
@app.get("/api/model/status")
def model_status():
    p=Path("models/influencer.joblib"); return {"available":p.exists(),"path":str(p) if p.exists() else None,"message":"Trained model ready" if p.exists() else "No trained model. Add permitted real posts and train; predictions will not be fabricated."}
@app.get("/api/model/evaluation")
def model_evaluation():
    p=Path("models/influencer.metrics.json")
    if not p.exists(): return {"available":False,"message":"Evaluation metrics appear after running training on real data."}
    import json
    return {"available":True,"metrics":json.loads(p.read_text())}
@app.get("/api/creators")
def creators(category:str|None=None,s:Session=Depends(db)):
    cs=s.query(Creator).all(); items=[creator_info(s,c,category) for c in cs]
    existing={x["id"] for x in items}; items.extend(x for x in public_snapshot_rows() if x["id"] not in existing)
    return {"items":items,"count":len(items),"demo_mode":any(c.id.startswith("demo-") for c in cs),"public_snapshot_available":bool(public_snapshot_rows())}
@app.get("/api/creators/{creator_id}")
def creator_detail(creator_id:str,s:Session=Depends(db)):
    c=s.get(Creator,creator_id)
    if not c:
        snapshot=next((x for x in public_snapshot_rows() if x["id"]==creator_id),None)
        if snapshot: return snapshot
        raise HTTPException(404,"Creator not found")
    return {**creator_info(s,c,c.category),"posts":posts_for(s,c)}
@app.get("/api/trends")
def trends(s:Session=Depends(db)):
    allp=[]
    for c in s.query(Creator).all(): allp += posts_for(s,c)
    return {"items":analyze(allp),"data_label":"Demo data" if any(c.id.startswith("demo-") for c in s.query(Creator).all()) else "Imported historical data","count":len(allp)}
@app.get("/api/audits")
def audits(s:Session=Depends(db)):
    return {"items":[{"creator_id":c.id,**audit(posts_for(s,c),c.category)} for c in s.query(Creator).all()]}
@app.post("/api/data/import")
def import_records(req:ImportRequest,s:Session=Depends(db)):
    """Import rows conforming to the documented post schema; no synthetic records accepted by this route."""
    added=0
    try:
        for row in req.records:
            pub=datetime.fromisoformat(row.publish_date.replace("Z","+00:00")).replace(tzinfo=None)
            collected=datetime.fromisoformat(row.data_collected_at.replace("Z","+00:00")).replace(tzinfo=None)
            c=s.get(Creator,row.creator_id)
            if c is None:
                c=Creator(id=row.creator_id,platform=row.platform,category=row.content_category,followers=row.followers,price_inr=0,simulated_price=False); s.add(c)
            elif c.platform!=row.platform: raise HTTPException(422,"A creator must have one consistent platform")
            if s.get(Post,row.post_id): continue
            s.add(Post(id=row.post_id,creator_id=row.creator_id,published_at=pub,category=row.content_category,views=row.views,likes=row.likes,comments=row.comments,followers=row.followers,collected_at=collected)); added+=1
        s.commit()
    except HTTPException: s.rollback(); raise
    except Exception as exc: s.rollback(); log.exception("post import rejected"); raise HTTPException(422,f"Could not import records: {type(exc).__name__}")
    return {"imported":added,"message":"Records stored. Train the model explicitly to generate ML forecasts."}
@app.post("/api/demo/load")
def load_demo(s:Session=Depends(db)):
    if s.query(Creator).filter(Creator.id.like("demo-%")).first(): return {"loaded":False,"message":"Demo records already loaded"}
    cats=["beauty","fitness","lifestyle","food","tech","fashion"]
    for j,cat in enumerate(cats):
        cid=f"demo-{j+1:02d}"; c=Creator(id=cid,platform="instagram",category=cat,followers=18000+j*21000,price_inr=25000+j*12000,simulated_price=True); s.add(c)
        base=900+j*420; rng=__import__("random").Random(j+18)
        for i in range(14):
            day=datetime.utcnow()-timedelta(days=(14-i)*9); views=max(100,int(base*(.9+i*.025)*rng.uniform(.72,1.28)))
            s.add(Post(id=f"{cid}-p{i:02d}",creator_id=cid,published_at=day,category=cat,views=views,likes=int(views*.035),comments=int(views*.006),followers=c.followers,collected_at=datetime.utcnow()))
    s.commit(); return {"loaded":True,"message":"Clearly labeled synthetic exploration records loaded; excluded from ML training."}
@app.post("/api/campaigns/parse")
def parse(req:GenerateRequest): return {"goal":req.goal,"budget":req.budget or budget_from(req.goal),**understand(req.goal)}
def budget_from(goal):
    m=re.search(r"(?:₹|rs\.?\s*)\s*([\d,.]+)\s*(lakh|lakhs|k|crore)?",goal,re.I)
    if not m: return 100000
    n=float(m.group(1).replace(",","")); unit=(m.group(2) or "").lower(); return n*(100000 if unit.startswith("lakh") else 1000 if unit=="k" else 10000000 if unit=="crore" else 1)
def build_plan(req,s,existing_id=None):
    parsed=understand(req.goal); budget=req.budget or budget_from(req.goal)
    cat=parsed.get("category") or next((x for x in ["beauty","fitness","food","tech","fashion","lifestyle"] if x in req.goal.lower()),None)
    candidates=[creator_info(s,c,cat) for c in s.query(Creator).all()]
    candidates=[x for x in candidates if x["predicted_views"] is not None]
    if not candidates: raise HTTPException(422,"No suitable creators with trained ML forecasts. Load clearly labeled demo data to explore, or import real posts and train a model.")
    text=req.goal.lower(); prefer_small=any(x in text for x in ["smaller creators","smaller creator","micro creators","small creators"])
    result=optimize(candidates,budget,req.objective or parsed["objective"],req.excluded_creators,prefer_small)
    result.update({"budget":budget,"objective":req.objective or parsed["objective"],"category":cat,"summary":parsed.get("summary",req.goal),"llm_used":parsed.get("llm_used",False),"notice":parsed.get("notice"),"confidence_note":"Intervals are empirical conformal bands from the measured model holdout."})
    campaign=s.get(Campaign,existing_id) if existing_id else None
    if campaign:
        campaign.goal=req.goal; campaign.budget=budget; campaign.objective=result["objective"]; campaign.result=result; campaign.status="draft"
        for a in list(campaign.allocations): s.delete(a)
    else:
        campaign=Campaign(id=str(uuid.uuid4()),goal=req.goal,budget=budget,objective=result["objective"],result=result); s.add(campaign)
    s.flush()
    for x in result["selected_creators"]: s.add(CampaignAllocation(campaign_id=campaign.id,creator_id=x["id"],amount=x["allocation"],expected_views=x["predicted_views"],expected_engagement=x["predicted_engagement"]))
    s.commit(); result["id"]=campaign.id; result["status"]=campaign.status; result["created_at"]=campaign.created_at.isoformat(); return result
@app.post("/api/campaigns/generate")
def generate(req:GenerateRequest,s:Session=Depends(db)): return build_plan(req,s)
@app.post("/api/campaigns/{campaign_id}/modify")
def modify(campaign_id:str,req:ModifyRequest,s:Session=Depends(db)):
    c=s.get(Campaign,campaign_id)
    if not c: raise HTTPException(404,"Campaign not found")
    text=req.instruction.lower(); excluded=[]
    if any(w in text for w in ["remove","exclude"]):
        nums={str(int(n)) for n in re.findall(r"\d+",text)}
        excluded=[x["id"] for x in c.result.get("selected_creators",[]) if x["id"].lower() in text or str(int(x["id"].split("-")[-1])) in nums]
    budget=c.budget
    m=re.search(r"(?:₹|rs\.?\s*)\s*([\d,.]+)\s*(lakh|lakhs|k|crore)?",text,re.I)
    if m: budget=budget_from(text)
    if "engagement" in text: objective="engagement"
    elif "reach" in text or "awareness" in text: objective="awareness"
    else: objective=c.objective
    goal=f"{c.goal}. Follow-up instruction: {req.instruction}"
    result=build_plan(GenerateRequest(goal=goal,budget=budget,objective=objective,excluded_creators=excluded),s,campaign_id)
    if "why" in text:
        numbers=re.findall(r"creator\s*(\d+)",text)
        if numbers:
            target=next((x for x in result.get("not_selected",[]) if x["creator_id"].split("-")[-1].lstrip("0")==str(int(numbers[-1]))),None)
            chosen=next((x for x in result.get("selected_creators",[]) if x["id"].split("-")[-1].lstrip("0")==str(int(numbers[-1]))),None)
            result["answer"]=(f"Creator {numbers[-1]} was not selected: {target['reason']}." if target else f"Creator {numbers[-1]} is selected in this plan based on the objective-adjusted value and constraints." if chosen else f"Creator {numbers[-1]} is not in the current available creator set.")
    return result
@app.post("/api/campaigns/{campaign_id}/approve")
def approve(campaign_id:str,s:Session=Depends(db)):
    c=s.get(Campaign,campaign_id)
    if not c: raise HTTPException(404,"Campaign not found")
    c.status="approved"; s.commit(); return {"id":c.id,"status":c.status}
@app.get("/api/campaigns")
def campaigns(s:Session=Depends(db)): return {"items":[campaign_out(c) for c in s.query(Campaign).order_by(Campaign.created_at.desc()).all()]}
def campaign_out(c): return {"id":c.id,"goal":c.goal,"budget":c.budget,"objective":c.objective,"status":c.status,"created_at":c.created_at.isoformat(),"result":c.result}
@app.get("/api/campaigns/{campaign_id}")
def campaign_detail(campaign_id:str,s:Session=Depends(db)):
    c=s.get(Campaign,campaign_id)
    if not c: raise HTTPException(404,"Campaign not found")
    return campaign_out(c)
@app.post("/api/campaigns/{campaign_id}/duplicate")
def duplicate(campaign_id:str,s:Session=Depends(db)):
    c=s.get(Campaign,campaign_id)
    if not c: raise HTTPException(404,"Campaign not found")
    return build_plan(GenerateRequest(goal=c.goal,budget=c.budget,objective=c.objective),s)
