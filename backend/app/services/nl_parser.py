"""Natural-language campaign brief & multi-intent revision command parser.

Works 100% deterministically with zero API keys required (transparent & reproducible),
and optionally enhances intent extraction using Gemini API when GEMINI_API_KEY is set.
"""

from __future__ import annotations

import json
import re
from typing import Any, Optional

from app.config import DEFAULT_BUDGET_INR, GEMINI_API_KEY, GEMINI_MODEL


def parse_inr_budget(text: str) -> Optional[int]:
    """Parse INR budgets like '10 lakhs', '₹6,00,000', '6L', '1.2 cr', '500k'."""
    low = text.lower().replace(",", "").replace("₹", " ").replace("rs.", " ").replace("rs ", " ")

    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:crore|crores|cr)\b", low)
    if m:
        return int(round(float(m.group(1)) * 10_000_000))

    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:lakh|lakhs|lac|lacs|l)\b", low)
    if m:
        return int(round(float(m.group(1)) * 100_000))

    m = re.search(r"(\d+(?:\.\d+)?)\s*(?:k|thousand)\b", low)
    if m:
        val = int(round(float(m.group(1)) * 1_000))
        if val >= 50_000:
            return val

    m = re.search(r"\b(\d{5,8})\b", low)
    if m:
        val = int(m.group(1))
        if 50_000 <= val <= 50_000_000:
            return val

    return None


def extract_creator_ids(text: str) -> list[str]:
    """Extract anonymized IDs like Creator_001 or creator 3."""
    found: list[str] = []
    for m in re.finditer(r"\bcreator[_\s-]?(\d{1,3})\b", text, re.IGNORECASE):
        cid = f"Creator_{int(m.group(1)):03d}"
        if cid not in found:
            found.append(cid)
    return found


