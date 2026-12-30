"""Standalone evaluation summary script for printing all 4 ML tests cleanly."""

from __future__ import annotations

import json
from app.config import METRICS_PATH


def print_evaluation_report() -> dict:
    if not METRICS_PATH.exists():
        raise FileNotFoundError(
            f"{METRICS_PATH} not found. Run `python -m app.ml.train_model` first."
        )
    data = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    print("=" * 68)
    print("SPEND IT RIGHT AI — INFLUENCER INTEL VALIDATION REPORT")
    print("=" * 68)
    print(f"Best model: {data['best_model_name']}")
    print(f"Split: {data['split']['method']}")
    print(f"  Train: {data['split']['train_rows']} rows ({data['split']['train_date_range']})")
    print(f"  Test:  {data['split']['test_rows']} rows ({data['split']['test_date_range']})")
    print("\nTest 1 — Model Comparison (Original Views / Log Scale):")
    for name, m in data["models"].items():
        print(
            f"  {name:30s} | MAE={m['mae']:>10,.1f} | RMSE={m['rmse']:>11,.1f} "
            f"| R²={m['r2']:>7.4f} | log-R²={m['log_r2']:>6.4f} | MedAPE={m['median_ape_pct']:>5.1f}%"
        )
    print("\nTest 2 — Creator Recent-Average Baseline:")
    rb = data["baselines"]["creator_recent_avg_3"]
    print(
        f"  {'Recent 3-post average':30s} | MAE={rb['mae']:>10,.1f} | RMSE={rb['rmse']:>11,.1f} "
        f"| R²={rb['r2']:>7.4f} | log-R²={rb['log_r2']:>6.4f} | MedAPE={rb['median_ape_pct']:>5.1f}%"
    )
    print("\nTest 3 — Zero-Shot LLM Guessing Baseline:")
    lb = data["baselines"]["heuristic_zero_shot_llm_proxy"]
    print(
        f"  {'Heuristic LLM proxy':30s} | MAE={lb['mae']:>10,.1f} | RMSE={lb['rmse']:>11,.1f} "
        f"| R²={lb['r2']:>7.4f} | log-R²={lb['log_r2']:>6.4f} | MedAPE={lb['median_ape_pct']:>5.1f}%"
    )
    if data["baselines"].get("live_llm_baseline"):
        lv = data["baselines"]["live_llm_baseline"]
        print(
            f"  {lv['source']:30s} | MAE={lv['mae']:>10,.1f} | RMSE={lv['rmse']:>11,.1f} "
            f"| R²={lv['r2']:>7.4f} | n={lv['sample_size']}"
        )
    else:
        print("  Live LLM baseline: skipped (set GEMINI_API_KEY to evaluate live).")
    print("\nTest 4 — 80% Prediction Interval Coverage:")
    ic = data["interval_calibration"]
    print(
        f"  Method: {ic['method']} | Claimed: {ic['nominal_coverage_pct']:.1f}% "
        f"| Actual: {ic['chosen_empirical_coverage_pct']:.2f}% "
        f"(below={ic['below_interval_pct']:.1f}%, above={ic['above_interval_pct']:.1f}%)"
    )
    print("=" * 68)
    return data


if __name__ == "__main__":
    print_evaluation_report()
