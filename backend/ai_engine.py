"""AI Engine integrating Gemini API (when configured) and rich multilingual offline/agronomic engines."""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from typing import Any

from backend.agri_knowledge import (
    DISEASE_LIBRARY,
    GENERIC_CROP_DISEASES,
    MSP_AND_BENCHMARK_REFERENCE,
)
from backend.config import RUNTIME_KEYS

LANGUAGE_NAMES = {
    "en": "English (simple, warm, farmer-friendly)",
    "hi": "Hindi (सरल, स्पष्ट और किसान-अनुकूल हिन्दी भाषा में)",
    "kn": "Kannada (ಸರಳ ಮತ್ತು ರೈತ ಸ್ನೇಹಿ ಕನ್ನಡ ಭಾಷೆಯಲ್ಲಿ)",
}


def _call_gemini(prompt: str, image_b64: str | None = None, mime_type: str = "image/jpeg") -> str | None:
    """Call Gemini generateContent REST API if GEMINI_API_KEY is configured."""
    api_key = RUNTIME_KEYS.get("gemini_api_key", "").strip()
    if not api_key:
        return None
    model = RUNTIME_KEYS.get("gemini_model", "gemini-3.5-flash-lite") or "gemini-3.5-flash-lite"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{urllib.parse.quote(model)}:generateContent?key={urllib.parse.quote(api_key)}"

    parts: list[dict[str, Any]] = [{"text": prompt}]
    if image_b64:
        # Strip data URL prefix if present
        raw_b64 = image_b64.split(",", 1)[-1].strip()
        parts.append({"inline_data": {"mime_type": mime_type or "image/jpeg", "data": raw_b64}})

    body = json.dumps(
        {
            "contents": [{"parts": parts}],
            "generationConfig": {"temperature": 0.4, "maxOutputTokens": 1100},
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=18) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = data.get("candidates") or []
        if not candidates:
            return None
        text_parts = candidates[0].get("content", {}).get("parts", [])
        return "\n".join(p.get("text", "") for p in text_parts if p.get("text")).strip() or None
    except Exception:
        return None


def transcribe_audio_message(
    audio_b64: str,
    mime_type: str = "audio/webm",
    language: str = "en",
) -> dict[str, Any]:
    """
    Transcribe recorded farmer speech via Gemini multimodal audio when configured.
    Provides a structured non-crashing response when Gemini is unavailable so the
    frontend can activate its text-based fallback cleanly.
    """
    if not audio_b64 or not str(audio_b64).strip():
        return {"ok": False, "reason": "empty_audio", "error": "No audio data received."}

    api_key = RUNTIME_KEYS.get("gemini_api_key", "").strip()
    if not api_key:
        return {
            "ok": False,
            "reason": "gemini_not_configured",
            "error": "Browser speech recognition hit a network error and no Gemini API key is configured for server-side audio transcription. Please use the text input below.",
        }

    lang_label = LANGUAGE_NAMES.get(language, LANGUAGE_NAMES["en"])
    model = RUNTIME_KEYS.get("gemini_model", "gemini-3.5-flash-lite") or "gemini-3.5-flash-lite"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{urllib.parse.quote(model)}:generateContent?key={urllib.parse.quote(api_key)}"
    raw_b64 = str(audio_b64).split(",", 1)[-1].strip()
    clean_mime = (mime_type or "audio/webm").split(";")[0].strip()

    body = json.dumps(
        {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                f"Transcribe the farmer's spoken audio accurately in {lang_label}. "
                                "Return ONLY the transcribed sentence with no extra commentary."
                            )
                        },
                        {"inline_data": {"mime_type": clean_mime, "data": raw_b64}},
                    ]
                }
            ],
            "generationConfig": {"temperature": 0.1, "maxOutputTokens": 300},
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        candidates = data.get("candidates") or []
        transcript = ""
        if candidates:
            parts = candidates[0].get("content", {}).get("parts", [])
            transcript = " ".join(p.get("text", "") for p in parts if p.get("text")).strip()
        if not transcript:
            return {"ok": False, "reason": "empty_transcript", "error": "Could not understand audio. Please try again or type your question."}
        return {"ok": True, "transcript": transcript, "engine": f"Gemini Audio ({model})"}
    except Exception as exc:
        return {"ok": False, "reason": "transcription_failed", "error": f"Audio transcription unavailable ({exc}). Please type your question below."}


def _extract_json_block(text: str) -> dict[str, Any] | None:
    if not text:
        return None
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return None


