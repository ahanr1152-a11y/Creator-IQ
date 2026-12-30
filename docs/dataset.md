# Dataset and import

No public dataset is bundled and no source or permission is implied. Provide records you are permitted to use. CSV columns: `creator_id, post_id, platform, publish_date, content_category, views, likes, comments, followers, data_collected_at`. IDs in submitted materials should be anonymous. Import JSON through `POST /api/data/import` with `{ "records": [...] }`; the request schema matches those column names. The training command accepts CSV. Keep snapshots and source/collection permission notes outside the demo dataset. Invalid/negative outcomes and missing creator/date/follower/target values are removed. Post-level outcome target is never directly used as a feature; creator rolling features use earlier posts only.

## Public historical engagement snapshot

Tyler Horan, *Sponsored and Unsponsored Posts on Instagram*, Zenodo record 5082114, DOI [10.5281/zenodo.5082114](https://doi.org/10.5281/zenodo.5082114), published 2021. Zenodo describes 29,425 sponsored and 28,779 unsponsored post rows collected 2020-04-15 through 2020-05-15. Documented columns are `user_id`, `user_followers`, `likes`, `comments`, and post `id`. The fetcher checks the record’s live license metadata and proceeds only for CC BY 4.0. It writes only SHA-256 pseudonymous creator IDs and grouped engagement summaries; raw identifiers are not saved. Cite the dataset and author in any use or submission.

This is historical, general Instagram data and may not represent Indian creators or today’s platform. Since it lacks creator category, individual publish dates, views, and rates, it is not suitable for the current chronological view model or the spend optimizer. It supports a descriptive engagement shortlist, not outcome prediction or a causal sponsorship comparison.

`/api/demo/load` creates separate `demo-*` synthetic records only for interface exploration; it does not fabricate observed public data and must never be used for model training. Demo pricing is clearly labeled simulated.
