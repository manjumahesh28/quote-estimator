"""
Generates sample_quotations.csv: 45 made-up UAE past quotations, each with a full BOQ.

Run from the backend folder:   python quotes/sample_data/make_sample_csv.py
The numbers are invented for demonstration - replace them with the firm's real quotations.
"""
import csv
import random
from pathlib import Path

random.seed(7)
OUT = Path(__file__).with_name("sample_quotations.csv")

# type: (label, base AED/m2 in 2024, Standard tier, Dubai, area range, floor range)
BUILDINGS = {
    "villa": ("Villa", 4500, (450, 900), (2, 3)),
    "residential_tower": ("Residential Tower", 5200, (6000, 18000), (12, 35)),
    "office": ("Office Building", 5000, (3000, 12000), (6, 20)),
    "retail": ("Retail Mall", 4300, (4000, 15000), (2, 4)),
    "warehouse": ("Warehouse", 1800, (2000, 10000), (1, 2)),
    "school": ("School", 4600, (3000, 9000), (2, 3)),
    "hospital": ("Medical Centre", 7000, (1500, 6000), (2, 5)),
    "hotel": ("Hotel", 6200, (5000, 16000), (6, 18)),
    "interior_fitout": ("Office Fit-out", 2200, (300, 2000), (1, 1)),
}
TIER_MULTIPLIER = {1: 0.80, 2: 1.00, 3: 1.30, 4: 1.70}
LOCATION_FACTOR = {"Dubai": 1.00, "Abu Dhabi": 1.03, "Sharjah": 0.92, "Ajman": 0.90,
                   "Ras Al Khaimah": 0.90, "Al Ain": 0.98}
LOCATIONS = ["Dubai", "Dubai", "Dubai", "Abu Dhabi", "Abu Dhabi", "Sharjah", "Ajman",
             "Ras Al Khaimah", "Al Ain"]
PLACES = ["Al Barsha", "Jumeirah", "Business Bay", "Al Reem", "Yas Island", "Saadiyat",
          "Khalifa City", "Al Khawaneej", "Dubai Marina", "Al Nahda", "MBZ City", "Al Jimi"]
CLIENTS = ["Private client", "Developer A", "Developer B", "Developer C", "Government entity"]

CATEGORY_ORDER = ["fees", "prelims", "substructure", "structure", "envelope",
                  "mep", "finishes", "external", "other"]
CATEGORY_SHARE = {"fees": 0.06, "prelims": 0.08, "substructure": 0.12, "structure": 0.22,
                  "envelope": 0.13, "mep": 0.17, "finishes": 0.15, "external": 0.05, "other": 0.02}

# (item, description, unit, quantity per m2 or None for lump sum, weight within category)
ITEMS = {
    "fees": [
        ("Architectural design fees", "Concept to tender design and drawings", "LS", None, 45),
        ("Structural engineering fees", "Structural design and calculations", "LS", None, 20),
        ("MEP consultancy fees", "MEP design and coordination", "LS", None, 20),
        ("Project management fees", "Contract administration and site visits", "LS", None, 15),
    ],
    "prelims": [
        ("Site establishment and offices", "Site offices, stores, welfare", "LS", None, 20),
        ("Temporary works and hoarding", "Hoarding, scaffolding, temporary access", "LS", None, 15),
        ("Site supervision staff", "Site engineer, foreman, safety officer", "LS", None, 30),
        ("Insurances and bonds", "CAR insurance, performance bond", "LS", None, 15),
        ("Plant and equipment hire", "Cranes, hoists, generators", "LS", None, 12),
        ("Site cleaning and utilities", "Water, power and cleaning", "LS", None, 8),
    ],
    "substructure": [
        ("Excavation", "Bulk excavation and disposal", "m3", 0.9, 12),
        ("Blinding concrete C15", "50mm blinding to formation", "m3", 0.05, 6),
        ("Reinforced concrete C40 (foundations)", "Raft, pad or strip foundations", "m3", 0.35, 30),
        ("Steel reinforcement (foundations)", "High-yield bar, fixed in place", "kg", 24, 30),
        ("Formwork to foundations", "Plywood formwork to edges", "m2", 0.5, 8),
        ("Waterproofing to foundations", "Membrane to basement and retaining walls", "m2", 0.4, 14),
    ],
    "structure": [
        ("Ready-mix concrete C40 (slabs, beams, columns)", "Supply, pump and place", "m3", 0.22, 25),
        ("Steel reinforcement (superstructure)", "High-yield bar, fixed in place", "kg", 42, 30),
        ("Formwork (slabs, beams, columns)", "Props and soffit formwork", "m2", 1.1, 20),
        ("Blockwork partitions", "200mm hollow blocks", "m2", 0.9, 15),
        ("Structural steelwork", "Canopies and roof framing", "kg", 4, 10),
    ],
    "envelope": [
        ("Curtain wall and glazing", "Unitised glazing system", "m2", 0.35, 30),
        ("Aluminium composite cladding", "ACP cladding with sub-frame", "m2", 0.6, 25),
        ("Roof waterproofing and finishes", "Membrane and screed to roof", "m2", 0.25, 15),
        ("External wall insulation", "Insulation and render to walls", "m2", 0.6, 18),
        ("Parapets and roof railings", "Balustrade and parapet works", "m", 0.12, 12),
    ],
    "mep": [
        ("Electrical installation (power and lighting)", "Cabling, distribution boards, lighting", "LS", None, 28),
        ("HVAC system (chillers, AHUs, ductwork)", "Full air-conditioning installation", "LS", None, 32),
        ("Plumbing and drainage", "Water supply, drainage and sanitary", "LS", None, 14),
        ("Fire fighting and fire alarm", "Sprinklers, detection and alarm", "LS", None, 12),
        ("Lifts and vertical transport", "Passenger and service lifts", "LS", None, 10),
        ("BMS and low-voltage systems", "Building management and data", "LS", None, 4),
    ],
    "finishes": [
        ("Floor tiles and stone", "Porcelain tiles and stone to floors", "m2", 0.9, 25),
        ("Wall tiles to wet areas", "Ceramic tiles to bathrooms", "m2", 0.3, 8),
        ("Wall painting", "Emulsion paint, two coats", "m2", 2.0, 15),
        ("Suspended ceilings", "Gypsum and acoustic ceilings", "m2", 0.8, 20),
        ("Joinery and kitchens", "Built-in wardrobes and kitchen units", "LS", None, 15),
        ("Sanitary ware and fittings", "WCs, basins, showers, taps", "LS", None, 10),
        ("Internal doors and ironmongery", "Doors, frames and hardware", "nos", 0.03, 7),
    ],
    "external": [
        ("Landscaping and paving", "Soft and hard landscape", "m2", 0.4, 40),
        ("Boundary wall and gates", "Perimeter wall, gates and fencing", "m", 0.2, 25),
        ("External drainage and utilities", "Services connections and drainage", "LS", None, 35),
    ],
    "other": [
        ("Contingency", "Allowance for unforeseen works", "LS", None, 60),
        ("Provisional sums", "Allowances for specialist items", "LS", None, 40),
    ],
}

