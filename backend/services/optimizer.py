def optimize(candidates, budget, objective="awareness", excluded=None, prefer_small=False):
    """Greedy 0/1 selection by objective-adjusted value per simulated/known quote."""
    excluded = set(excluded or [])
    key = "engagement" if objective.lower() in {"engagement", "consideration"} else "views"
    ranked = []
    for c in candidates:
        cost = max(float(c.get("price_inr", 0)), 0)
        if c["id"] in excluded or cost <= 0 or cost > budget: continue
        quality = c.get("suitability", .5) * max(.25, 1 - .08 * len(c.get("warnings", [])))
        if prefer_small: quality *= 1 + 25000 / max(c.get("followers", 0), 1)
        value = c.get("predicted_engagement", 0) if key == "engagement" else c.get("predicted_views", 0)
        ranked.append((value * quality / cost, c))
    ranked.sort(key=lambda x: x[0], reverse=True)
    selected, spent = [], 0
    for _, c in ranked:
        if spent + c["price_inr"] <= budget:
            selected.append({**c, "allocation": c["price_inr"], "posts": 1})
            spent += c["price_inr"]
    selected_ids={x["id"] for x in selected}
    not_selected=[{"creator_id":c["id"],"reason":"Excluded by your instruction" if c["id"] in excluded else "Cost did not fit remaining budget or lower risk-adjusted value density"} for c in candidates if c["id"] not in selected_ids]
    return {"selected_creators": selected, "not_selected": not_selected, "allocated": spent, "remaining": budget-spent,
            "expected_views": sum(x["predicted_views"] for x in selected),
            "expected_engagement": sum(x["predicted_engagement"] for x in selected),
            "objective": key, "method": "Greedy 0/1 selection by risk-adjusted predicted outcome per quoted cost; candidates ordered by value density."+(" with a smaller-audience preference" if prefer_small else ""),
            "price_label": "Prices are simulated demo quotes" if any(x.get("simulated_price") for x in selected) else "Creator costs supplied in dataset"}
