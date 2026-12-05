/** Module 2: AI Crop Disease Detection (Photo Upload, Camera Capture, Visual Telemetry & KVK Escalation) */

import { apiFetch, escapeHtml } from "../api.js";

/** Compute RGB/HSV foliage & lesion color ratios from an image on an offscreen canvas */
async function extractVisualTelemetry(dataUrl) {
  return new Promise((resolve) => {
    const img = new Image();
    img.onload = () => {
      const size = 96;
      const canvas = document.createElement("canvas");
      canvas.width = size;
      canvas.height = size;
      const ctx = canvas.getContext("2d");
      ctx.drawImage(img, 0, 0, size, size);
      const { data } = ctx.getImageData(0, 0, size, size);

      let total = 0, green = 0, yellow = 0, brown = 0, white = 0, orange = 0, dark = 0;
      for (let i = 0; i < data.length; i += 4) {
        const r = data[i], g = data[i + 1], b = data[i + 2];
        total++;
        const max = Math.max(r, g, b), min = Math.min(r, g, b);
        if (max < 55) {
          dark++;
        } else if (min > 205 && max - min < 32) {
          white++;
        } else if (g > r * 1.12 && g > b * 1.15) {
          green++;
        } else if (r > 165 && g > 135 && b < 110 && Math.abs(r - g) < 55) {
          yellow++;
        } else if (r > 175 && g >= 75 && g <= 145 && b < 80) {
          orange++;
        } else if (r > g && g >= b && r > 70 && r < 175) {
          brown++;
        }
      }
      const pct = (n) => Number(((n / total) * 100).toFixed(1));
      resolve({
        green_pct: pct(green),
        yellow_pct: pct(yellow),
        brown_pct: pct(brown),
        white_pct: pct(white),
        orange_pct: pct(orange),
        dark_pct: pct(dark),
      });
    };
    img.onerror = () => resolve(null);
    img.src = dataUrl;
  });
}

