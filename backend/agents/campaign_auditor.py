import statistics

def audit(posts, requested_category=None):
    warnings = []
    if len(posts) < 5: warnings.append("Limited history: fewer than 5 observed posts")
    views = [p["views"] for p in posts if p["views"] is not None and p["views"] >= 0]
    if len(views) < len(posts): warnings.append("Some performance records are missing")
    if len(views) >= 4:
        med = statistics.median(views)
        spikes = [v for v in views if v > max(med * 4, 1)]
        if spikes: warnings.append(f"{len(spikes)} unusually high post(s); review context before relying on averages")
        if med and statistics.pstdev(views) / med > 1.5: warnings.append("High historical variability")
    categories = [p["category"] for p in posts]
    relevance = sum(c == requested_category for c in categories) / len(categories) if categories and requested_category else .7
    return {"reliability": "limited" if len(posts) < 5 else "review" if warnings else "consistent", "brand_suitability": round(relevance, 2), "warnings": warnings,
            "evidence": {"observed_posts": len(posts), "valid_views": len(views), "category_match_share": round(relevance, 2)},
            "limitation": "Pattern flags are review signals, not findings of fraud."}
