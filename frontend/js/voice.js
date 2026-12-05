/**
 * Multilingual Voice Input (STT) and Voice Output (TTS) Engine
 * Handles browser mic permissions, SpeechRecognition compatibility, network/offline
 * fallback (MediaRecorder + Gemini or clean Text Fallback), and EN/HI/KN TTS.
 */

import { apiFetch } from "./api.js";
import { VOICE_LOCALES } from "./i18n.js";

let activeRecognition = null;
let activeRecorder = null;
let activeStream = null;
let activeUtterance = null; // Prevent Chromium GC from cutting off speech mid-sentence
let ttsMuted = false;
let cachedVoices = [];

const LOCALIZED_VOICE_MESSAGES = {
  en: {
    network:
      "Voice server connection failed ('network' error). Browser speech-to-text needs an active cloud speech connection (blocked in some webviews/firewalls or offline). Please type below or tap a quick question.",
    not_allowed:
      "Microphone permission was blocked. Click the lock/mic icon near the address bar to allow microphone access, or type your question below.",
    audio_capture:
      "No working microphone was detected on this device. You can type your question or tap a quick prompt below.",
    no_speech: "Did not hear speech clearly. Please speak closer to the mic or type your question below.",
    unsupported:
      "Live browser speech recognition is not supported in this browser. Use Chrome/Edge or type below.",
    insecure:
      "Microphone access requires HTTPS or localhost (127.0.0.1). Please type below.",
    lang_fallback:
      "Your browser speech engine could not load this language directly. Please type below or switch language.",
  },
  hi: {
    network:
      "वॉइस सर्वर से कनेक्शन नहीं हो सका ('network' त्रुटि)। कृपया नीचे टाइप करें या तैयार प्रश्न चुनें।",
    not_allowed:
      "माइक्रोफ़ोन की अनुमति बंद है। ब्राउज़र के एड्रेस बार से माइक की अनुमति दें या नीचे टाइप करें।",
    audio_capture:
      "इस डिवाइस पर माइक्रोफ़ोन नहीं मिला। कृपया नीचे अपना सवाल टाइप करें।",
    no_speech: "आवाज़ साफ सुनाई नहीं दी। माइक के पास बोलें या नीचे टाइप करें।",
    unsupported:
      "इस ब्राउज़र में लाइव वॉइस इनपुट उपलब्ध नहीं है। कृपया नीचे अपना सवाल टाइप करें।",
    insecure: "माइक्रोफ़ोन के लिए HTTPS या localhost आवश्यक है। कृपया नीचे टाइप करें।",
    lang_fallback: "यह भाषा ब्राउज़र वॉइस सेवा में उपलब्ध नहीं है। कृपया नीचे टाइप करें।",
  },
  kn: {
    network:
      "ಧ್ವನಿ ಸೇವೆಗೆ ಸಂಪರ್ಕ ಸಾಧ್ಯವಾಗಲಿಲ್ಲ ('network' ದೋಷ). ದಯವಿಟ್ಟು ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಸಿದ್ಧ ಪ್ರಶ್ನೆಯನ್ನು ಆಯ್ಕೆಮಾಡಿ.",
    not_allowed:
      "ಮೈಕ್ರೊಫೋನ್ ಅನುಮತಿ ನಿರಾಕರಿಸಲಾಗಿದೆ. ಬ್ರೌಸರ್ ವಿಳಾಸ ಪಟ್ಟಿಯಿಂದ ಮೈಕ್ ಅನುಮತಿ ನೀಡಿ ಅಥವಾ ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.",
    audio_capture:
      "ಈ ಸಾಧನದಲ್ಲಿ ಮೈಕ್ರೊಫೋನ್ ಪತ್ತೆಯಾಗಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗೆ ನಿಮ್ಮ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ.",
    no_speech: "ಧ್ವನಿ ಸ್ಪಷ್ಟವಾಗಿ ಕೇಳಿಸಲಿಲ್ಲ. ಮೈಕ್ ಹತ್ತಿರ ಮಾತನಾಡಿ ಅಥವಾ ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.",
    unsupported:
      "ಈ ಬ್ರೌಸರ್‌ನಲ್ಲಿ ನೇರ ಧ್ವನಿ ಇನ್‌ಪುಟ್ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.",
    insecure: "ಮೈಕ್ರೊಫೋನ್ ಬಳಸಲು HTTPS ಅಥವಾ localhost ಅಗತ್ಯವಿದೆ. ದಯವಿಟ್ಟು ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.",
    lang_fallback: "ಈ ಭಾಷೆ ಬ್ರೌಸರ್ ಧ್ವನಿ ಸೇವೆಯಲ್ಲಿ ಲಭ್ಯವಿಲ್ಲ. ದಯವಿಟ್ಟು ಕೆಳಗೆ ಟೈಪ್ ಮಾಡಿ.",
  },
};

