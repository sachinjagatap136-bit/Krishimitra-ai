"""Mandi Intelligence service using data.gov.in Agmarknet API with honest MSP/Benchmark fallback."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Any

from backend.agri_knowledge import MSP_AND_BENCHMARK_REFERENCE
from backend.config import RUNTIME_KEYS

AGMARKNET_RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"

CROP_API_SYNONYMS = {
    "Rice": "Paddy(Dhan)(Common)",
    "Sweet Potato": "Sweet Potato",
    "Tomato": "Tomato",
    "Potato": "Potato",
    "Wheat": "Wheat",
    "Onion": "Onion",
    "Cotton": "Cotton",
    "Maize": "Maize",
    "Chilli": "Chilli Red",
    "Banana": "Banana",
}


def get_mandi_prices(crop_name: str = "Tomato", state_filter: str = "") -> dict[str, Any]:
    """
    Fetch live Agmarknet prices via data.gov.in if DATA_GOV_API_KEY is configured.
    If not configured or unreachable, NEVER display fake live prices: return clearly
    labelled Government MSP + Historical Benchmark Reference data.
    """
    api_key = RUNTIME_KEYS.get("data_gov_api_key", "").strip()
    ref = MSP_AND_BENCHMARK_REFERENCE.get(crop_name, MSP_AND_BENCHMARK_REFERENCE["Tomato"])

    if api_key:
        try:
            commodity = CROP_API_SYNONYMS.get(crop_name, crop_name)
            params: dict[str, str] = {
                "api-key": api_key,
                "format": "json",
                "limit": "20",
                "filters[commodity]": commodity,
            }
            if state_filter.strip():
                params["filters[state]"] = state_filter.strip()

            url = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE_ID}?" + urllib.parse.urlencode(params)
            req = urllib.request.Request(url, headers={"User-Agent": "KrishiMitra/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            records = data.get("records") or []
            if records:
                parsed_rows = []
                for r in records:
                    try:
                        min_p = float(r.get("min_price") or 0)
                        max_p = float(r.get("max_price") or 0)
                        modal_p = float(r.get("modal_price") or 0)
                    except (TypeError, ValueError):
                        continue
                    parsed_rows.append(
                        {
                            "state": r.get("state", ""),
                            "district": r.get("district", ""),
                            "mandi": f"{r.get('market', '')} ({r.get('district', '')})",
                            "variety": r.get("variety", "Standard"),
                            "min": min_p,
                            "max": max_p,
                            "modal": modal_p,
                            "arrival_date": r.get("arrival_date", ""),
                        }
                    )
                if parsed_rows:
                    best = max(parsed_rows, key=lambda x: x["modal"])
                    return {
                        "is_live": True,
                        "crop_name": crop_name,
                        "state_filter": state_filter,
                        "source": "Agmarknet / data.gov.in Official Open Government Data (Live)",
                        "last_updated": parsed_rows[0].get("arrival_date") or datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                        "msp_2025_26": ref["msp_2025_26"],
                        "msp_note": ref["msp_note"],
                        "unit": "₹/Quintal",
                        "markets": parsed_rows,
                        "recommended_market": best,
                        "recommendation_note": (
                            f"Highest verified modal price in fetched results: {best['mandi']} at ₹{best['modal']:,.0f}/Quintal "
                            f"(₹{best['modal']/100:.2f}/kg). Compare transport cost before deciding."
                        ),
                    }
        except Exception as exc:
            fallback_reason = f"Live Agmarknet request failed ({exc}); showing clearly labelled benchmark data instead."
    else:
        fallback_reason = (
            "No data.gov.in API key configured. Live mandi feed is disabled—showing clearly labelled "
            "Government MSP & Historical Reference Benchmarks (NOT live prices). Add a free data.gov.in key in Settings for live Agmarknet rates."
        )

    # Filter reference mandis by state if requested
    all_ref = ref["reference_mandis"]
    if state_filter.strip():
        filtered = [m for m in all_ref if state_filter.strip().lower() in m["state"].lower()]
        rows = filtered if filtered else all_ref
    else:
        rows = all_ref

    formatted = [
        {
            "state": m["state"],
            "district": m["state"],
            "mandi": m["mandi"],
            "variety": "Reference Benchmark",
            "min": m["min"],
            "max": m["max"],
            "modal": m["modal"],
            "arrival_date": "Reference Benchmark (Not Live)",
        }
        for m in rows
    ]
    best = max(formatted, key=lambda x: x["modal"])
    return {
        "is_live": False,
        "crop_name": crop_name,
        "state_filter": state_filter,
        "source": "CACP Official MSP & Clearly Labelled Historical Reference Sample (Not Live Prices)",
        "notice": fallback_reason,
        "last_updated": "Reference Dataset (Configure data.gov.in key for live Agmarknet timestamps)",
        "msp_2025_26": ref["msp_2025_26"],
        "msp_note": ref["msp_note"],
        "unit": ref["unit"],
        "markets": formatted,
        "recommended_market": best,
        "recommendation_note": (
            f"In this reference dataset, {best['mandi']} shows the strongest benchmark modal price "
            f"(₹{best['modal']:,.0f}/Quintal). Always verify today's live APMC rate via e-NAM / Agmarknet before transport."
        ),
    }
