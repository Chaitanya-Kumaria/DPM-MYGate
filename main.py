from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Optional
import json, random, math
from datetime import datetime, timedelta

app = FastAPI(title="MyGate Utility Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Mock Data Store ──────────────────────────────────────────────────────────

SOCIETIES = {
    "prestige-sunrise": {
        "name": "Prestige Sunrise Park",
        "units": 480,
        "towers": ["A", "B", "C", "D", "E", "F"],
    }
}

AMENITY_COSTS = {
    "Swimming Pool":    19900,
    "Gym & Fitness":    14200,
    "Clubhouse":        22500,
    "Common Lighting":  31000,
    "Lifts":            28400,
    "Security":         62000,
    "Water Supply":     41000,
    "Housekeeping":     38000,
    "Generator":        18500,
}

TOWER_CONSUMPTION = {
    "A": {"electricity_kwh": 4820, "water_kl": 210},
    "B": {"electricity_kwh": 5310, "water_kl": 198},
    "C": {"electricity_kwh": 4610, "water_kl": 225},
    "D": {"electricity_kwh": 6240, "water_kl": 187},   # anomaly tower
    "E": {"electricity_kwh": 4790, "water_kl": 202},
    "F": {"electricity_kwh": 4880, "water_kl": 215},
}

VENDORS = [
    {
        "id": "v1", "name": "SecureShield Services", "contact": "Rajesh Kumar",
        "category": "Security", "status": "active",
        "monthly_cost": 45000, "budget": 42000,
        "contract_start": "2024-04-01", "contract_end": "2025-03-31",
        "score": 8, "reliability": 98,
        "issues": 1, "repeat_repairs": 0,
        "audit_trail": [
            {"date": "2025-03-01", "amount": 45000, "proof": "Invoice #SEC-312", "note": "Monthly retainer"},
            {"date": "2025-02-01", "amount": 45000, "proof": "Invoice #SEC-298", "note": "Monthly retainer"},
            {"date": "2025-01-01", "amount": 43000, "proof": "Invoice #SEC-281", "note": "Jan retainer"},
        ]
    },
    {
        "id": "v2", "name": "AquaFlow Tankers", "contact": "Suresh Patel",
        "category": "Water Tankers", "status": "active",
        "monthly_cost": 28000, "budget": 22000,
        "contract_start": "2024-06-15", "contract_end": "2025-06-14",
        "score": 5, "reliability": 82,
        "issues": 4, "repeat_repairs": 2,
        "audit_trail": [
            {"date": "2025-03-05", "amount": 28000, "proof": "Invoice #AQ-089", "note": "12 tankers delivered"},
            {"date": "2025-02-05", "amount": 26500, "proof": "Invoice #AQ-071", "note": "11 tankers"},
            {"date": "2025-01-05", "amount": 24000, "proof": "Invoice #AQ-055", "note": "10 tankers"},
        ]
    },
    {
        "id": "v3", "name": "PureWater Supplies", "contact": "Anita Sharma",
        "category": "Water Tankers", "status": "in-review",
        "monthly_cost": 24000, "budget": 22000,
        "contract_start": "2025-01-01", "contract_end": "2025-06-30",
        "score": 7, "reliability": 90,
        "issues": 1, "repeat_repairs": 0,
        "audit_trail": [
            {"date": "2025-03-01", "amount": 24000, "proof": "Invoice #PW-018", "note": "Trial month 3"},
        ]
    },
    {
        "id": "v4", "name": "FastFix Plumbing", "contact": "Manoj Verma",
        "category": "Plumbing", "status": "active",
        "monthly_cost": 18000, "budget": 15000,
        "contract_start": "2024-09-01", "contract_end": "2025-08-31",
        "score": 4, "reliability": 75,
        "issues": 6, "repeat_repairs": 3,
        "audit_trail": [
            {"date": "2025-03-10", "amount": 18000, "proof": "Invoice #FF-201", "note": "Monthly AMC"},
            {"date": "2025-02-18", "amount": 4500,  "proof": "Invoice #FF-198", "note": "Emergency call — pump room"},
        ]
    },
    {
        "id": "v5", "name": "DieselDirect Co.", "contact": "Vikram Singh",
        "category": "Diesel", "status": "active",
        "monthly_cost": 35000, "budget": 32000,
        "contract_start": "2024-01-01", "contract_end": "2025-12-31",
        "score": 6, "reliability": 95,
        "issues": 2, "repeat_repairs": 0,
        "audit_trail": [
            {"date": "2025-03-15", "amount": 35000, "proof": "Invoice #DD-441", "note": "460L @ ₹76/L"},
            {"date": "2025-02-15", "amount": 33600, "proof": "Invoice #DD-418", "note": "440L @ ₹76/L"},
        ]
    },
    {
        "id": "v6", "name": "CleanAce Housekeeping", "contact": "Priya Nair",
        "category": "Housekeeping", "status": "active",
        "monthly_cost": 38000, "budget": 38000,
        "contract_start": "2023-07-01", "contract_end": "2025-06-30",
        "score": 9, "reliability": 99,
        "issues": 0, "repeat_repairs": 0,
        "audit_trail": [
            {"date": "2025-03-01", "amount": 38000, "proof": "Invoice #CA-156", "note": "12 staff × ₹3,166"},
        ]
    },
]

PROJECTS = [
    {
        "id": "p1", "title": "Exterior Whitewash — All Towers",
        "category": "Painting", "status": "in-progress",
        "budget": 480000, "spent": 192000,
        "start_date": "2025-02-15", "end_date": "2025-04-30",
        "vendor": "ColorCraft Painters", "progress_pct": 40,
        "updates": [
            {"date": "2025-03-10", "note": "Towers A & B complete. Tower C scaffolding up."},
            {"date": "2025-02-28", "note": "Material procurement done. Work started Tower A."},
        ]
    },
    {
        "id": "p2", "title": "CCTV Upgrade — All Gates",
        "category": "Security", "status": "completed",
        "budget": 220000, "spent": 214500,
        "start_date": "2025-01-10", "end_date": "2025-02-28",
        "vendor": "SecureShield Services", "progress_pct": 100,
        "updates": [
            {"date": "2025-02-28", "note": "All 14 cameras installed and tested. DVR room set up."},
        ]
    },
    {
        "id": "p3", "title": "Lift Modernisation — Tower D & E",
        "category": "Electrical", "status": "planning",
        "budget": 950000, "spent": 0,
        "start_date": "2025-05-01", "end_date": "2025-07-31",
        "vendor": "ThyssenKrupp Elevators", "progress_pct": 0,
        "updates": [
            {"date": "2025-03-08", "note": "Vendor shortlisted. AGM approval pending."},
        ]
    },
    {
        "id": "p4", "title": "Terrace Waterproofing",
        "category": "Civil", "status": "in-progress",
        "budget": 310000, "spent": 155000,
        "start_date": "2025-03-01", "end_date": "2025-03-31",
        "vendor": "DryShield Solutions", "progress_pct": 50,
        "updates": [
            {"date": "2025-03-12", "note": "50% area covered. Rain delay expected."},
        ]
    },
    {
        "id": "p5", "title": "Gym Equipment Replacement",
        "category": "Amenities", "status": "completed",
        "budget": 180000, "spent": 176000,
        "start_date": "2025-01-20", "end_date": "2025-02-10",
        "vendor": "FitWorld Supplies", "progress_pct": 100,
        "updates": [
            {"date": "2025-02-10", "note": "8 machines installed. Residents notified."},
        ]
    },
]

COMMON_AREA_RENTALS = [
    {
        "id": "r1", "vendor": "Fresh Veggies Daily", "area_type": "Kiosk A (Main Gate)",
        "start_date": "2025-01-01", "end_date": "2025-06-30",
        "monthly_rent": 8000, "status": "active",
        "payment_status": "paid", "last_payment_date": "2025-03-01",
        "contact": "Ramesh Singh"
    },
    {
        "id": "r2", "vendor": "Spring Fest Exhibition", "area_type": "Clubhouse Hall",
        "start_date": "2025-03-22", "end_date": "2025-03-24",
        "monthly_rent": 15000, "status": "upcoming",
        "payment_status": "pending", "last_payment_date": None,
        "contact": "Event Co."
    },
    {
        "id": "r3", "vendor": "Quick Bite Food Truck", "area_type": "Parking Bay 4",
        "start_date": "2025-02-01", "end_date": "2025-12-31",
        "monthly_rent": 12000, "status": "active",
        "payment_status": "paid", "last_payment_date": "2025-03-05",
        "contact": "Arun Kumar"
    }
]

WASTE_DATA = {
    "A": {"wet": 450, "dry": 320, "hazardous": 15, "recyclable": 110},
    "B": {"wet": 480, "dry": 310, "hazardous": 20, "recyclable": 105},
    "C": {"wet": 420, "dry": 290, "hazardous": 10, "recyclable": 95},
    "D": {"wet": 550, "dry": 380, "hazardous": 25, "recyclable": 130}, # higher population
    "E": {"wet": 460, "dry": 300, "hazardous": 12, "recyclable": 100},
    "F": {"wet": 440, "dry": 315, "hazardous": 18, "recyclable": 115},
}

def _months_back(n: int) -> list[dict]:
    now = datetime.now()
    result = []
    base_e, base_w = 29000, 1220
    for i in range(n - 1, -1, -1):
        d = now - timedelta(days=30 * i)
        seasonal = 1 + 0.18 * math.sin((d.month - 1) * math.pi / 6)
        noise_e = random.uniform(0.94, 1.06)
        noise_w = random.uniform(0.96, 1.04)
        result.append({
            "month": d.strftime("%b %Y"),
            "electricity_kwh": round(base_e * seasonal * noise_e),
            "water_kl": round(base_w * seasonal * noise_w),
            "cost": round((base_e * seasonal * noise_e * 8.5) + (base_w * seasonal * noise_w * 45)),
        })
    return result

# ── Models ───────────────────────────────────────────────────────────────────

class MeterReading(BaseModel):
    tower: str
    electricity_kwh: float
    water_kl: float
    month: Optional[str] = None

# ── Endpoints ────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok", "ts": datetime.now().isoformat()}


@app.get("/api/cam-breakdown/{society_id}")
def cam_breakdown(society_id: str):
    """Resident view: amenity-wise cost split + per-unit share."""
    soc = SOCIETIES.get(society_id)
    if not soc:
        raise HTTPException(404, "Society not found")

    total = sum(AMENITY_COSTS.values())
    per_unit = round(total / soc["units"])

    amenities = [
        {"name": k, "cost": v, "pct": round(v / total * 100, 1)}
        for k, v in sorted(AMENITY_COSTS.items(), key=lambda x: -x[1])
    ]
    return {
        "society": soc["name"],
        "units": soc["units"],
        "total_cam": total,
        "per_unit_share": per_unit,
        "formula": f"₹{total:,} ÷ {soc['units']} units = ₹{per_unit:,}/unit",
        "amenities": amenities,
    }


@app.get("/api/tower-stats/{society_id}")
def tower_stats(society_id: str):
    """RWA view: tower-wise electricity & water with anomaly flags."""
    soc = SOCIETIES.get(society_id)
    if not soc:
        raise HTTPException(404, "Society not found")

    towers = []
    avg_e = sum(v["electricity_kwh"] for v in TOWER_CONSUMPTION.values()) / len(TOWER_CONSUMPTION)
    avg_w = sum(v["water_kl"]        for v in TOWER_CONSUMPTION.values()) / len(TOWER_CONSUMPTION)

    for t, data in TOWER_CONSUMPTION.items():
        e_var = round((data["electricity_kwh"] - avg_e) / avg_e * 100, 1)
        w_var = round((data["water_kl"]        - avg_w) / avg_w * 100, 1)
        towers.append({
            "tower": t,
            "electricity_kwh": data["electricity_kwh"],
            "water_kl": data["water_kl"],
            "electricity_variance_pct": e_var,
            "water_variance_pct": w_var,
            "anomaly": abs(e_var) > 15 or abs(w_var) > 15,
        })
    return {
        "society": soc["name"],
        "avg_electricity_kwh": round(avg_e),
        "avg_water_kl": round(avg_w),
        "towers": towers,
    }


@app.get("/api/trends/{society_id}")
def trends(society_id: str, months: int = 12):
    """Month-on-month consumption trend for charts."""
    if society_id not in SOCIETIES:
        raise HTTPException(404, "Society not found")
    random.seed(society_id)
    return {"society": SOCIETIES[society_id]["name"], "trend": _months_back(months)}


@app.get("/api/insights/{society_id}")
def insights(society_id: str):
    """Auto-generated optimisation recommendations."""
    if society_id not in SOCIETIES:
        raise HTTPException(404, "Society not found")
    return {
        "insights": [
            {
                "type": "warning",
                "title": "Tower D over-consumption",
                "detail": "Tower D uses 28% more electricity than the society average. Possible cause: lifts running on manual override.",
                "saving": 8400,
            },
            {
                "type": "tip",
                "title": "Common lights on during daytime",
                "detail": "Corridor sensors show lights active 7 AM–6 PM. Motion-sensor retrofit could cut this zone by ~20%.",
                "saving": 6200,
            },
            {
                "type": "tip",
                "title": "Pool pump schedule",
                "detail": "Pool filtration running 18 hrs/day. Industry standard is 8–10 hrs. Reschedule to off-peak hours.",
                "saving": 4100,
            },
            {
                "type": "info",
                "title": "Water trending up",
                "detail": "Water consumption has risen 9% over 3 months. Check for leaks in Towers C and F.",
                "saving": None,
            },
        ]
    }


@app.post("/api/meter-reading")
def submit_reading(reading: MeterReading):
    """RWA manually submits a meter reading."""
    return {
        "status": "accepted",
        "tower": reading.tower,
        "recorded_at": datetime.now().isoformat(),
        "message": f"Reading for Tower {reading.tower} recorded successfully.",
    }


# ── Serve frontend ────────────────────────────────────────────────────────────
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
def root():
    return FileResponse("static/index.html")


@app.get("/api/vendors/{society_id}")
def get_vendors(society_id: str, category: Optional[str] = None):
    if society_id not in SOCIETIES:
        raise HTTPException(404, "Society not found")
    vendors = VENDORS if not category or category == "all" else [v for v in VENDORS if v["category"].lower() == category.lower()]
    total_spend  = sum(v["monthly_cost"] for v in VENDORS)
    total_budget = sum(v["budget"]       for v in VENDORS)
    cat_sums: dict = {}
    for v in VENDORS:
        cat_sums.setdefault(v["category"], []).append(v["monthly_cost"])
    cat_avg = {k: sum(vals)/len(vals) for k, vals in cat_sums.items()}
    enriched = []
    for v in vendors:
        vs_budget_pct = round((v["monthly_cost"] - v["budget"]) / v["budget"] * 100, 1)
        above_avg_pct = round((v["monthly_cost"] - cat_avg.get(v["category"], v["monthly_cost"])) / cat_avg.get(v["category"], v["monthly_cost"]) * 100, 1)
        days_to_expiry = (datetime.strptime(v["contract_end"], "%Y-%m-%d") - datetime.now()).days
        enriched.append({**v, "vs_budget_pct": vs_budget_pct, "above_avg_pct": above_avg_pct, "benchmark_alert": above_avg_pct > 15, "days_to_expiry": days_to_expiry, "expiry_alert": days_to_expiry < 60})
    return {"society": SOCIETIES[society_id]["name"], "total_monthly_spend": total_spend, "total_monthly_budget": total_budget, "budget_variance_pct": round((total_spend - total_budget) / total_budget * 100, 1), "categories": sorted(set(v["category"] for v in VENDORS)), "vendors": enriched}


@app.get("/api/vendors/{society_id}/{vendor_id}/audit")
def vendor_audit(society_id: str, vendor_id: str):
    if society_id not in SOCIETIES:
        raise HTTPException(404, "Society not found")
    vendor = next((v for v in VENDORS if v["id"] == vendor_id), None)
    if not vendor:
        raise HTTPException(404, "Vendor not found")
    return {"vendor": vendor["name"], "category": vendor["category"], "audit_trail": vendor["audit_trail"]}


@app.get("/api/projects/{society_id}")
def get_projects(society_id: str, status: Optional[str] = None):
    if society_id not in SOCIETIES:
        raise HTTPException(404, "Society not found")
    projects = PROJECTS if not status or status == "all" else [p for p in PROJECTS if p["status"] == status]
    total_budget = sum(p["budget"] for p in PROJECTS)
    total_spent  = sum(p["spent"]  for p in PROJECTS)
    enriched = [{**p, "budget_utilisation_pct": round(p["spent"] / p["budget"] * 100, 1) if p["budget"] else 0, "remaining_budget": p["budget"] - p["spent"]} for p in projects]
    return {"society": SOCIETIES[society_id]["name"], "total_project_budget": total_budget, "total_project_spent": total_spent, "active_count": sum(1 for p in PROJECTS if p["status"] == "in-progress"), "projects": enriched}


@app.get("/api/common-area-rentals/{society_id}")
def get_common_area_rentals(society_id: str):
    if society_id not in SOCIETIES:
        raise HTTPException(404, "Society not found")
    
    total_monthly_rent = sum(r["monthly_rent"] for r in COMMON_AREA_RENTALS if r["status"] == "active")
    total_pending = sum(r["monthly_rent"] for r in COMMON_AREA_RENTALS if r["payment_status"] == "pending")
    active_rentals = sum(1 for r in COMMON_AREA_RENTALS if r["status"] == "active")

    return {
        "society": SOCIETIES[society_id]["name"],
        "total_monthly_rent": total_monthly_rent,
        "total_pending_dues": total_pending,
        "active_rentals_count": active_rentals,
        "rentals": COMMON_AREA_RENTALS
    }

@app.get("/api/waste-management/{society_id}")
def waste_management(society_id: str):
    if society_id not in SOCIETIES:
        raise HTTPException(404, "Society not found")
        
    towers_data = []
    total_wet = total_dry = total_hazardous = total_recyclable = 0

    for tower, data in WASTE_DATA.items():
        total = sum(data.values())
        segregated_pct = round(((data["dry"] + data["recyclable"]) / total) * 100, 1) if total > 0 else 0
        
        towers_data.append({
            "tower": tower,
            "wet_kg": data["wet"],
            "dry_kg": data["dry"],
            "hazardous_kg": data["hazardous"],
            "recyclable_kg": data["recyclable"],
            "total_kg": total,
            "segregation_pct": segregated_pct
        })
        
        total_wet += data["wet"]
        total_dry += data["dry"]
        total_hazardous += data["hazardous"]
        total_recyclable += data["recyclable"]

    total_waste = total_wet + total_dry + total_hazardous + total_recyclable
    total_segregated_pct = round(((total_dry + total_recyclable) / total_waste) * 100, 1) if total_waste > 0 else 0

    return {
        "society": SOCIETIES[society_id]["name"],
        "total_waste_kg": total_waste,
        "total_wet_kg": total_wet,
        "total_dry_kg": total_dry,
        "total_hazardous_kg": total_hazardous,
        "total_recyclable_kg": total_recyclable,
        "total_segregated_pct": total_segregated_pct,
        "towers": towers_data
    }