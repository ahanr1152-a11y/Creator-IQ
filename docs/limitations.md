# Limitations

- No genuine public post dataset, creator rate card, or live social trend provider is bundled. Demo records and prices are synthetic and labeled.
- ML predictions remain unavailable until users supply permitted data and train a model.
- Trend Scout compares observed topic averages in recent 30 days with the prior 90 days; it is not a live feed or validated future forecast.
- The optimizer is a transparent greedy value-density heuristic, not a globally optimal integer program. It uses available model predictions, audit flags, suitability and supplied/demo prices.
- Gemini is optional and used for brief parsing only. It does not generate numerical claims. Deterministic parsing remains available without credentials.
- Evaluation currently covers chronological model/recent-average comparison and held-out interval coverage. LLM outcome baseline and recommended-versus-most-followed backtest are outstanding.
- No actual campaign outcome ingestion, causal measurement, authentication, multi-tenant access control, or migration framework is implemented. Deploy behind suitable access controls before handling sensitive business data.
- Model artifacts and evaluation output are local; they are excluded from Git by default.
