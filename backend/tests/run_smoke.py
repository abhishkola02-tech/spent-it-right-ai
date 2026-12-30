"""Standalone verification script (works with or without pytest installed)."""

from __future__ import annotations

import json
import time

from fastapi.testclient import TestClient

from app.agents.campaign_auditor import campaign_auditor
from app.agents.campaign_planner import planner
from app.agents.trend_scout import trend_scout
from app.config import METRICS_PATH, MODEL_ARTIFACT_PATH
from app.main import app
from app.ml.predict import predictor
from app.services.nl_parser import parse_chat_command, parse_inr_budget


def main() -> None:
    t0 = time.time()

    # 1. Parsers
    assert parse_inr_budget("budget of 10 lakhs") == 1_000_000
    assert parse_inr_budget("reduce to 6L") == 600_000
    assert parse_inr_budget("₹12,50,000 campaign") == 1_250_000
    assert parse_inr_budget("spend 1.5 cr") == 15_000_000
    assert parse_chat_command("Remove Creator_003")["exclude_creators"] == ["Creator_003"]
    assert parse_chat_command("Find creators with better engagement")["strategy"] == "max_engagement"
    assert parse_chat_command("Show me a more affordable campaign")["strategy"] == "affordable"
    print("[PASS] Natural language & INR budget parser")

    # 2. Artifacts & metrics
    assert MODEL_ARTIFACT_PATH.exists() and METRICS_PATH.exists()
    metrics = json.loads(METRICS_PATH.read_text(encoding="utf-8"))
    assert "strict chronological" in metrics["split"]["method"].lower()
    print(f"[PASS] Model artifacts ready ({metrics['best_model_name']}, test={metrics['split']['test_rows']} rows)")

    # 3. Single prediction interval ordering
    roster = planner.get_creator_roster()
    pred = predictor.predict_for_creator(str(roster.iloc[0]["creator_id"]))
    assert pred["predicted_views"]["low"] <= pred["predicted_views"]["expected"] <= pred["predicted_views"]["high"]
    print("[PASS] Predictor interval ordering")

    # 4. Trend Scout + Auditor
    tr = trend_scout.analyze("sunscreen skincare for college students")
    aud = campaign_auditor.audit_all(tr["relevance_by_category"], "sunscreen")
    print(f"[PASS] Trend Scout ({len(tr['topics'])} topics) + Campaign Auditor ({aud['headline']})")

    # 5. FastAPI full lifecycle via TestClient
    client = TestClient(app)
    h = client.get("/health")
    assert h.status_code == 200 and h.json()["ml_model_ready"] is True
    print(f"[PASS] /health -> {h.json()}")

    tc = time.time()
    r = client.post("/api/campaigns", json={
        "raw_prompt": "We are launching a sunscreen brand for college students with a budget of 10 lakhs.",
        "strategy": "balanced",
    })
    assert r.status_code == 200, r.text
    c1 = r.json()
    cid = c1["id"]
    m1 = c1["metrics"]
    bc = c1["baseline_comparison"]
    assert m1["allocated_budget_inr"] <= 1_000_000
    assert all(x["audit_status"] != "Flagged" for x in c1["recommendations"])
    print(
        f"[PASS] POST /api/campaigns (10L) in {time.time()-tc:.2f}s | "
        f"alloc=₹{m1['allocated_budget_inr']:,} | creators={m1['recommended_creator_count']} | "
        f"views={m1['predicted_views_expected']:,.0f} | eng={m1['predicted_engagements']:,.0f} | "
        f"vs_baseline={bc['views_delta_pct']:+.1f}% views, {bc['audit_delta_points']:+.1f} audit pts | "
        f"conflicts={len(c1['conflicts'])}"
    )

    t2 = time.time()
    r2 = client.post(f"/api/campaigns/{cid}/chat", json={"message": "Reduce my budget to 6 lakhs"})
    assert r2.status_code == 200, r2.text
    c2 = r2.json()
    assert c2["metrics"]["total_budget_inr"] == 600_000
    assert c2["metrics"]["allocated_budget_inr"] <= 600_000
    print(
        f"[PASS] NL budget cut to 6L in {time.time()-t2:.2f}s | "
        f"alloc=₹{c2['metrics']['allocated_budget_inr']:,} | creators={c2['metrics']['recommended_creator_count']} | "
        f"views={c2['metrics']['predicted_views_expected']:,.0f}"
    )

    drop = c2["recommendations"][0]["creator_id"]
    r3 = client.post(f"/api/campaigns/{cid}/chat", json={"message": f"Remove {drop}"})
    assert r3.status_code == 200
    c3 = r3.json()
    assert drop not in [x["creator_id"] for x in c3["recommendations"]]
    print(f"[PASS] NL remove {drop} -> remaining={c3['metrics']['recommended_creator_count']}")

    r4 = client.post(f"/api/campaigns/{cid}/chat", json={"message": "Find creators with better engagement"})
    assert r4.status_code == 200
    c4 = r4.json()
    assert c4["strategy"] == "max_engagement"
    print(f"[PASS] NL strategy shift -> {c4['strategy']} (ER={c4['metrics']['blended_engagement_rate']*100:.2f}%)")

    # 5b. Multi-intent compound NL command (budget + creator removal in one prompt)
    drop2 = c4["recommendations"][0]["creator_id"]
    rm = client.post(f"/api/campaigns/{cid}/chat", json={"message": f"Reduce budget to 7 lakhs and remove {drop2}"})
    assert rm.status_code == 200, rm.text
    cm = rm.json()
    assert cm["metrics"]["total_budget_inr"] == 700_000
    assert cm["metrics"]["allocated_budget_inr"] <= 700_000
    assert drop2 not in [x["creator_id"] for x in cm["recommendations"]]
    print(f"[PASS] Multi-intent NL -> 7L + removed {drop2} in one call")

    # 5c. Full rejection lookup (even creators outside top 25 rejected list)
    far_creator = next(iter(cm["rejection_lookup"].keys()))
    rr = client.post(f"/api/campaigns/{cid}/chat", json={"message": f"Why did you reject {far_creator}?"})
    assert rr.status_code == 200 and far_creator in rr.json()["chat_history"][-1]["text"]
    print(f"[PASS] Full rejection lookup works for {far_creator} ({len(cm['rejection_lookup'])} tracked)")

    r5 = client.post(f"/api/campaigns/{cid}/compare", json={
        "budget_a": 1_000_000, "strategy_a": "balanced",
        "budget_b": 600_000, "strategy_b": "affordable",
    })
    assert r5.status_code == 200
    print(f"[PASS] POST /compare -> deltas={r5.json()['deltas']}")

    r6 = client.post(f"/api/campaigns/{cid}/approve", json={
        "approved_by": "Hackathon Judge",
        "notes": "Verified",
        "acknowledged_disclaimers": True,
    })
    assert r6.status_code == 200 and r6.json()["status"] == "approved"

    # 5d. Approved campaign lock guard (409 on mutations, 200 on read-only questions, /reopen unlocks)
    assert client.patch(f"/api/campaigns/{cid}", json={"budget_inr": 500_000}).status_code == 409
    assert client.post(f"/api/campaigns/{cid}/chat", json={"message": "Reduce budget to 5 lakhs"}).status_code == 409
    assert client.post(f"/api/campaigns/{cid}/chat", json={"message": f"Why did you reject {far_creator}?"}).status_code == 200
    ro = client.post(f"/api/campaigns/{cid}/reopen")
    assert ro.status_code == 200 and ro.json()["status"] == "draft"
    print("[PASS] Approved lock guard (409 on edits, 200 on read-only Why, /reopen unlocks)")

    # 6. Multi-budget stress test
    for b in [250_000, 600_000, 1_000_000, 1_500_000]:
        p = planner.build_plan("sunscreen college", budget_inr=b, strategy="balanced")
        assert p["metrics"]["allocated_budget_inr"] <= b
        assert p["metrics"]["remaining_budget_inr"] == b - p["metrics"]["allocated_budget_inr"]
    print("[PASS] Budget hard-cap stress test (2.5L, 6L, 10L, 15L)")

    # 7. Secondary routes & cleanup
    assert client.get("/api/model/metrics").status_code == 200
    assert client.get("/api/influencers?limit=5").status_code == 200
    assert client.post("/api/agents/run", json={"agent": "all"}).status_code == 200
    assert client.delete(f"/api/campaigns/{cid}").status_code == 200
    print(f"[PASS] ALL SECONDARY ROUTES & CLEANUP OK — TOTAL TIME {time.time()-t0:.2f}s")


if __name__ == "__main__":
    main()
