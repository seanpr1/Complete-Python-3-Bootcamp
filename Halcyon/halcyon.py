from dataclasses import dataclass, field, asdict
from datetime import date
from typing import Optional
import json
import os

# ── Package Tiers ─────────────────────────────────────────────────────────────

PACKAGE_TIERS = {
    "basic": {
        "name": "Basic",
        "price_monthly": 99,
        "description": "Quarterly inspections + seasonal checklists",
        "includes": ["seasonal", "annual"],
    },
    "standard": {
        "name": "Standard",
        "price_monthly": 179,
        "description": "Monthly check-ins + all seasonal and annual tasks",
        "includes": ["monthly", "seasonal", "annual"],
    },
    "premium": {
        "name": "Premium",
        "price_monthly": 299,
        "description": "Full-service: weekly, monthly, and seasonal with priority contractor coordination",
        "includes": ["weekly", "monthly", "quarterly", "seasonal", "annual"],
    },
}

# ── Task Library ──────────────────────────────────────────────────────────────

TASKS = [
    # SAFETY
    dict(id="smoke_co_test", name="Smoke & CO Detector Test", category="safety",
         description="Test all smoke and carbon monoxide detectors, replace batteries as needed.",
         frequency="monthly", seasons=["spring", "summer", "fall", "winter"],
         requires_license=False, license_type=None, estimated_hours=0.25, risk_weight=10,
         tip="Replace detectors older than 10 years (smoke) or 5-7 years (CO)."),
    dict(id="fire_extinguisher", name="Fire Extinguisher Check", category="safety",
         description="Verify pressure gauge is in green zone, check for visible damage or expiration.",
         frequency="annual", seasons=["spring"],
         requires_license=False, license_type=None, estimated_hours=0.25, risk_weight=8,
         tip="Extinguishers have expiration dates — check the label."),
    # ELECTRICAL
    dict(id="gfci_test", name="GFCI Outlet Test", category="electrical",
         description="Test all GFCI outlets in bathrooms, kitchen, garage, and exterior.",
         frequency="monthly", seasons=["spring", "summer", "fall", "winter"],
         requires_license=False, license_type=None, estimated_hours=0.25, risk_weight=7,
         tip="Press TEST then RESET — should trip and restore power."),
    dict(id="panel_inspect", name="Electrical Panel Inspection", category="electrical",
         description="Check for tripped breakers, heat signs, corrosion, and proper labeling.",
         frequency="annual", seasons=["spring"],
         requires_license=True, license_type="electrical", estimated_hours=1.5, risk_weight=9,
         tip="Any scorching or burning smell = call a licensed electrician immediately."),
    # HVAC
    dict(id="hvac_filter", name="HVAC Filter Replacement", category="hvac",
         description="Replace air filter — 1-3 inch filters monthly, 4-5 inch every 6-12 months.",
         frequency="monthly", seasons=["spring", "summer", "fall", "winter"],
         requires_license=False, license_type=None, estimated_hours=0.25, risk_weight=5,
         tip="Note the filter size on your phone so reordering is quick."),
    dict(id="hvac_service", name="HVAC Annual Tune-Up", category="hvac",
         description="Professional service: coils, refrigerant, electrical connections, thermostat calibration.",
         frequency="annual", seasons=["spring"],
         requires_license=True, license_type="hvac", estimated_hours=2.0, risk_weight=9,
         tip="Schedule before summer — HVAC techs book out 4-6 weeks in June/July."),
    # ROOF
    dict(id="roof_inspect", name="Roof Visual Inspection", category="roof",
         description="Check for missing/damaged shingles, sagging, moss growth, and flashing condition.",
         frequency="seasonal", seasons=["spring", "fall"],
         requires_license=False, license_type=None, estimated_hours=0.5, risk_weight=8,
         tip="Binoculars from the ground work fine — no need to climb."),
    dict(id="gutter_clean", name="Gutter Cleaning", category="roof",
         description="Remove debris, check drainage, verify gutters are securely attached.",
         frequency="seasonal", seasons=["spring", "fall"],
         requires_license=False, license_type=None, estimated_hours=2.0, risk_weight=6,
         tip="Downspout extensions should direct water 4+ feet from the foundation."),
    # PLUMBING
    dict(id="leak_check", name="Plumbing Leak Inspection", category="plumbing",
         description="Check under sinks, around toilets, and water heater connections for leaks or corrosion.",
         frequency="monthly", seasons=["spring", "summer", "fall", "winter"],
         requires_license=False, license_type=None, estimated_hours=0.5, risk_weight=7,
         tip="Turn off all fixtures and watch the water meter — any movement means a hidden leak."),
    dict(id="water_heater_flush", name="Water Heater Flush", category="plumbing",
         description="Flush sediment buildup to extend lifespan and maintain heating efficiency.",
         frequency="annual", seasons=["fall"],
         requires_license=False, license_type=None, estimated_hours=1.0, risk_weight=6,
         tip="Turn off the heating element or gas 2 hours before flushing."),
    dict(id="winterize", name="Winterize Exterior Plumbing", category="plumbing",
         description="Disconnect hoses, shut off exterior faucets, insulate exposed pipes.",
         frequency="seasonal", seasons=["fall"],
         requires_license=False, license_type=None, estimated_hours=1.0, risk_weight=8,
         tip="Burst pipes average $15,000 in damage — don't skip this one."),
    # STRUCTURAL
    dict(id="foundation_check", name="Foundation & Drainage Inspection", category="structural",
         description="Look for cracks, efflorescence, and water pooling near the foundation.",
         frequency="seasonal", seasons=["spring", "fall"],
         requires_license=False, license_type=None, estimated_hours=1.0, risk_weight=9,
         tip="Grade should slope away from the home at 6 inches over 10 feet."),
    dict(id="caulk_seals", name="Caulk & Weatherstripping", category="exterior",
         description="Inspect and re-caulk windows, doors, and exterior penetrations.",
         frequency="annual", seasons=["fall"],
         requires_license=False, license_type=None, estimated_hours=3.0, risk_weight=5,
         tip="Prevents air infiltration and moisture intrusion — pays back in lower energy bills."),
    # PEST
    dict(id="pest_inspect", name="Pest & Termite Inspection", category="pest",
         description="Check for termite damage, rodent entry points, and ant trails.",
         frequency="seasonal", seasons=["spring", "summer"],
         requires_license=False, license_type=None, estimated_hours=1.0, risk_weight=7,
         tip="Focus on wood-to-soil contact, attic, crawlspace, and garage perimeter."),
    # APPLIANCES
    dict(id="dryer_vent", name="Dryer Vent Cleaning", category="appliances",
         description="Clean lint from dryer vent duct — a leading cause of house fires.",
         frequency="annual", seasons=["fall"],
         requires_license=False, license_type=None, estimated_hours=1.0, risk_weight=8,
         tip="Disconnect the duct and clean from both ends using a vent brush kit."),
    dict(id="fridge_coils", name="Refrigerator Coil Cleaning", category="appliances",
         description="Vacuum condenser coils to maintain efficiency and extend appliance life.",
         frequency="annual", seasons=["spring"],
         requires_license=False, license_type=None, estimated_hours=0.5, risk_weight=3,
         tip="Coils are usually under or behind the unit — unplug before cleaning."),
]

