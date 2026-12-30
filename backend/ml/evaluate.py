"""Train/evaluation artifact generation is performed by ml.train; this command prints stored, measured metrics."""
import argparse, json
from pathlib import Path
import joblib
ap=argparse.ArgumentParser(); ap.add_argument("--model",type=Path,default=Path("models/influencer.joblib")); args=ap.parse_args()
if not args.model.exists(): raise SystemExit("No evaluation artifact. Train first with python -m ml.train <real-posts.csv>.")
print(json.dumps(joblib.load(args.model)["metrics"],indent=2))
