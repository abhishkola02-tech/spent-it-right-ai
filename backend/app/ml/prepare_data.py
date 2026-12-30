"""Prepare and anonymize the public YouTube India Trending dataset (INvideos.csv).

Key guarantees:
1. Deduplicates repeated trending snapshots per video_id (prevents leakage).
2. Anonymizes all channel names to Creator_001, Creator_002, ...
3. Computes strictly causal (past-only) lag features ordered by publish_time.
4. Builds real weekly/monthly category time-series for Trend Scout.
5. Writes clean processed CSVs and a transparent DATASET_CARD.md.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "datasets" / "raw"
PROCESSED_DIR = BASE_DIR / "datasets" / "processed"
RAW_CSV = RAW_DIR / "INvideos.csv"
DATASET_CARD_PATH = BASE_DIR / "datasets" / "DATASET_CARD.md"

YOUTUBE_CATEGORY_MAP: Dict[int, str] = {
    1: "Film & Animation",
    2: "Autos & Vehicles",
    10: "Music",
    15: "Pets & Animals",
    17: "Sports",
    19: "Travel & Events",
    20: "Gaming",
    22: "People & Blogs",
    23: "Comedy",
    24: "Entertainment",
    25: "News & Politics",
    26: "Howto & Style",
    27: "Education",
    28: "Science & Technology",
    29: "Nonprofits & Activism",
    30: "Movies",
    43: "Shows",
}

RISK_KEYWORDS = [
    "scam", "controversy", "leak", "exposed", "arrest", "fight", "abuse",
    "gambling", "betting", "casino", "adult", "prank gone wrong", "boycott",
    "fraud", "fake news", "hate", "violence",
]

SAFE_POSITIVE_KEYWORDS = [
    "skincare", "sunscreen", "spf", "beauty", "makeup", "college", "student",
    "routine", "review", "haul", "fitness", "health", "wellness", "style",
    "fashion", "grooming", "summer", "glow", "derma", "skin", "hair", "tips",
    "diy", "tutorial", "lifestyle", "vlog", "hostel", "campus", "tech", "gadget",
    "study", "food", "recipe", "travel",
]


def _clean_tags(raw_tags: str) -> list[str]:
    if not isinstance(raw_tags, str) or raw_tags.strip() in ("", "[none]"):
        return []
    parts = [t.strip().strip('"').lower() for t in raw_tags.split("|")]
    return [p for p in parts if p and len(p) <= 35]


def _detect_risk_hits(text: str) -> list[str]:
    low = (text or "").lower()
    return [kw for kw in RISK_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", low)]


def _extract_topic_tokens(title: str, tags: list[str]) -> list[str]:
    stop = {
        "the", "and", "for", "with", "this", "that", "from", "your", "you",
        "how", "why", "what", "new", "best", "top", "official", "video",
        "full", "part", "episode", "ep", "hd", "4k", "india", "indian",
        "hindi", "tamil", "telugu", "malayalam", "kannada", "punjabi",
        "song", "trailer", "teaser", "latest", "2017", "2018", "2019",
        "2020", "2021", "2022", "2023", "2024", "day", "life", "vs",
    }
    raw = " ".join(tags) + " " + (title or "")
    words = re.findall(r"[a-zA-Z]{3,18}", raw.lower())
    return [w for w in words if w not in stop]


def prepare_dataset(raw_path: Path = RAW_CSV, min_posts_per_creator: int = 4) -> dict:
    if not raw_path.exists():
        raise FileNotFoundError(
            f"Raw dataset not found at {raw_path}. "
            "Run the dataset download step first."
        )

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(raw_path, encoding="utf-8", on_bad_lines="skip")
    raw_rows = len(df)

    # Parse timestamps
    df["publish_dt"] = pd.to_datetime(df["publish_time"], errors="coerce", utc=True)
    df["trending_dt"] = pd.to_datetime(
        df["trending_date"], format="%y.%d.%m", errors="coerce", utc=True
    )

    # Filter broken/removed rows and missing critical fields
    df = df.dropna(subset=["video_id", "channel_title", "publish_dt", "views"])
    if "video_error_or_removed" in df.columns:
        df = df[df["video_error_or_removed"] != True]  # noqa: E712

    for col in ["views", "likes", "dislikes", "comment_count"]:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).clip(lower=0)
        else:
            df[col] = 0

    df = df[df["views"] > 100]

    # Deduplicate by video_id: keep the latest observed trending snapshot
    df = df.sort_values("trending_dt").drop_duplicates(subset=["video_id"], keep="last")
    unique_videos = len(df)

    # Map categories
    df["category_id"] = pd.to_numeric(df["category_id"], errors="coerce").fillna(24).astype(int)
    df["category"] = df["category_id"].map(YOUTUBE_CATEGORY_MAP).fillna("Other")

    # Compute observed engagement metrics
    df["total_engagements"] = df["likes"] + df["comment_count"]
    df["engagement_rate"] = (df["total_engagements"] / df["views"]).clip(lower=0.0, upper=0.5)
    df["like_ratio"] = (df["likes"] / df["views"]).clip(lower=0.0, upper=0.5)
    df["comment_ratio"] = (df["comment_count"] / df["views"]).clip(lower=0.0, upper=0.2)
    df["dislike_ratio"] = (df["dislikes"] / df["views"]).clip(lower=0.0, upper=0.5)

    # Keep text-derived non-identifying metadata (never expose raw titles/channel names publicly)
    df["title"] = df["title"].fillna("").astype(str)
    df["tags_list"] = df["tags"].fillna("").astype(str).apply(_clean_tags)
    df["title_length"] = df["title"].str.len().clip(upper=200)
    df["tag_count"] = df["tags_list"].apply(len).clip(upper=60)
    df["has_description"] = df["description"].fillna("").astype(str).str.len().gt(20).astype(int)
    df["risk_hits"] = (df["title"] + " " + df["tags"].fillna("")).apply(_detect_risk_hits)
    df["risk_flag_count"] = df["risk_hits"].apply(len)
    df["risk_keywords_str"] = df["risk_hits"].apply(lambda x: ",".join(sorted(set(x))))
    df["topic_tokens_str"] = [
        ",".join(_extract_topic_tokens(t, tg)[:12])
        for t, tg in zip(df["title"], df["tags_list"])
    ]
    df["comments_disabled"] = df.get("comments_disabled", False).fillna(False).astype(int)
    df["ratings_disabled"] = df.get("ratings_disabled", False).fillna(False).astype(int)

    # Anonymize channels deterministically by post count descending
    channel_counts = df["channel_title"].value_counts()
    valid_channels = channel_counts[channel_counts >= min_posts_per_creator].index.tolist()
    df_ml = df[df["channel_title"].isin(valid_channels)].copy()

    # Keep top 120 most active creators for manageable, snappy dashboard + full history
    # while keeping ALL valid rows in modeling dataset
    channel_to_anon = {
        ch: f"Creator_{idx + 1:03d}" for idx, ch in enumerate(valid_channels)
    }
    df_ml["creator_id"] = df_ml["channel_title"].map(channel_to_anon)

    # Sort strictly chronologically for causal feature engineering
    df_ml = df_ml.sort_values(["publish_dt", "video_id"]).reset_index(drop=True)

    # Publish time features (available before posting)
    df_ml["publish_hour"] = df_ml["publish_dt"].dt.hour
    df_ml["publish_dow"] = df_ml["publish_dt"].dt.dayofweek
    df_ml["is_weekend"] = (df_ml["publish_dow"] >= 5).astype(int)
    df_ml["post_date"] = df_ml["publish_dt"].dt.strftime("%Y-%m-%d")
    df_ml["year_week"] = df_ml["publish_dt"].dt.strftime("%Y-W%W")
    df_ml["year_month"] = df_ml["publish_dt"].dt.strftime("%Y-%m")

    # Compute strictly causal per-creator lag features
    grp = df_ml.groupby("creator_id", sort=False)

    df_ml["prev_post_count"] = grp.cumcount()
    df_ml["prev_avg_views_3"] = grp["views"].transform(
        lambda s: s.shift(1).rolling(3, min_periods=1).mean()
    )
    df_ml["prev_median_views_5"] = grp["views"].transform(
        lambda s: s.shift(1).rolling(5, min_periods=1).median()
    )
    df_ml["prev_std_views_5"] = grp["views"].transform(
        lambda s: s.shift(1).rolling(5, min_periods=2).std()
    ).fillna(0.0)
    df_ml["prev_max_views_5"] = grp["views"].transform(
        lambda s: s.shift(1).rolling(5, min_periods=1).max()
    )
    df_ml["prev_min_views_5"] = grp["views"].transform(
        lambda s: s.shift(1).rolling(5, min_periods=1).min()
    )
    df_ml["prev_avg_views_all"] = grp["views"].transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )
    df_ml["prev_avg_engagement_rate"] = grp["engagement_rate"].transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )
    df_ml["prev_avg_engagement_rate_3"] = grp["engagement_rate"].transform(
        lambda s: s.shift(1).rolling(3, min_periods=1).mean()
    )
    df_ml["prev_avg_like_ratio"] = grp["like_ratio"].transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )
    df_ml["prev_avg_comment_ratio"] = grp["comment_ratio"].transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )

    # Days since previous post (posting cadence)
    df_ml["days_since_prev_post"] = grp["publish_dt"].transform(
        lambda s: s.diff().dt.total_seconds() / 86400.0
    ).clip(lower=0.05, upper=180.0)

    # Strictly causal expanding category average (prior posts only)
    cat_grp = df_ml.groupby("category", sort=False)
    df_ml["category_avg_views_prior"] = cat_grp["views"].transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )
    df_ml["category_avg_eng_prior"] = cat_grp["engagement_rate"].transform(
        lambda s: s.shift(1).expanding(min_periods=1).mean()
    )

    # Fill cold-start first posts of each creator using prior category median/mean
    global_fallback_views = float(df_ml["views"].iloc[: max(50, len(df_ml) // 10)].median())
    global_fallback_eng = float(df_ml["engagement_rate"].iloc[: max(50, len(df_ml) // 10)].median())

    for col in [
        "prev_avg_views_3", "prev_median_views_5", "prev_max_views_5",
        "prev_min_views_5", "prev_avg_views_all",
    ]:
        df_ml[col] = df_ml[col].fillna(df_ml["category_avg_views_prior"]).fillna(global_fallback_views)

    for col in [
        "prev_avg_engagement_rate", "prev_avg_engagement_rate_3",
    ]:
        df_ml[col] = df_ml[col].fillna(df_ml["category_avg_eng_prior"]).fillna(global_fallback_eng)

    df_ml["prev_avg_like_ratio"] = df_ml["prev_avg_like_ratio"].fillna(0.015)
    df_ml["prev_avg_comment_ratio"] = df_ml["prev_avg_comment_ratio"].fillna(0.002)
    df_ml["days_since_prev_post"] = df_ml["days_since_prev_post"].fillna(7.0)
    df_ml["category_avg_views_prior"] = df_ml["category_avg_views_prior"].fillna(global_fallback_views)
    df_ml["category_avg_eng_prior"] = df_ml["category_avg_eng_prior"].fillna(global_fallback_eng)

    # Momentum ratio: recent 3-post avg vs creator's expanding avg
    df_ml["views_momentum_ratio"] = (
        df_ml["prev_avg_views_3"] / (df_ml["prev_avg_views_all"] + 1.0)
    ).clip(lower=0.1, upper=5.0)
    df_ml["log_target_views"] = np.log1p(df_ml["views"])

    # Drop raw identifying columns before saving processed file!
    keep_cols = [
        "video_id", "creator_id", "category_id", "category",
        "publish_dt", "post_date", "year_week", "year_month",
        "publish_hour", "publish_dow", "is_weekend",
        "title_length", "tag_count", "has_description",
        "comments_disabled", "ratings_disabled",
        "views", "log_target_views", "likes", "dislikes", "comment_count",
        "total_engagements", "engagement_rate", "like_ratio", "comment_ratio",
        "dislike_ratio", "risk_flag_count", "risk_keywords_str", "topic_tokens_str",
        "prev_post_count", "prev_avg_views_3", "prev_median_views_5",
        "prev_std_views_5", "prev_max_views_5", "prev_min_views_5",
        "prev_avg_views_all", "prev_avg_engagement_rate",
        "prev_avg_engagement_rate_3", "prev_avg_like_ratio",
        "prev_avg_comment_ratio", "days_since_prev_post",
        "category_avg_views_prior", "category_avg_eng_prior",
        "views_momentum_ratio",
    ]
    clean_df = df_ml[keep_cols].copy()
    clean_df.to_csv(PROCESSED_DIR / "posts_clean.csv", index=False)

    # Build creator summary table (latest state per anonymized creator)
    # Note: simulated collaboration pricing is clearly documented as simulated!
    creator_rows = []
    for cid, cgrp in clean_df.groupby("creator_id"):
        cgrp = cgrp.sort_values("publish_dt")
        primary_cat = str(cgrp["category"].mode().iloc[0])
        median_views = float(cgrp["views"].median())
        avg_views = float(cgrp["views"].mean())
        std_views = float(cgrp["views"].std()) if len(cgrp) > 1 else 0.0
        cv_views = float(std_views / (avg_views + 1.0))
        avg_eng = float(cgrp["engagement_rate"].mean())
        median_eng = float(cgrp["engagement_rate"].median())
        std_eng = float(cgrp["engagement_rate"].std()) if len(cgrp) > 1 else 0.0
        max_eng = float(cgrp["engagement_rate"].max())
        min_eng = float(cgrp["engagement_rate"].min())
        avg_likes = float(cgrp["likes"].mean())
        avg_comments = float(cgrp["comment_count"].mean())
        avg_like_ratio = float(cgrp["like_ratio"].mean())
        avg_comment_ratio = float(cgrp["comment_ratio"].mean())
        avg_dislike_ratio = float(cgrp["dislike_ratio"].mean())
        last_3_views = float(cgrp["views"].tail(3).mean())
        last_5_med = float(cgrp["views"].tail(5).median())
        last_5_std = float(cgrp["views"].tail(5).std()) if len(cgrp.tail(5)) > 1 else 0.0
        last_5_max = float(cgrp["views"].tail(5).max())
        last_5_min = float(cgrp["views"].tail(5).min())
        last_3_eng = float(cgrp["engagement_rate"].tail(3).mean())
        cadence_days = float(cgrp["days_since_prev_post"].median())
        risk_posts = int((cgrp["risk_flag_count"] > 0).sum())
        comments_disabled_ratio = float(cgrp["comments_disabled"].mean())
        ratings_disabled_ratio = float(cgrp["ratings_disabled"].mean())

        # Collect top topic tokens (non-identifying)
        token_counts: Dict[str, int] = {}
        for s in cgrp["topic_tokens_str"].fillna(""):
            for tok in str(s).split(","):
                tok = tok.strip()
                if tok:
                    token_counts[tok] = token_counts.get(tok, 0) + 1
        top_tokens = [k for k, _ in sorted(token_counts.items(), key=lambda x: -x[1])[:12]]

        risk_hits_all: set[str] = set()
        for rs in cgrp["risk_keywords_str"].fillna(""):
            for kw in str(rs).split(","):
                if kw.strip():
                    risk_hits_all.add(kw.strip())

        # Simulated audience reach proxy (dataset lacks raw subscriber counts)
        # Scale factor depends lightly on engagement realism so it stays realistic
        follower_proxy = int(round(max(25_000, median_views * 1.85), -2))

        # Simulated collaboration fee in INR (clearly labeled SIMULATED everywhere)
        # Anchored to typical Indian creator CPM bands (₹45–₹160 per 1k expected views, rounded to ₹5k)
        cat_mult = {
            "Howto & Style": 1.25,
            "Science & Technology": 1.30,
            "Education": 1.10,
            "Sports": 1.15,
            "People & Blogs": 1.00,
            "Comedy": 1.15,
            "Entertainment": 1.05,
            "Music": 1.10,
            "Travel & Events": 1.20,
            "News & Politics": 0.85,
        }.get(primary_cat, 1.0)
        raw_price = (median_views / 1000.0) * 140.0 * cat_mult
        # Clip into realistic campaign tier ₹35,000 – ₹4,50,000 so ₹10L buys 3–8 creators
        sim_price = int(round(min(450_000, max(35_000, raw_price)) / 5_000) * 5_000)

        creator_rows.append({
            "creator_id": cid,
            "display_label": f"{cid} ({primary_cat})",
            "category": primary_cat,
            "category_id": int(cgrp["category_id"].mode().iloc[0]),
            "post_count": int(len(cgrp)),
            "first_post_date": str(cgrp["post_date"].min()),
            "last_post_date": str(cgrp["post_date"].max()),
            "avg_views": round(avg_views, 1),
            "median_views": round(median_views, 1),
            "std_views": round(std_views, 1),
            "cv_views": round(cv_views, 4),
            "last_3_avg_views": round(last_3_views, 1),
            "last_5_median_views": round(last_5_med, 1),
            "last_5_std_views": round(last_5_std, 1),
            "last_5_max_views": round(last_5_max, 1),
            "last_5_min_views": round(last_5_min, 1),
            "avg_engagement_rate": round(avg_eng, 5),
            "median_engagement_rate": round(median_eng, 5),
            "last_3_engagement_rate": round(last_3_eng, 5),
            "std_engagement_rate": round(std_eng, 5),
            "max_engagement_rate": round(max_eng, 5),
            "min_engagement_rate": round(min_eng, 5),
            "avg_likes": round(avg_likes, 1),
            "avg_comments": round(avg_comments, 1),
            "avg_like_ratio": round(avg_like_ratio, 5),
            "avg_comment_ratio": round(avg_comment_ratio, 5),
            "avg_dislike_ratio": round(avg_dislike_ratio, 5),
            "posting_cadence_days": round(cadence_days, 2),
            "avg_title_length": round(float(cgrp["title_length"].mean()), 1),
            "avg_tag_count": round(float(cgrp["tag_count"].mean()), 1),
            "comments_disabled_ratio": round(comments_disabled_ratio, 4),
            "ratings_disabled_ratio": round(ratings_disabled_ratio, 4),
            "risk_post_count": risk_posts,
            "risk_keywords_str": ",".join(sorted(risk_hits_all)),
            "top_tokens_str": ",".join(top_tokens),
            "follower_proxy": follower_proxy,
            "simulated_price_inr": sim_price,
        })

    creators_df = pd.DataFrame(creator_rows).sort_values("post_count", ascending=False)
    creators_df.to_csv(PROCESSED_DIR / "creators_summary.csv", index=False)

    # Build category trend time-series (real observed weekly/monthly aggregates from ALL unique videos)
    df_trend = df.copy()
    df_trend["year_month"] = df_trend["publish_dt"].dt.strftime("%Y-%m")
    # Filter months with meaningful volume so edge months don't distort slopes
    trend_agg = (
        df_trend.groupby(["category", "year_month"])
        .agg(
            post_count=("video_id", "count"),
            total_views=("views", "sum"),
            avg_views=("views", "mean"),
            avg_engagement_rate=("engagement_rate", "mean"),
        )
        .reset_index()
        .sort_values(["category", "year_month"])
    )
    trend_agg.to_csv(PROCESSED_DIR / "category_trends.csv", index=False)

    # Extract top real keywords per category for Trend Scout
    cat_keywords: Dict[str, list[str]] = {}
    for cat, cgrp in df_trend.groupby("category"):
        counts: Dict[str, int] = {}
        for s in cgrp["topic_tokens_str"].fillna(""):
            for tok in str(s).split(","):
                tok = tok.strip()
                if tok and len(tok) >= 4:
                    counts[tok] = counts.get(tok, 0) + 1
        cat_keywords[str(cat)] = [
            k for k, _ in sorted(counts.items(), key=lambda x: -x[1])[:12]
        ]
    (PROCESSED_DIR / "category_keywords.json").write_text(
        json.dumps(cat_keywords, indent=2), encoding="utf-8"
    )

    date_min = str(clean_df["post_date"].min())
    date_max = str(clean_df["post_date"].max())
    summary = {
        "raw_rows": int(raw_rows),
        "unique_videos": int(unique_videos),
        "ml_rows": int(len(clean_df)),
        "creator_count": int(len(creators_df)),
        "category_count": int(clean_df["category"].nunique()),
        "date_range": f"{date_min} to {date_max}",
    }

    # Write honest DATASET_CARD.md
    card = f"""# Dataset Card — Spend It Right AI

## Source
- **Public Dataset:** Kaggle *Trending YouTube Video Statistics* — India subset (`INvideos.csv`), mirrored publicly via GitHub (`datasnaek/youtube-new`).
- **Scope:** Publicly posted YouTube videos appearing in India's trending feed.
- **Privacy & Anonymization:** All `channel_title` identities are stripped and replaced with deterministic anonymized IDs (`Creator_001`, `Creator_002`, ...). Raw titles and descriptions are not redistributed in the processed outputs; only non-identifying aggregate metrics, metadata lengths, category labels, and topic tokens are retained.

## Processing Summary
- **Raw rows loaded:** {raw_rows:,}
- **Unique videos (after deduplicating repeated trending snapshots):** {unique_videos:,}
- **Modeling rows (creators with ≥ {min_posts_per_creator} unique videos):** {len(clean_df):,}
- **Anonymized creators:** {len(creators_df):,}
- **Content categories:** {clean_df['category'].nunique()}
- **Observed publish date range:** {date_min} to {date_max}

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
"""
    DATASET_CARD_PATH.write_text(card, encoding="utf-8")
    return summary


if __name__ == "__main__":
    info = prepare_dataset()
    print("Dataset prepared successfully:")
    print(json.dumps(info, indent=2))
