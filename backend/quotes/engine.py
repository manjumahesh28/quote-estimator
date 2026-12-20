"""
Closest-match estimating engine (pure Python, no Django imports).

For a NEW project and a list of PAST quotations:
  1. Score each past quotation's similarity to the new project (0-100%).
  2. Pick the K closest (k-nearest neighbours).
  3. Adjust each match's cost/sqm to today's prices, the new quality tier and location.
  4. Blend the adjusted rates (closer matches weigh more).
  5. Give a range, a confidence level, and a Bill of Quantities in the firm's order.
"""
import math
from datetime import date

# Building types in the same family are partly similar
TYPE_FAMILY = {
    "villa": "residential", "residential_tower": "residential",
    "office": "commercial", "retail": "commercial",
    "hotel": "hospitality",
    "school": "institutional", "hospital": "institutional",
    "warehouse": "industrial",
    "interior_fitout": "fitout",
}

# Cost level of each quality tier (Standard = 1.0)
TIER_MULTIPLIER = {1: 0.80, 2: 1.00, 3: 1.30, 4: 1.70}

# Construction cost level by location (Dubai = 1.0)
LOCATION_FACTOR = {
    "dubai": 1.00, "abu dhabi": 1.03, "sharjah": 0.92, "ajman": 0.90,
    "ras al khaimah": 0.90, "fujairah": 0.93, "umm al quwain": 0.88, "al ain": 0.98,
}

# How much each attribute matters for "closeness" (total = 1.0)
WEIGHTS = {
    "building_type": 0.35,
    "area": 0.25,
    "quality": 0.20,
    "floors": 0.08,
    "location": 0.07,
    "recency": 0.05,
}

# The firm's required BOQ order. "Other" is shown only when the matches contain it.
CATEGORY_ORDER = [
    "fees",          # 1. Design & Consultancy Fees
    "prelims",       # 2. Preliminaries
    "substructure",  # 3. Substructure & Foundations
    "structure",     # 4. Superstructure
    "envelope",      # 5. Facade & Envelope
    "mep",           # 6. MEP Services
    "finishes",      # 7. Internal Finishes
    "external",      # 8. External Works
    "other",         # 9. Other
]
CATEGORY_TITLES = {
    "fees": "Design & Consultancy Fees",
    "prelims": "Preliminaries",
    "substructure": "Substructure & Foundations",
    "structure": "Superstructure",
    "envelope": "Facade & Envelope",
    "mep": "MEP Services",
    "finishes": "Internal Finishes",
    "external": "External Works",
    "other": "Other",
}


def location_factor(loc):
    return LOCATION_FACTOR.get((loc or "").strip().lower(), 1.0)


# ---------- Step 1: similarity ----------

def attribute_scores(new, past, year):
    """Each attribute scored 0..1 (1 = identical)."""
    # Building type: same = 1, same family = 0.5, different = 0
    if new["building_type"] == past["building_type"]:
        s_type = 1.0
    elif TYPE_FAMILY.get(new["building_type"]) == TYPE_FAMILY.get(past["building_type"]):
        s_type = 0.5
    else:
        s_type = 0.0

    # Area on a log scale: 4x bigger or smaller -> 0
    ratio = abs(math.log(float(new["area_sqm"]) / float(past["area_sqm"])))
    s_area = max(0.0, 1 - ratio / math.log(4))

    # Quality tier 1-4: each step apart loses 1/3
    s_quality = 1 - abs(int(new["quality_tier"]) - int(past["quality_tier"])) / 3

    # Floors on a log scale: 10x difference -> 0
    f_ratio = abs(math.log(max(1, new["floors"]) / max(1, past["floors"])))
    s_floors = max(0.0, 1 - f_ratio / math.log(10))

    # Location: same = 1, different = 0.5 (the price difference is corrected later)
    same_loc = new["location"].strip().lower() == past["location"].strip().lower()
    s_location = 1.0 if same_loc else 0.5

    # Recency: loses 10% per year, 10+ years old -> 0
    age = max(0, year - int(past["quote_year"]))
    s_recency = max(0.0, 1 - age / 10)

    return {
        "building_type": round(s_type, 3), "area": round(s_area, 3),
        "quality": round(s_quality, 3), "floors": round(s_floors, 3),
        "location": round(s_location, 3), "recency": round(s_recency, 3),
    }


def similarity(scores):
    return 100 * sum(scores[k] * w for k, w in WEIGHTS.items())


# ---------- Step 3: adjust a past rate to the new project ----------

def adjusted_rate(new, past, year, escalation):
    base_rate = float(past["total_cost"]) / float(past["area_sqm"])
    f_time = (1 + escalation) ** max(0, year - int(past["quote_year"]))
    f_tier = TIER_MULTIPLIER[int(new["quality_tier"])] / TIER_MULTIPLIER[int(past["quality_tier"])]
    f_loc = location_factor(new["location"]) / location_factor(past["location"])
    return {
        "original_rate": round(base_rate, 2),
        "time_factor": round(f_time, 4),
        "tier_factor": round(f_tier, 4),
        "location_factor": round(f_loc, 4),
        "adjusted_rate": round(base_rate * f_time * f_tier * f_loc, 2),
    }


# ---------- Step 5c: Bill of Quantities ----------