TASKS_BY_ID = {t["id"]: t for t in TASKS}

# ── Data Classes ──────────────────────────────────────────────────────────────

@dataclass
class Property:
    address: str
    city: str
    state: str
    sqft: int
    year_built: int
    roof_type: str    # shingle | tile | flat | metal
    hvac_type: str    # central | mini-split | window-unit
    notes: str = ""

@dataclass
class Customer:
    name: str
    email: str
    phone: str
    prop: Property
    package_tier: str           # basic | standard | premium
    start_date: str = field(default_factory=lambda: str(date.today()))
    discount_pct: float = 0.0   # 0.30 = 30% off
    promo_notes: str = ""

@dataclass
class TaskRecord:
    task_id: str
    customer_name: str
    season: str
    year: int
    completed: bool = False
    completed_date: Optional[str] = None
    completed_by: str = ""
    passed: bool = False
    notes: str = ""
    cost: float = 0.0

# ── Core Logic ────────────────────────────────────────────────────────────────

def current_season() -> str:
    m = date.today().month
    if m in [3, 4, 5]:   return "spring"
    if m in [6, 7, 8]:   return "summer"
    if m in [9, 10, 11]: return "fall"
    return "winter"

def tasks_for_package(tier: str, season: str = None) -> list:
    if tier not in PACKAGE_TIERS:
        raise ValueError(f"Unknown tier '{tier}'. Choose: {list(PACKAGE_TIERS)}")
    included = PACKAGE_TIERS[tier]["includes"]
    season = season or current_season()
    result = []
    for t in TASKS:
        freq = t["frequency"]
        if freq in ["weekly", "monthly", "quarterly"] and freq in included:
            result.append(t)
        elif freq in ["seasonal", "annual"] and freq in included and season in t["seasons"]:
            result.append(t)
    return result

def pricing(customer: Customer) -> dict:
    pkg = PACKAGE_TIERS[customer.package_tier]
    base = pkg["price_monthly"]
    disc = round(base * customer.discount_pct, 2)
    final = round(base - disc, 2)
    return {
        "tier": pkg["name"],
        "base_monthly": base,
        "discount_pct": customer.discount_pct * 100,
        "discount_amount": disc,
        "final_monthly": final,
        "annual_value": round(final * 12, 2),
    }

