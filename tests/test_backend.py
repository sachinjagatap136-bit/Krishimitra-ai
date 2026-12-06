"""Automated unit and HTTP API integration tests for KrishiMitra."""

from __future__ import annotations

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from backend.ai_engine import (
    analyze_crop_disease,
    evaluate_bargaining_session,
    process_bargaining_turn,
    start_bargaining_session,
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
from backend.server import create_server


class TestKrishiMitraCore(unittest.TestCase):
    def test_password_hashing_and_privacy_aadhaar(self) -> None:
        h, s = hash_password("SecureFarm@99")
        self.assertTrue(verify_password("SecureFarm@99", h, s))
        self.assertFalse(verify_password("WrongPass", h, s))

        # Blank Aadhaar is allowed & returns None
        val, err = sanitize_optional_aadhaar("", False)
        self.assertIsNone(val)
        self.assertIsNone(err)

        # Full 12-digit Aadhaar MUST be rejected
        val, err = sanitize_optional_aadhaar("123456789012", True)
        self.assertIsNone(val)
        self.assertIn("never stored", err)

        # Last 4 digits with consent is accepted
        val, err = sanitize_optional_aadhaar("4821", True)
        self.assertEqual(val, "4821")
        self.assertIsNone(err)

    def test_soil_salinity_and_crops(self) -> None:
        res = analyze_soil_salinity(ph=8.4, ec_dsm=4.6, soil_texture="clay", nitrogen_status="low")
        self.assertEqual(res["salinity_class"], "Strongly Saline")
        self.assertTrue(len(res["suitable_crops"]) > 0)
        self.assertTrue(any("Barley" in c["crop"] for c in res["suitable_crops"]))
        self.assertTrue(any("Gypsum" in m or "Leaching" in m for m in res["improvement_methods"]))

    def test_fertilizer_and_profit_and_water_and_planner(self) -> None:
        fert = recommend_fertilizers("Sweet Potato", area_acres=2.0, soil_ph=7.2, soil_ec=2.4)
        self.assertGreater(fert["total_chemical_estimate_kg"]["Urea"], 0)
        self.assertTrue(len(fert["soil_adjustments"]) >= 1)

        plan = generate_crop_plan("Tomato", "2026-06-15", 1.5, "drip")
        self.assertEqual(len(plan["stages"]), 8)

        profit = calculate_profit("Tomato", 2.0, 5000, 10000, 20000, 3000, 7000, 50, "Quintal", 2000)
        self.assertEqual(profit["total_expense"], 45000.0)
        self.assertEqual(profit["gross_revenue"], 100000.0)
        self.assertEqual(profit["net_profit"], 55000.0)
        self.assertEqual(profit["break_even_price"], 900.0)

        water = calculate_water_schedule("Rice", "clay", "flowering", recent_rain_mm=25, temp_c=32)
        self.assertEqual(water["rain_skip_days"], 4)
        self.assertIn("Alternate Wetting", water["recommended_method"])

    def test_disease_low_confidence_and_bargaining_flow(self) -> None:
        unclear = analyze_crop_disease(
            crop_name="Tomato",
            symptoms_text="",
            image_b64="data:image/jpeg;base64,AAAA",
            visual_stats={"green_pct": 2.0, "yellow_pct": 1.0, "brown_pct": 1.0, "white_pct": 85.0, "orange_pct": 0.0, "dark_pct": 11.0},
        )
        self.assertTrue(unclear["needs_expert_verification"])
        self.assertLess(unclear["confidence_pct"], 50.0)

        started = start_bargaining_session("Tomato", "2 Quintals", "Grade A", 5000, 3200, "beginner")
        self.assertEqual(started["buyer_opening_offer"], 3000.0)

        session_state = {
            "crop_name": "Tomato",
            "quality_grade": "Grade A",
            "mode": "beginner",
            "expected_price": 5000.0,
            "buyer_opening_offer": 3000.0,
            "current_buyer_offer": 3000.0,
        }
        transcript = [{"role": "buyer", "content": started["buyer_reply"], "offer": 3000.0}]
        turn = process_bargaining_turn(
            session_state,
            "My Grade A tomatoes are fresh and cleanly sorted, and my transport and fertilizer cost is high while mandi demand is strong. I expect ₹4800.",
            transcript,
        )
        self.assertGreater(turn["new_buyer_offer"], 3000.0)
        session_state["current_buyer_offer"] = turn["new_buyer_offer"]
        transcript.append({"role": "farmer", "content": "Grade A fresh sorted transport cost mandi rate ₹4800"})
        ev = evaluate_bargaining_session(session_state, transcript)
        self.assertGreaterEqual(ev["total_score"], 75)


class TestKrishiMitraHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._saved_gemini_key = RUNTIME_KEYS.get("gemini_api_key", "")
        RUNTIME_KEYS["gemini_api_key"] = ""
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.db_path = Path(cls._tmpdir.name) / "test_krishi.db"
        cls.server = create_server(host="127.0.0.1", port=0, db_path=cls.db_path)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        RUNTIME_KEYS["gemini_api_key"] = cls._saved_gemini_key
        cls.server.shutdown()
        cls.server.server_close()
        cls._tmpdir.cleanup()

    def _req(self, method: str, path: str, body: dict | None = None, token: str = "") -> tuple[int, dict]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        req = urllib.request.Request(self.base_url + path, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body_text = exc.read().decode("utf-8")
            exc.close()
            return exc.code, json.loads(body_text)

    def test_end_to_end_api_journey(self) -> None:
        # 1. Health & landing page
        status, health = self._req("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(health["status"], "ok")

        with urllib.request.urlopen(self.base_url + "/", timeout=5) as html_resp:
            html = html_resp.read().decode("utf-8")
            self.assertIn("KrishiMitra", html)

        # 2. Register new farmer (reject 12-digit Aadhaar, then register cleanly without Aadhaar)
        bad_status, bad_reg = self._req(
            "POST",
            "/api/auth/register",
            {
                "full_name": "Suresh Kumar",
                "phone_or_id": "9988776655",
                "password": "Password123",
                "aadhaar_last4_optional": "123456789012",
                "aadhaar_consent": True,
            },
        )
        self.assertEqual(bad_status, 400)
        self.assertIn("never stored", bad_reg["error"])

        reg_status, reg = self._req(
            "POST",
            "/api/auth/register",
            {
                "full_name": "Suresh Kumar",
                "phone_or_id": "9988776655",
                "password": "Password123",
                "state": "Karnataka",
                "district": "Mandya",
                "land_size_acres": 3.0,
                "preferred_language": "kn",
            },
        )
        self.assertEqual(reg_status, 201)
        token = reg["token"]

        # 3. Multilingual chat saved to DB
        chat_status, chat_res = self._req(
            "POST",
            "/api/chat",
            {"message": "ಮಣ್ಣಿನ ಉಪ್ಪಿನಾಂಶ ಹೆಚ್ಚಾದರೆ ಏನು ಮಾಡಬೇಕು?", "language": "kn"},
            token=token,
        )
        self.assertEqual(chat_status, 200)
        self.assertIsNotNone(chat_res["conversation_id"])

        # 4. Mandi never fakes live prices when key absent
        m_status, mandi = self._req("GET", "/api/mandi?crop=Sweet%20Potato")
        self.assertEqual(m_status, 200)
        self.assertFalse(mandi["is_live"])
        self.assertIn("Not Live", mandi["source"])

        # 5. Crop plan create + toggle stage persistence
        p_status, plan = self._req(
            "POST",
            "/api/planner/create",
            {"crop_name": "Sweet Potato", "sowing_date": "2026-07-01", "land_area_acres": 2.0},
            token=token,
        )
        self.assertEqual(p_status, 200)
        plan_id = plan["plan_id"]
        t_status, toggled = self._req(
            "PUT",
            f"/api/planner/{plan_id}/toggle",
            {"completed_stages": ["stage_1_crop"]},
            token=token,
        )
        self.assertEqual(t_status, 200)
        self.assertEqual(toggled["completed_stages"], ["stage_1_crop"])

        # 6. Expert KVK request & profile history check
        e_status, _ = self._req(
            "POST",
            "/api/expert/request",
            {"crop_name": "Sweet Potato", "kvk_center": "KVK Mandya", "issue_summary": "Need verification on vine leaf mottle"},
            token=token,
        )
        self.assertEqual(e_status, 201)

        prof_status, prof = self._req("GET", "/api/profile", token=token)
        self.assertEqual(prof_status, 200)
        self.assertEqual(len(prof["history"]["conversations"]), 1)
        self.assertEqual(len(prof["history"]["crop_plans"]), 1)
        self.assertEqual(len(prof["history"]["expert_requests"]), 1)

        # 7. Demo login, soil, fertilizer, profit, water, disease, bargaining & weather endpoints
        demo_status, demo_res = self._req("POST", "/api/auth/login", {"demo": True})
        self.assertEqual(demo_status, 200)
        demo_token = demo_res["token"]

        s_status, soil_res = self._req("POST", "/api/soil/analyze", {"ph": 7.9, "ec_dsm": 3.2}, token=demo_token)
        self.assertEqual(s_status, 200)
        self.assertEqual(soil_res["salinity_class"], "Moderately Saline")

        f_status, fert_res = self._req("POST", "/api/fertilizer/recommend", {"crop_name": "Tomato", "area_acres": 2}, token=demo_token)
        self.assertEqual(f_status, 200)
        self.assertIn("Urea", fert_res["total_chemical_estimate_kg"])

        pr_status, pr_res = self._req(
            "POST",
            "/api/profit/calculate",
            {
                "crop_name": "Tomato",
                "land_area_acres": 2,
                "seed_expense": 5000,
                "fertilizer_expense": 10000,
                "labour_expense": 20000,
                "irrigation_expense": 4000,
                "other_expense": 6000,
                "expected_production": 50,
                "production_unit": "Quintal",
                "expected_selling_price": 2200,
            },
            token=demo_token,
        )
        self.assertEqual(pr_status, 200)
        self.assertEqual(pr_res["net_profit"], 65000.0)

        w_status, w_res = self._req("POST", "/api/water/schedule", {"crop_name": "Rice", "soil_texture": "clay", "growth_stage": "flowering"})
        self.assertEqual(w_status, 200)
        self.assertIn("recommended_interval_days", w_res)

        d_status, d_res = self._req(
            "POST",
            "/api/disease/analyze",
            {"crop_name": "Tomato", "symptoms_text": "leaves curling upward with whiteflies"},
            token=demo_token,
        )
        self.assertEqual(d_status, 200)
        self.assertIn("Leaf Curl", d_res["predicted_disease"])

        b1_status, b1 = self._req(
            "POST",
            "/api/bargain/start",
            {"crop_name": "Tomato", "quantity_label": "2 Quintals", "quality_grade": "Grade A", "expected_price": 5000, "production_cost": 3200, "mode": "beginner"},
            token=demo_token,
        )
        self.assertEqual(b1_status, 200)
        b2_status, b2 = self._req(
            "POST",
            "/api/bargain/turn",
            {"session_id": b1["session_id"], "session": b1["session"], "transcript": b1["transcript"], "message": "Grade A fresh quality, high transport cost and strong mandi rate ₹4800"},
            token=demo_token,
        )
        self.assertEqual(b2_status, 200)
        b3_status, b3 = self._req(
            "POST",
            "/api/bargain/finish",
            {"session_id": b1["session_id"], "session": b2["session"], "transcript": b2["transcript"]},
            token=demo_token,
        )
        self.assertEqual(b3_status, 200)
        self.assertGreaterEqual(b3["total_score"], 60)

        wx_status, wx = self._req("GET", "/api/weather?location=Mandya")
        self.assertEqual(wx_status, 200)
        self.assertIn("current", wx)

        # 8. Voice transcribe endpoint handles missing audio and unconfigured Gemini gracefully
        v_bad_status, _ = self._req("POST", "/api/voice/transcribe", {"language": "kn"})
        self.assertEqual(v_bad_status, 400)
        v_ok_status, v_res = self._req(
            "POST",
            "/api/voice/transcribe",
            {"audio_base64": "data:audio/webm;base64,GkXfo59ChoEBQveBAULygQRC84EIQoKEd2VibQ==", "language": "kn"},
        )
        self.assertEqual(v_ok_status, 200)
        self.assertFalse(v_res["ok"])
        self.assertEqual(v_res["reason"], "gemini_not_configured")


if __name__ == "__main__":
    unittest.main(verbosity=2)