def extract_campaign_brief(prompt: str, budget_override: Optional[int] = None) -> dict[str, Any]:
    """Extract structured product, audience, objectives, and budget from natural language."""
    text = prompt.strip()
    low = text.lower()

    parsed_budget = budget_override or parse_inr_budget(text) or DEFAULT_BUDGET_INR
    parsed_budget = int(max(50_000, min(50_000_000, parsed_budget)))

    product = "Consumer Brand Launch"
    for kw, label in [
        ("sunscreen", "Sunscreen / SPF Skincare"),
        ("skincare", "Skincare Product"),
        ("serum", "Skincare Serum"),
        ("moisturizer", "Daily Moisturizer"),
        ("cosmetic", "Cosmetics & Beauty Line"),
        ("makeup", "Makeup Collection"),
        ("shampoo", "Haircare / Shampoo"),
        ("perfume", "Fragrance / Perfume"),
        ("fitness", "Fitness & Wellness Brand"),
        ("protein", "Protein & Nutrition"),
        ("snack", "Healthy Snack Brand"),
        ("coffee", "Coffee / Beverage Brand"),
        ("fashion", "Fashion & Apparel"),
        ("sneaker", "Footwear / Sneakers"),
        ("phone", "Smartphone / Tech Gadget"),
        ("earbud", "Audio / Earbuds"),
        ("laptop", "Laptop / Tech Launch"),
        ("app", "Mobile App Launch"),
        ("edtech", "EdTech Platform"),
        ("course", "Online Course"),
    ]:
        if kw in low:
            product = label
            break

    audience = "Young Indian digital consumers"
    for kw, label in [
        ("college", "College students & Gen-Z (18–24)"),
        ("student", "Students & young adults (17–24)"),
        ("gen z", "Gen-Z digital-native audience"),
        ("gen-z", "Gen-Z digital-native audience"),
        ("teens", "Teenagers & campus audiences"),
        ("working professional", "Urban working professionals (24–35)"),
        ("women", "Young urban women"),
        ("men", "Young urban men"),
        ("parent", "Young parents & families"),
        ("gamer", "Gamers & tech enthusiasts"),
        ("runner", "Fitness & running enthusiasts"),
        ("traveler", "Young travelers & explorers"),
    ]:
        if kw in low:
            audience = label
            break

    objectives: list[str] = []
    if any(w in low for w in ["launch", "awareness", "reach", "buzz", "discover"]):
        objectives.append("Launch awareness & qualified reach")
    if any(w in low for w in ["engagement", "comment", "community", "trust", "authentic"]):
        objectives.append("High engagement & creator trust")
    if any(w in low for w in ["sale", "conversion", "roi", "purchase", "revenue", "budget"]):
        objectives.append("Cost-efficient ROI & safe spend")
    if not objectives:
        objectives = [
            "Launch awareness & qualified reach",
            "High engagement & audience fit",
            "Low brand-safety risk",
        ]

    cat_keywords = [
        kw for kw in [
            "sunscreen", "skincare", "beauty", "spf", "college", "student",
            "summer", "fitness", "fashion", "tech", "food", "travel", "education",
            "gaming", "comedy", "lifestyle", "routine",
        ] if kw in low
    ]

    parser_mode = "deterministic_nlp"

    if GEMINI_API_KEY:
        try:
            import httpx

            url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_API_KEY}"
            sys_prompt = (
                "Extract JSON with keys: product (string), audience (string), "
                "objectives (list of 2-3 short strings), budget_inr (integer or null). "
                "Return ONLY valid JSON, no markdown.\n"
                f"Campaign prompt: {text}"
            )
            r = httpx.post(
                url,
                json={"contents": [{"parts": [{"text": sys_prompt}]}]},
                timeout=8.0,
            )
            if r.status_code == 200:
                raw_out = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                raw_out = raw_out.strip("`").replace("json\n", "", 1).strip()
                parsed = json.loads(raw_out)
                product = str(parsed.get("product") or product)
                audience = str(parsed.get("audience") or audience)
                if isinstance(parsed.get("objectives"), list) and parsed["objectives"]:
                    objectives = [str(o) for o in parsed["objectives"][:4]]
                if budget_override is None and parsed.get("budget_inr"):
                    bval = int(parsed["budget_inr"])
                    if 50_000 <= bval <= 50_000_000:
                        parsed_budget = bval
                parser_mode = f"gemini_api ({GEMINI_MODEL})"
        except Exception:
            parser_mode = "deterministic_nlp (gemini_fallback)"

    return {
        "raw_prompt": text,
        "product": product,
        "audience": audience,
        "objectives": objectives,
        "budget_inr": parsed_budget,
        "category_keywords": cat_keywords,
        "parser_mode": parser_mode,
    }


def _extract_clause_actions(clause: str) -> tuple[list[str], list[str], bool]:
    """Extract include/exclude creator IDs from a single clause."""
    low = clause.lower()
    ids = extract_creator_ids(clause)
    excludes: list[str] = []
    includes: list[str] = []
    implicit_exclude = False

    if any(w in low for w in ["remove", "exclude", "drop", "skip", "kick", "don't use", "dont use"]):
        if ids:
            excludes.extend(ids)
        else:
            implicit_exclude = True
    elif any(w in low for w in ["add ", "include", "pin ", "keep ", "restore"]):
        includes.extend(ids)
    return includes, excludes, implicit_exclude