HEADER = ["reference", "project_name", "client", "building_type", "location", "area_sqm",
          "floors", "quality_tier", "quote_year", "total_cost", "notes", "category", "item",
          "description", "unit", "quantity", "rate", "amount"]


def make_quote(n):
    btype = random.choice(list(BUILDINGS))
    label, base, area_rng, floor_rng = BUILDINGS[btype]
    year = random.choice([2021, 2022, 2023, 2024, 2025, 2026])
    tier = random.choices([1, 2, 3, 4], weights=[1, 3, 3, 1])[0]
    location = random.choice(LOCATIONS)
    area = round(random.uniform(*area_rng))
    floors = random.randint(*floor_rng)
    name = f"{random.choice(PLACES)} {label}"
    rate = (base * TIER_MULTIPLIER[tier] * LOCATION_FACTOR[location]
            * 1.04 ** (year - 2024) * random.uniform(0.9, 1.1))
    total = round(rate * area, 2)
    reference = f"Q{year}-{n:03d}"

    shares = dict(CATEGORY_SHARE)
    if btype == "interior_fitout":
        shares.update(substructure=0.01, structure=0.03, envelope=0.02)
    if random.random() < 0.6:          # not every quotation has an "Other" section
        shares.pop("other")
    shares = {c: s * random.uniform(0.9, 1.1) for c, s in shares.items()}
    norm = sum(shares.values())

    lines = []
    for cat in CATEGORY_ORDER:
        if cat not in shares:
            continue
        cat_amount = total * shares[cat] / norm
        wsum = sum(item[4] for item in ITEMS[cat])
        for item, desc, unit, per_sqm, weight in ITEMS[cat]:
            amount = round(cat_amount * weight / wsum, 2)
            quantity = rate_val = None
            if per_sqm is not None:
                quantity = round(per_sqm * area * random.uniform(0.95, 1.05), 3)
                rate_val = round(amount / quantity, 2)
            lines.append({"category": cat, "item": item, "description": desc, "unit": unit,
                          "quantity": quantity, "rate": rate_val, "amount": amount})

    # Make the lines add up to the quotation total exactly (absorb rounding in the last line)
    lines[-1]["amount"] = round(lines[-1]["amount"] + total - sum(l["amount"] for l in lines), 2)

    rows = []
    for line in lines:
        rows.append({
            "reference": reference, "project_name": name,
            "client": random.choice(CLIENTS), "building_type": btype, "location": location,
            "area_sqm": area, "floors": floors, "quality_tier": tier, "quote_year": year,
            "total_cost": total, "notes": "", **line,
        })
    return rows


def main():
    rows = []
    for n in range(1, 46):
        rows.extend(make_quote(n))
    with OUT.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=HEADER)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: ("" if row.get(k) is None else row[k]) for k in HEADER})
    print(f"Wrote {OUT.name}: 45 quotations, {len(rows)} BOQ lines")


if __name__ == "__main__":
    main()
