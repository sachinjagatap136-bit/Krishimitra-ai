"""Modular HTTP API server and static file host for KrishiMitra."""

from __future__ import annotations

import json
import mimetypes
import os
import re
import urllib.parse
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from backend.agri_knowledge import KVK_DIRECTORY, SUPPORTED_CROPS
from backend.ai_engine import (
    analyze_crop_disease,
    evaluate_bargaining_session,
    generate_chat_reply,
    process_bargaining_turn,
    start_bargaining_session,
    transcribe_audio_message,
)
from backend.auth import (
    create_session_token,
    hash_password,
    sanitize_optional_aadhaar,
    verify_password,
    verify_session_token,
)
from backend.calculators import (
    analyze_soil_salinity,
    calculate_profit,
    calculate_water_schedule,
    generate_crop_plan,
    recommend_fertilizers,
)
from backend.config import DB_PATH, FRONTEND_DIR, HOST, PORT, RUNTIME_KEYS
from backend.database import get_connection, init_db, utc_now
from backend.mandi_service import get_mandi_prices
from backend.weather_service import get_weather_for_location

MAX_BODY_BYTES = 8 * 1024 * 1024  # 8 MB for base64 crop photos


def _safe_farmer_row(row: Any) -> dict[str, Any]:
    crops = []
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
        "created_at": row["created_at"],
    }


