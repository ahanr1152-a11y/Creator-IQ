import os, tempfile
from datetime import datetime, timedelta
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from services.optimizer import optimize
from agents.campaign_auditor import audit
from ml.features import historical_rows, chronological_split

def test_optimizer_budget_exclusion_and_dynamic_prediction():
    cs=[{"id":"a","price_inr":60,"predicted_views":1000,"predicted_engagement":10,"suitability":1,"warnings":[]},{"id":"b","price_inr":50,"predicted_views":500,"predicted_engagement":40,"suitability":1,"warnings":[]}]
    r=optimize(cs,100,"awareness",["b"]); assert r["allocated"]==60 and all(x["id"]!="b" for x in r["selected_creators"])
    assert optimize(cs,55)["allocated"]==50

def test_feature_history_excludes_target_and_split_is_chronological():
    rows=[]; start=datetime(2023,1,1)
    for creator in ["a","b"]:
        for i in range(12): rows.append({"creator_id":creator,"post_id":f"{creator}{i}","platform":"ig","publish_date":(start+timedelta(days=i)).isoformat(),"content_category":"beauty","views":100+i*10,"likes":5,"comments":2,"followers":1000,"data_collected_at":(start+timedelta(days=i+20)).isoformat()})
    f=historical_rows(pd.DataFrame(rows)); assert "target" in f and "views" not in f.columns
    assert f.iloc[0].hist_avg_views==105
    train,test=chronological_split(f); assert train.publish_date.max()<=test.publish_date.min()

def test_audit_limited_history():
    assert audit([],"beauty")["reliability"]=="limited"

def test_api_health_and_model_unavailable(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path); monkeypatch.setenv("DATABASE_URL",f"sqlite:///{tmp_path/'test.db'}")
    # A separately launched test process may already have imported database bindings; health remains read-only.
    from main import app
    with TestClient(app) as client:
        assert client.get('/api/health').status_code==200
        m=client.get('/api/model/status').json(); assert m["available"] is False

def test_end_to_end_demo_plan_modify_approve(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path); monkeypatch.setenv("DATABASE_URL",f"sqlite:///{tmp_path/'flow.db'}")
    from main import app
    with TestClient(app) as client:
        assert client.post('/api/demo/load').status_code==200
        r=client.post('/api/campaigns/generate',json={"goal":"Plan a beauty campaign for students","budget":200000,"objective":"awareness"})
        assert r.status_code==200, r.text
        initial=r.json(); assert initial["allocated"]<=200000 and initial["selected_creators"]
        excluded=initial["selected_creators"][0]["id"]
        number=int(excluded.split('-')[-1])
        changed=client.post(f"/api/campaigns/{initial['id']}/modify",json={"instruction":f"Remove Creator {number} and focus on engagement"})
        assert changed.status_code==200, changed.text
        assert changed.json()["objective"]=="engagement"
        assert excluded not in [x["id"] for x in changed.json()["selected_creators"]]
        assert client.post(f"/api/campaigns/{initial['id']}/approve").json()["status"]=="approved"
        assert client.get(f"/api/campaigns/{initial['id']}").json()["status"]=="approved"

def test_import_schema_rejects_invalid_followers():
    from schemas.api import PostImport
    with pytest.raises(Exception): PostImport(creator_id="x",post_id="p",platform="ig",publish_date="2024-01-01",content_category="x",views=0,likes=0,comments=0,followers=0,data_collected_at="2024-02-01")