def parse_chat_command(message: str) -> dict[str, Any]:
    """Classify a follow-up command and extract single or compound state mutations.

    Supports multi-intent prompts such as:
    - "Reduce my budget to 6 lakhs and remove Creator_052"
    - "Cut budget to 6L, pin Creator_010, and focus on engagement"
    """
    low = message.lower().strip()
    all_creators = extract_creator_ids(message)
    budget = parse_inr_budget(message)

    # Read-only intents take priority when explicitly asking a question/comparison
    if any(w in low for w in ["compare", "difference between", "vs ", "versus", "two plans"]):
        return {
            "intent": "compare_plans",
            "is_mutation": False,
            "budget_inr": None,
            "strategy": None,
            "include_creators": [],
            "exclude_creators": [],
            "implicit_exclude_last": False,
            "target_creators": all_creators,
            "compare_budget": budget,
        }
    if any(w in low for w in ["why did you reject", "why reject", "why not", "why was", "excluded", "flagged"]):
        return {
            "intent": "explain_rejection",
            "is_mutation": False,
            "budget_inr": None,
            "strategy": None,
            "include_creators": [],
            "exclude_creators": [],
            "implicit_exclude_last": False,
            "target_creators": all_creators,
            "compare_budget": None,
        }
    if any(w in low for w in ["why did you select", "why select", "why pick", "why recommend", "why this", "explain "]):
        return {
            "intent": "explain_selection",
            "is_mutation": False,
            "budget_inr": None,
            "strategy": None,
            "include_creators": [],
            "exclude_creators": [],
            "implicit_exclude_last": False,
            "target_creators": all_creators,
            "compare_budget": None,
        }

    # Split compound sentences on "and", ",", ";" to parse multi-intent creator actions accurately
    clauses = re.split(r"(?:\band\b|[,;])+", message, flags=re.IGNORECASE)
    include_creators: list[str] = []
    exclude_creators: list[str] = []
    implicit_exclude_last = False

    for cl in clauses:
        inc, exc, imp = _extract_clause_actions(cl)
        for cid in inc:
            if cid not in include_creators:
                include_creators.append(cid)
        for cid in exc:
            if cid not in exclude_creators:
                exclude_creators.append(cid)
        if imp:
            implicit_exclude_last = True

    # Detect strategy shift independently so it combines with budget/exclude commands
    strategy: Optional[str] = None
    if any(w in low for w in ["affordable", "cheaper", "lower cost", "save money", "cost effective", "more creators"]):
        strategy = "affordable"
    elif any(w in low for w in ["better engagement", "higher engagement", "most engaging", "engagement focus", "focus on engagement", "max engagement"]):
        strategy = "max_engagement"
    elif any(w in low for w in ["max reach", "maximum reach", "more views", "highest views", "most views"]):
        strategy = "max_reach"
    elif any(w in low for w in ["safer", "low risk", "lowest risk", "brand safe", "trustworthy", "reliable"]):
        strategy = "low_risk"
    elif any(w in low for w in ["balanced", "reset strategy", "default strategy"]):
        strategy = "balanced"

    # Only treat budget as a mutation when accompanied by budget/change verbs or standalone amount
    has_budget_intent = budget is not None and any(
        w in low for w in [
            "budget", "reduce", "cut", "increase", "raise", "set",
            "change", "spend", "make it", "with", "drop to", "lower to", "up to",
        ]
    )
    if budget is not None and not has_budget_intent and not include_creators and not exclude_creators and not strategy:
        has_budget_intent = True

    mutation_budget = budget if has_budget_intent else None
    is_mutation = bool(
        mutation_budget is not None
        or strategy is not None
        or include_creators
        or exclude_creators
        or implicit_exclude_last
    )

    mutation_kinds = sum([
        mutation_budget is not None,
        strategy is not None,
        bool(include_creators),
        bool(exclude_creators or implicit_exclude_last),
    ])

    if mutation_kinds > 1:
        intent = "multi_update"
    elif exclude_creators or implicit_exclude_last:
        intent = "exclude_creator"
    elif include_creators:
        intent = "include_creator"
    elif strategy is not None:
        intent = "change_strategy"
    elif mutation_budget is not None:
        intent = "change_budget"
    else:
        intent = "general_question"

    return {
        "intent": intent,
        "is_mutation": is_mutation,
        "budget_inr": mutation_budget,
        "strategy": strategy,
        "include_creators": include_creators,
        "exclude_creators": exclude_creators,
        "implicit_exclude_last": implicit_exclude_last,
        "target_creators": all_creators,
        "compare_budget": None,
    }
