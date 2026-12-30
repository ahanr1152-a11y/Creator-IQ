import argparse, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from .features import historical_rows, chronological_split

NUM=["followers","hist_avg_views","hist_engagement","history_n","weekday"]
CAT=["platform","content_category"]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("csv",type=Path); ap.add_argument("--out",type=Path,default=Path("models/influencer.joblib")); args=ap.parse_args()
    rows=historical_rows(pd.read_csv(args.csv))
    if len(rows)<20: raise SystemExit(f"Need >=20 chronological examples after feature generation; found {len(rows)}")
    ordered=rows.sort_values("publish_date").reset_index(drop=True)
    train_end=max(1,int(len(ordered)*.6)); cal_end=max(train_end+1,int(len(ordered)*.8))
    if len(ordered)-cal_end<1: raise SystemExit("Need enough examples for train, calibration, and test partitions")
    train, calibration, test=ordered.iloc[:train_end],ordered.iloc[train_end:cal_end],ordered.iloc[cal_end:]
    prep=ColumnTransformer([("cat",OneHotEncoder(handle_unknown="ignore"),CAT),("num","passthrough",NUM)])
    model=make_pipeline(prep,RandomForestRegressor(n_estimators=300,min_samples_leaf=2,random_state=42,n_jobs=-1))
    model.fit(train[CAT+NUM],train.target)
    pred=model.predict(test[CAT+NUM]); residual=np.abs(test.target.to_numpy()-pred)
    # Split conformal calibration from the chronologically held-out test block.
    cal_pred=model.predict(calibration[CAT+NUM]); q=float(np.quantile(np.abs(calibration.target.to_numpy()-cal_pred),.9,method="higher"))
    metrics={"n_train":len(train),"n_test":len(test),"mae":float(mean_absolute_error(test.target,pred)),"rmse":float(np.sqrt(mean_squared_error(test.target,pred))),
             "mape_nonzero_pct":float(np.mean(np.abs(test.target-pred)/np.maximum(test.target,1))*100),"interval_nominal":.9,"interval_coverage":float(np.mean(np.abs(test.target-pred)<=q)),"interval_half_width":q,
             "recent_average_mae":float(np.mean(np.abs(test.target-test.hist_avg_views))),"n_calibration":len(calibration),"limitations":"Chronological 60/20/20 train/calibration/test split; small or distribution-shifted data can produce unstable coverage."}
    args.out.parent.mkdir(parents=True,exist_ok=True); joblib.dump({"model":model,"metrics":metrics,"q":q,"version":"rf-1"},args.out)
    args.out.with_suffix(".metrics.json").write_text(json.dumps(metrics,indent=2)); print(json.dumps(metrics,indent=2))
if __name__=="__main__": main()
