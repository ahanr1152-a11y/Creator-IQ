import pandas as pd
REQUIRED = {"creator_id", "post_id", "platform", "publish_date", "content_category", "views", "likes", "comments", "followers", "data_collected_at"}

def validate_frame(frame):
    missing = REQUIRED - set(frame.columns)
    if missing: raise ValueError("Missing required columns: " + ", ".join(sorted(missing)))
    data = frame.copy()
    data["publish_date"] = pd.to_datetime(data["publish_date"], utc=True, errors="coerce")
    data["data_collected_at"] = pd.to_datetime(data["data_collected_at"], utc=True, errors="coerce")
    for col in ["views", "likes", "comments", "followers"]: data[col] = pd.to_numeric(data[col], errors="coerce")
    data = data.dropna(subset=["creator_id", "publish_date", "views", "followers"])
    data = data[(data["views"] >= 0) & (data["followers"] > 0)]
    # Exclude measurements collected before the target post's outcome had matured.
    return data.sort_values("publish_date").reset_index(drop=True)

def historical_rows(frame):
    """Each row uses only earlier posts from that creator; current target views are never features."""
    data = validate_frame(frame)
    rows=[]
    for creator, group in data.groupby("creator_id", sort=False):
        history=[]
        for _, post in group.iterrows():
            if len(history) >= 2:
                recent = history[-5:]
                rows.append({"creator_id":creator,"platform":post.platform,"content_category":post.content_category,
                    "followers":float(history[-1]["followers"]),"hist_avg_views":sum(x["views"] for x in recent)/len(recent),
                    "hist_engagement":sum((x["likes"]+x["comments"])/max(x["followers"],1) for x in recent)/len(recent),
                    "history_n":len(history),"weekday":post.publish_date.dayofweek,"target":float(post.views),"publish_date":post.publish_date})
            history.append(post)
    return pd.DataFrame(rows)

def chronological_split(rows, test_fraction=.2):
    ordered=rows.sort_values("publish_date").reset_index(drop=True)
    cut=max(1,int(len(ordered)*(1-test_fraction)))
    return ordered.iloc[:cut].copy(), ordered.iloc[cut:].copy()