def build_boq(matches, est, area):
    """
    Bill of Quantities for the new project, in the firm's category order.

    Each item's share of the cost is averaged across the matches (weighted by closeness).
    Its quantity is the matches' average quantity per m2 multiplied by the new area.
    Items with no quantity (or unit "LS") are lump sums.
    Returns (boq, breakdown).
    """
    groups = {}
    total_w = 0.0
    for m in matches:
        items = m["items"]
        item_total = sum(float(i["amount"]) for i in items)
        if item_total <= 0:
            continue
        w = m["weight"]
        total_w += w
        for i in items:
            key = (i["category"], (i.get("item") or "").strip(), (i.get("unit") or "").strip())
            g = groups.setdefault(key, {
                "share": 0.0, "qty": 0.0, "qty_w": 0.0, "order": 0.0, "w": 0.0,
                "description": (i.get("description") or "").strip(),
            })
            g["share"] += w * float(i["amount"]) / item_total
            g["order"] += w * (i.get("sort_order") or 0)
            g["w"] += w
            if i.get("quantity") is not None and m["area_sqm"] > 0:
                g["qty"] += w * float(i["quantity"]) / m["area_sqm"]
                g["qty_w"] += w
    if total_w == 0:
        return [], []

    rows = {cat: [] for cat in CATEGORY_ORDER}
    for (cat, name, unit), g in groups.items():
        amount = round(est * g["share"] / total_w, 2)
        if g["qty_w"] > 0 and unit.upper() != "LS":
            quantity = round(g["qty"] / g["qty_w"] * area, 3)
            rate = round(amount / quantity, 2) if quantity else None
            row_unit = unit
        else:
            quantity, rate, row_unit = None, None, "LS"
        row = {
            "item": name or CATEGORY_TITLES[cat],
            "description": g["description"],
            "unit": row_unit,
            "quantity": quantity,
            "rate": rate,
            "amount": amount,
        }
        rows[cat].append((g["order"] / g["w"], row))

    boq, breakdown = [], []
    for number, cat in enumerate(CATEGORY_ORDER, start=1):
        lines = [row for _, row in sorted(rows[cat], key=lambda t: (t[0], t[1]["item"]))]
        if not lines:
            continue
        for n, row in enumerate(lines, start=1):
            row["code"] = f"{number}.{n:02d}"
        subtotal = round(sum(r["amount"] for r in lines), 2)
        percent = round(subtotal / est * 100, 1) if est else 0.0
        boq.append({
            "number": number, "category": cat, "title": CATEGORY_TITLES[cat],
            "subtotal": subtotal, "percent": percent, "items": lines,
        })
        breakdown.append({"category": cat, "title": CATEGORY_TITLES[cat],
                          "percent": percent, "amount": subtotal})
    return boq, breakdown


# ---------- Main function ----------

def estimate(new, past_quotations, k=3, escalation=0.04, vat_rate=0.05,
             year=None, min_similarity=40.0):
    if not past_quotations:
        raise ValueError("No past quotations to compare against.")
    if float(new["area_sqm"]) <= 0:
        raise ValueError("Area must be greater than zero.")

    year = year or date.today().year
    warnings = []

    # Steps 1-2: score all past quotations, keep the K closest
    scored = []
    for p in past_quotations:
        scores = attribute_scores(new, p, year)
        scored.append((similarity(scores), scores, p))
    scored.sort(key=lambda s: s[0], reverse=True)

    top = [s for s in scored if s[0] >= min_similarity][:k]
    if not top:
        top = scored[:k]
        warnings.append(f"No past quotation is {min_similarity:.0f}% similar or more. "
                        "Treat this estimate as indicative only.")
    elif len(top) < k:
        warnings.append(f"Only {len(top)} similar quotation(s) found (wanted {k}).")

    # Step 3: adjust each match's rate
    matches = []
    for sim, scores, p in top:
        matches.append({
            "reference": p["reference"],
            "project_name": p["project_name"],
            "building_type": p["building_type"],
            "location": p["location"],
            "area_sqm": float(p["area_sqm"]),
            "floors": p["floors"],
            "quality_tier": int(p["quality_tier"]),
            "quote_year": int(p["quote_year"]),
            "total_cost": float(p["total_cost"]),
            "similarity": round(sim, 1),
            "attribute_scores": scores,
            **adjusted_rate(new, p, year, escalation),
            "items": p.get("items") or [],
        })

    # Step 4: blend - weight = similarity squared, so closer matches count more
    raw = [m["similarity"] ** 2 for m in matches]
    for m, w in zip(matches, raw):
        m["weight"] = round(w / sum(raw), 4)

    rate = sum(m["adjusted_rate"] * m["weight"] for m in matches)
    est = rate * float(new["area_sqm"])

    # Step 5a: range from how much the matches disagree (min +/-5%), wider if matches are weak
    if len(matches) > 1:
        variance = sum(m["weight"] * (m["adjusted_rate"] - rate) ** 2 for m in matches)
        spread = math.sqrt(variance) / rate
    else:
        spread = 0.10
    best = matches[0]["similarity"]
    spread = min(max(spread, 0.05) + (100 - best) / 400, 0.40)

    # Step 5b: confidence
    if best >= 85 and len(matches) >= min(k, 3) and spread <= 0.12:
        confidence = "high"
    elif best >= 70:
        confidence = "medium"
    else:
        confidence = "low"

    # Step 5c: Bill of Quantities (every item, firm order) and the category breakdown
    boq, breakdown = build_boq(matches, est, float(new["area_sqm"]))
    if not boq:
        warnings.append("Matched quotations have no BOQ items, so there is no item breakdown.")

    for m in matches:
        m.pop("items")

    vat = est * vat_rate
    return {
        "estimated_cost": round(est, 2),
        "low_cost": round(est * (1 - spread), 2),
        "high_cost": round(est * (1 + spread), 2),
        "rate_per_sqm": round(rate, 2),
        "confidence": confidence,
        "vat": round(vat, 2),
        "total_with_vat": round(est + vat, 2),
        "matches": matches,
        "boq": boq,
        "breakdown": breakdown,
        "candidates_considered": len(past_quotations),
        "warnings": warnings,
    }