def home_health_score(customer: Customer, records: list, season: str = None) -> dict:
    season = season or current_season()
    applicable = tasks_for_package(customer.package_tier, season)
    if not applicable:
        return {"score": 100, "grade": "A", "categories": {}, "overdue": [], "done": [], "season": season}

    total_weight = sum(t["risk_weight"] for t in applicable)
    done_ids = {r.task_id for r in records if r.completed and r.passed}
    earned = sum(t["risk_weight"] for t in applicable if t["id"] in done_ids)
    score = round((earned / total_weight) * 100)

    if score >= 90:   grade = "A"
    elif score >= 80: grade = "B"
    elif score >= 70: grade = "C"
    elif score >= 60: grade = "D"
    else:             grade = "F"

    categories = {}
    for t in applicable:
        cat = t["category"]
        if cat not in categories:
            categories[cat] = {"done": 0, "total": 0, "weight_done": 0, "weight_total": 0}
        categories[cat]["total"] += 1
        categories[cat]["weight_total"] += t["risk_weight"]
        if t["id"] in done_ids:
            categories[cat]["done"] += 1
            categories[cat]["weight_done"] += t["risk_weight"]

    for cat in categories:
        c = categories[cat]
        c["score"] = round(c["weight_done"] / c["weight_total"] * 100) if c["weight_total"] else 100

    return {
        "score": score,
        "grade": grade,
        "categories": categories,
        "overdue": [t for t in applicable if t["id"] not in done_ids],
        "done":    [t for t in applicable if t["id"] in done_ids],
        "season":  season,
    }

# ── Dashboard ─────────────────────────────────────────────────────────────────

def dashboard(customer: Customer, records: list, season: str = None):
    h = home_health_score(customer, records, season)
    p = pricing(customer)
    W = 64

    print("═" * W)
    print(f"  HALCYON  |  {customer.prop.address}")
    print(f"           |  {customer.prop.city}, {customer.prop.state}  •  Built {customer.prop.year_built}")
    print("═" * W)
    print(f"  Customer  : {customer.name}")
    print(f"  Email     : {customer.email}  |  {customer.phone}")
    print(f"  Package   : {p['tier']}  —  ${p['final_monthly']:.2f}/mo  (${p['annual_value']:.2f}/yr)")
    if customer.discount_pct:
        print(f"  Discount  : {p['discount_pct']:.0f}% promotional  (saves ${p['discount_amount']:.2f}/mo)")
    print(f"  Season    : {h['season'].capitalize()}")
    print()

    filled = h["score"] // 5
    score_bar = "█" * filled + "░" * (20 - filled)
    print(f"  HOME HEALTH SCORE  {h['score']}/100  [{h['grade']}]")
    print(f"  [{score_bar}]")
    print()

    if h["categories"]:
        print("  CATEGORY BREAKDOWN:")
        for cat, stats in sorted(h["categories"].items(), key=lambda x: x[1]["score"]):
            bar = "█" * stats["done"] + "░" * (stats["total"] - stats["done"])
            print(f"    {cat.upper():<14} [{bar:<10}]  {stats['score']:3d}%  ({stats['done']}/{stats['total']})")
        print()

    if h["overdue"]:
        print(f"  ACTION REQUIRED  ({len(h['overdue'])} tasks pending):")
        for t in sorted(h["overdue"], key=lambda x: -x["risk_weight"]):
            flag = "  ⚠  LICENSED CONTRACTOR" if t["requires_license"] else ""
            print(f"    ▸ [risk:{t['risk_weight']:2d}]  {t['name']}{flag}")
            print(f"              {t['description']}")
            print(f"              Tip: {t['tip']}")
        print()

    if h["done"]:
        print(f"  COMPLETED  ({len(h['done'])} tasks):")
        for t in h["done"]:
            print(f"    ✓  {t['name']}")
        print()

    licensed_pending = [t for t in h["overdue"] if t["requires_license"]]
    if licensed_pending:
        print(f"  CONTRACTOR COORDINATION NEEDED:")
        for t in licensed_pending:
            print(f"    →  {t['name']}  ({t['license_type'].upper()} license required, ~{t['estimated_hours']}h)")
        print()

    print("═" * W)

# ── Package Overview ──────────────────────────────────────────────────────────

def show_packages():
    print("\n  HALCYON SERVICE PACKAGES")
    print("  " + "─" * 46)
    for key, pkg in PACKAGE_TIERS.items():
        print(f"\n  {pkg['name'].upper()}  —  ${pkg['price_monthly']}/mo")
        print(f"    {pkg['description']}")
    print()

# ── Persistence ───────────────────────────────────────────────────────────────

def save_data(customers: dict, all_records: dict, filepath: str = "halcyon_data.json"):
    data = {
        "customers": {name: asdict(c) for name, c in customers.items()},
        "records":   {name: [asdict(r) for r in recs] for name, recs in all_records.items()},
    }
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2)
    print(f"Saved to {filepath}")

def load_data(filepath: str = "halcyon_data.json") -> tuple:
    if not os.path.exists(filepath):
        print(f"No saved data found at {filepath}. Starting fresh.")
        return {}, {}
    with open(filepath) as f:
        data = json.load(f)

    customers = {}
    for name, c in data["customers"].items():
        prop_data = c.pop("prop")
        customers[name] = Customer(prop=Property(**prop_data), **c)

    records = {}
    for name, recs in data["records"].items():
        records[name] = [TaskRecord(**r) for r in recs]

    print(f"Loaded {len(customers)} customer(s) from {filepath}")
    return customers, records
