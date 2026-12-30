from collections import defaultdict
from datetime import datetime, timedelta

def analyze(posts):
    """Historical topic momentum, measured from the supplied records only."""
    now = max((p["published_at"] for p in posts), default=datetime.utcnow())
    windows = defaultdict(lambda: {"old": [], "recent": []})
    for p in posts:
        age = (now - p["published_at"]).days
        slot = "recent" if age <= 30 else "old" if age <= 120 else None
        if slot:
            windows[p["category"]][slot].append(p["views"])
    out = []
    for topic, w in windows.items():
        recent = sum(w["recent"]) / max(len(w["recent"]), 1)
        old = sum(w["old"]) / max(len(w["old"]), 1) if w["old"] else recent
        growth = (recent - old) / max(old, 1)
        out.append({"topic": topic, "recent_avg_views": round(recent), "historical_avg_views": round(old),
                    "growth_pct": round(growth * 100, 1), "direction": "rising" if growth > .1 else "cooling" if growth < -.1 else "steady",
                    "posts_recent": len(w["recent"]), "period": "last 30 days vs prior 90 days", "confidence": "limited" if len(w["recent"]) < 5 else "moderate"})
    return sorted(out, key=lambda x: x["growth_pct"], reverse=True)
