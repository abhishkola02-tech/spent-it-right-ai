# Dataset Card — Spend It Right AI

## Source
- **Public Dataset:** Kaggle *Trending YouTube Video Statistics* — India subset (`INvideos.csv`), mirrored publicly via GitHub (`datasnaek/youtube-new`).
- **Scope:** Publicly posted YouTube videos appearing in India's trending feed.
- **Privacy & Anonymization:** All `channel_title` identities are stripped and replaced with deterministic anonymized IDs (`Creator_001`, `Creator_002`, ...). Raw titles and descriptions are not redistributed in the processed outputs; only non-identifying aggregate metrics, metadata lengths, category labels, and topic tokens are retained.

## Processing Summary
- **Raw rows loaded:** 37,352
- **Unique videos (after deduplicating repeated trending snapshots):** 16,306
- **Modeling rows (creators with ≥ 4 unique videos):** 15,248
- **Anonymized creators:** 787
- **Content categories:** 17
- **Observed publish date range:** 2017-11-07 to 2018-06-13

## Strict Anti-Leakage Design
- Deduplicated by `video_id` before splitting so the same video never appears in both train and test.
- Chronological split ordered strictly by `publish_time` (oldest posts → train, newest posts → test).
- Every historical creator feature (`prev_avg_views_3`, `prev_median_views_5`, `prev_avg_engagement_rate`, etc.) is computed using `.shift(1)` — strictly prior posts only.
- Same-post `likes` and `comment_count` are **never** fed as inputs to predict that post's `views`.

## Known Limitations (Disclosed Honestly)
1. **Historical time window:** The classic `INvideos.csv` trending archive spans 2017–2018. It demonstrates genuine real-world creator-post dynamics and ML validation, though modern short-form Reels/Shorts algorithms differ.
2. **Trending selection bias:** Only videos that reached the trending chart appear, skewing the sample toward higher-reach posts and creators.
3. **No raw subscriber counts:** The source file lacks `subscriber_count`. Where a follower-scale baseline is required, we construct an explicitly labeled **Simulated Audience Proxy** derived from historical median reach.
4. **Simulated pricing:** Real influencer rate cards are private. Collaboration fees in INR (`simulated_price_inr`) are explicitly simulated using typical Indian creator CPM tiers rounded to ₹5,000.
5. **Anomaly flags ≠ fraud:** Campaign Auditor uses statistical anomalies and keyword heuristics to flag patterns for human investigation, not as proof of fraud.