function msgFor(lang, key) {
  return (LOCALIZED_VOICE_MESSAGES[lang] && LOCALIZED_VOICE_MESSAGES[lang][key]) || LOCALIZED_VOICE_MESSAGES.en[key];
}

function refreshVoicesCache() {
  if (!window.speechSynthesis) return [];
  const list = window.speechSynthesis.getVoices() || [];
  if (list.length) cachedVoices = list;
  return cachedVoices;
}

if (typeof window !== "undefined" && window.speechSynthesis) {
  refreshVoicesCache();
  if ("onvoiceschanged" in window.speechSynthesis) {
    window.speechSynthesis.addEventListener("voiceschanged", refreshVoicesCache);
  }
}

export function isSpeechRecognitionSupported() {
  return Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);
}

export function isMediaRecorderSupported() {
  return Boolean(window.MediaRecorder && navigator.mediaDevices?.getUserMedia);
}

export function isSpeechSynthesisSupported() {
  return Boolean(window.speechSynthesis);
}

export function setVoiceMuted(muted) {
  ttsMuted = Boolean(muted);
  if (ttsMuted && window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
}

export function isVoiceMuted() {
  return ttsMuted;
}

export function stopSpeaking() {
  if (window.speechSynthesis) {
    window.speechSynthesis.cancel();
  }
  activeUtterance = null;
}

export function findBestVoice(lang = "en") {
  const voices = refreshVoicesCache();
  const targetLocale = (VOICE_LOCALES[lang] || "en-IN").toLowerCase();
  const prefix = lang.toLowerCase();
  return (
    voices.find((v) => v.lang.toLowerCase() === targetLocale) ||
    voices.find((v) => v.lang.toLowerCase().startsWith(prefix + "-")) ||
    voices.find((v) => v.lang.toLowerCase().startsWith(prefix)) ||
    null
  );
}

export function speakText(text, lang = "en", { onError } = {}) {
  if (ttsMuted) return { ok: false, reason: "muted" };
  if (!window.speechSynthesis) {
    if (onError) onError("Text-to-speech is not supported in this browser.");
    return { ok: false, reason: "unsupported" };
  }
  if (!text) return { ok: false, reason: "empty" };

  window.speechSynthesis.cancel();

  const clean = String(text)
    .replace(/\*\*/g, "")
    .replace(/[#*_`👉•]/g, " ")
    .replace(/\s+/g, " ")
    .trim();

  const utter = new SpeechSynthesisUtterance(clean);
  const targetLocale = VOICE_LOCALES[lang] || "en-IN";
  utter.lang = targetLocale;
  utter.rate = 0.96;

  const matched = findBestVoice(lang);
  if (matched) {
    utter.voice = matched;
  }

  utter.onerror = (ev) => {
    activeUtterance = null;
    if (ev.error !== "interrupted" && ev.error !== "canceled" && onError) {
      onError(`Audio playback unavailable for ${targetLocale} (${ev.error || "no OS voice"}). Text response is shown above.`);
    }
  };
  utter.onend = () => {
    activeUtterance = null;
  };

  activeUtterance = utter;
  window.speechSynthesis.speak(utter);
  return {
    ok: true,
    voiceName: matched ? `${matched.name} (${matched.lang})` : `${targetLocale} (system default)`,
    hasNativeLangVoice: Boolean(matched),
  };
}

/** Check permission state and verify microphone hardware access cleanly */
export async function checkMicrophonePermission() {
  if (!window.isSecureContext) {
    return { ok: false, state: "insecure", message: msgFor("en", "insecure") };
  }
  if (!navigator.mediaDevices?.getUserMedia) {
    return { ok: false, state: "unsupported", message: msgFor("en", "audio_capture") };
  }
  let permState = "prompt";
  if (navigator.permissions?.query) {
    try {
      const res = await navigator.permissions.query({ name: "microphone" });
      permState = res.state;
      if (permState === "denied") {
        return { ok: false, state: "denied", message: msgFor("en", "not_allowed") };
      }
    } catch {
      /* Safari/some webviews reject microphone permission query; fall through to getUserMedia */
    }
  }
  return { ok: true, state: permState };
}

async function probeMicrophoneHardware(lang) {
  if (!navigator.mediaDevices?.getUserMedia) {
    return { ok: false, code: "audio-capture", message: msgFor(lang, "audio_capture") };
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((tr) => tr.stop());
    return { ok: true };
  } catch (err) {
    const name = err?.name || "";
    if (name === "NotAllowedError" || name === "PermissionDeniedError" || name === "SecurityError") {
      return { ok: false, code: "not-allowed", message: msgFor(lang, "not_allowed") };
    }
    return { ok: false, code: "audio-capture", message: msgFor(lang, "audio_capture") };
  }
}

export function stopListening() {
  if (activeRecognition) {
    try {
      activeRecognition.stop();
    } catch {
      /* ignore */
    }
    activeRecognition = null;
  }
  if (activeRecorder && activeRecorder.state !== "inactive") {
    try {
      activeRecorder.stop();
    } catch {
      /* ignore */
    }
  }
  if (activeStream) {
    activeStream.getTracks().forEach((tr) => tr.stop());
    activeStream = null;
  }
}

/**
 * Start speech recognition with:
 * 1. Secure context + mic hardware permission pre-check
 * 2. Toggle-to-stop if already listening
 * 3. Clean error mapping (never wiped out by onend)
 * 4. Optional MediaRecorder + Gemini Audio fallback when cloud SpeechRecognition hits 'network'
 */
export async function startListening({
  lang = "en",
  allowAudioFallback = false,
  onResult,
  onError,
  onStateChange,
}) {
  // If already listening or recording, clicking mic again stops cleanly
  if (activeRecognition || (activeRecorder && activeRecorder.state === "recording")) {
    stopListening();
    return null;
  }

  if (!window.isSecureContext) {
    onError && onError({ code: "insecure", message: msgFor(lang, "insecure"), activateTextFallback: true });
    return null;
  }

  const hw = await probeMicrophoneHardware(lang);
  if (!hw.ok) {
    onError && onError({ code: hw.code, message: hw.message, activateTextFallback: true });
    return null;
  }

  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    if (allowAudioFallback && isMediaRecorderSupported()) {
      return startAudioRecordingFallback({ lang, onResult, onError, onStateChange });
    }
    onError && onError({ code: "unsupported", message: msgFor(lang, "unsupported"), activateTextFallback: true });
    return null;
  }

  const rec = new SpeechRec();
  rec.lang = VOICE_LOCALES[lang] || "en-IN";
  rec.interimResults = false;
  rec.continuous = false;
  rec.maxAlternatives = 1;

  let hadError = false;
  let gotResult = false;

  rec.onstart = () => {
    onStateChange && onStateChange(true, "listening");
  };

  rec.onerror = async (ev) => {
    hadError = true;
    const code = ev?.error || "unknown";
    activeRecognition = null;
    onStateChange && onStateChange(false, "error");

    if (code === "aborted") {
      return;
    }

    if (code === "network") {
      // Cloud SpeechRecognition failed (common in offline/firewall/embedded webviews).
      // If Gemini server audio transcription is enabled, seamlessly offer/run MediaRecorder fallback.
      if (allowAudioFallback && isMediaRecorderSupported()) {
        onError &&
          onError({
            code: "network_audio_fallback",
            message: "Browser speech server unreachable — switching to recorded voice note transcription...",
            activateTextFallback: false,
          });
        await startAudioRecordingFallback({ lang, onResult, onError, onStateChange });
        return;
      }
      onError &&
        onError({
          code: "network",
          message: msgFor(lang, "network"),
          activateTextFallback: true,
        });
      return;
    }

    if (code === "not-allowed" || code === "service-not-allowed") {
      onError && onError({ code, message: msgFor(lang, "not_allowed"), activateTextFallback: true });
    } else if (code === "audio-capture") {
      onError && onError({ code, message: msgFor(lang, "audio_capture"), activateTextFallback: true });
    } else if (code === "no-speech") {
      onError && onError({ code, message: msgFor(lang, "no_speech"), activateTextFallback: true });
    } else if (code === "language-not-supported") {
      onError && onError({ code, message: msgFor(lang, "lang_fallback"), activateTextFallback: true });
    } else {
      onError &&
        onError({
          code,
          message: `${msgFor(lang, "network")} (${code})`,
          activateTextFallback: true,
        });
    }
  };

  rec.onresult = (ev) => {
    gotResult = true;
    const transcript = ev.results?.[0]?.[0]?.transcript || "";
    if (transcript && onResult) {
      onResult(transcript, "Browser Speech-to-Text");
    }
  };

  rec.onend = () => {
    activeRecognition = null;
    if (!hadError) {
      onStateChange && onStateChange(false, gotResult ? "done" : "idle");
    }
  };

  try {
    activeRecognition = rec;
    rec.start();
    return rec;
  } catch (err) {
    activeRecognition = null;
    onStateChange && onStateChange(false, "error");
    onError &&
      onError({
        code: "start-failed",
        message: `${msgFor(lang, "network")} (${err.message || "start failed"})`,
        activateTextFallback: true,
      });
    return null;
  }
}

/** Record up to 6 seconds via MediaRecorder and transcribe using backend Gemini Audio if configured */
export async function startAudioRecordingFallback({ lang = "en", onResult, onError, onStateChange }) {
  if (!isMediaRecorderSupported()) {
    onError && onError({ code: "unsupported", message: msgFor(lang, "unsupported"), activateTextFallback: true });
    return null;
  }
  try {
    activeStream = await navigator.mediaDevices.getUserMedia({ audio: true });
    const mimeType = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
    const recorder = mimeType ? new MediaRecorder(activeStream, { mimeType }) : new MediaRecorder(activeStream);
    const chunks = [];

    recorder.ondataavailable = (e) => {
      if (e.data && e.data.size > 0) chunks.push(e.data);
    };

    recorder.onstop = async () => {
      if (activeStream) {
        activeStream.getTracks().forEach((tr) => tr.stop());
        activeStream = null;
      }
      activeRecorder = null;
      onStateChange && onStateChange(false, "processing");

      try {
        const blob = new Blob(chunks, { type: recorder.mimeType || "audio/webm" });
        const reader = new FileReader();
        reader.onloadend = async () => {
          try {
            const res = await apiFetch("/api/voice/transcribe", {
              method: "POST",
              body: JSON.stringify({
                audio_base64: reader.result,
                mime_type: blob.type || "audio/webm",
                language: lang,
              }),
            });
            if (res.ok && res.transcript) {
              onResult && onResult(res.transcript, res.engine || "Gemini Audio");
            } else {
              onError &&
                onError({
                  code: res.reason || "transcription_unavailable",
                  message: res.error || msgFor(lang, "network"),
                  activateTextFallback: true,
                });
            }
          } catch (err) {
            onError &&
              onError({
                code: "transcription_error",
                message: err.message || msgFor(lang, "network"),
                activateTextFallback: true,
              });
          }
        };
        reader.readAsDataURL(blob);
      } catch {
        onError && onError({ code: "record_error", message: msgFor(lang, "network"), activateTextFallback: true });
      }
    };

    activeRecorder = recorder;
    onStateChange && onStateChange(true, "recording");
    recorder.start();

    // Auto-stop after 6.5 seconds if user doesn't tap mic again
    setTimeout(() => {
      if (activeRecorder === recorder && recorder.state === "recording") {
        recorder.stop();
      }
    }, 6500);
    return recorder;
  } catch {
    onStateChange && onStateChange(false, "error");
    onError && onError({ code: "not-allowed", message: msgFor(lang, "not_allowed"), activateTextFallback: true });
    return null;
  }
}

export async function runVoiceDiagnostics() {
  const perm = await checkMicrophonePermission();
  const voices = refreshVoicesCache();
  return {
    secureContext: Boolean(window.isSecureContext),
    micPermission: perm.state,
    micSupported: Boolean(navigator.mediaDevices?.getUserMedia),
    sttSupported: isSpeechRecognitionSupported(),
    mediaRecorderSupported: isMediaRecorderSupported(),
    ttsSupported: isSpeechSynthesisSupported(),
    voicesLoadedCount: voices.length,
    ttsLanguages: {
      en: Boolean(findBestVoice("en")),
      hi: Boolean(findBestVoice("hi")),
      kn: Boolean(findBestVoice("kn")),
    },
  };
}
