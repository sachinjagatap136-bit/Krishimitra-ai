"""Agronomic calculation engines for Soil Salinity, Fertilizers, Crop Planning, Profit, and Water."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from backend.agri_knowledge import (
    CROP_PLAN_PROFILES,
    DEFAULT_FERTILIZER_PROFILE,
    FERTILIZER_GUIDE,
    ORGANIC_VS_CHEMICAL_COMPARISON,
    SALINITY_CROP_GUIDE,
)


def analyze_soil_salinity(
    ph: float,
    ec_dsm: float,
    soil_texture: str = "loam",
    nitrogen_status: str = "medium",
    phosphorus_status: str = "medium",
    potassium_status: str = "medium",
) -> dict[str, Any]:
    """Analyze pH and Electrical Conductivity (EC in dS/m) to diagnose salinity/sodicity."""
    if ph < 0 or ph > 14:
        raise ValueError("Soil pH must be between 0 and 14.")
    if ec_dsm < 0 or ec_dsm > 30:
        raise ValueError("Electrical Conductivity (EC) must be between 0 and 30 dS/m.")

    # Salinity classification (USDA / ICAR CSSRI standard)
    if ec_dsm < 1.0:
        salinity_class = "Normal (Non-Saline)"
        severity = "low"
        salinity_score = 95
    elif ec_dsm < 2.0:
        salinity_class = "Slightly Saline"
        severity = "mild"
        salinity_score = 78
    elif ec_dsm < 4.0:
        salinity_class = "Moderately Saline"
        severity = "moderate"
        salinity_score = 55
    elif ec_dsm < 8.0:
        salinity_class = "Strongly Saline"
        severity = "high"
        salinity_score = 32
    else:
        salinity_class = "Very Strongly Saline"
        severity = "critical"
        salinity_score = 15

    # pH classification
    if ph < 5.5:
        ph_class = "Strongly Acidic"
    elif ph < 6.5:
        ph_class = "Slightly Acidic (Good for Potato/Tea)"
    elif ph <= 7.5:
        ph_class = "Neutral (Ideal for Most Crops)"
    elif ph <= 8.5:
        ph_class = "Slightly Alkaline"
    else:
        ph_class = "Strongly Alkaline / Potential Sodic Soil"

    # Simple farmer-friendly explanation of WHY salt hurts the crop
    if ec_dsm >= 2.0:
        why_salt_affects = (
            f"Your soil EC is {ec_dsm:.2f} dS/m ({salinity_class}). Excess dissolved salts around roots act like a magnet "
            "that pulls water OUT of plant roots instead of letting roots drink water—even when the soil looks wet! "
            "This causes tip burning, stunted growth, and blocks nutrients like phosphorus and zinc from entering the crop."
        )
    elif ec_dsm >= 1.0:
        why_salt_affects = (
            f"Your soil EC ({ec_dsm:.2f} dS/m) shows mild salt buildup. Most field crops will grow well, "
            "but salt-sensitive vegetables (onion, beans, potato, carrot) can lose 10–20% yield if salt rises further."
        )
    else:
        why_salt_affects = (
            f"Your soil EC ({ec_dsm:.2f} dS/m) is healthy and non-saline. Roots can absorb water and nutrients freely."
        )

    # Soil improvement methods tailored to EC, pH, and texture
    improvements: list[str] = []
    if ec_dsm >= 2.0:
        improvements.append(
            "Leaching with Good Quality Water: Flood the field with clean, low-salt irrigation water (or rainwater) and ensure open drainage channels carry dissolved salts below the root zone."
        )
        improvements.append(
            "Add Organic Matter Heavily: Mix 6–8 tonnes/acre of well-rotted Cow Dung Manure (FYM) or Vermicompost + paddy straw mulch to reduce surface evaporation (which pulls salt upward)."
        )
        improvements.append(
            "Green Manuring: Grow Dhaincha (Sesbania) for 45 days and plough it into the soil before planting—it loosens hard salty soil and adds organic acids."
        )
        improvements.append(
            "Raised Bed Planting: Plant crops on the side shoulder of ridges rather than the ridge peak where white salt crust gathers."
        )
    if ph > 8.2:
        improvements.append(
            "Alkaline / Sodic Correction: Get a Gypsum Requirement test at your nearest KVK/Soil Lab; applying agricultural Gypsum along with FYM and leaching helps replace harmful sodium."
        )
    elif ph < 5.8:
        improvements.append(
            "Acidity Correction: Apply agricultural Lime or Dolomite (as per KVK soil test dose) mixed into soil 2–3 weeks before sowing to raise pH toward 6.5."
        )
    if not improvements:
        improvements.append(
            "Maintain Soil Health: Add 3–4 tonnes/acre of compost/FYM annually, rotate crops with pulses, and avoid over-using chemical fertilizers."
        )

    # Recommend suitable crops based on EC
    if ec_dsm >= 4.0:
        suitable_crops = SALINITY_CROP_GUIDE["tolerant"]
        avoid_crops = SALINITY_CROP_GUIDE["sensitive"] + SALINITY_CROP_GUIDE["moderately_tolerant"][:3]
    elif ec_dsm >= 2.0:
        suitable_crops = SALINITY_CROP_GUIDE["tolerant"][:4] + SALINITY_CROP_GUIDE["moderately_tolerant"]
        avoid_crops = SALINITY_CROP_GUIDE["sensitive"]
    else:
        suitable_crops = SALINITY_CROP_GUIDE["moderately_tolerant"] + SALINITY_CROP_GUIDE["sensitive"]
        avoid_crops = []

    nutrient_notes = []
    if nitrogen_status == "low":
        nutrient_notes.append("Nitrogen is Low: Incorporate green manure / FYM and split Urea doses.")
    if phosphorus_status == "low":
        nutrient_notes.append("Phosphorus is Low: Add PSB biofertilizer + DAP/SSP near root zone.")
    if potassium_status == "low":
        nutrient_notes.append("Potassium is Low: Apply Potash (MOP) or wood ash—potash also helps plants tolerate salt stress!")

    return {
        "ph": round(ph, 2),
        "ec_dsm": round(ec_dsm, 2),
        "soil_texture": soil_texture,
        "salinity_class": salinity_class,
        "severity": severity,
        "health_score": max(10, min(100, salinity_score - (10 if (ph > 8.4 or ph < 5.3) else 0))),
        "ph_class": ph_class,
        "why_salt_affects": why_salt_affects,
        "improvement_methods": improvements,
        "suitable_crops": suitable_crops,
        "avoid_crops": avoid_crops,
        "salt_tolerant_guide": SALINITY_CROP_GUIDE["tolerant"],
        "nutrient_notes": nutrient_notes,
        "summary": f"{salinity_class} (EC {ec_dsm:.2f} dS/m) | {ph_class} (pH {ph:.1f})",
    }


def recommend_fertilizers(
    crop_name: str,
    area_acres: float = 1.0,
    soil_ph: float | None = None,
    soil_ec: float | None = None,
    preference: str = "integrated",
) -> dict[str, Any]:
    """Calculate crop & area-adjusted organic + chemical fertilizer guidance."""
    if area_acres <= 0 or area_acres > 1000:
        raise ValueError("Land area must be between 0.05 and 1000 acres.")

    profile = FERTILIZER_GUIDE.get(crop_name, DEFAULT_FERTILIZER_PROFILE)
    npk = profile["npk_kg_per_acre"]

    scaled_schedule = []
    total_urea = 0.0
    total_dap = 0.0
    total_mop = 0.0
    for step in profile["chemical_schedule"]:
        u = round(step["urea_kg"] * area_acres, 1)
        d = round(step["dap_kg"] * area_acres, 1)
        m = round(step["mop_kg"] * area_acres, 1)
        total_urea += u
        total_dap += d
        total_mop += m
        scaled_schedule.append(
            {
                "stage": step["stage"],
                "urea_kg": u,
                "dap_kg": d,
                "mop_kg": m,
                "note": step["note"],
            }
        )

    soil_adjustments: list[str] = []
    if soil_ec is not None and soil_ec >= 2.0:
        soil_adjustments.append(
            f"Salinity Caution (EC {soil_ec:.1f} dS/m): Reduce chemical fertilizer dose by 15–20% and increase cow dung/vermicompost—chemical salts worsen root burn in saline soil."
        )
    if soil_ph is not None and soil_ph >= 8.0:
        soil_adjustments.append(
            f"Alkaline Soil (pH {soil_ph:.1f}): Prefer Ammonium Sulphate or SSP + organic compost rather than heavy Urea; zinc/iron deficiency is common above pH 8.0."
        )
    elif soil_ph is not None and soil_ph <= 5.5:
        soil_adjustments.append(
            f"Acidic Soil (pH {soil_ph:.1f}): Apply agricultural lime before fertilizer; otherwise phosphorus gets locked in acidic soil."
        )

    if preference == "organic":
        strategy_note = (
            "100% Organic Nutrient Plan selected: Rely on well-decomposed Cow Dung Manure (FYM), Vermicompost, "
            "Neem Cake, Jeevamrutha, and Biofertilizers (Azotobacter/Rhizobium + PSB) for long-term soil fertility."
        )
    elif preference == "chemical":
        strategy_note = (
            "Balanced Chemical Plan selected (with mandatory organic base recommended): Always mix at least 2–3 tonnes/acre "
            "compost so chemical fertilizers stay available to roots without hardening soil."
        )
    else:
        strategy_note = (
            "Integrated Nutrient Management (Recommended): Combine 50% organic manure for soil life + targeted split chemical doses "
            "to cut expenses by 15–25% and boost yield."
        )

    return {
        "crop_name": crop_name,
        "area_acres": round(area_acres, 2),
        "preference": preference,
        "strategy_note": strategy_note,
        "total_npk_target_kg": {
            "N": round(npk["N"] * area_acres, 1),
            "P2O5": round(npk["P2O5"] * area_acres, 1),
            "K2O": round(npk["K2O"] * area_acres, 1),
        },
        "total_chemical_estimate_kg": {
            "Urea": round(total_urea, 1),
            "DAP": round(total_dap, 1),
            "MOP": round(total_mop, 1),
        },
        "organic_recommendations": profile["organic_options"],
        "chemical_schedule": scaled_schedule,
        "when_and_how": profile["application_method"],
        "organic_vs_chemical": ORGANIC_VS_CHEMICAL_COMPARISON,
        "soil_adjustments": soil_adjustments,
        "verification_note": "Based on general ICAR/SAU crop dose ranges. Always verify exact dose against your local Soil Health Card or KVK.",
    }


def generate_crop_plan(
    crop_name: str,
    sowing_date_str: str,
    land_area_acres: float = 1.0,
    irrigation_type: str = "drip",
) -> dict[str, Any]:
    """Build a complete 8-stage dated crop growth journey."""
    if land_area_acres <= 0 or land_area_acres > 1000:
        raise ValueError("Land area must be between 0.05 and 1000 acres.")
    try:
        sow_date = datetime.strptime(sowing_date_str, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError("Please provide a valid sowing date (YYYY-MM-DD).") from exc

    profile = CROP_PLAN_PROFILES.get(
        crop_name,
        {
            "duration_days": 115,
            "season": "Kharif / Rabi depending on local district rainfall",
            "varieties": f"Certified local KVK-recommended {crop_name} hybrids/varieties",
            "seed_rate": "Follow certified seed packet recommendation per acre",
            "land_prep": "Deep plough 2 times, mix 4–5 tonnes FYM/compost per acre, level field.",
            "planting": "Sow/transplant at recommended row spacing with moist seedbed.",
            "watering": f"Irrigate using {irrigation_type} at critical flowering and fruit/grain filling stages.",
            "fertilizer": "Basal organic manure + phosphorus/potash; split nitrogen at 25 and 45 days.",
            "disease_watch": "Inspect undersides of leaves weekly; install yellow sticky traps.",
            "harvesting": "Harvest at full physiological maturity during dry morning hours.",
        },
    )

    dur = int(profile["duration_days"])

    def fmt(offset_days: int) -> str:
        return (sow_date + timedelta(days=offset_days)).strftime("%d %b %Y")

    stages = [
        {
            "id": "stage_1_crop",
            "step": 1,
            "title": "Crop Selection & Field Suitability",
            "date_window": f"Before {fmt(-14)}",
            "guidance": f"Crop: {crop_name} ({land_area_acres:.2f} acres). Ideal Season: {profile['season']}. Verify drainage and check soil EC/pH before planting.",
        },
        {
            "id": "stage_2_seed",
            "step": 2,
            "title": "Seed / Planting Material Selection",
            "date_window": f"{fmt(-10)} – {fmt(-3)}",
            "guidance": f"Recommended Varieties: {profile['varieties']}. Quantity needed for {land_area_acres:.2f} acres: {profile['seed_rate']}. Treat seeds with Trichoderma (5 g/kg) before planting.",
        },
        {
            "id": "stage_3_land",
            "step": 3,
            "title": "Land Preparation & Organic Base",
            "date_window": f"{fmt(-7)} – {fmt(-1)}",
            "guidance": profile["land_prep"],
        },
        {
            "id": "stage_4_planting",
            "step": 4,
            "title": "Planting / Sowing Schedule",
            "date_window": f"{fmt(0)}",
            "guidance": profile["planting"],
        },
        {
            "id": "stage_5_watering",
            "step": 5,
            "title": "Watering & Moisture Schedule",
            "date_window": f"{fmt(1)} – {fmt(dur - 12)}",
            "guidance": f"Method: {irrigation_type.title()}. {profile['watering']}",
        },
        {
            "id": "stage_6_fertilizer",
            "step": 6,
            "title": "Fertilizer & Manure Schedule",
            "date_window": f"{fmt(0)}, {fmt(25)}, {fmt(45)}",
            "guidance": profile["fertilizer"],
        },
        {
            "id": "stage_7_disease",
            "step": 7,
            "title": "Disease & Pest Monitoring",
            "date_window": f"Weekly ({fmt(14)} – {fmt(dur - 10)})",
            "guidance": profile["disease_watch"],
        },
        {
            "id": "stage_8_harvest",
            "step": 8,
            "title": "Harvesting & Post-Harvest Schedule",
            "date_window": f"Around {fmt(dur)}",
            "guidance": profile["harvesting"],
        },
    ]

    return {
        "crop_name": crop_name,
        "sowing_date": sowing_date_str,
        "expected_harvest_date": (sow_date + timedelta(days=dur)).strftime("%Y-%m-%d"),
        "duration_days": dur,
        "land_area_acres": round(land_area_acres, 2),
        "irrigation_type": irrigation_type,
        "stages": stages,
    }


def calculate_profit(
    crop_name: str,
    land_area_acres: float,
    seed_expense: float,
    fertilizer_expense: float,
    labour_expense: float,
    irrigation_expense: float,
    other_expense: float,
    expected_production: float,
    production_unit: str,
    expected_selling_price: float,
) -> dict[str, Any]:
    """Calculate total expenses, break-even price, gross revenue, and net profit/loss."""
    if land_area_acres <= 0:
        raise ValueError("Land area must be greater than zero.")
    expenses = [seed_expense, fertilizer_expense, labour_expense, irrigation_expense, other_expense]
    if any(x < 0 for x in expenses):
        raise ValueError("Expenses cannot be negative.")
    if expected_production <= 0 or expected_selling_price < 0:
        raise ValueError("Expected production must be > 0 and selling price cannot be negative.")

    total_expense = round(sum(expenses), 2)
    gross_revenue = round(expected_production * expected_selling_price, 2)
    net_profit = round(gross_revenue - total_expense, 2)
    roi_pct = round((net_profit / total_expense) * 100, 1) if total_expense > 0 else 0.0
    break_even_price = round(total_expense / expected_production, 2)
    cost_per_acre = round(total_expense / land_area_acres, 2)
    profit_per_acre = round(net_profit / land_area_acres, 2)

    breakdown = [
        {"label": "Seeds", "amount": round(seed_expense, 2)},
        {"label": "Fertilizer & Manure", "amount": round(fertilizer_expense, 2)},
        {"label": "Labour", "amount": round(labour_expense, 2)},
        {"label": "Irrigation & Power", "amount": round(irrigation_expense, 2)},
        {"label": "Pesticides / Transport / Other", "amount": round(other_expense, 2)},
    ]

    tips: list[str] = []
    if total_expense > 0 and (fertilizer_expense / total_expense) > 0.30:
        tips.append("Fertilizer is >30% of your cost. Mixing farm-made cow dung/vermicompost + Soil Health Card testing can cut chemical bills.")
    if total_expense > 0 and (labour_expense / total_expense) > 0.40:
        tips.append("Labour is >40% of cost. Mulching, line sowing, or shared custom-hiring machinery reduces weeding/harvest labour.")
    if net_profit < 0:
        tips.append(
            f"Projected Loss of ₹{abs(net_profit):,.0f}! You need at least ₹{break_even_price:,.2f}/{production_unit} just to break even. "
            "Practice selling higher in the AI Bargaining Simulator or compare nearby Mandis."
        )
    else:
        tips.append(
            f"Your break-even price is ₹{break_even_price:,.2f}/{production_unit}. "
            f"Negotiating just 10% higher (₹{expected_selling_price * 1.1:,.0f}/{production_unit}) adds ₹{gross_revenue * 0.1:,.0f} extra profit!"
        )

    return {
        "crop_name": crop_name,
        "land_area_acres": round(land_area_acres, 2),
        "total_expense": total_expense,
        "gross_revenue": gross_revenue,
        "net_profit": net_profit,
        "is_profitable": net_profit >= 0,
        "roi_pct": roi_pct,
        "break_even_price": break_even_price,
        "production_unit": production_unit,
        "expected_production": expected_production,
        "expected_selling_price": expected_selling_price,
        "cost_per_acre": cost_per_acre,
        "profit_per_acre": profit_per_acre,
        "expense_breakdown": breakdown,
        "tips": tips,
    }


def calculate_water_schedule(
    crop_name: str,
    soil_texture: str = "loam",
    growth_stage: str = "vegetative",
    recent_rain_mm: float = 0.0,
    temp_c: float = 30.0,
    salinity_ec: float = 0.8,
) -> dict[str, Any]:
    """Recommend smart irrigation frequency, duration, and water-saving techniques."""
    base_interval_days = {
        "Rice": 3,
        "Tomato": 4,
        "Potato": 6,
        "Sweet Potato": 8,
        "Wheat": 14,
        "Cotton": 10,
        "Onion": 5,
        "Chilli": 5,
        "Maize": 8,
        "Banana": 3,
    }.get(crop_name, 6)

    # Soil adjustment
    if soil_texture == "sandy":
        interval = max(2, round(base_interval_days * 0.7))
        soil_note = "Sandy soil drains fast: give lighter, more frequent irrigations."
    elif soil_texture == "clay":
        interval = round(base_interval_days * 1.25)
        soil_note = "Clay soil holds moisture longer: avoid over-watering to prevent root rot."
    else:
        interval = base_interval_days
        soil_note = "Loamy soil has balanced water holding and drainage."

    # Stage adjustment
    if growth_stage in ("flowering", "fruiting"):
        interval = max(2, interval - 1)
        stage_note = "Critical flowering/fruiting stage: never allow moisture stress now, or flowers/fruits will drop."
    elif growth_stage == "maturity":
        interval = interval + 3
        stage_note = "Maturity stage: reduce watering before harvest to improve crop quality and shelf life."
    else:
        stage_note = "Early/vegetative growth: keep rootzone evenly moist without waterlogging."

    # Temperature & rain adjustment
    if temp_c >= 36:
        interval = max(2, interval - 1)
    rain_skip_days = 0
    if recent_rain_mm >= 20:
        rain_skip_days = 4
    elif recent_rain_mm >= 10:
        rain_skip_days = 2

    if salinity_ec >= 2.0:
        salinity_note = "Saline soil detected (EC ≥ 2.0): Give slightly deeper periodic leaching irrigation so salts wash downward instead of crusting near roots."
    else:
        salinity_note = "Normal salinity: standard light irrigation is safe."

    recommended_method = (
        "Alternate Wetting & Drying (AWD) with 2–5 cm shallow standing water"
        if crop_name == "Rice"
        else "Drip Irrigation with Organic Mulching (saves 40–55% water)"
    )

    water_saving_tips = [
        "Irrigate early morning (5–8 AM) or late evening (after 5 PM) to cut evaporation loss by up to 30%.",
        "Spread dry paddy straw, sugarcane trash, or weed-free mulch between rows to keep soil cool and moist.",
        "Adopt Drip Irrigation or Micro-sprinklers (eligible for PMKSY 'Per Drop More Crop' subsidy in India).",
        "Build a small farm pond / rainwater recharge pit at the lower corner of your field.",
    ]

    return {
        "crop_name": crop_name,
        "soil_texture": soil_texture,
        "growth_stage": growth_stage,
        "recommended_interval_days": interval,
        "rain_skip_days": rain_skip_days,
        "next_irrigation_advice": (
            f"Skip irrigation for {rain_skip_days} days due to {recent_rain_mm:.0f} mm rain, then resume every {interval} days."
            if rain_skip_days > 0
            else f"Irrigate once every {interval} days based on current {temp_c:.0f}°C weather and {soil_texture} soil."
        ),
        "recommended_method": recommended_method,
        "soil_note": soil_note,
        "stage_note": stage_note,
        "salinity_note": salinity_note,
        "water_saving_tips": water_saving_tips,
    }
