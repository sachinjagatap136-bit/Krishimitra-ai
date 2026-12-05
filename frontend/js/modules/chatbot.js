/** Module 14 & 9: General AI Chatbot + Voice-Based Multilingual Assistant (EN / HI / KN) */

import { apiFetch, escapeHtml, formatSimpleMarkdown } from "../api.js";
import { t } from "../i18n.js";
import {
  isVoiceMuted,
  runVoiceDiagnostics,
  setVoiceMuted,
  speakText,
  startAudioRecordingFallback,
  startListening,
  stopSpeaking,
} from "../voice.js";

export function renderChatbotView(container, app) {
  const { state } = app;
  const lang = state.language || "en";
  const geminiEnabled = Boolean(state.health?.gemini_configured);

  const samplePrompts = {
    en: [
      "My tomato leaves are curling upward, what should I do?",
      "Soil EC is 2.8 dS/m — which crops survive best?",
      "Compare cow dung manure vs urea for sweet potato",
      "How do I bargain for a better price at the mandi?",
    ],
    hi: [
      "टमाटर की पत्तियाँ ऊपर की ओर मुड़ रही हैं, क्या करूँ?",
      "मिट्टी का EC 2.8 dS/m है, कौन सी फसल लगाऊँ?",
      "शकरकंद के लिए गोबर की खाद बनाम यूरिया बताएं",
    ],
    kn: [
      "ಟೊಮ್ಯಾಟೊ ಎಲೆಗಳು ಮುದುಡುತ್ತಿವೆ, ಏನು ಮಾಡಬೇಕು?",
      "ಮಣ್ಣಿನ EC 2.8 dS/m ಇದೆ, ಯಾವ ಬೆಳೆ ಸೂಕ್ತ?",
      "ಮಾರುಕಟ್ಟೆಯಲ್ಲಿ ಉತ್ತಮ ಬೆಲೆಗೆ ಚೌಕಾಶಿ ಹೇಗೆ ಮಾಡುವುದು?",
    ],
  };

  const fallbackUiText = {
    en: {
      title: "⌨️ Text Input Fallback Active",
      hint: "You can type any farming question below or tap one of the quick questions above.",
      retryBtn: "↻ Retry Mic",
      recordBtn: "🎙️ Record Voice Note (AI)",
    },
    hi: {
      title: "⌨️ टेक्स्ट फ़ॉलबैक सक्रिय है",
      hint: "आप नीचे अपना सवाल लिख सकते हैं या ऊपर दिए गए तैयार प्रश्न चुन सकते हैं।",
      retryBtn: "↻ माइक फिर से आज़माएं",
      recordBtn: "🎙️ वॉइस नोट रिकॉर्ड करें",
    },
    kn: {
      title: "⌨️ ಪಠ್ಯ (Text) ಪರ್ಯಾಯ ಸಕ್ರಿಯವಾಗಿದೆ",
      hint: "ನೀವು ಕೆಳಗೆ ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಬಹುದು ಅಥವಾ ಮೇಲಿನ ಸಿದ್ಧ ಪ್ರಶ್ನೆಗಳನ್ನು ಒತ್ತಿ.",
      retryBtn: "↻ ಮೈಕ್ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ",
      recordBtn: "🎙️ ಧ್ವನಿ ಸಂದೇಶ ರೆಕಾರ್ಡ್ ಮಾಡಿ",
    },
  }[lang] || {
    title: "⌨️ Text Input Fallback Active",
    hint: "Type any farming question below or tap a quick question above.",
    retryBtn: "↻ Retry Mic",
    recordBtn: "🎙️ Record Voice Note (AI)",
  };

  container.innerHTML = `
    <div class="grid-sidebar">
      <section class="card">
        <div class="card-head">
          <div>
            <h3>🤖 KrishiMitra Multilingual AI &amp; Voice Assistant</h3>
            <p style="font-size:0.85rem;color:var(--text-muted);margin:0;">
              Speak or type in <strong>English</strong>, <strong>हिन्दी</strong>, or <strong>ಕನ್ನಡ</strong>.
            </p>
          </div>
          <div style="display:flex;gap:0.45rem;flex-wrap:wrap;align-items:center;">
            <button id="chat-mute-btn" class="btn btn-sm btn-outline">${isVoiceMuted() ? "🔇 Voice Muted" : "🔊 Voice On"}</button>
            <button id="chat-stop-voice-btn" class="btn btn-sm btn-outline">⏹ Stop Audio</button>
            <button id="chat-new-btn" class="btn btn-sm btn-soft">+ New Chat</button>
          </div>
        </div>

        <div id="chat-messages" class="chat-window">
          ${renderMessagesHtml(state.chatMessages, lang)}
        </div>

        <div class="chip-row">
          ${(samplePrompts[lang] || samplePrompts.en)
            .map((p) => `<button type="button" class="quick-chip chat-sample-chip">${escapeHtml(p)}</button>`)
            .join("")}
        </div>

        <div id="voice-fallback-banner" class="alert alert-warning hidden mt-1">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:0.6rem;flex-wrap:wrap;">
            <div>
              <strong>${escapeHtml(fallbackUiText.title)}</strong>
              <p id="voice-fallback-reason" style="margin:0.25rem 0;font-size:0.86rem;"></p>
              <p style="margin:0;font-size:0.82rem;opacity:0.9;">${escapeHtml(fallbackUiText.hint)}</p>
            </div>
            <div style="display:flex;gap:0.4rem;flex-wrap:wrap;">
              ${
                geminiEnabled
                  ? `<button type="button" id="voice-record-fallback-btn" class="btn btn-sm btn-soft">${escapeHtml(fallbackUiText.recordBtn)}</button>`
                  : ""
              }
              <button type="button" id="voice-retry-btn" class="btn btn-sm btn-outline">${escapeHtml(fallbackUiText.retryBtn)}</button>
            </div>
          </div>
        </div>

        <form id="chat-form" class="chat-composer">
          <button type="button" id="chat-mic-btn" class="icon-btn mic-btn" title="Speak your question (click again to stop)">🎙️</button>
          <input id="chat-input" type="text" placeholder="${escapeHtml(t(lang, "chat_placeholder"))}" autocomplete="off" />
          <button type="submit" id="chat-send-btn" class="btn btn-primary">${escapeHtml(t(lang, "send_btn"))}</button>
        </form>
        <div id="chat-status" style="font-size:0.8rem;color:var(--text-muted);margin-top:0.45rem;"></div>
      </section>

      <aside class="card">
        <div class="card-head">
          <h4>🎙️ Simple Farmer Voice Mode</h4>
          <span class="badge badge-green">${lang.toUpperCase()}</span>
        </div>
        <p style="font-size:0.86rem;color:var(--text-muted);">
          Not comfortable typing? Tap the large green microphone below, speak naturally in Kannada, Hindi, or English, and KrishiMitra will answer and read it aloud.
        </p>
        <button id="big-voice-btn" class="btn btn-primary btn-lg btn-full" style="padding:1.05rem;">
          🎙️ Tap &amp; Speak Now (${lang === "kn" ? "ಕನ್ನಡ" : lang === "hi" ? "हिन्दी" : "English"})
        </button>

        <div class="mt-1" style="display:flex;justify-content:space-between;align-items:center;gap:0.5rem;">
          <strong style="font-size:0.85rem;">🩺 Mic &amp; Voice Status</strong>
          <button type="button" id="check-voice-diag-btn" class="btn btn-sm btn-outline">Check Mic &amp; Voices</button>
        </div>
        <div id="voice-diag-box" class="kpi-tile mt-1" style="font-size:0.8rem;">
          Checking microphone &amp; TTS voices...
        </div>

        <hr style="border:none;border-top:1px solid var(--border-light);margin:1rem 0;" />

        <h4>🕘 Saved Conversations</h4>
        <div id="conv-list" style="display:flex;flex-direction:column;gap:0.45rem;margin-top:0.5rem;">
          ${
            state.history?.conversations?.length
              ? state.history.conversations
                  .map(
                    (c) => `
                  <button class="btn btn-outline btn-sm conv-load-btn" data-id="${c.id}" style="justify-content:flex-start;text-align:left;">
                    💬 ${escapeHtml(c.title)}
                  </button>`
                  )
                  .join("")
              : `<p style="font-size:0.84rem;color:var(--text-muted);">${state.farmer ? "Ask a question to save your first conversation." : "Sign in (or use Demo Farmer) to save chat history."}</p>`
          }
        </div>
      </aside>
    </div>
  `;

  const msgBox = container.querySelector("#chat-messages");
  const input = container.querySelector("#chat-input");
  const statusEl = container.querySelector("#chat-status");
  const micBtn = container.querySelector("#chat-mic-btn");
  const bigVoiceBtn = container.querySelector("#big-voice-btn");
  const fallbackBanner = container.querySelector("#voice-fallback-banner");
  const fallbackReason = container.querySelector("#voice-fallback-reason");
  const diagBox = container.querySelector("#voice-diag-box");
  msgBox.scrollTop = msgBox.scrollHeight;

  async function updateDiagnostics() {
    const d = await runVoiceDiagnostics();
    diagBox.innerHTML = `
      <div><strong>Mic Permission:</strong> ${escapeHtml(d.micPermission)} ${d.secureContext ? "" : "(Insecure context!)"}</div>
      <div><strong>Speech-to-Text:</strong> ${d.sttSupported ? "Web Speech API Ready" : "Not in browser (Text Fallback Ready)"}</div>
      <div><strong>Text-to-Speech:</strong> EN ${d.ttsLanguages.en ? "✅" : "⚠️"} · HI ${d.ttsLanguages.hi ? "✅" : "⚠️"} · KN ${d.ttsLanguages.kn ? "✅" : "⚠️"} <small>(${d.voicesLoadedCount} OS voices)</small></div>
    `;
  }
  updateDiagnostics();
  container.querySelector("#check-voice-diag-btn").addEventListener("click", async () => {
    await updateDiagnostics();
    const ttsRes = speakText(
      lang === "kn" ? "ಕೃಷಿಮಿತ್ರ ಧ್ವನಿ ಪರೀಕ್ಷೆ ಯಶಸ್ವಿಯಾಗಿದೆ." : lang === "hi" ? "कृषिमित्र आवाज़ जांच सफल रही।" : "KrishiMitra voice test ready.",
      lang,
      { onError: (m) => app.showToast(m) }
    );
    if (ttsRes.ok) {
      statusEl.textContent = `TTS Audio: ${ttsRes.voiceName}`;
    }
  });

  async function sendQuestion(questionText, autoSpeak = false) {
    const trimmed = questionText.trim();
    if (!trimmed) return;
    input.value = "";
    fallbackBanner.classList.add("hidden");
    state.chatMessages.push({ role: "user", content: trimmed });
    msgBox.innerHTML = renderMessagesHtml(state.chatMessages, lang);
    msgBox.scrollTop = msgBox.scrollHeight;
    statusEl.innerHTML = `<span class="spinner"></span> Thinking...`;

    try {
      const res = await apiFetch("/api/chat", {
        method: "POST",
        body: JSON.stringify({
          message: trimmed,
          language: state.language || "en",
          conversation_id: state.activeConversationId,
        }),
      });
      if (res.conversation_id) state.activeConversationId = res.conversation_id;
      state.chatMessages.push({ role: "assistant", content: res.reply, ai_mode: res.ai_mode });
      msgBox.innerHTML = renderMessagesHtml(state.chatMessages, lang);
      msgBox.scrollTop = msgBox.scrollHeight;
      statusEl.textContent = `Mode: ${res.ai_mode}`;
      if (autoSpeak) {
        const tts = speakText(res.reply, state.language || "en", {
          onError: (m) => {
            statusEl.textContent = m;
          },
        });
        if (tts.ok && !tts.hasNativeLangVoice && (lang === "kn" || lang === "hi")) {
          statusEl.textContent += ` · Note: Install OS ${lang.toUpperCase()} voice pack if audio is silent.`;
        }
      }
      if (state.farmer) app.refreshHistoryQuietly();
    } catch (err) {
      statusEl.textContent = `Error: ${err.message}`;
      app.showToast(err.message);
    }
  }

  container.querySelector("#chat-form").addEventListener("submit", (e) => {
    e.preventDefault();
    sendQuestion(input.value, false);
  });

  container.querySelectorAll(".chat-sample-chip").forEach((chip) => {
    chip.addEventListener("click", () => sendQuestion(chip.textContent, false));
  });

  container.querySelector("#chat-new-btn").addEventListener("click", () => {
    state.activeConversationId = null;
    state.chatMessages = [
      { role: "assistant", content: "Started a fresh farming conversation! Ask me anything about soil, crops, pests, fertilizer, or prices." },
    ];
    msgBox.innerHTML = renderMessagesHtml(state.chatMessages, lang);
  });

  container.querySelector("#chat-mute-btn").addEventListener("click", (e) => {
    const next = !isVoiceMuted();
    setVoiceMuted(next);
    e.currentTarget.textContent = next ? "🔇 Voice Muted" : "🔊 Voice On";
  });

  container.querySelector("#chat-stop-voice-btn").addEventListener("click", () => stopSpeaking());

  function triggerVoice(autoSpeakReply) {
    fallbackBanner.classList.add("hidden");
    startListening({
      lang: state.language || "en",
      allowAudioFallback: geminiEnabled,
      onStateChange: (listening, phase) => {
        micBtn.classList.toggle("listening", listening);
        if (listening) {
          statusEl.textContent =
            phase === "recording"
              ? "🎙️ Recording voice note (up to 6s)... tap mic again to send."
              : "🎙️ Listening... please speak clearly (tap mic to stop).";
        } else if (phase === "processing") {
          statusEl.innerHTML = `<span class="spinner"></span> Transcribing audio...`;
        } else if (phase === "idle" || phase === "done") {
          statusEl.textContent = "";
        }
      },
      onResult: (transcript, engine) => {
        fallbackBanner.classList.add("hidden");
        input.value = transcript;
        statusEl.textContent = `Heard via ${engine}: "${transcript}"`;
        sendQuestion(transcript, autoSpeakReply);
      },
      onError: (errObj) => {
        const message = typeof errObj === "string" ? errObj : errObj.message;
        const activateFallback = typeof errObj === "object" && errObj.activateTextFallback;
        statusEl.textContent = message;
        if (activateFallback) {
          fallbackReason.textContent = message;
          fallbackBanner.classList.remove("hidden");
          input.focus();
        }
        updateDiagnostics();
      },
    });
  }

  micBtn.addEventListener("click", () => triggerVoice(true));
  bigVoiceBtn.addEventListener("click", () => triggerVoice(true));
  container.querySelector("#voice-retry-btn").addEventListener("click", () => triggerVoice(true));

  const recFallbackBtn = container.querySelector("#voice-record-fallback-btn");
  if (recFallbackBtn) {
    recFallbackBtn.addEventListener("click", () => {
      startAudioRecordingFallback({
        lang: state.language || "en",
        onStateChange: (listening, phase) => {
          micBtn.classList.toggle("listening", listening);
          statusEl.textContent = listening
            ? "🎙️ Recording voice note..."
            : phase === "processing"
              ? "Transcribing voice note..."
              : "";
        },
        onResult: (transcript, engine) => {
          fallbackBanner.classList.add("hidden");
          input.value = transcript;
          sendQuestion(transcript, true);
        },
        onError: (errObj) => {
          const message = typeof errObj === "string" ? errObj : errObj.message;
          fallbackReason.textContent = message;
          fallbackBanner.classList.remove("hidden");
          input.focus();
        },
      });
    });
  }

  msgBox.addEventListener("click", (e) => {
    const speakBtn = e.target.closest(".speak-msg-btn");
    if (speakBtn) {
      const idx = Number(speakBtn.dataset.idx);
      const item = state.chatMessages[idx];
      if (item) {
        speakText(item.content, state.language || "en", {
          onError: (m) => {
            statusEl.textContent = m;
            app.showToast(m);
          },
        });
      }
    }
  });

  container.querySelectorAll(".conv-load-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      try {
        const data = await apiFetch(`/api/conversations/${btn.dataset.id}`);
        state.activeConversationId = data.conversation.id;
        state.chatMessages = data.messages;
        msgBox.innerHTML = renderMessagesHtml(state.chatMessages, lang);
        msgBox.scrollTop = msgBox.scrollHeight;
      } catch (err) {
        app.showToast(err.message);
      }
    });
  });
}

function renderMessagesHtml(messages, lang) {
  return messages
    .map(
      (m, idx) => `
      <div class="chat-bubble ${m.role === "user" ? "user" : "assistant"}">
        <div class="bubble-meta">
          <span>${m.role === "user" ? "👨‍🌾 You" : "🌱 KrishiMitra AI"}</span>
          ${m.role === "assistant" ? `<button type="button" class="speak-msg-btn" data-idx="${idx}" style="border:none;background:transparent;cursor:pointer;font-size:0.85rem;" title="Read aloud (${lang})">🔊</button>` : ""}
        </div>
        <div class="chat-bubble-body">${formatSimpleMarkdown(m.content)}</div>
      </div>
    `
    )
    .join("");
}