class KrishiMitraHandler(BaseHTTPRequestHandler):
    server_version = "KrishiMitra/1.0"
    db_path: Path = DB_PATH

    def log_message(self, fmt: str, *args: Any) -> None:
        # Clean concise server logs
        pass

    def _send_json(self, status: int, data: Any) -> None:
        payload = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(payload)

    def _read_json_body(self) -> dict[str, Any]:
        length_str = self.headers.get("Content-Length", "0")
        try:
            length = int(length_str)
        except ValueError as exc:
            raise ValueError("Invalid Content-Length header.") from exc
        if length > MAX_BODY_BYTES:
            raise ValueError("Request payload too large (max 8 MB).")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except Exception as exc:
            raise ValueError("Request body must be valid JSON.") from exc
        if not isinstance(data, dict):
            raise ValueError("JSON body must be an object.")
        return data

    def _get_current_farmer(self) -> dict[str, Any] | None:
        auth_header = self.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return None
        token = auth_header[7:].strip()
        payload = verify_session_token(token)
        if not payload:
            return None
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM farmers WHERE id = ?", (payload["uid"],)).fetchone()
            return _safe_farmer_row(row) if row else None
        finally:
            conn.close()

    def _require_farmer(self) -> dict[str, Any] | None:
        farmer = self._get_current_farmer()
        if not farmer:
            self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Please sign in to access your farmer profile and history."})
            return None
        return farmer

    def do_GET(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        if path.startswith("/api/"):
            self._handle_api_get(path, query)
        else:
            self._serve_static(path)

    def do_POST(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        self._handle_api_post(parsed.path)

    def do_PUT(self) -> None:
        parsed = urllib.parse.urlparse(self.path)
        self._handle_api_put(parsed.path)

    def _serve_static(self, req_path: str) -> None:
        rel = "index.html" if req_path in ("", "/") else req_path.lstrip("/")
        target = (FRONTEND_DIR / rel).resolve()
        frontend_root = FRONTEND_DIR.resolve()
        try:
            common = os.path.commonpath([str(frontend_root), str(target)])
        except ValueError:
            self._send_json(HTTPStatus.FORBIDDEN, {"error": "Forbidden"})
            return
        if common != str(frontend_root) or not target.is_file():
            # SPA fallback to index.html only for non-file routes
            if "." not in Path(rel).name:
                target = (FRONTEND_DIR / "index.html").resolve()
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "File not found"})
                return

        mime, _ = mimetypes.guess_type(str(target))
        content = target.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8" if (mime or "").startswith("text/") or mime == "application/javascript" else (mime or "application/octet-stream"))
        self.send_header("Content-Length", str(len(content)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Permissions-Policy", "microphone=(self), camera=(self)")
        self.end_headers()
        self.wfile.write(content)

    def _handle_api_get(self, path: str, query: dict[str, list[str]]) -> None:
        try:
            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "service": "KrishiMitra Smart Farmer Assistant",
                        "gemini_configured": bool(RUNTIME_KEYS.get("gemini_api_key")),
                        "gemini_model": RUNTIME_KEYS.get("gemini_model", "gemini-3.5-flash-lite"),
                        "data_gov_configured": bool(RUNTIME_KEYS.get("data_gov_api_key")),
                    },
                )
                return

            if path == "/api/meta":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "supported_crops": SUPPORTED_CROPS,
                        "kvk_directory": KVK_DIRECTORY,
                        "languages": [
                            {"code": "en", "name": "English", "voice": "en-IN"},
                            {"code": "hi", "name": "हिन्दी (Hindi)", "voice": "hi-IN"},
                            {"code": "kn", "name": "ಕನ್ನಡ (Kannada)", "voice": "kn-IN"},
                        ],
                    },
                )
                return

            if path == "/api/weather":
                loc = (query.get("location", [""])[0] or "Mandya, Karnataka").strip()
                self._send_json(HTTPStatus.OK, get_weather_for_location(loc))
                return

            if path == "/api/mandi":
                crop = (query.get("crop", ["Tomato"])[0] or "Tomato").strip()
                state = (query.get("state", [""])[0] or "").strip()
                self._send_json(HTTPStatus.OK, get_mandi_prices(crop, state))
                return

            if path == "/api/profile":
                farmer = self._require_farmer()
                if not farmer:
                    return
                conn = get_connection(self.db_path)
                try:
                    fid = farmer["id"]
                    convs = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, title, language, updated_at FROM conversations WHERE farmer_id = ? ORDER BY updated_at DESC LIMIT 12",
                            (fid,),
                        ).fetchall()
                    ]
                    scans = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, crop_name, predicted_disease, confidence_pct, confidence_level, needs_expert_verification, analysis_mode, created_at FROM disease_scans WHERE farmer_id = ? ORDER BY created_at DESC LIMIT 10",
                            (fid,),
                        ).fetchall()
                    ]
                    soils = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, ph, ec_dsm, soil_texture, salinity_class, ph_class, created_at FROM soil_tests WHERE farmer_id = ? ORDER BY created_at DESC LIMIT 10",
                            (fid,),
                        ).fetchall()
                    ]
                    plans_raw = conn.execute(
                        "SELECT id, crop_name, sowing_date, land_area_acres, irrigation_type, completed_stages_json, plan_json, updated_at FROM crop_plans WHERE farmer_id = ? ORDER BY updated_at DESC LIMIT 6",
                        (fid,),
                    ).fetchall()
                    plans = [
                        {
                            "id": p["id"],
                            "crop_name": p["crop_name"],
                            "sowing_date": p["sowing_date"],
                            "land_area_acres": p["land_area_acres"],
                            "irrigation_type": p["irrigation_type"],
                            "completed_stages": json.loads(p["completed_stages_json"] or "[]"),
                            "plan": json.loads(p["plan_json"]),
                            "updated_at": p["updated_at"],
                        }
                        for p in plans_raw
                    ]
                    profits = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, crop_name, land_area_acres, total_expense, gross_revenue, net_profit, created_at FROM profit_records WHERE farmer_id = ? ORDER BY created_at DESC LIMIT 10",
                            (fid,),
                        ).fetchall()
                    ]
                    bargains = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, crop_name, quality_grade, mode, expected_price, buyer_opening_offer, current_buyer_offer, status, score, updated_at FROM negotiation_sessions WHERE farmer_id = ? ORDER BY updated_at DESC LIMIT 10",
                            (fid,),
                        ).fetchall()
                    ]
                    experts = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, crop_name, kvk_center, issue_summary, urgency, status, created_at FROM expert_requests WHERE farmer_id = ? ORDER BY created_at DESC LIMIT 10",
                            (fid,),
                        ).fetchall()
                    ]
                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "farmer": farmer,
                            "history": {
                                "conversations": convs,
                                "disease_scans": scans,
                                "soil_tests": soils,
                                "crop_plans": plans,
                                "profit_records": profits,
                                "negotiations": bargains,
                                "expert_requests": experts,
                            },
                        },
                    )
                finally:
                    conn.close()
                return

            if path.startswith("/api/conversations/"):
                farmer = self._require_farmer()
                if not farmer:
                    return
                conv_id_str = path.split("/")[-1]
                if not conv_id_str.isdigit():
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Invalid conversation ID"})
                    return
                conn = get_connection(self.db_path)
                try:
                    conv = conn.execute(
                        "SELECT * FROM conversations WHERE id = ? AND farmer_id = ?",
                        (int(conv_id_str), farmer["id"]),
                    ).fetchone()
                    if not conv:
                        self._send_json(HTTPStatus.NOT_FOUND, {"error": "Conversation not found"})
                        return
                    msgs = [
                        dict(m)
                        for m in conn.execute(
                            "SELECT id, role, content, created_at FROM chat_messages WHERE conversation_id = ? ORDER BY id ASC",
                            (conv["id"],),
                        ).fetchall()
                    ]
                    self._send_json(HTTPStatus.OK, {"conversation": dict(conv), "messages": msgs})
                finally:
                    conn.close()
                return

            if path == "/api/expert/requests":
                farmer = self._require_farmer()
                if not farmer:
                    return
                conn = get_connection(self.db_path)
                try:
                    rows = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT * FROM expert_requests WHERE farmer_id = ? ORDER BY created_at DESC",
                            (farmer["id"],),
                        ).fetchall()
                    ]
                    self._send_json(HTTPStatus.OK, {"requests": rows})
                finally:
                    conn.close()
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "API endpoint not found"})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})

    def _handle_api_post(self, path: str) -> None:
        try:
            body = self._read_json_body()
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        try:
            if path == "/api/auth/register":
                full_name = str(body.get("full_name", "")).strip()
                phone_or_id = str(body.get("phone_or_id", "")).strip()
                password = str(body.get("password", ""))
                state = str(body.get("state", "Karnataka")).strip() or "Karnataka"
                district = str(body.get("district", "")).strip() or "Mandya"
                village = str(body.get("village_or_taluk", "")).strip()
                lang = str(body.get("preferred_language", "en")).strip()
                land_size = float(body.get("land_size_acres", 2.0) or 2.0)
                crops = body.get("primary_crops") or ["Tomato", "Rice"]
                aadhaar_raw = body.get("aadhaar_last4_optional")
                aadhaar_consent = bool(body.get("aadhaar_consent", False))

                if len(full_name) < 2:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Please enter your full name."})
                    return
                if not re.fullmatch(r"[A-Za-z0-9_+-]{4,20}", phone_or_id):
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Phone or Farmer ID must be 4–20 characters (digits/letters)."},
                    )
                    return
                if len(password) < 6:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Password must be at least 6 characters."})
                    return
                if land_size <= 0 or land_size > 1000:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Land size must be between 0.1 and 1000 acres."})
                    return

                aadhaar_last4, aadhaar_err = sanitize_optional_aadhaar(aadhaar_raw, aadhaar_consent)
                if aadhaar_err:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": aadhaar_err})
                    return

                pwd_hash, pwd_salt = hash_password(password)
                now = utc_now()
                conn = get_connection(self.db_path)
                try:
                    if conn.execute("SELECT id FROM farmers WHERE phone_or_id = ?", (phone_or_id,)).fetchone():
                        self._send_json(HTTPStatus.CONFLICT, {"error": "An account with this Phone / Farmer ID already exists."})
                        return
                    cur = conn.execute(
                        """
                        INSERT INTO farmers (
                            full_name, phone_or_id, password_hash, password_salt,
                            state, district, village_or_taluk, land_size_acres,
                            primary_crops, preferred_language, aadhaar_last4_optional,
                            aadhaar_consent, is_demo, created_at, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
                        """,
                        (
                            full_name,
                            phone_or_id,
                            pwd_hash,
                            pwd_salt,
                            state,
                            district,
                            village,
                            land_size,
                            json.dumps(crops if isinstance(crops, list) else [str(crops)]),
                            lang if lang in ("en", "hi", "kn") else "en",
                            aadhaar_last4,
                            1 if aadhaar_consent else 0,
                            now,
                            now,
                        ),
                    )
                    conn.commit()
                    row = conn.execute("SELECT * FROM farmers WHERE id = ?", (cur.lastrowid,)).fetchone()
                    farmer = _safe_farmer_row(row)
                    token = create_session_token(farmer["id"], farmer["phone_or_id"])
                    self._send_json(HTTPStatus.CREATED, {"token": token, "farmer": farmer})
                finally:
                    conn.close()
                return

            if path == "/api/auth/login":
                is_demo_req = bool(body.get("demo", False))
                phone_or_id = "demo-farmer" if is_demo_req else str(body.get("phone_or_id", "")).strip()
                password = str(body.get("password", ""))
                conn = get_connection(self.db_path)
                try:
                    row = conn.execute("SELECT * FROM farmers WHERE phone_or_id = ?", (phone_or_id,)).fetchone()
                    if not row:
                        self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Invalid Phone/Farmer ID or password."})
                        return
                    if not is_demo_req and not verify_password(password, row["password_hash"], row["password_salt"]):
                        self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "Invalid Phone/Farmer ID or password."})
                        return
                    farmer = _safe_farmer_row(row)
                    token = create_session_token(farmer["id"], farmer["phone_or_id"])
                    self._send_json(HTTPStatus.OK, {"token": token, "farmer": farmer})
                finally:
                    conn.close()
                return

            if path == "/api/settings/keys":
                farmer = self._require_farmer()
                if not farmer:
                    return
                if "gemini_api_key" in body:
                    RUNTIME_KEYS["gemini_api_key"] = str(body["gemini_api_key"] or "").strip()
                if "gemini_model" in body and str(body["gemini_model"]).strip():
                    RUNTIME_KEYS["gemini_model"] = str(body["gemini_model"]).strip()
                if "data_gov_api_key" in body:
                    RUNTIME_KEYS["data_gov_api_key"] = str(body["data_gov_api_key"] or "").strip()
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "gemini_configured": bool(RUNTIME_KEYS["gemini_api_key"]),
                        "gemini_model": RUNTIME_KEYS["gemini_model"],
                        "data_gov_configured": bool(RUNTIME_KEYS["data_gov_api_key"]),
                    },
                )
                return

            if path == "/api/voice/transcribe":
                audio_b64 = str(body.get("audio_base64", "")).strip()
                mime_type = str(body.get("mime_type", "audio/webm")).strip()
                language = str(body.get("language", "en")).strip()
                if not audio_b64:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "No audio recording provided."})
                    return
                res = transcribe_audio_message(audio_b64=audio_b64, mime_type=mime_type, language=language)
                self._send_json(HTTPStatus.OK, res)
                return

            if path == "/api/chat":
                message = str(body.get("message", "")).strip()
                language = str(body.get("language", "en")).strip()
                conv_id = body.get("conversation_id")
                if not message:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Please type or speak a question first."})
                    return

                farmer = self._get_current_farmer()
                farmer_ctx = dict(farmer) if farmer else {}
                history: list[dict[str, str]] = []

                conn = get_connection(self.db_path) if farmer else None
                try:
                    if conn and farmer:
                        soil_row = conn.execute(
                            "SELECT salinity_class, ph, ec_dsm FROM soil_tests WHERE farmer_id = ? ORDER BY created_at DESC LIMIT 1",
                            (farmer["id"],),
                        ).fetchone()
                        if soil_row:
                            farmer_ctx["latest_soil"] = f"{soil_row['salinity_class']} (pH {soil_row['ph']}, EC {soil_row['ec_dsm']} dS/m)"

                        if conv_id:
                            existing = conn.execute(
                                "SELECT id FROM conversations WHERE id = ? AND farmer_id = ?",
                                (int(conv_id), farmer["id"]),
                            ).fetchone()
                            if existing:
                                history = [
                                    dict(m)
                                    for m in conn.execute(
                                        "SELECT role, content FROM chat_messages WHERE conversation_id = ? ORDER BY id ASC",
                                        (existing["id"],),
                                    ).fetchall()
                                ]
                            else:
                                conv_id = None

                    ai_result = generate_chat_reply(message, language=language, farmer_context=farmer_ctx, history=history)

                    saved_conv_id = None
                    if conn and farmer:
                        now = utc_now()
                        if not conv_id:
                            title = message[:48] + ("..." if len(message) > 48 else "")
                            cur = conn.execute(
                                "INSERT INTO conversations (farmer_id, title, language, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                                (farmer["id"], title, language, now, now),
                            )
                            saved_conv_id = cur.lastrowid
                        else:
                            saved_conv_id = int(conv_id)
                            conn.execute(
                                "UPDATE conversations SET updated_at = ?, language = ? WHERE id = ?",
                                (now, language, saved_conv_id),
                            )
                        conn.execute(
                            "INSERT INTO chat_messages (conversation_id, role, content, metadata_json, created_at) VALUES (?, 'user', ?, '{}', ?)",
                            (saved_conv_id, message, now),
                        )
                        conn.execute(
                            "INSERT INTO chat_messages (conversation_id, role, content, metadata_json, created_at) VALUES (?, 'assistant', ?, ?, ?)",
                            (saved_conv_id, ai_result["reply"], json.dumps({"ai_mode": ai_result["ai_mode"]}), now),
                        )
                        conn.commit()

                    self._send_json(
                        HTTPStatus.OK,
                        {
                            "conversation_id": saved_conv_id,
                            "reply": ai_result["reply"],
                            "ai_mode": ai_result["ai_mode"],
                            "language": language,
                        },
                    )
                finally:
                    if conn:
                        conn.close()
                return

            if path == "/api/disease/analyze":
                crop_name = str(body.get("crop_name", "Tomato")).strip() or "Tomato"
                symptoms = str(body.get("symptoms_text", "")).strip()
                image_b64 = body.get("image_base64")
                image_filename = str(body.get("image_filename", "")).strip()
                visual_stats = body.get("visual_stats")
                if not image_b64 and not symptoms:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": "Please upload/capture a crop photo or describe the leaf symptoms."},
                    )
                    return

                result = analyze_crop_disease(
                    crop_name=crop_name,
                    symptoms_text=symptoms,
                    image_b64=image_b64 if isinstance(image_b64, str) else None,
                    image_filename=image_filename,
                    visual_stats=visual_stats if isinstance(visual_stats, dict) else None,
                )
                farmer = self._get_current_farmer()
                if farmer:
                    conn = get_connection(self.db_path)
                    try:
                        conn.execute(
                            """
                            INSERT INTO disease_scans (
                                farmer_id, crop_name, symptoms_text, image_filename,
                                predicted_disease, confidence_pct, confidence_level,
                                needs_expert_verification, analysis_mode, result_json, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                farmer["id"],
                                crop_name,
                                symptoms,
                                image_filename,
                                result["predicted_disease"],
                                result["confidence_pct"],
                                result["confidence_level"],
                                1 if result["needs_expert_verification"] else 0,
                                result["analysis_mode"],
                                json.dumps(result),
                                utc_now(),
                            ),
                        )
                        conn.commit()
                    finally:
                        conn.close()
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/soil/analyze":
                try:
                    ph = float(body.get("ph"))
                    ec = float(body.get("ec_dsm"))
                except (TypeError, ValueError):
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Please enter valid numeric pH and EC (dS/m) values."})
                    return

                result = analyze_soil_salinity(
                    ph=ph,
                    ec_dsm=ec,
                    soil_texture=str(body.get("soil_texture", "loam")).lower(),
                    nitrogen_status=str(body.get("nitrogen_status", "medium")).lower(),
                    phosphorus_status=str(body.get("phosphorus_status", "medium")).lower(),
                    potassium_status=str(body.get("potassium_status", "medium")).lower(),
                )
                farmer = self._get_current_farmer()
                if farmer:
                    conn = get_connection(self.db_path)
                    try:
                        conn.execute(
                            """
                            INSERT INTO soil_tests (
                                farmer_id, ph, ec_dsm, soil_texture, nitrogen_status,
                                phosphorus_status, potassium_status, salinity_class,
                                ph_class, result_json, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                farmer["id"],
                                result["ph"],
                                result["ec_dsm"],
                                result["soil_texture"],
                                str(body.get("nitrogen_status", "medium")).lower(),
                                str(body.get("phosphorus_status", "medium")).lower(),
                                str(body.get("potassium_status", "medium")).lower(),
                                result["salinity_class"],
                                result["ph_class"],
                                json.dumps(result),
                                utc_now(),
                            ),
                        )
                        conn.commit()
                    finally:
                        conn.close()
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/fertilizer/recommend":
                crop = str(body.get("crop_name", "Tomato")).strip() or "Tomato"
                area = float(body.get("area_acres", 1.0) or 1.0)
                soil_ph = float(body["soil_ph"]) if body.get("soil_ph") not in (None, "") else None
                soil_ec = float(body["soil_ec"]) if body.get("soil_ec") not in (None, "") else None
                pref = str(body.get("preference", "integrated")).lower()
                result = recommend_fertilizers(crop, area, soil_ph, soil_ec, pref)
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/bargain/start":
                crop = str(body.get("crop_name", "Tomato")).strip() or "Tomato"
                qty = str(body.get("quantity_label", "10 Quintals")).strip() or "10 Quintals"
                grade = str(body.get("quality_grade", "Grade A")).strip() or "Grade A"
                mode = str(body.get("mode", "beginner")).lower()
                expected = float(body.get("expected_price", 5000))
                prod_cost = float(body.get("production_cost", expected * 0.6))

                started = start_bargaining_session(crop, qty, grade, expected, prod_cost, mode)
                transcript = [
                    {
                        "role": "buyer",
                        "content": started["buyer_reply"],
                        "offer": started["buyer_opening_offer"],
                        "coach_tip": started["coach_tip"],
                    }
                ]

                session_id = None
                farmer = self._get_current_farmer()
                if farmer:
                    now = utc_now()
                    conn = get_connection(self.db_path)
                    try:
                        cur = conn.execute(
                            """
                            INSERT INTO negotiation_sessions (
                                farmer_id, crop_name, quantity_label, quality_grade, mode,
                                expected_price, buyer_opening_offer, current_buyer_offer,
                                status, transcript_json, created_at, updated_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?, ?)
                            """,
                            (
                                farmer["id"],
                                crop,
                                qty,
                                grade,
                                mode,
                                expected,
                                started["buyer_opening_offer"],
                                started["buyer_opening_offer"],
                                json.dumps(transcript),
                                now,
                                now,
                            ),
                        )
                        conn.commit()
                        session_id = cur.lastrowid
                    finally:
                        conn.close()

                self._send_json(
                    HTTPStatus.OK,
                    {
                        "session_id": session_id,
                        "session": {
                            "crop_name": crop,
                            "quantity_label": qty,
                            "quality_grade": grade,
                            "mode": mode,
                            "expected_price": expected,
                            "production_cost": prod_cost,
                            "buyer_opening_offer": started["buyer_opening_offer"],
                            "current_buyer_offer": started["buyer_opening_offer"],
                            "walk_away_floor": started["walk_away_floor"],
                        },
                        "transcript": transcript,
                        "suggested_replies": started["suggested_replies"],
                    },
                )
                return

            if path == "/api/bargain/turn":
                farmer_msg = str(body.get("message", "")).strip()
                session_state = body.get("session")
                transcript = body.get("transcript") or []
                session_id = body.get("session_id")
                if not farmer_msg or not isinstance(session_state, dict):
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Missing negotiation message or session state."})
                    return

                turn_res = process_bargaining_turn(session_state, farmer_msg, transcript)
                new_transcript = list(transcript) + [
                    {"role": "farmer", "content": farmer_msg},
                    {
                        "role": "buyer",
                        "content": turn_res["buyer_reply"],
                        "offer": turn_res["new_buyer_offer"],
                        "coach_tip": turn_res["coach_tip"],
                    },
                ]
                session_state["current_buyer_offer"] = turn_res["new_buyer_offer"]

                farmer = self._get_current_farmer()
                if farmer and session_id:
                    conn = get_connection(self.db_path)
                    try:
                        conn.execute(
                            """
                            UPDATE negotiation_sessions
                            SET current_buyer_offer = ?, transcript_json = ?, updated_at = ?
                            WHERE id = ? AND farmer_id = ?
                            """,
                            (
                                turn_res["new_buyer_offer"],
                                json.dumps(new_transcript),
                                utc_now(),
                                int(session_id),
                                farmer["id"],
                            ),
                        )
                        conn.commit()
                    finally:
                        conn.close()

                self._send_json(
                    HTTPStatus.OK,
                    {
                        "session": session_state,
                        "transcript": new_transcript,
                        "turn_result": turn_res,
                    },
                )
                return

            if path == "/api/bargain/finish":
                session_state = body.get("session")
                transcript = body.get("transcript") or []
                session_id = body.get("session_id")
                if not isinstance(session_state, dict):
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Missing negotiation session."})
                    return
                evaluation = evaluate_bargaining_session(session_state, transcript)

                farmer = self._get_current_farmer()
                if farmer and session_id:
                    conn = get_connection(self.db_path)
                    try:
                        conn.execute(
                            """
                            UPDATE negotiation_sessions
                            SET final_agreed_price = ?, status = 'completed', score = ?, evaluation_json = ?, updated_at = ?
                            WHERE id = ? AND farmer_id = ?
                            """,
                            (
                                evaluation["final_offer"],
                                evaluation["total_score"],
                                json.dumps(evaluation),
                                utc_now(),
                                int(session_id),
                                farmer["id"],
                            ),
                        )
                        conn.commit()
                    finally:
                        conn.close()
                self._send_json(HTTPStatus.OK, evaluation)
                return

            if path == "/api/planner/create":
                crop = str(body.get("crop_name", "Tomato")).strip() or "Tomato"
                sowing_date = str(body.get("sowing_date", "")).strip()
                area = float(body.get("land_area_acres", 1.0) or 1.0)
                irrigation = str(body.get("irrigation_type", "drip")).strip() or "drip"
                plan = generate_crop_plan(crop, sowing_date, area, irrigation)

                plan_id = None
                farmer = self._get_current_farmer()
                if farmer:
                    now = utc_now()
                    conn = get_connection(self.db_path)
                    try:
                        cur = conn.execute(
                            """
                            INSERT INTO crop_plans (
                                farmer_id, crop_name, sowing_date, land_area_acres,
                                irrigation_type, completed_stages_json, plan_json, created_at, updated_at
                            ) VALUES (?, ?, ?, ?, ?, '[]', ?, ?, ?)
                            """,
                            (farmer["id"], crop, sowing_date, area, irrigation, json.dumps(plan), now, now),
                        )
                        conn.commit()
                        plan_id = cur.lastrowid
                    finally:
                        conn.close()

                self._send_json(HTTPStatus.OK, {"plan_id": plan_id, "completed_stages": [], "plan": plan})
                return

            if path == "/api/profit/calculate":
                result = calculate_profit(
                    crop_name=str(body.get("crop_name", "Tomato")).strip() or "Tomato",
                    land_area_acres=float(body.get("land_area_acres", 1.0)),
                    seed_expense=float(body.get("seed_expense", 0)),
                    fertilizer_expense=float(body.get("fertilizer_expense", 0)),
                    labour_expense=float(body.get("labour_expense", 0)),
                    irrigation_expense=float(body.get("irrigation_expense", 0)),
                    other_expense=float(body.get("other_expense", 0)),
                    expected_production=float(body.get("expected_production", 1)),
                    production_unit=str(body.get("production_unit", "Quintal")).strip() or "Quintal",
                    expected_selling_price=float(body.get("expected_selling_price", 0)),
                )
                farmer = self._get_current_farmer()
                if farmer:
                    conn = get_connection(self.db_path)
                    try:
                        conn.execute(
                            """
                            INSERT INTO profit_records (
                                farmer_id, crop_name, land_area_acres, total_expense,
                                gross_revenue, net_profit, details_json, created_at
                            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                farmer["id"],
                                result["crop_name"],
                                result["land_area_acres"],
                                result["total_expense"],
                                result["gross_revenue"],
                                result["net_profit"],
                                json.dumps(result),
                                utc_now(),
                            ),
                        )
                        conn.commit()
                    finally:
                        conn.close()
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/water/schedule":
                result = calculate_water_schedule(
                    crop_name=str(body.get("crop_name", "Tomato")).strip() or "Tomato",
                    soil_texture=str(body.get("soil_texture", "loam")).lower(),
                    growth_stage=str(body.get("growth_stage", "vegetative")).lower(),
                    recent_rain_mm=float(body.get("recent_rain_mm", 0) or 0),
                    temp_c=float(body.get("temp_c", 30) or 30),
                    salinity_ec=float(body.get("salinity_ec", 0.8) or 0.8),
                )
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/expert/request":
                farmer = self._require_farmer()
                if not farmer:
                    return
                crop = str(body.get("crop_name", "General")).strip() or "General"
                kvk = str(body.get("kvk_center", "Nearest District KVK")).strip()
                issue = str(body.get("issue_summary", "")).strip()
                urgency = str(body.get("urgency", "normal")).strip()
                context_data = body.get("attached_context") or {}
                if len(issue) < 10:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Please describe your crop question (at least 10 characters)."})
                    return
                now = utc_now()
                conn = get_connection(self.db_path)
                try:
                    cur = conn.execute(
                        """
                        INSERT INTO expert_requests (
                            farmer_id, crop_name, kvk_center, issue_summary,
                            urgency, attached_context_json, status, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, 'Submitted (Saved to Local KVK Queue)', ?)
                        """,
                        (farmer["id"], crop, kvk, issue, urgency, json.dumps(context_data), now),
                    )
                    conn.commit()
                    self._send_json(
                        HTTPStatus.CREATED,
                        {
                            "id": cur.lastrowid,
                            "status": "Submitted (Saved to Local KVK Queue)",
                            "message": "Your request has been saved. For immediate live phone help, call Kisan Call Centre at 1800-180-1551.",
                        },
                    )
                finally:
                    conn.close()
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "API endpoint not found"})
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
        except Exception as exc:
            self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": f"Server error: {exc}"})

    def _handle_api_put(self, path: str) -> None:
        try:
            body = self._read_json_body()
        except ValueError as exc:
            self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
            return

        if path == "/api/profile":
            farmer = self._require_farmer()
            if not farmer:
                return
            full_name = str(body.get("full_name", farmer["full_name"])).strip()
            state = str(body.get("state", farmer["state"])).strip()
            district = str(body.get("district", farmer["district"])).strip()
            village = str(body.get("village_or_taluk", farmer["village_or_taluk"])).strip()
            land_size = float(body.get("land_size_acres", farmer["land_size_acres"]) or farmer["land_size_acres"])
            crops = body.get("primary_crops", farmer["primary_crops"])
            lang = str(body.get("preferred_language", farmer["preferred_language"])).strip()
            aadhaar_raw = body.get("aadhaar_last4_optional")
            aadhaar_consent = bool(body.get("aadhaar_consent", False))

            aadhaar_last4, aadhaar_err = sanitize_optional_aadhaar(aadhaar_raw, aadhaar_consent)
            if aadhaar_err:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": aadhaar_err})
                return

            conn = get_connection(self.db_path)
            try:
                conn.execute(
                    """
                    UPDATE farmers
                    SET full_name = ?, state = ?, district = ?, village_or_taluk = ?,
                        land_size_acres = ?, primary_crops = ?, preferred_language = ?,
                        aadhaar_last4_optional = ?, aadhaar_consent = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (
                        full_name,
                        state,
                        district,
                        village,
                        land_size,
                        json.dumps(crops if isinstance(crops, list) else [str(crops)]),
                        lang if lang in ("en", "hi", "kn") else "en",
                        aadhaar_last4,
                        1 if aadhaar_consent else 0,
                        utc_now(),
                        farmer["id"],
                    ),
                )
                conn.commit()
                row = conn.execute("SELECT * FROM farmers WHERE id = ?", (farmer["id"],)).fetchone()
                self._send_json(HTTPStatus.OK, {"farmer": _safe_farmer_row(row)})
            finally:
                conn.close()
            return

        match = re.fullmatch(r"/api/planner/(\d+)/toggle", path)
        if match:
            farmer = self._require_farmer()
            if not farmer:
                return
            plan_id = int(match.group(1))
            completed = body.get("completed_stages")
            if not isinstance(completed, list):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "completed_stages must be a list."})
                return
            conn = get_connection(self.db_path)
            try:
                cur = conn.execute(
                    "UPDATE crop_plans SET completed_stages_json = ?, updated_at = ? WHERE id = ? AND farmer_id = ?",
                    (json.dumps(completed), utc_now(), plan_id, farmer["id"]),
                )
                conn.commit()
                if cur.rowcount == 0:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "Crop plan not found."})
                    return
                self._send_json(HTTPStatus.OK, {"plan_id": plan_id, "completed_stages": completed})
            finally:
                conn.close()
            return

        self._send_json(HTTPStatus.NOT_FOUND, {"error": "API endpoint not found"})


def create_server(host: str = HOST, port: int = PORT, db_path: Path | None = None) -> ThreadingHTTPServer:
    init_db(db_path)

    class BoundHandler(KrishiMitraHandler):
        pass

    BoundHandler.db_path = db_path or DB_PATH
    return ThreadingHTTPServer((host, port), BoundHandler)


def run_server() -> None:
    server = create_server()
    print(f"KrishiMitra server running at http://{HOST}:{PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down KrishiMitra server...")
        server.server_close()
