"""
KrishiMitra – AI Smart Farmer Assistant (Streamlit Deployment Entry Point)

Set Main file path to `streamlit_app.py` when deploying on Streamlit Community Cloud.
Reuses all modular backend engines in `backend/`.
"""

from __future__ import annotations

import base64
import io
import json
from datetime import date
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

from backend.agri_knowledge import KVK_DIRECTORY, SUPPORTED_CROPS
from backend.ai_engine import (
    analyze_crop_disease,
    evaluate_bargaining_session,
    generate_chat_reply,
    process_bargaining_turn,
    start_bargaining_session,
    transcribe_audio_message,
)
from backend.auth import hash_password, sanitize_optional_aadhaar, verify_password
from backend.calculators import (
    analyze_soil_salinity,
    calculate_profit,
    calculate_water_schedule,
    generate_crop_plan,
    recommend_fertilizers,
)
from backend.config import RUNTIME_KEYS
from backend.database import get_connection, init_db, utc_now
from backend.mandi_service import get_mandi_prices
from backend.weather_service import get_weather_for_location

st.set_page_config(
    page_title="KrishiMitra – AI Smart Farmer Assistant",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
.km-hero {
  background: linear-gradient(125deg, #14532d 0%, #16a34a 65%, #22c55e 100%);
  color: #ffffff;
  padding: 1.4rem 1.7rem;
  border-radius: 18px;
  margin-bottom: 1.1rem;
  box-shadow: 0 10px 26px rgba(15, 61, 33, 0.14);
}
.km-hero h1, .km-hero p { color: #ffffff !important; margin: 0; }
.km-hero p { opacity: 0.92; margin-top: 0.35rem; }
.km-card {
  background: #ffffff;
  border: 1px solid #d7ebd9;
  border-radius: 14px;
  padding: 1rem 1.15rem;
  box-shadow: 0 2px 10px rgba(15, 61, 33, 0.05);
  margin-bottom: 0.8rem;
}
.km-journey {
  display: flex; flex-wrap: wrap; gap: 0.45rem; margin-top: 0.85rem;
}
.km-pill {
  background: rgba(255,255,255,0.18);
  border: 1px solid rgba(255,255,255,0.35);
  border-radius: 999px;
  padding: 0.28rem 0.72rem;
  font-size: 0.8rem;
  font-weight: 700;
}
</style>
"""

NAV_PAGES = [
    "🏡 Dashboard",
    "🤖 AI Chatbot & Voice",
    "🔬 Crop Disease Detection",
    "🧪 Soil & Salinity",
    "🌿 Fertilizer & Manure",
    "🤝 Bargaining Simulator",
    "📊 Mandi Intelligence",
    "🌦️ Smart Weather",
    "🗓️ Crop Planner",
    "💰 Profit Calculator",
    "💧 Water Management",
    "👨‍🌾 KVK Expert Help",
    "🪪 Profile & History",
]

LANG_OPTIONS = {"English": "en", "हिन्दी (Hindi)": "hi", "ಕನ್ನಡ (Kannada)": "kn"}
TTS_LOCALE_MAP = {"en": "en-IN", "hi": "hi-IN", "kn": "kn-IN"}


def _bootstrap() -> None:
    init_db()
    # Load optional keys from Streamlit Secrets when deployed on Streamlit Cloud
    try:
        if "GEMINI_API_KEY" in st.secrets and not RUNTIME_KEYS.get("gemini_api_key"):
            RUNTIME_KEYS["gemini_api_key"] = str(st.secrets["GEMINI_API_KEY"]).strip()
        if "DATA_GOV_API_KEY" in st.secrets and not RUNTIME_KEYS.get("data_gov_api_key"):
            RUNTIME_KEYS["data_gov_api_key"] = str(st.secrets["DATA_GOV_API_KEY"]).strip()
    except Exception:
        pass

    defaults: dict[str, Any] = {
        "page": "🏡 Dashboard",
        "language": "en",
        "farmer": None,
        "chat_messages": [
            {
                "role": "assistant",
                "content": (
                    "Namaste! 🌱 I am **KrishiMitra**, your AI Smart Farmer Assistant. "
                    "Ask me about crop diseases, soil salinity, fertilizers, irrigation, or selling prices in English, हिन्दी, or ಕನ್ನಡ."
                ),
            }
        ],
        "active_conv_id": None,
        "bargain_state": None,
        "latest_soil": None,
        "latest_weather": None,
        "expert_prefill": None,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


def _safe_farmer_dict(row: Any) -> dict[str, Any]:
    try:
        crops = json.loads(row["primary_crops"] or "[]")
    except Exception:
        crops = []
    return {
        "id": row["id"],
        "full_name": row["full_name"],
        "phone_or_id": row["phone_or_id"],
        "state": row["state"],
        "district": row["district"],
        "village_or_taluk": row["village_or_taluk"],
        "land_size_acres": row["land_size_acres"],
        "primary_crops": crops,
        "preferred_language": row["preferred_language"],
        "aadhaar_last4_optional": row["aadhaar_last4_optional"],
        "aadhaar_consent": bool(row["aadhaar_consent"]),
        "is_demo": bool(row["is_demo"]),
    }


def _sign_in_demo() -> None:
    conn = get_connection()
    try:
        row = conn.execute("SELECT * FROM farmers WHERE phone_or_id = ?", ("demo-farmer",)).fetchone()
        if row:
            st.session_state["farmer"] = _safe_farmer_dict(row)
    finally:
        conn.close()


def _speak_button_widget(text: str, lang: str, key: str) -> None:
    """Render an inline browser SpeechSynthesis speaker button with safe fallback."""
    locale = TTS_LOCALE_MAP.get(lang, "en-IN")
    clean = json.dumps(str(text).replace("**", "").replace("#", ""))
    html = f"""
    <button onclick="
      if (!('speechSynthesis' in window)) {{
        this.innerText = 'TTS unavailable in browser';
        return;
      }}
      window.speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance({clean});
      u.lang = '{locale}';
      const vs = window.speechSynthesis.getVoices();
      const m = vs.find(v => v.lang.toLowerCase() === '{locale}'.toLowerCase()) || vs.find(v => v.lang.toLowerCase().startsWith('{lang}'));
      if (m) u.voice = m;
      window.speechSynthesis.speak(u);
    " style="background:#eaf6ee;border:1px solid #b7dec0;color:#14532d;border-radius:8px;padding:4px 10px;font-size:12px;font-weight:600;cursor:pointer;">
      🔊 Listen ({lang.upper()})
    </button>
    """
    components.html(html, height=34)


def _extract_pil_telemetry(image_bytes: bytes) -> dict[str, float] | None:
    """Extract RGB leaf/lesion telemetry using Pillow (bundled with Streamlit)."""
    try:
        from PIL import Image

        img = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((96, 96))
        pixels = list(img.getdata())
        total = max(1, len(pixels))
        green = yellow = brown = white = orange = dark = 0
        for r, g, b in pixels:
            mx, mn = max(r, g, b), min(r, g, b)
            if mx < 55:
                dark += 1
            elif mn > 205 and (mx - mn) < 32:
                white += 1
            elif g > r * 1.12 and g > b * 1.15:
                green += 1
            elif r > 165 and g > 135 and b < 110 and abs(r - g) < 55:
                yellow += 1
            elif r > 175 and 75 <= g <= 145 and b < 80:
                orange += 1
            elif r > g >= b and 70 < r < 175:
                brown += 1
        def pct(n: int) -> float:
            return round((n / total) * 100, 1)
        return {
            "green_pct": pct(green),
            "yellow_pct": pct(yellow),
            "brown_pct": pct(brown),
            "white_pct": pct(white),
            "orange_pct": pct(orange),
            "dark_pct": pct(dark),
        }
    except Exception:
        return None


def _render_sidebar() -> str:
    with st.sidebar:
        st.markdown("## 🌱 KrishiMitra")
        st.caption("AI Smart Farmer Assistant")

        lang_label = st.selectbox(
            "Language / भाषा / ಭಾಷೆ",
            list(LANG_OPTIONS.keys()),
            index=list(LANG_OPTIONS.values()).index(st.session_state["language"]),
        )
        st.session_state["language"] = LANG_OPTIONS[lang_label]

        farmer = st.session_state.get("farmer")
        if farmer:
            st.success(f"👨‍🌾 {farmer['full_name']}\n\n📍 {farmer['district']}, {farmer['state']}")
            if st.button("Sign Out", use_container_width=True):
                st.session_state["farmer"] = None
                st.rerun()
        else:
            st.info("Not signed in")
            if st.button("🚜 Try Demo Farmer Account", type="primary", use_container_width=True):
                _sign_in_demo()
                st.rerun()

        st.divider()
        current_idx = NAV_PAGES.index(st.session_state["page"]) if st.session_state["page"] in NAV_PAGES else 0
        chosen = st.radio("Smart Farm Modules", NAV_PAGES, index=current_idx)
        st.session_state["page"] = chosen
        st.divider()
        st.caption("📞 Kisan Call Centre: **1800-180-1551** (Toll-Free)")
        return chosen


def _page_dashboard() -> None:
    farmer = st.session_state.get("farmer")
    greeting = f"Namaste, {farmer['full_name']}! 🌾" if farmer else "Welcome to KrishiMitra Smart Farm Ecosystem 🌱"
    subtitle = (
        f"{farmer['district']}, {farmer['state']} · {farmer['land_size_acres']} Acres · Crops: {', '.join(farmer['primary_crops'])}"
        if farmer
        else "Understand the Soil → Grow Healthy Crops → Prevent Diseases → Reduce Expenses → Bargain & Earn Better Profits."
    )
    st.markdown(
        f"""
        <div class="km-hero">
          <h1>{greeting}</h1>
          <p>{subtitle}</p>
          <div class="km-journey">
            <span class="km-pill">1. Understand Soil</span>
            <span class="km-pill">2. Healthy Crops</span>
            <span class="km-pill">3. Prevent Diseases</span>
            <span class="km-pill">4. Cut Expenses</span>
            <span class="km-pill">5. Fair Mandi Price</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    loc = f"{farmer['district']}, {farmer['state']}" if farmer else "Mandya, Karnataka"
    wx = st.session_state.get("latest_weather") or get_weather_for_location(loc)
    st.session_state["latest_weather"] = wx
    crop_default = (farmer["primary_crops"][0] if farmer and farmer["primary_crops"] else "Tomato")
    mandi = get_mandi_prices(crop_default, farmer["state"] if farmer else "")

    c1, c2 = st.columns(2)
    with c1:
        cur = wx["current"]
        st.subheader("🌦️ Weather Overview")
        st.metric(
            label=f"{wx['resolved_location']} ({'Live Open-Meteo' if wx['is_live'] else 'Sample Data'})",
            value=f"{cur['temperature_c']}°C · {cur['condition']}",
            delta=f"Humidity {cur['humidity_pct']}% · Wind {cur['wind_kmh']} km/h",
        )
        if wx.get("alerts"):
            st.info(f"**{wx['alerts'][0]['title']}:** {wx['alerts'][0]['detail']}")
    with c2:
        rec = mandi.get("recommended_market") or {}
        st.subheader("📊 Market Price Overview")
        st.metric(
            label=f"{mandi['crop_name']} ({'Live Agmarknet' if mandi['is_live'] else 'Reference Benchmark — Not Live'})",
            value=f"₹{rec.get('modal', 0):,.0f}/qtl",
            delta=f"{rec.get('mandi', '')} (₹{rec.get('min', 0):,.0f}–₹{rec.get('max', 0):,.0f})",
        )
        st.caption(f"Source: {mandi['source']}")

    st.subheader("⚡ Quick Access Features")
    cards = [
        ("🤝 Bargaining Simulator", "🤝 Bargaining Simulator"),
        ("🔬 Crop Disease Scan", "🔬 Crop Disease Detection"),
        ("🧪 Soil & Salinity", "🧪 Soil & Salinity"),
        ("🌿 Fertilizer & Manure", "🌿 Fertilizer & Manure"),
        ("📊 Mandi Intelligence", "📊 Mandi Intelligence"),
        ("🌦️ Weather Alerts", "🌦️ Smart Weather"),
        ("🗓️ 8-Stage Crop Plan", "🗓️ Crop Planner"),
        ("💰 Profit Calculator", "💰 Profit Calculator"),
    ]
    cols = st.columns(4)
    for idx, (label, target) in enumerate(cards):
        if cols[idx % 4].button(label, use_container_width=True, key=f"dash_btn_{idx}"):
            st.session_state["page"] = target
            st.rerun()


def _page_chatbot() -> None:
    lang = st.session_state["language"]
    st.header("🤖 AI Chatbot & Voice Assistant")
    st.caption("Speak or type in English, हिन्दी, or ಕನ್ನಡ. Includes automatic text fallback if microphone/speech-to-text is unavailable.")

    # Optional Voice Recording via Streamlit st.audio_input (when supported & Gemini configured)
    with st.expander("🎙️ Voice Input & Multilingual Audio Controls", expanded=False):
        st.write(
            "In browsers where cloud SpeechRecognition encounters a `network` error, you can record a voice note below "
            "(transcribed via Gemini Audio when `GEMINI_API_KEY` is configured) or type directly in the chat box."
        )
        if hasattr(st, "audio_input"):
            audio_val = st.audio_input("Record farming question (Kannada / Hindi / English)")
            if audio_val is not None and st.button("Transcribe & Ask Voice Note"):
                raw_bytes = audio_val.getvalue()
                b64 = base64.b64encode(raw_bytes).decode("ascii")
                tr = transcribe_audio_message(b64, mime_type="audio/wav", language=lang)
                if tr.get("ok"):
                    st.success(f"Heard: {tr['transcript']}")
                    _handle_chat_turn(tr["transcript"], lang)
                else:
                    st.warning(tr.get("error", "Voice transcription unavailable. Please type your question below."))
        else:
            st.info("Type your question below in English, हिन्दी, or ಕನ್ನಡ, and use the 🔊 Listen button on any reply.")

    for i, m in enumerate(st.session_state["chat_messages"]):
        with st.chat_message("user" if m["role"] == "user" else "assistant"):
            st.markdown(m["content"])
            if m["role"] == "assistant":
                _speak_button_widget(m["content"], lang, key=f"tts_{i}")

    sample_q = {
        "en": "My tomato leaves are curling upward, what should I do?",
        "hi": "टमाटर की पत्तियाँ ऊपर मुड़ रही हैं, क्या करूँ?",
        "kn": "ಟೊಮ್ಯಾಟೊ ಎಲೆಗಳು ಮುದುಡುತ್ತಿವೆ, ಏನು ಮಾಡಬೇಕು?",
    }[lang]
    if st.button(f"💡 Try sample: {sample_q}"):
        _handle_chat_turn(sample_q, lang)
        st.rerun()

    prompt = st.chat_input("Ask any farming question in English, हिन्दी, or ಕನ್ನಡ...")
    if prompt:
        _handle_chat_turn(prompt, lang)
        st.rerun()


def _handle_chat_turn(message: str, lang: str) -> None:
    farmer = st.session_state.get("farmer") or {}
    res = generate_chat_reply(message, language=lang, farmer_context=farmer, history=st.session_state["chat_messages"])
    st.session_state["chat_messages"].append({"role": "user", "content": message})
    st.session_state["chat_messages"].append({"role": "assistant", "content": res["reply"]})

    if farmer.get("id"):
        conn = get_connection()
        try:
            now = utc_now()
            conv_id = st.session_state.get("active_conv_id")
            if not conv_id:
                cur = conn.execute(
                    "INSERT INTO conversations (farmer_id, title, language, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                    (farmer["id"], message[:48], lang, now, now),
                )
                conv_id = cur.lastrowid
                st.session_state["active_conv_id"] = conv_id
            conn.execute(
                "INSERT INTO chat_messages (conversation_id, role, content, metadata_json, created_at) VALUES (?, 'user', ?, '{}', ?)",
                (conv_id, message, now),
            )
            conn.execute(
                "INSERT INTO chat_messages (conversation_id, role, content, metadata_json, created_at) VALUES (?, 'assistant', ?, '{}', ?)",
                (conv_id, res["reply"], now),
            )
            conn.commit()
        finally:
            conn.close()


def _page_disease() -> None:
    st.header("🔬 AI Crop Disease Detection")
    c1, c2 = st.columns([1, 1.15])
    with c1:
        crop = st.selectbox("Select Crop", SUPPORTED_CROPS)
        input_mode = st.radio("Image Source", ["Upload Crop Photo", "Take Camera Photo"], horizontal=True)
        uploaded = (
            st.file_uploader("Upload leaf/crop image", type=["jpg", "jpeg", "png", "webp"])
            if input_mode == "Upload Crop Photo"
            else st.camera_input("Capture leaf photo")
        )
        symptoms = st.text_area("Describe Symptoms (Optional)", placeholder="e.g. Yellow curling leaves, brown spots with rings...")
        analyze_clicked = st.button("🔍 Analyze Crop Health", type="primary", use_container_width=True)

    with c2:
        if analyze_clicked:
            if not uploaded and not symptoms.strip():
                st.error("Please upload/capture a crop photo or describe symptoms.")
                return
            img_b64 = None
            stats = None
            fname = ""
            if uploaded is not None:
                raw = uploaded.getvalue()
                fname = getattr(uploaded, "name", "camera.jpg")
                img_b64 = "data:image/jpeg;base64," + base64.b64encode(raw).decode("ascii")
                stats = _extract_pil_telemetry(raw)
                st.image(raw, caption=fname, width=280)

            res = analyze_crop_disease(crop, symptoms, img_b64, fname, stats)
            st.subheader(res["predicted_disease"])
            st.caption(f"Analysis Mode: {res['analysis_mode']}")
            st.metric("Confidence", f"{res['confidence_pct']}%", res["confidence_level"])
            if res["needs_expert_verification"]:
                st.warning(f"⚠️ **Expert Verification Recommended:** {res['verification_reason']}")
                if st.button("👨‍🌾 Escalate to KVK Expert"):
                    st.session_state["expert_prefill"] = {
                        "crop": crop,
                        "issue": f"Need expert check for {crop}: AI suggested {res['predicted_disease']} ({res['confidence_pct']}% confidence).",
                    }
                    st.session_state["page"] = "👨‍🌾 KVK Expert Help"
                    st.rerun()
            else:
                st.success(res["verification_reason"])

            st.write(f"**Simple Explanation:** {res['simple_explanation']}")
            st.write("**Causes:**", ", ".join(res.get("causes", [])))
            st.write("**🌿 Organic Treatment:**")
            for item in res.get("organic_treatment", []):
                st.markdown(f"- {item}")
            st.write("**🧪 Targeted Intervention:**")
            for item in res.get("chemical_treatment", []):
                st.markdown(f"- {item}")
            st.write("**🛡️ Prevention:**")
            for item in res.get("prevention", []):
                st.markdown(f"- {item}")


def _page_soil() -> None:
    st.header("🧪 Soil Intelligence & Salinity Detection")
    c1, c2 = st.columns([1, 1.2])
    with c1:
        ph = st.number_input("Soil pH (0–14)", min_value=0.0, max_value=14.0, value=7.8, step=0.1)
        ec = st.number_input("Electrical Conductivity (EC in dS/m)", min_value=0.0, max_value=30.0, value=2.6, step=0.1)
        texture = st.selectbox("Soil Texture", ["loam", "clay", "sandy"])
        n_lvl = st.selectbox("Nitrogen (N)", ["low", "medium", "high"], index=1)
        p_lvl = st.selectbox("Phosphorus (P)", ["low", "medium", "high"], index=1)
        k_lvl = st.selectbox("Potassium (K)", ["low", "medium", "high"], index=1)
        run = st.button("🔬 Analyze Soil & Salinity", type="primary", use_container_width=True)
    with c2:
        if run or st.session_state.get("latest_soil"):
            res = analyze_soil_salinity(ph, ec, texture, n_lvl, p_lvl, k_lvl) if run else st.session_state["latest_soil"]
            st.session_state["latest_soil"] = res
            st.metric("Soil Health Score", f"{res['health_score']}/100", res["salinity_class"])
            st.write(f"**pH Class:** {res['ph_class']} ({res['ph']}) | **EC:** {res['ec_dsm']} dS/m")
            st.info(f"**Why Salinity Affects Soil:** {res['why_salt_affects']}")
            st.write("**🛠️ Soil Improvement Methods:**")
            for step in res["improvement_methods"]:
                st.markdown(f"- {step}")
            st.write("**✅ Suitable Crops:**")
            for cr in res["suitable_crops"]:
                st.markdown(f"- **{cr['crop']}** (up to {cr['max_ec']}): {cr['note']}")


def _page_fertilizer() -> None:
    st.header("🌿 AI Fertilizer & Organic Manure Assistant")
    c1, c2 = st.columns(2)
    crop = c1.selectbox("Crop", SUPPORTED_CROPS)
    area = c2.number_input("Land Area (Acres)", min_value=0.1, max_value=1000.0, value=2.0, step=0.5)
    c3, c4, c5 = st.columns(3)
    soil = st.session_state.get("latest_soil") or {}
    ph = c3.number_input("Soil pH", min_value=0.0, max_value=14.0, value=float(soil.get("ph", 7.0)), step=0.1)
    ec = c4.number_input("Soil EC (dS/m)", min_value=0.0, max_value=30.0, value=float(soil.get("ec_dsm", 1.0)), step=0.1)
    pref = c5.selectbox("Nutrient Strategy", ["integrated", "organic", "chemical"])

    res = recommend_fertilizers(crop, area, ph, ec, pref)
    st.success(res["strategy_note"])
    for adj in res["soil_adjustments"]:
        st.warning(adj)

    m1, m2, m3 = st.columns(3)
    m1.metric("Urea Estimate", f"{res['total_chemical_estimate_kg']['Urea']} kg")
    m2.metric("DAP Estimate", f"{res['total_chemical_estimate_kg']['DAP']} kg")
    m3.metric("MOP (Potash) Estimate", f"{res['total_chemical_estimate_kg']['MOP']} kg")

    st.subheader("🐄 Organic Manure Options")
    for o in res["organic_recommendations"]:
        st.markdown(f"- {o}")
    st.subheader("⏱️ Stage-wise Application Schedule")
    st.table(res["chemical_schedule"])
    st.info(f"**How to Apply:** {res['when_and_how']}")
    st.subheader("⚖️ Organic vs Chemical Fertilizers")
    st.table(res["organic_vs_chemical"])


def _page_bargaining() -> None:
    st.header("🤝 AI Farmer Bargaining Simulator")
    st.caption("Practice countering low buyer offers in Beginner or Advanced mode with live AI coaching and a 0–100 scorecard.")
    b = st.session_state.get("bargain_state")

    if not b:
        with st.form("bargain_setup"):
            c1, c2 = st.columns(2)
            crop = c1.selectbox("Crop", SUPPORTED_CROPS)
            qty = c2.text_input("Quantity", "2 Quintals (200 kg)")
            c3, c4 = st.columns(2)
            grade = c3.selectbox("Quality Grade", ["Grade A (Clean & Sorted)", "Grade B (Standard Mixed)", "Organic Certified Lot"])
            mode = c4.selectbox("Difficulty Mode", ["beginner", "advanced"])
            c5, c6 = st.columns(2)
            expected = c5.number_input("Expected Selling Price (₹)", min_value=100.0, value=5000.0, step=100.0)
            cost = c6.number_input("Production + Transport Cost (₹)", min_value=0.0, value=3200.0, step=100.0)
            if st.form_submit_button("🎬 Start Negotiation Practice", type="primary", use_container_width=True):
                started = start_bargaining_session(crop, qty, grade, expected, cost, mode)
                st.session_state["bargain_state"] = {
                    "session": {
                        "crop_name": crop,
                        "quantity_label": qty,
                        "quality_grade": grade,
                        "mode": mode,
                        "expected_price": expected,
                        "production_cost": cost,
                        "buyer_opening_offer": started["buyer_opening_offer"],
                        "current_buyer_offer": started["buyer_opening_offer"],
                        "walk_away_floor": started["walk_away_floor"],
                    },
                    "transcript": [
                        {
                            "role": "buyer",
                            "content": started["buyer_reply"],
                            "offer": started["buyer_opening_offer"],
                            "coach_tip": started["coach_tip"],
                        }
                    ],
                    "evaluation": None,
                }
                st.rerun()
        return

    s = b["session"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Buyer Opening", f"₹{s['buyer_opening_offer']:,.0f}")
    m2.metric("Current Offer", f"₹{s['current_buyer_offer']:,.0f}", f"+₹{s['current_buyer_offer'] - s['buyer_opening_offer']:,.0f}")
    m3.metric("Your Target", f"₹{s['expected_price']:,.0f}")
    m4.metric("Walk-Away Floor", f"₹{s['walk_away_floor']:,.0f}")

    progress = min(1.0, max(0.05, s["current_buyer_offer"] / max(1.0, s["expected_price"])))
    st.progress(progress)

    col_chat, col_coach = st.columns([1.4, 0.9])
    with col_chat:
        for msg in b["transcript"]:
            with st.chat_message("user" if msg["role"] == "farmer" else "assistant"):
                st.markdown(msg["content"])

        if b["evaluation"]:
            ev = b["evaluation"]
            st.success(f"🏆 **Score: {ev['total_score']}/100 ({ev['tier']})** · Gained +₹{ev['money_gained_vs_opening']:,.0f}")
            st.write(ev["breakdown"])
            for f in ev["feedback"]:
                st.markdown(f"- {f}")
        else:
            reply = st.chat_input("Counter with your quality, transport cost, mandi rate & ₹ price...")
            if reply:
                turn = process_bargaining_turn(s, reply, b["transcript"])
                s["current_buyer_offer"] = turn["new_buyer_offer"]
                b["transcript"].append({"role": "farmer", "content": reply})
                b["transcript"].append(
                    {"role": "buyer", "content": turn["buyer_reply"], "offer": turn["new_buyer_offer"], "coach_tip": turn["coach_tip"]}
                )
                st.rerun()

        b1, b2 = st.columns(2)
        if not b["evaluation"] and b1.button("🏁 Finish & Get Scorecard", type="primary", use_container_width=True):
            b["evaluation"] = evaluate_bargaining_session(s, b["transcript"])
            st.rerun()
        if b2.button("↺ New Scenario", use_container_width=True):
            st.session_state["bargain_state"] = None
            st.rerun()

    with col_coach:
        last_buyer = next((m for m in reversed(b["transcript"]) if m["role"] == "buyer"), {})
        st.subheader("🧠 Live AI Coach")
        st.info(last_buyer.get("coach_tip", "Explain quality, transport costs, and market rate calmly."))


def _page_mandi() -> None:
    st.header("📊 Mandi Intelligence")
    c1, c2 = st.columns(2)
    crop = c1.selectbox("Crop", SUPPORTED_CROPS)
    state = c2.text_input("State Filter (Optional)", "")
    res = get_mandi_prices(crop, state)

    if res["is_live"]:
        st.success(f"● **Live Data** · Source: {res['source']} · Updated: {res['last_updated']}")
    else:
        st.warning(f"**Reference MSP / Benchmark (Not Live)** · {res.get('notice', res['source'])}")

    m1, m2 = st.columns(2)
    m1.metric("GoI MSP Reference", f"₹{res['msp_2025_26']:,.0f}/qtl" if res["msp_2025_26"] else "No Fixed MSP", res["msp_note"])
    rec = res.get("recommended_market") or {}
    m2.metric("Highest Modal Rate", f"₹{rec.get('modal', 0):,.0f}/qtl", rec.get("mandi", ""))
    st.table(res["markets"])


def _page_weather() -> None:
    st.header("🌦️ Smart Weather Assistant")
    loc = st.text_input("District / City", "Mandya, Karnataka")
    wx = get_weather_for_location(loc)
    st.session_state["latest_weather"] = wx
    st.caption(f"Location: {wx['resolved_location']} | Source: {wx['source']} | Updated: {wx['last_updated']}")
    cur = wx["current"]
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Temperature", f"{cur['temperature_c']}°C", cur["condition"])
    m2.metric("Humidity", f"{cur['humidity_pct']}%")
    m3.metric("Wind", f"{cur['wind_kmh']} km/h")
    m4.metric("Rain", f"{cur['rain_mm']} mm")
    for a in wx.get("alerts", []):
        st.info(f"**{a['title']}:** {a['detail']}")
    st.subheader("🚜 Recommended Farming Activities")
    for act in wx.get("recommended_activities", []):
        st.markdown(f"- {act}")
    st.subheader("📅 7-Day Forecast")
    st.table(wx.get("daily", []))


def _page_planner() -> None:
    st.header("🗓️ Smart Crop Planner (8-Stage Journey)")
    c1, c2, c3, c4 = st.columns(4)
    crop = c1.selectbox("Crop", SUPPORTED_CROPS)
    sow = c2.date_input("Sowing Date", value=date.today())
    area = c3.number_input("Land Area (Acres)", min_value=0.1, value=1.5, step=0.5)
    irr = c4.selectbox("Irrigation", ["drip", "furrow", "sprinkler", "rainfed"])
    plan = generate_crop_plan(crop, sow.strftime("%Y-%m-%d"), area, irr)
    st.success(f"**{plan['crop_name']}** ({plan['land_area_acres']} acres) · Expected Harvest (~{plan['duration_days']} days): **{plan['expected_harvest_date']}**")
    for stg in plan["stages"]:
        st.checkbox(f"**Step {stg['step']}: {stg['title']}** ({stg['date_window']}) — {stg['guidance']}", key=f"plan_{crop}_{stg['id']}")


def _page_profit() -> None:
    st.header("💰 Farmer Profit Calculator")
    c1, c2 = st.columns(2)
    with c1:
        crop = st.selectbox("Crop Type", SUPPORTED_CROPS)
        area = st.number_input("Land Area (Acres)", min_value=0.1, value=2.0, step=0.5)
        seed = st.number_input("Seed Expense (₹)", min_value=0.0, value=6500.0, step=500.0)
        fert = st.number_input("Fertilizer & Manure Expense (₹)", min_value=0.0, value=12000.0, step=500.0)
        labour = st.number_input("Labour Expense (₹)", min_value=0.0, value=24000.0, step=500.0)
        irrig = st.number_input("Irrigation Expense (₹)", min_value=0.0, value=4500.0, step=500.0)
        other = st.number_input("Sprays / Transport / Other (₹)", min_value=0.0, value=9000.0, step=500.0)
        prod = st.number_input("Expected Production", min_value=0.5, value=55.0, step=1.0)
        unit = st.selectbox("Unit", ["Quintal", "Kg", "Ton"])
        price = st.number_input("Expected Selling Price (₹/Unit)", min_value=0.0, value=2100.0, step=50.0)

    res = calculate_profit(crop, area, seed, fert, labour, irrig, other, prod, unit, price)
    with c2:
        st.metric("Net Profit / Loss", f"₹{res['net_profit']:,.0f}", f"ROI {res['roi_pct']}%")
        m1, m2, m3 = st.columns(3)
        m1.metric("Total Expense", f"₹{res['total_expense']:,.0f}")
        m2.metric("Gross Revenue", f"₹{res['gross_revenue']:,.0f}")
        m3.metric("Break-Even Price", f"₹{res['break_even_price']:,.2f}/{unit}")
        st.bar_chart({x["label"]: x["amount"] for x in res["expense_breakdown"]})
        for tip in res["tips"]:
            st.info(tip)


def _page_water() -> None:
    st.header("💧 Smart Water Management")
    c1, c2, c3 = st.columns(3)
    crop = c1.selectbox("Crop", SUPPORTED_CROPS)
    tex = c2.selectbox("Soil Texture", ["loam", "sandy", "clay"])
    stg = c3.selectbox("Growth Stage", ["vegetative", "flowering", "fruiting", "maturity"])
    c4, c5, c6 = st.columns(3)
    rain = c4.number_input("Recent Rain (mm)", min_value=0.0, value=0.0, step=1.0)
    temp = c5.number_input("Day Temp (°C)", value=30.0, step=1.0)
    ec = c6.number_input("Soil EC (dS/m)", min_value=0.0, value=0.9, step=0.1)

    res = calculate_water_schedule(crop, tex, stg, rain, temp, ec)
    st.success(res["next_irrigation_advice"])
    st.write(f"**Best Method:** {res['recommended_method']}")
    st.markdown(f"- **Soil:** {res['soil_note']}\n- **Stage:** {res['stage_note']}\n- **Salinity:** {res['salinity_note']}")
    st.subheader("🌿 Water-Saving Techniques")
    for t_tip in res["water_saving_tips"]:
        st.markdown(f"- {t_tip}")


def _page_expert() -> None:
    st.header("👨‍🌾 KVK & Agriculture Expert Assistance")
    st.info("📞 **Kisan Call Centre (All India Toll-Free):** `1800-180-1551` (6 AM – 10 PM, 22 Indian languages)")
    prefill = st.session_state.get("expert_prefill") or {}

    with st.form("expert_req_form"):
        crop = st.selectbox("Crop", SUPPORTED_CROPS + ["General"])
        kvk = st.selectbox("Select KVK Center", [f"{k['state']} — {k['kvk_name']}" for k in KVK_DIRECTORY])
        urgency = st.selectbox("Urgency", ["normal", "high"])
        issue = st.text_area("Describe Your Question", value=prefill.get("issue", ""))
        if st.form_submit_button("📩 Submit Expert Request", type="primary"):
            farmer = st.session_state.get("farmer")
            if not farmer:
                st.warning("Please click 'Try Demo Farmer Account' or register in Profile first to save requests.")
            elif len(issue.strip()) < 10:
                st.error("Please enter at least 10 characters describing your issue.")
            else:
                conn = get_connection()
                try:
                    conn.execute(
                        "INSERT INTO expert_requests (farmer_id, crop_name, kvk_center, issue_summary, urgency, attached_context_json, status, created_at) VALUES (?, ?, ?, ?, ?, '{}', 'Submitted (Local KVK Demo Queue)', ?)",
                        (farmer["id"], crop, kvk, issue.strip(), urgency, utc_now()),
                    )
                    conn.commit()
                    st.success("Request saved to your farming history!")
                    st.session_state["expert_prefill"] = None
                finally:
                    conn.close()

    st.subheader("🏛️ KVK Directory")
    st.table(KVK_DIRECTORY)


def _page_profile() -> None:
    st.header("🪪 Farmer Profile, Secure Database & Settings")
    farmer = st.session_state.get("farmer")

    if not farmer:
        t_login, t_reg = st.tabs(["Sign In", "New Farmer Registration"])
        with t_login:
            with st.form("login_form"):
                pid = st.text_input("Phone or Farmer ID", placeholder="demo-farmer")
                pwd = st.text_input("Password", type="password")
                if st.form_submit_button("Sign In", type="primary"):
                    conn = get_connection()
                    try:
                        row = conn.execute("SELECT * FROM farmers WHERE phone_or_id = ?", (pid.strip(),)).fetchone()
                        if row and verify_password(pwd, row["password_hash"], row["password_salt"]):
                            st.session_state["farmer"] = _safe_farmer_dict(row)
                            st.rerun()
                        else:
                            st.error("Invalid Phone/ID or password.")
                    finally:
                        conn.close()
        with t_reg:
            with st.form("reg_form"):
                name = st.text_input("Full Name *")
                pid = st.text_input("Phone or Farmer ID *")
                state = st.text_input("State *", "Karnataka")
                district = st.text_input("District *", "Mandya")
                land = st.number_input("Land Size (Acres)", min_value=0.1, value=2.0)
                crops_txt = st.text_input("Primary Crops (comma separated)", "Tomato, Rice, Sweet Potato")
                pwd = st.text_input("Password (min 6 chars) *", type="password")
                st.caption("Privacy-First: Aadhaar is strictly optional; full 12-digit Aadhaar numbers are never stored.")
                aadhaar_consent = st.checkbox("Optional: store only last 4 digits of Aadhaar")
                aadhaar_last4 = st.text_input("Optional last 4 digits only", max_chars=4)
                if st.form_submit_button("Create Secure Account", type="primary"):
                    a_val, a_err = sanitize_optional_aadhaar(aadhaar_last4, aadhaar_consent)
                    if a_err:
                        st.error(a_err)
                    elif len(name.strip()) < 2 or len(pid.strip()) < 4 or len(pwd) < 6:
                        st.error("Please fill Name, Phone/ID (4+ chars), and Password (6+ chars).")
                    else:
                        h, s = hash_password(pwd)
                        now = utc_now()
                        conn = get_connection()
                        try:
                            cur = conn.execute(
                                """
                                INSERT INTO farmers (
                                    full_name, phone_or_id, password_hash, password_salt,
                                    state, district, village_or_taluk, land_size_acres,
                                    primary_crops, preferred_language, aadhaar_last4_optional,
                                    aadhaar_consent, is_demo, created_at, updated_at
                                ) VALUES (?, ?, ?, ?, ?, ?, '', ?, ?, ?, ?, ?, 0, ?, ?)
                                """,
                                (
                                    name.strip(),
                                    pid.strip(),
                                    h,
                                    s,
                                    state.strip(),
                                    district.strip(),
                                    land,
                                    json.dumps([c.strip() for c in crops_txt.split(",") if c.strip()]),
                                    st.session_state["language"],
                                    a_val,
                                    1 if aadhaar_consent else 0,
                                    now,
                                    now,
                                ),
                            )
                            conn.commit()
                            row = conn.execute("SELECT * FROM farmers WHERE id = ?", (cur.lastrowid,)).fetchone()
                            st.session_state["farmer"] = _safe_farmer_dict(row)
                            st.rerun()
                        except Exception as exc:
                            st.error(f"Could not register: {exc}")
                        finally:
                            conn.close()
        return

    st.success(f"Signed in as **{farmer['full_name']}** (`{farmer['phone_or_id']}`)")
    with st.expander("🔐 Optional Runtime API Keys (Gemini AI & data.gov.in Agmarknet)"):
        g_key = st.text_input("Gemini API Key", type="password", placeholder="Leave empty to keep existing")
        d_key = st.text_input("data.gov.in API Key", type="password", placeholder="Leave empty to keep existing")
        if st.button("Apply Keys"):
            if g_key.strip():
                RUNTIME_KEYS["gemini_api_key"] = g_key.strip()
            if d_key.strip():
                RUNTIME_KEYS["data_gov_api_key"] = d_key.strip()
            st.success("Runtime keys updated for this session.")

    conn = get_connection()
    try:
        fid = farmer["id"]
        st.subheader("📜 Saved Farming History")
        convs = [dict(r) for r in conn.execute("SELECT title, language, updated_at FROM conversations WHERE farmer_id = ? ORDER BY updated_at DESC LIMIT 8", (fid,)).fetchall()]
        soils = [dict(r) for r in conn.execute("SELECT ph, ec_dsm, salinity_class, created_at FROM soil_tests WHERE farmer_id = ? ORDER BY created_at DESC LIMIT 8", (fid,)).fetchall()]
        reqs = [dict(r) for r in conn.execute("SELECT crop_name, kvk_center, status, created_at FROM expert_requests WHERE farmer_id = ? ORDER BY created_at DESC LIMIT 8", (fid,)).fetchall()]
        c1, c2, c3 = st.columns(3)
        c1.write("**💬 Conversations**")
        c1.table(convs or [{"info": "None yet"}])
        c2.write("**🧪 Soil Tests**")
        c2.table(soils or [{"info": "None yet"}])
        c3.write("**👨‍🌾 KVK Requests**")
        c3.table(reqs or [{"info": "None yet"}])
    finally:
        conn.close()


def main() -> None:
    _bootstrap()
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)
    page = _render_sidebar()

    routes = {
        "🏡 Dashboard": _page_dashboard,
        "🤖 AI Chatbot & Voice": _page_chatbot,
        "🔬 Crop Disease Detection": _page_disease,
        "🧪 Soil & Salinity": _page_soil,
        "🌿 Fertilizer & Manure": _page_fertilizer,
        "🤝 Bargaining Simulator": _page_bargaining,
        "📊 Mandi Intelligence": _page_mandi,
        "🌦️ Smart Weather": _page_weather,
        "🗓️ Crop Planner": _page_planner,
        "💰 Profit Calculator": _page_profit,
        "💧 Water Management": _page_water,
        "👨‍🌾 KVK Expert Help": _page_expert,
        "🪪 Profile & History": _page_profile,
    }
    routes.get(page, _page_dashboard)()


if __name__ == "__main__":
    main()