def generate_chat_reply(
    message: str,
    language: str = "en",
    farmer_context: dict[str, Any] | None = None,
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Generate a helpful, step-by-step agricultural response in English, Hindi, or Kannada."""
    lang_code = language if language in LANGUAGE_NAMES else "en"
    ctx = farmer_context or {}
    ctx_summary = (
        f"Farmer: {ctx.get('full_name', 'Farmer')}, Location: {ctx.get('district', '')}, {ctx.get('state', 'India')}, "
        f"Land: {ctx.get('land_size_acres', 2)} acres, Crops: {ctx.get('primary_crops', [])}."
    )
    if ctx.get("latest_soil"):
        ctx_summary += f" Latest Soil Test: {ctx['latest_soil']}."

    history_text = ""
    if history:
        recent = history[-6:]
        history_text = "\n".join(f"{m['role'].upper()}: {m['content']}" for m in recent)

    gemini_prompt = (
        "You are KrishiMitra, an empathetic, practical Indian smart farming assistant.\n"
        f"Reply ONLY in {LANGUAGE_NAMES[lang_code]}.\n"
        "Use simple farmer-friendly language, avoid heavy scientific jargon, give clear numbered steps, "
        "and mention organic options alongside safe chemical options. If uncertain, advise consulting the nearest KVK.\n"
        f"Farmer Context: {ctx_summary}\n"
        f"Recent Chat:\n{history_text}\n\n"
        f"Farmer Question: {message}"
    )

    ai_text = _call_gemini(gemini_prompt)
    if ai_text:
        return {"reply": ai_text, "ai_mode": f"Gemini AI ({RUNTIME_KEYS.get('gemini_model', 'gemini-3.5-flash-lite')})"}

    # Rich local multilingual agronomic reasoning engine fallback
    q = message.lower()
    reply = _offline_chat_response(q, message, lang_code, ctx)
    return {
        "reply": reply,
        "ai_mode": "KrishiMitra Local Agri-Engine (Add Gemini API Key in Settings for full LLM)",
    }


def _offline_chat_response(q: str, raw: str, lang: str, ctx: dict[str, Any]) -> str:
    district = ctx.get("district") or "your district"
    state = ctx.get("state") or "your state"

    # Topic matching
    if any(w in q for w in ["salt", "salin", "ec", "ph", "alkal", "क्षार", "नमक", "ಉಪ್ಪು", "ಮಣ್ಣು"]):
        if lang == "hi":
            return (
                "मिट्टी में अधिक नमक (Salinity) या क्षारीयता फसल की जड़ों को पानी सोखने से रोकती है:\n"
                "1. **अच्छे पानी से लीचिंग करें**: खेत में जल निकासी (drainage) बनाकर साफ पानी से सिंचाई करें ताकि नमक जड़ों से नीचे बह जाए।\n"
                "2. **गोबर की खाद व केंचुआ खाद डालें**: प्रति एकड़ 6–8 टन सड़ी गोबर खाद या ढैंचा हरी खाद मिलाएं।\n"
                "3. **सही फसल चुनें**: यदि EC 4 dS/m से ऊपर है तो जौ, सरसों, कपास या KRL-210 जैसी नमक-सहिष्णु गेहूँ किस्में लगाएं।\n"
                "👉 सटीक जांच के लिए **Soil Intelligence** टैब में अपना pH और EC मान दर्ज करें।"
            )
        if lang == "kn":
            return (
                "ಮಣ್ಣಿನಲ್ಲಿ ಉಪ್ಪಿನಾಂಶ (Salinity) ಹೆಚ್ಚಾದರೆ ಬೇರುಗಳು ನೀರು ಹೀರುವುದು ಕಷ್ಟವಾಗುತ್ತದೆ:\n"
                "1. **ಶುದ್ಧ ನೀರಿನಿಂದ ತೊಳೆಯಿರಿ (Leaching)**: ಉತ್ತಮ ಬಸಿದು ಹೋಗುವ ವ್ಯವಸ್ಥೆ ಮಾಡಿ ಸಿಹಿ ನೀರು ಹಾಯಿಸಿ ಉಪ್ಪನ್ನು ಕೆಳಗೆ ತಳ್ಳಿ.\n"
                "2. **ಸಾವಯವ ಗೊಬ್ಬರ ಬಳಸಿ**: ಎಕರೆಗೆ 6–8 ಟನ್ ಚೆನ್ನಾಗಿ ಕೊಳೆತ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಅಥವಾ ಎರೆಹುಳು ಗೊಬ್ಬರ ಸೇರಿಸಿ.\n"
                "3. **ಉಪ್ಪು ತಡೆಯುವ ಬೆಳೆಗಳು**: EC ಹೆಚ್ಚಿದ್ದರೆ ಹತ್ತಿ, ಸಾಸಿವೆ, ಬಾರ್ಲಿ ಅಥವಾ ಉಪ್ಪು ಸಹಿಷ್ಣು ಭತ್ತ/ಗೋಧಿ ತಳಿಗಳನ್ನು ಬೆಳೆಯಿರಿ.\n"
                "👉 **Soil Intelligence** ವಿಭಾಗದಲ್ಲಿ ನಿಮ್ಮ ಮಣ್ಣಿನ pH ಮತ್ತು EC ನಮೂದಿಸಿ ಸಂಪೂರ್ಣ ವರದಿ ಪಡೆಯಿರಿ."
            )
        return (
            "Excess soil salt (high EC) pulls moisture away from crop roots and blocks nutrients. Here is what helps:\n"
            "1. **Leach with Clean Water**: Flood gently with low-salt water while ensuring open drainage channels carry salt below the root zone.\n"
            "2. **Add Heavy Organic Matter**: Mix 6–8 tonnes/acre of well-rotted cow dung manure (FYM) or vermicompost + straw mulch to stop salt crusting.\n"
            "3. **Grow Salt-Tolerant Crops**: For higher EC (>3 dS/m), choose Barley, Mustard, Cotton, or salt-tolerant Rice (CSR-36) / Wheat (KRL-210).\n"
            "👉 Open the **Soil Intelligence** module to enter your exact pH & EC for a tailored crop & reclamation plan."
        )

    if any(w in q for w in ["disease", "spot", "curl", "blight", "yellow", "leaf", "pest", "रोग", "पत्ती", "कीट", "ರೋಗ", "ಎಲೆ"]):
        if lang == "hi":
            return (
                "फसल रोग और पत्तियों की समस्या से निपटने के सरल कदम:\n"
                "1. **प्रभावित पत्तियाँ हटाएँ**: निचली सूखी या धब्बेदार पत्तियों को तुरंत खेत से बाहर निकालें।\n"
                "2. **जैविक सुरक्षा**: सफेद मक्खी या रस चूसने वाले कीटों के लिए प्रति एकड़ 10 पीले चिपचिपे ट्रैप और नीम का तेल (3–5 मिली/लीटर) छिड़कें।\n"
                "3. **फोटो जाँच करें**: सटीक पहचान के लिए **Disease Detection** टैब में पत्ती की साफ तस्वीर अपलोड करें।"
            )
        if lang == "kn":
            return (
                "ಬೆಳೆ ರೋಗ ಮತ್ತು ಎಲೆಗಳ ಸಮಸ್ಯೆಗೆ ಸರಳ ಪರಿಹಾರ ಕ್ರಮಗಳು:\n"
                "1. **ರೋಗಗ್ರಸ್ತ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ**: ಕೆಳಭಾಗದ ಕಲೆ ಇರುವ ಅಥವಾ ಮುದುಡಿದ ಎಲೆಗಳನ್ನು ತಕ್ಷಣ ತೆಗೆದು ನಾಶಪಡಿಸಿ.\n"
                "2. **ಸಾವಯವ ನಿಯಂತ್ರಣ**: ಬಿಳಿ ನೊಣ ಮತ್ತು ರಸ ಹೀರುವ ಕೀಟಗಳಿಗೆ ಎಕರೆಗೆ 10 ಹಳದಿ ಅಂಟು ಬಲೆ ಮತ್ತು ಬೇವಿನ ಎಣ್ಣೆ (3–5 ಮಿಲಿ/ಲೀಟರ್) ಸಿಂಪಡಿಸಿ.\n"
                "3. **ಫೋಟೋ ಪರೀಕ್ಷೆ**: **Disease Detection** ವಿಭಾಗದಲ್ಲಿ ಎಲೆಯ ಸ್ಪಷ್ಟ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ."
            )
        return (
            "To handle leaf spots, curling, or crop disease safely:\n"
            "1. **Isolate Early**: Prune badly spotted lower leaves (or uproot early virus-curled plants) so infection stops spreading.\n"
            "2. **Organic First Aid**: Spray Neem oil (3–5 ml/litre) + install yellow sticky traps (10/acre) for whiteflies/aphids.\n"
            "3. **Check Drainage & Nitrogen**: Avoid excess Urea and evening overhead watering, which trigger fungal blights.\n"
            "👉 Upload a clear photo in **AI Crop Disease Detection** for confidence-scored diagnosis and treatment."
        )

    if any(w in q for w in ["price", "mandi", "sell", "bargain", "buyer", "market", "भाव", "मंडी", "ಬೆಲೆ", "ಮಾರುಕಟ್ಟೆ"]):
        if lang == "hi":
            return (
                "अच्छा मंडी भाव पाने और मोलभाव करने के 4 मजबूत तरीके:\n"
                "1. **ग्रेडिंग करें**: खराब और दागी माल अलग करके ग्रेड-A माल अलग पैक करें—इससे 15–25% ज्यादा दाम मिलता है।\n"
                "2. **लागत और मंडी भाव जानें**: बेचने से पहले **Mandi Intelligence** में आसपास की मंडियों के भाव देखें और अपना न्यूनतम लाभ मूल्य तय रखें।\n"
                "3. **अभ्यास करें**: **AI Bargaining Simulator** में व्यापारी से मोलभाव का अभ्यास करें ताकि आप आत्मविश्वास से सही दाम मांग सकें!"
            )
        if lang == "kn":
            return (
                "ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಉತ್ತಮ ಬೆಲೆ ಪಡೆಯಲು 4 ಪ್ರಮುಖ ತಂತ್ರಗಳು:\n"
                "1. **ಗ್ರೇಡಿಂಗ್ ಮಾಡಿ**: ಉತ್ತಮ ಗುಣಮಟ್ಟದ ಬೆಳೆಯನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ವಿಂಗಡಿಸಿ ತಂದರೆ 15–25% ಹೆಚ್ಚಿನ ಬೆಲೆ ಸಿಗುತ್ತದೆ.\n"
                "2. **ಬೆಲೆ ಹೋಲಿಕೆ ಮಾಡಿ**: ಮಾರಾಟಕ್ಕೆ ಮುನ್ನ **Mandi Intelligence** ನಲ್ಲಿ ವಿವಿಧ ಮಂಡಿಗಳ ದರ ನೋಡಿ.\n"
                "3. **ಚೌಕಾಶಿ ಅಭ್ಯಾಸ ಮಾಡಿ**: **AI Bargaining Simulator** ನಲ್ಲಿ ವ್ಯಾಪಾರಿಯೊಂದಿಗೆ ಆತ್ಮವಿಶ್ವಾಸದಿಂದ ಬೆಲೆ ಮಾತನಾಡುವುದನ್ನು ಅಭ್ಯಾಸ ಮಾಡಿ!"
            )
        return (
            "To get a fairer selling price at the mandi:\n"
            "1. **Sort & Grade**: Separating Grade-A produce from damaged pieces alone raises buyer offers by 15–25%.\n"
            "2. **Know Your Break-Even Cost**: Use **Profit Calculator** so you never sell below your seed + fertilizer + transport cost.\n"
            "3. **Practice Before You Go**: Open our **AI Bargaining Simulator** to practice countering lowball offers using quality, cost, and mandi demand!"
        )

    if any(w in q for w in ["fertilizer", "urea", "manure", "vermicompost", "cow dung", "खाद", "उर्वरक", "ಗೊಬ್ಬರ"]):
        if lang == "hi":
            return (
                "संतुलित खाद प्रबंधन से खर्च कम और उपज ज्यादा होती है:\n"
                "1. **आधार में जैविक खाद**: बुवाई से पहले प्रति एकड़ 4–5 टन गोबर की खाद या 1.5 टन वर्मीकम्पोस्ट मिलाएं।\n"
                "2. **यूरिया किश्तों में दें**: एक साथ ज्यादा यूरिया न डालें—इससे कीट/रोग बढ़ते हैं। इसे 2–3 बार में बांटकर नमी वाली मिट्टी में दें।\n"
                "👉 **Fertilizer & Manure** टैब में अपनी फसल के अनुसार सही मात्रा देखें।"
            )
        if lang == "kn":
            return (
                "ಸಮತೋಲಿತ ಗೊಬ್ಬರ ಬಳಕೆಯಿಂದ ಖರ್ಚು ಕಡಿಮೆ ಮಾಡಿ ಇಳುವರಿ ಹೆಚ್ಚಿಸಬಹುದು:\n"
                "1. **ಸಾವಯವ ಬುನಾದಿ**: ನಾಟಿಗೆ ಮುನ್ನ ಎಕರೆಗೆ 4–5 ಟನ್ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ ಅಥವಾ 1.5 ಟನ್ ಎರೆಹುಳು ಗೊಬ್ಬರ ಸೇರಿಸಿ.\n"
                "2. **ಕಂತುಗಳಲ್ಲಿ ಯೂರಿಯಾ**: ಒಮ್ಮೆಲೇ ಹೆಚ್ಚು ಯೂರಿಯಾ ಹಾಕಿದರೆ ರೋಗ ಹೆಚ್ಚುತ್ತದೆ; 2–3 ಕಂತುಗಳಲ್ಲಿ ಬೇರಿನ ಹತ್ತಿರ ಹಾಕಿ.\n"
                "👉 **Fertilizer Assistant** ನಲ್ಲಿ ನಿಮ್ಮ ಬೆಳೆಗೆ ತಕ್ಕ ಲೆಕ್ಕಾಚಾರ ನೋಡಿ."
            )
        return (
            "Smart fertilizer management cuts expenses while protecting soil life:\n"
            "1. **Build an Organic Base**: Apply 4–5 tonnes/acre cow dung manure (FYM) or 1.5 tonnes vermicompost before planting.\n"
            "2. **Split Chemical Doses**: Apply Phosphorus & Potash at basal stage, and split Urea into 2–3 doses in moist soil near roots.\n"
            "👉 Open **AI Fertilizer & Organic Manure** for your crop's exact schedule and organic comparison."
        )

    # General welcoming response tailored to farmer context
    if lang == "hi":
        return (
            f"नमस्ते! मैं **कृषिमित्र (KrishiMitra)** हूँ ({district}, {state} के लिए आपका स्मार्ट कृषि सहायक)।\n"
            f"आपने पूछा: *\"{raw}\"*\n\n"
            "मैं आपकी इन कामों में तुरंत मदद कर सकता हूँ:\n"
            "• **फसल रोग पहचान**: पत्ती की फोटो अपलोड करें\n"
            "• **मिट्टी व लवणता (pH/EC) जांच**: नमक की समस्या और सही फसल चुनें\n"
            "• **मोलभाव सिम्युलेटर (Bargaining)**: मंडी में ज्यादा दाम पाने का अभ्यास करें\n"
            "• **मौसम, खाद, सिंचाई और लाभ कैलकुलेटर**: अपनी खेती की लागत घटाएं!\n\n"
            "कृपया अपनी फसल का नाम और मुख्य समस्या (जैसे पीले पत्ते, खाद मात्रा, या सिंचाई) बताएं ताकि मैं चरण-दर-चरण सलाह दूं।"
        )
    if lang == "kn":
        return (
            f"ನಮಸ್ಕಾರ! ನಾನು **ಕೃಷಿಮಿತ್ರ (KrishiMitra)** ({district}, {state} ರೈತರ ಸ್ಮಾರ್ಟ್ ಕೃಷಿ ಸಹಾಯಕ).\n"
            f"ನಿಮ್ಮ ಪ್ರಶ್ನೆ: *\"{raw}\"*\n\n"
            "ನಾನು ನಿಮಗೆ ಈ ವಿಭಾಗಗಳಲ್ಲಿ ಸಹಾಯ ಮಾಡಬಲ್ಲೆ:\n"
            "• **ಬೆಳೆ ರೋಗ ಪತ್ತೆ**: ಎಲೆಯ ಫೋಟೋ ಅಪ್‌ಲೋಡ್ ಮಾಡಿ ಚಿಕಿತ್ಸೆ ಪಡೆಯಿರಿ\n"
            "• **ಮಣ್ಣಿನ ಆರೋಗ್ಯ (pH/EC)**: ಉಪ್ಪಿನಾಂಶ ಮತ್ತು ಸೂಕ್ತ ಬೆಳೆ ಆಯ್ಕೆ\n"
            "• **ಬೆಲೆ ಚೌಕಾಶಿ ತರಬೇತಿ**: ವ್ಯಾಪಾರಿಯೊಂದಿಗೆ ಉತ್ತಮ ಬೆಲೆ ಪಡೆಯುವ ಅಭ್ಯಾಸ\n"
            "• **ಹವಾಮಾನ, ಗೊಬ್ಬರ, ನೀರಾವರಿ ಮತ್ತು ಲಾಭ ಲೆಕ್ಕಾಚಾರ**\n\n"
            "ದಯವಿಟ್ಟು ನಿಮ್ಮ ಬೆಳೆ ಹೆಸರು ಮತ್ತು ಸಮಸ್ಯೆಯನ್ನು ತಿಳಿಸಿ, ಹಂತ-ಹಂತವಾಗಿ ಮಾರ್ಗದರ್ಶನ ನೀಡುತ್ತೇನೆ."
        )
    return (
        f"Namaste! I am **KrishiMitra**, your smart farming companion for {district}, {state}.\n\n"
        f"Regarding your question (*\"{raw}\"*), here is a practical approach:\n"
        "1. **Check Crop & Soil Context**: Tell me your exact **crop name, growth stage (days after sowing), and visible symptoms** (or soil pH/EC) for precise guidance.\n"
        "2. **Use Specialized Tools**: For leaf photos use **Crop Disease Detection**, for pH/EC use **Soil Intelligence**, and for better selling rates practice in the **AI Bargaining Simulator**.\n"
        "3. **Expert Safety Net**: Whenever symptoms are severe or unclear, connect with your local **KVK** or call **1800-180-1551** (toll-free Kisan Call Centre)."
    )


def analyze_crop_disease(
    crop_name: str,
    symptoms_text: str = "",
    image_b64: str | None = None,
    image_filename: str = "",
    visual_stats: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Analyze crop image + symptoms.
    Uses Gemini Vision if GEMINI_API_KEY is configured; otherwise uses pixel color telemetry
    extracted from the uploaded image + symptom matching with calibrated confidence.
    """
    crop_diseases = DISEASE_LIBRARY.get(crop_name) or GENERIC_CROP_DISEASES.get(crop_name) or DISEASE_LIBRARY["Tomato"]

    # Try genuine Gemini Vision first if key and image exist
    if RUNTIME_KEYS.get("gemini_api_key") and image_b64:
        prompt = (
            f"You are an Indian plant pathologist helping a farmer with crop: {crop_name}.\n"
            f"Farmer notes: {symptoms_text or 'No extra notes provided'}.\n"
            "Inspect the image carefully. If the image is NOT a plant/crop leaf or is too blurry/unclear, "
            "set confidence_pct below 45 and needs_expert_verification to true.\n"
            "Respond strictly as valid JSON with keys:\n"
            '{"predicted_disease": "...", "confidence_pct": 0-100, "simple_explanation": "...", '
            '"causes": ["..."], "symptoms": ["..."], "organic_treatment": ["..."], '
            '"chemical_treatment": ["..."], "prevention": ["..."], "needs_expert_verification": true/false, '
            '"verification_reason": "..."}'
        )
        mime = "image/png" if "image/png" in image_b64[:40] else "image/jpeg"
        raw_ai = _call_gemini(prompt, image_b64=image_b64, mime_type=mime)
        parsed = _extract_json_block(raw_ai or "")
        if parsed and parsed.get("predicted_disease"):
            conf = float(parsed.get("confidence_pct", 65))
            level = "High" if conf >= 78 else ("Medium" if conf >= 55 else "Low (Uncertain)")
            return {
                "crop_name": crop_name,
                "predicted_disease": parsed["predicted_disease"],
                "confidence_pct": round(conf, 1),
                "confidence_level": level,
                "needs_expert_verification": bool(parsed.get("needs_expert_verification", conf < 65)),
                "verification_reason": parsed.get(
                    "verification_reason",
                    "Recommend confirming with local KVK agronomist before spraying chemical pesticides."
                    if conf < 70
                    else "High visual match; still double-check underside of leaves before spraying.",
                ),
                "simple_explanation": parsed.get("simple_explanation", ""),
                "causes": parsed.get("causes", []),
                "symptoms": parsed.get("symptoms", []),
                "organic_treatment": parsed.get("organic_treatment", []),
                "chemical_treatment": parsed.get("chemical_treatment", []),
                "prevention": parsed.get("prevention", []),
                "analysis_mode": f"Gemini Vision AI ({RUNTIME_KEYS.get('gemini_model', 'gemini-3.5-flash-lite')})",
                "visual_telemetry": visual_stats or {},
            }

    # Visual telemetry + symptom scoring fallback
    stats = visual_stats or {}
    green_pct = float(stats.get("green_pct", 0))
    yellow_pct = float(stats.get("yellow_pct", 0))
    brown_pct = float(stats.get("brown_pct", 0))
    white_pct = float(stats.get("white_pct", 0))
    orange_pct = float(stats.get("orange_pct", 0))
    dark_pct = float(stats.get("dark_pct", 0))
    has_image = bool(image_b64 or stats)

    symptom_lower = (symptoms_text or "").lower()
    fname_lower = (image_filename or "").lower()
    combined_text = f"{symptom_lower} {fname_lower}"

    # Check if image looks like plant foliage at all
    plant_signal = green_pct + yellow_pct + brown_pct + orange_pct
    if has_image and stats and plant_signal < 12.0 and not symptom_lower.strip():
        return {
            "crop_name": crop_name,
            "predicted_disease": "Inconclusive Image — Leaf/Crop Tissue Not Clearly Detected",
            "confidence_pct": 28.0,
            "confidence_level": "Low (Uncertain)",
            "needs_expert_verification": True,
            "verification_reason": (
                "The uploaded photo contains very little green/yellow/brown plant foliage signal. "
                "Please retake a close-up photo of the affected leaf in daylight or consult a KVK expert."
            ),
            "simple_explanation": "We could not clearly isolate leaf or plant tissue in this photo to safely name a disease.",
            "causes": ["Photo may be too dark, zoomed out, blurry, or not focused on the plant leaf"],
            "symptoms": ["Retake photo 15–20 cm away from the leaf against a plain background"],
            "organic_treatment": ["Do not spray chemicals without confirming the pest or disease first."],
            "chemical_treatment": ["Avoid unverified chemical sprays."],
            "prevention": ["Check 5–10 plants across your field and note whether spots, curling, or insects are present."],
            "analysis_mode": "On-Device Visual Color Telemetry + Agronomic Engine (No Gemini Key)",
            "visual_telemetry": stats,
        }

    # Score candidate diseases for this crop
    best_disease = crop_diseases[0]
    best_score = -1.0
    for d in crop_diseases:
        score = 0.0
        tags = d.get("visual_tags", [])
        if "yellow" in tags:
            score += yellow_pct * 1.1
        if "brown" in tags or "dark_spot" in tags:
            score += (brown_pct + dark_pct) * 1.3
        if "white" in tags or "white_mold" in tags or "powder" in tags:
            score += white_pct * 1.1
        if "orange" in tags or "rust" in tags:
            score += orange_pct * 1.8
        if "black" in tags:
            score += dark_pct * 1.4

        # Keyword boost from farmer symptom description
        for kw in tags + d["name"].lower().split():
            if len(kw) > 3 and kw in combined_text:
                score += 18.0
        if "curl" in combined_text and "curl" in d["name"].lower():
            score += 28.0
        if "blight" in combined_text and "blight" in d["name"].lower():
            score += 24.0
        if "rust" in combined_text and "rust" in d["name"].lower():
            score += 30.0
        if "spot" in combined_text and "spot" in d["name"].lower():
            score += 22.0

        if score > best_score:
            best_score = score
            best_disease = d

    # Healthy leaf check
    if has_image and stats and green_pct >= 68 and (yellow_pct + brown_pct + dark_pct + orange_pct) < 10 and not symptom_lower.strip():
        return {
            "crop_name": crop_name,
            "predicted_disease": f"Mostly Healthy {crop_name} Foliage (Low Stress Indicators)",
            "confidence_pct": 72.0,
            "confidence_level": "Medium",
            "needs_expert_verification": False,
            "verification_reason": "Leaf appears predominantly healthy green (>68% healthy chlorophyll tone). Continue weekly scouting.",
            "simple_explanation": "No heavy yellowing, dark lesions, or rust patches were detected in the photo.",
            "causes": ["Normal chlorophyll levels visible in uploaded image"],
            "symptoms": ["Mostly green leaf area"],
            "organic_treatment": ["Continue preventive neem oil spray (3 ml/litre) every 15 days and balanced compost."],
            "chemical_treatment": ["No chemical spray needed right now."],
            "prevention": ["Check leaf undersides weekly for whiteflies, aphids, or early spots."],
            "analysis_mode": "On-Device Visual Color Telemetry + Agronomic Engine (No Gemini Key)",
            "visual_telemetry": stats,
        }

    # Calibrate confidence honestly (never pretend 95% certainty from color heuristics alone!)
    raw_conf = 48.0 + min(26.0, best_score * 0.45) + (10.0 if symptom_lower.strip() else 0.0)
    confidence_pct = round(min(79.0, max(42.0, raw_conf)), 1)
    confidence_level = "Medium" if confidence_pct >= 62 else "Low (Uncertain)"
    needs_expert = confidence_pct < 68.0

    return {
        "crop_name": crop_name,
        "predicted_disease": best_disease["name"],
        "confidence_pct": confidence_pct,
        "confidence_level": confidence_level,
        "needs_expert_verification": needs_expert,
        "verification_reason": (
            "Visual color telemetry + symptom matching gives a probable match, not a lab confirmation. "
            "Please verify with your local KVK officer before buying costly sprays (or add a Gemini API Key in Settings for deep Vision AI)."
        ),
        "simple_explanation": best_disease["simple_explanation"],
        "causes": best_disease["causes"],
        "symptoms": best_disease["symptoms"],
        "organic_treatment": best_disease["organic_treatment"],
        "chemical_treatment": best_disease["chemical_treatment"],
        "prevention": best_disease["prevention"],
        "analysis_mode": "On-Device Visual Color Telemetry + Agronomic Engine (Demo/Heuristic Mode — Add Gemini Key for Vision AI)",
        "visual_telemetry": stats,
    }


def start_bargaining_session(
    crop_name: str,
    quantity_label: str,
    quality_grade: str,
    expected_price: float,
    production_cost: float,
    mode: str = "beginner",
) -> dict[str, Any]:
    """Create initial buyer lowball offer and coaching guidance for the Bargaining Simulator."""
    if expected_price <= 0:
        raise ValueError("Expected selling price must be greater than zero.")

    # Buyer starts significantly lower (e.g., ₹5,000 expected -> ₹3,000 opening offer in typical mandi haggling)
    opening_ratio = 0.60 if mode == "beginner" else 0.55
    buyer_opening = round(expected_price * opening_ratio, -1 if expected_price >= 500 else 0)
    buyer_opening = max(100.0, float(buyer_opening))

    ref = MSP_AND_BENCHMARK_REFERENCE.get(crop_name, {})
    msp_note = ref.get("msp_note", "Check local APMC rates for benchmark support.")

    if mode == "advanced":
        buyer_msg = (
            f"Look bhai, plenty of {crop_name} arrived in the mandi this morning! "
            f"For your {quantity_label} ({quality_grade}), I will take the whole lot right now at ₹{buyer_opening:,.0f}. "
            "Cash today, no waiting. Take it or check elsewhere."
        )
    else:
        buyer_msg = (
            f"Namaste! Your {crop_name} ({quantity_label}, {quality_grade}) looks decent, "
            f"but transport and market rush are tight today. I can offer ₹{buyer_opening:,.0f}. What do you say?"
        )

    walk_away_floor = round(max(production_cost * 1.12, expected_price * 0.84), 0)
    coach_tip = (
        f"Don't panic at the ₹{buyer_opening:,.0f} opening offer—buyers always start 35–45% low! "
        f"Counter around ₹{round(expected_price * 0.96, 0):,.0f}–₹{expected_price:,.0f}. Mention three facts:\n"
        f"1) Your {quality_grade} sorting & freshness (less wastage for buyer)\n"
        f"2) Your production + transport cost (₹{production_cost:,.0f}) and fair floor (₹{walk_away_floor:,.0f})\n"
        f"3) Market benchmark ({msp_note})."
    )

    return {
        "buyer_opening_offer": buyer_opening,
        "buyer_reply": buyer_msg,
        "coach_tip": coach_tip,
        "walk_away_floor": walk_away_floor,
        "suggested_replies": [
            f"My {crop_name} is {quality_grade}, freshly harvested and cleanly graded. With ₹{production_cost:,.0f} cost and transport, ₹{buyer_opening:,.0f} is too low—I expect ₹{round(expected_price * 0.96):,.0f}.",
            f"Sir, nearby mandi rates are higher for {quality_grade} produce and my lot has zero damaged pieces. Can we settle near ₹{round(expected_price * 0.92):,.0f}?",
        ],
    }


def _extract_offered_price(text: str) -> float | None:
    """Extract numeric ₹ counter-offer from farmer message."""
    cleaned = text.replace(",", "")
    matches = re.findall(r"(?:₹|rs\.?|inr|\b)\s*(\d{3,7}(?:\.\d{1,2})?)", cleaned, flags=re.IGNORECASE)
    if not matches:
        return None
    nums = [float(m) for m in matches if float(m) >= 100]
    return max(nums) if nums else None


def process_bargaining_turn(
    session: dict[str, Any],
    farmer_message: str,
    transcript: list[dict[str, Any]],
) -> dict[str, Any]:
    """Process one farmer negotiation turn, update buyer offer, and generate live AI coach advice."""
    expected = float(session["expected_price"])
    current_offer = float(session["current_buyer_offer"])
    opening = float(session["buyer_opening_offer"])
    mode = session["mode"]
    crop = session["crop_name"]
    grade = session["quality_grade"]

    msg_lower = farmer_message.lower()
    farmer_price = _extract_offered_price(farmer_message)

    # Evaluate farmer's argumentation quality in this turn
    used_quality = any(w in msg_lower for w in ["quality", "grade", "fresh", "clean", "sort", "size", "organic", "sweet", "moisture", "अच्छा", "ಗುಣಮಟ್ಟ"])
    used_cost = any(w in msg_lower for w in ["cost", "transport", "labour", "seed", "fertilizer", "expense", "loss", "भाड़ा", "लागत", "ಖರ್ಚು", "ಸಾಗಣೆ"])
    used_market = any(w in msg_lower for w in ["mandi", "market", "demand", "msp", "rate", "price", "apmc", "मंडी", "ಮಂಡಿ", "ಬೆಲೆ"])
    is_polite_firm = len(farmer_message.strip()) >= 18 and not any(w in msg_lower for w in ["stupid", "idiot", "cheat"])

    argument_strength = sum([used_quality, used_cost, used_market, is_polite_firm, farmer_price is not None])

    # Compute realistic buyer price concession
    max_buyer_ceiling = expected * (0.98 if mode == "beginner" else 0.91)
    headroom = max(0.0, max_buyer_ceiling - current_offer)
    step_fraction = 0.22 + (0.10 * min(3, argument_strength))
    if mode == "advanced":
        step_fraction *= 0.72

    new_offer = round(current_offer + headroom * step_fraction, 0)
    if farmer_price and farmer_price <= new_offer and farmer_price >= current_offer:
        new_offer = farmer_price
        deal_reached = True
    elif farmer_price and abs(farmer_price - new_offer) <= expected * 0.03 and argument_strength >= 3:
        new_offer = farmer_price
        deal_reached = True
    else:
        deal_reached = False

    new_offer = min(new_offer, expected * 1.02)

    # Optional Gemini enhancement for realistic buyer dialogue & coaching
    if RUNTIME_KEYS.get("gemini_api_key"):
        g_prompt = (
            f"You are running an Indian agricultural Bargaining Simulator ({mode} mode).\n"
            f"Crop: {crop}, Grade: {grade}, Farmer Target: ₹{expected:.0f}, Buyer Previous Offer: ₹{current_offer:.0f}, "
            f"New Buyer Offer computed by rules: ₹{new_offer:.0f}, Deal Reached: {deal_reached}.\n"
            f"Farmer just said: \"{farmer_message}\"\n"
            "Respond strictly in JSON:\n"
            '{"buyer_reply": "realistic 2-sentence buyer response in Indian mandi style citing the new offer", '
            '"coach_tip": "2-3 practical sentences praising what the farmer did well and teaching exact words to justify quality, transport cost, or demand next"}'
        )
        parsed = _extract_json_block(_call_gemini(g_prompt) or "")
        if parsed and parsed.get("buyer_reply"):
            return {
                "buyer_reply": parsed["buyer_reply"],
                "new_buyer_offer": new_offer,
                "coach_tip": parsed.get("coach_tip", ""),
                "deal_reached": deal_reached,
                "turn_signals": {
                    "used_quality": used_quality,
                    "used_cost": used_cost,
                    "used_market": used_market,
                    "stated_counter_price": farmer_price is not None,
                },
            }

    # Intelligent deterministic buyer + coach response
    if deal_reached:
        buyer_reply = (
            f"Alright, you know your numbers and your {grade} {crop} really is clean. "
            f"Done! I agree to ₹{new_offer:,.0f}. Let's weigh the bags and settle payment."
        )
        coach_tip = (
            f"Great closing! You moved the buyer up by ₹{new_offer - opening:,.0f} from the opening ₹{opening:,.0f} offer. "
            "Click 'Finish & Get Scorecard' to review your bargaining rating."
        )
    else:
        if argument_strength >= 3:
            buyer_reply = (
                f"Hmm, fair point about {'your quality and transport' if used_quality or used_cost else 'market rates'}. "
                f"I can stretch my offer up to ₹{new_offer:,.0f}, because your {grade} lot looks uniform. Can we close there?"
            )
        elif mode == "advanced":
            buyer_reply = (
                f"Everyone says their crop is Grade A, brother—other farmers are selling for less! "
                f"Still, I'll raise slightly to ₹{new_offer:,.0f}. Don't waste morning rush hours."
            )
        else:
            buyer_reply = (
                f"I understand your effort, so let me improve my offer to ₹{new_offer:,.0f}. "
                "Tell me why your lot deserves more—mention grading, freshness, or your transport cost."
            )

        missing_points = []
        if not used_quality:
            missing_points.append("crop quality (freshness, uniform size, low spoilage)")
        if not used_cost:
            missing_points.append("your actual transport + input costs")
        if not used_market:
            missing_points.append("current mandi/APMC demand")
        if farmer_price is None:
            missing_points.append(f"a clear ₹ counter-offer (e.g., ₹{round(expected * 0.93):,.0f})")

        if missing_points:
            coach_tip = (
                f"Buyer moved up +₹{new_offer - current_offer:,.0f}! To push even closer to ₹{expected:,.0f}, "
                f"next time explicitly mention: {', '.join(missing_points)}."
            )
        else:
            coach_tip = (
                f"Strong turn! You combined quality, cost, and market demand with a firm price anchor. "
                f"If ₹{new_offer:,.0f} covers your break-even + fair profit, you can accept or counter slightly higher at ₹{round((new_offer + expected) / 2):,.0f}."
            )

    return {
        "buyer_reply": buyer_reply,
        "new_buyer_offer": new_offer,
        "coach_tip": coach_tip,
        "deal_reached": deal_reached,
        "turn_signals": {
            "used_quality": used_quality,
            "used_cost": used_cost,
            "used_market": used_market,
            "stated_counter_price": farmer_price is not None,
        },
    }


def evaluate_bargaining_session(session: dict[str, Any], transcript: list[dict[str, Any]]) -> dict[str, Any]:
    """Score the farmer's overall negotiation skills and summarize earnings gained."""
    expected = float(session["expected_price"])
    opening = float(session["buyer_opening_offer"])
    final_offer = float(session["current_buyer_offer"])

    farmer_msgs = [m for m in transcript if m.get("role") == "farmer"]
    combined = " ".join(m.get("content", "").lower() for m in farmer_msgs)

    price_recovery = (
        min(1.0, max(0.0, (final_offer - opening) / max(1.0, expected - opening)))
    )
    quality_score = 20 if any(w in combined for w in ["quality", "grade", "fresh", "clean", "sort"]) else 8
    cost_score = 20 if any(w in combined for w in ["cost", "transport", "labour", "seed", "fertilizer", "expense"]) else 8
    market_score = 20 if any(w in combined for w in ["mandi", "market", "demand", "msp", "rate", "apmc"]) else 8
    anchoring_score = 20 if any(re.search(r"\d{3,}", m.get("content", "")) for m in farmer_msgs) else 9
    outcome_score = round(price_recovery * 20)

    total_score = min(100, quality_score + cost_score + market_score + anchoring_score + outcome_score)
    money_gained = round(final_offer - opening, 2)

    if total_score >= 82:
        tier = "Master Negotiator"
    elif total_score >= 62:
        tier = "Confident Seller"
    else:
        tier = "Developing Negotiator"

    feedback: list[str] = []
    if quality_score < 15:
        feedback.append("Highlight your crop's grading, freshness, and low wastage early to stop buyers from discounting.")
    if cost_score < 15:
        feedback.append("Quote your transport and cultivation expenses calmly—it reminds buyers of your fair floor price.")
    if market_score < 15:
        feedback.append("Check Mandi Intelligence before negotiating so you can cite nearby APMC rates.")
    if anchoring_score < 15:
        feedback.append("Always name a specific ₹ counter-price instead of only saying 'give more'.")
    if not feedback:
        feedback.append("Excellent balance of quality defense, cost logic, and firm price anchoring!")

    return {
        "total_score": total_score,
        "tier": tier,
        "opening_offer": opening,
        "final_offer": final_offer,
        "expected_price": expected,
        "money_gained_vs_opening": money_gained,
        "recovery_pct": round(price_recovery * 100, 1),
        "breakdown": {
            "Price Anchoring": anchoring_score,
            "Quality Defense": quality_score,
            "Cost & Transport Logic": cost_score,
            "Market Awareness": market_score,
            "Price Recovery": outcome_score,
        },
        "feedback": feedback,
    }
