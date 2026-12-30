from pathlib import Path
import joblib
import pandas as pd

def predict(features, path=Path("models/influencer.joblib")):
    if not path.exists(): raise RuntimeError("No trained model is available. Import permitted post-level data and run python -m ml.train first.")
    bundle=joblib.load(path); model=bundle["model"]
    X=pd.DataFrame([features]); y=float(model.predict(X)[0]); q=float(bundle["q"])
    return {"prediction":max(0,y),"lower":max(0,y-q),"upper":max(0,y+q),"model_version":bundle["version"]}
