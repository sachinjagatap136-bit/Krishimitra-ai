# KrishiMitra – AI Smart Farmer Assistant 🌱

A complete, modular, AI-powered smart farming web platform designed for Indian farmers:

**UNDERSTAND THE SOIL → GROW HEALTHY CROPS → PREVENT DISEASES → REDUCE EXPENSES → SELL AT FAIR PRICES → EARN BETTER PROFITS.**

## Key Modules
1. **Animated Farmer Dashboard & Landing Page** — Green & white responsive UI with quick-access tools, weather/mandi summaries, and persistent farming history.
2. **AI Crop Disease Detection** — Photo upload & live camera capture, client-side visual color telemetry + optional Gemini Vision AI, simple explanations, organic/chemical treatments, confidence score, and KVK escalation when uncertain.
3. **Soil Intelligence & Salinity Detection** — Analyzes pH & EC (dS/m), explains why excess salt affects roots, recommends reclamation steps, and suggests salt-tolerant crops.
4. **AI Fertilizer & Organic Manure Assistant** — ICAR/SAU baseline doses scaled by acreage, cow dung/vermicompost/biofertilizer guidance, organic vs chemical comparison, and application methods.
5. **AI Farmer Bargaining Simulator** — Beginner & Advanced buyer negotiation arena with live AI coaching on quality, transport costs, market demand, and a 0–100 evaluation scorecard.
6. **Mandi Intelligence** — Supports live Agmarknet prices (`DATA_GOV_API_KEY`) and falls back to clearly labelled Government MSP & Historical Reference Benchmarks (never fake live prices).
7. **Smart Weather Assistant** — Genuine live weather via Open-Meteo API with rain/heat/frost/wind alerts and farm activity recommendations.
8. **Smart Crop Planner** — Dated 8-stage crop growth calendar with persistent completion tracking.
9. **Voice-Based Multilingual Assistant** — English (`en-IN`), Hindi (`hi-IN`), and Kannada (`kn-IN`) UI, chat, and Web Speech API mic/speaker controls.
10. **Farmer Profit Calculator** — Computes total expenses, break-even price, gross revenue, net profit/loss, ROI %, and expense breakdown chart.
11. **Smart Water Management** — Crop, soil, salinity, and weather-synced irrigation scheduler.
12. **Expert Assistance (KVK & Kisan Call Centre)** — Filterable KVK directory, toll-free `1800-180-1551` helpline, and consultation ticket tracking.
13. **Farmer Profile & Secure SQLite Database** — PBKDF2-HMAC-SHA256 password hashing, HMAC-SHA256 signed sessions, and privacy-first optional Aadhaar handling (never stores full 12-digit numbers).
14. **General AI Chatbot** — Multilingual step-by-step agricultural assistant.

## Running Locally

### Option 1: Standalone Full Web App
```powershell
python run.py
```
Then open `http://127.0.0.1:8000` in your browser.

### Option 2: Streamlit App / Streamlit Community Cloud Deployment
```powershell
pip install -r requirements.txt
streamlit run streamlit_app.py
```

When deploying on **Streamlit Community Cloud (`share.streamlit.io`)**:
1. Connect your GitHub repository (`sachinjagatap136-bit/Krishimitra-ai-farmer`), branch `main`.
2. Set **Main file path** to:
   ```
   streamlit_app.py
   ```
3. (Optional) Add your keys under **App Settings → Secrets**:
   ```toml
   GEMINI_API_KEY = "your-gemini-key"
   DATA_GOV_API_KEY = "your-data-gov-key"
   ```

### Optional Live API Integrations
- **Gemini AI (Vision + Chat + Bargaining LLM):** Set `GEMINI_API_KEY` environment variable or enter it in **Profile & History → Runtime API Keys**.
- **Live Agmarknet Mandi Prices:** Set `DATA_GOV_API_KEY` from `data.gov.in` or enter it in **Profile & History → Runtime API Keys**.
- **Weather:** Uses the free, keyless Open-Meteo API automatically when internet access is available.