export function renderDiseaseView(container, app) {
  const crops = app.state.meta?.supported_crops || ["Sweet Potato", "Tomato", "Potato", "Rice", "Wheat"];
  let selectedImageDataUrl = "";
  let selectedFilename = "";
  let visualStats = null;
  let activeStream = null;

  container.innerHTML = `
    <div class="grid-2">
      <section class="card">
        <div class="card-head">
          <h3>🔬 AI Crop Disease Detection</h3>
          <span class="badge badge-green">Supports Sweet Potato, Tomato, Potato, Rice, Wheat+</span>
        </div>
        <form id="disease-form" class="form-stack">
          <label>
            <span>Select Crop *</span>
            <select name="crop_name" id="disease-crop">
              ${crops.map((c) => `<option value="${escapeHtml(c)}">${escapeHtml(c)}</option>`).join("")}
            </select>
          </label>

          <div id="drop-zone" class="upload-zone" tabindex="0">
            <input type="file" id="disease-file-input" accept="image/*" capture="environment" class="hidden" />
            <p style="font-weight:700;margin-bottom:0.35rem;">📷 Upload or Capture Crop Leaf Photo</p>
            <p style="font-size:0.83rem;color:var(--text-muted);margin-bottom:0.75rem;">Click to choose from gallery/camera, or use Live Camera below</p>
            <div style="display:flex;gap:0.5rem;justify-content:center;flex-wrap:wrap;">
              <button type="button" id="choose-photo-btn" class="btn btn-soft btn-sm">📁 Choose Image</button>
              <button type="button" id="open-cam-btn" class="btn btn-outline btn-sm">🎥 Live Camera</button>
            </div>
            <div id="photo-preview-wrap" class="hidden mt-1">
              <img id="photo-preview" class="preview-img" alt="Uploaded crop preview" />
              <div id="telemetry-pills" class="chip-row" style="justify-content:center;"></div>
            </div>
          </div>

          <div id="camera-panel" class="hidden card" style="padding:0.8rem;background:#f8fcf9;">
            <video id="cam-video" autoplay playsinline style="width:100%;border-radius:10px;max-height:220px;background:#000;"></video>
            <div style="display:flex;gap:0.5rem;margin-top:0.5rem;">
              <button type="button" id="snap-btn" class="btn btn-primary btn-sm">📸 Capture Photo</button>
              <button type="button" id="close-cam-btn" class="btn btn-outline btn-sm">Cancel</button>
            </div>
          </div>

          <label>
            <span>Describe Symptoms (Optional — helps improve accuracy)</span>
            <textarea name="symptoms_text" rows="2" placeholder="e.g. Yellow curling leaves, brown spots with rings, white powder on underside..."></textarea>
          </label>

          <button type="submit" id="analyze-disease-btn" class="btn btn-primary btn-full">🔍 Analyze Crop Health</button>
        </form>
      </section>

      <section class="card" id="disease-result-card">
        <div class="card-head">
          <h3>📋 Diagnosis &amp; Treatment Plan</h3>
        </div>
        <div id="disease-result-body">
          <div class="alert alert-info">
            Upload a clear photo of an affected leaf (15–20 cm away in daylight) or describe symptoms to get:
            <ul style="margin:0.4rem 0 0 1.1rem;">
              <li>Simple farmer-friendly explanation</li>
              <li>Causes &amp; symptoms checklist</li>
              <li>Organic &amp; safe treatment options</li>
              <li>Confidence score + KVK expert verification alert when uncertain</li>
            </ul>
          </div>
        </div>
      </section>
    </div>
  `;

  const fileInput = container.querySelector("#disease-file-input");
  const previewWrap = container.querySelector("#photo-preview-wrap");
  const previewImg = container.querySelector("#photo-preview");
  const telemetryPills = container.querySelector("#telemetry-pills");
  const resultBody = container.querySelector("#disease-result-body");

  async function handleImageReady(dataUrl, fname) {
    selectedImageDataUrl = dataUrl;
    selectedFilename = fname || "captured-leaf.jpg";
    previewImg.src = dataUrl;
    previewWrap.classList.remove("hidden");
    visualStats = await extractVisualTelemetry(dataUrl);
    if (visualStats) {
      telemetryPills.innerHTML = `
        <span class="badge badge-green">Green ${visualStats.green_pct}%</span>
        <span class="badge badge-amber">Yellow ${visualStats.yellow_pct}%</span>
        <span class="badge badge-red">Brown/Dark ${(visualStats.brown_pct + visualStats.dark_pct).toFixed(1)}%</span>
      `;
    }
  }

  container.querySelector("#choose-photo-btn").addEventListener("click", (e) => {
    e.stopPropagation();
    fileInput.click();
  });
  container.querySelector("#drop-zone").addEventListener("click", () => fileInput.click());

  fileInput.addEventListener("change", () => {
    const file = fileInput.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => handleImageReady(String(reader.result), file.name);
    reader.readAsDataURL(file);
  });

  // Live webcam capture
  const camPanel = container.querySelector("#camera-panel");
  const video = container.querySelector("#cam-video");

  function stopCamera() {
    if (activeStream) {
      activeStream.getTracks().forEach((tr) => tr.stop());
      activeStream = null;
    }
    camPanel.classList.add("hidden");
  }

  container.querySelector("#open-cam-btn").addEventListener("click", async (e) => {
    e.stopPropagation();
    if (!navigator.mediaDevices?.getUserMedia) {
      app.showToast("Camera not supported in this browser; please upload a photo instead.");
      return;
    }
    try {
      activeStream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      video.srcObject = activeStream;
      camPanel.classList.remove("hidden");
    } catch {
      app.showToast("Camera permission denied. Please upload an image file.");
    }
  });

  container.querySelector("#close-cam-btn").addEventListener("click", stopCamera);
  container.querySelector("#snap-btn").addEventListener("click", () => {
    const c = document.createElement("canvas");
    c.width = video.videoWidth || 640;
    c.height = video.videoHeight || 480;
    c.getContext("2d").drawImage(video, 0, 0);
    const dataUrl = c.toDataURL("image/jpeg", 0.85);
    stopCamera();
    handleImageReady(dataUrl, "camera-capture.jpg");
  });

  container.querySelector("#disease-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const crop_name = container.querySelector("#disease-crop").value;
    const symptoms_text = e.target.symptoms_text.value.trim();
    resultBody.innerHTML = `<p><span class="spinner"></span> Analyzing leaf image &amp; symptoms...</p>`;

    try {
      const res = await apiFetch("/api/disease/analyze", {
        method: "POST",
        body: JSON.stringify({
          crop_name,
          symptoms_text,
          image_base64: selectedImageDataUrl || null,
          image_filename: selectedFilename,
          visual_stats: visualStats,
        }),
      });

      const badgeClass =
        res.confidence_pct >= 75 ? "badge-green" : res.confidence_pct >= 55 ? "badge-amber" : "badge-red";

      resultBody.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;flex-wrap:wrap;margin-bottom:0.7rem;">
          <h4 style="margin:0;">${escapeHtml(res.predicted_disease)}</h4>
          <span class="badge ${badgeClass}">Confidence: ${res.confidence_pct}% (${escapeHtml(res.confidence_level)})</span>
        </div>

        <p style="font-size:0.8rem;color:var(--text-muted);margin-bottom:0.7rem;">
          <strong>Analysis Mode:</strong> ${escapeHtml(res.analysis_mode)}
        </p>

        ${
          res.needs_expert_verification
            ? `<div class="alert alert-warning mb-1">
                <strong>⚠️ Expert Verification Recommended:</strong> ${escapeHtml(res.verification_reason)}
                <div class="mt-1">
                  <button type="button" id="escalate-kvk-btn" class="btn btn-sm btn-outline">👨‍🌾 Send This Case to KVK Expert</button>
                </div>
              </div>`
            : `<div class="alert alert-good mb-1">${escapeHtml(res.verification_reason)}</div>`
        }

        <p><strong>Simple Explanation:</strong> ${escapeHtml(res.simple_explanation)}</p>

        <div class="grid-2 mt-1">
          <div>
            <strong>Possible Causes</strong>
            <ul style="padding-left:1.1rem;font-size:0.88rem;">
              ${(res.causes || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("")}
            </ul>
          </div>
          <div>
            <strong>Symptoms to Check</strong>
            <ul style="padding-left:1.1rem;font-size:0.88rem;">
              ${(res.symptoms || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("")}
            </ul>
          </div>
        </div>

        <div class="mt-1">
          <strong>🌿 Organic &amp; Safe Treatment</strong>
          <ul style="padding-left:1.1rem;font-size:0.88rem;">
            ${(res.organic_treatment || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("")}
          </ul>
        </div>

        <div class="mt-1">
          <strong>🧪 Targeted Intervention (If Severe)</strong>
          <ul style="padding-left:1.1rem;font-size:0.88rem;">
            ${(res.chemical_treatment || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("")}
          </ul>
        </div>

        <div class="mt-1">
          <strong>🛡️ Prevention for Next Season</strong>
          <ul style="padding-left:1.1rem;font-size:0.88rem;">
            ${(res.prevention || []).map((x) => `<li>${escapeHtml(x)}</li>`).join("")}
          </ul>
        </div>
      `;

      const escBtn = resultBody.querySelector("#escalate-kvk-btn");
      if (escBtn) {
        escBtn.addEventListener("click", () => {
          app.state.expertDraft = {
            crop_name: res.crop_name,
            issue_summary: `Need expert verification for ${res.crop_name}: AI suggested "${res.predicted_disease}" (${res.confidence_pct}% confidence). Symptoms: ${symptoms_text || "See attached scan"}.`,
          };
          app.navigate("expert");
        });
      }
      if (app.state.farmer) app.refreshHistoryQuietly();
    } catch (err) {
      resultBody.innerHTML = `<div class="alert alert-danger">${escapeHtml(err.message)}</div>`;
    }
  });
}
