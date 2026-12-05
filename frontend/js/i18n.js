/** Multilingual UI labels & voice locale definitions (English, Hindi, Kannada) */

export const VOICE_LOCALES = {
  en: "en-IN",
  hi: "hi-IN",
  kn: "kn-IN",
};

export const TRANSLATIONS = {
  en: {
    hero_title: "Grow Smarter, Cut Costs & Earn Fair Mandi Prices",
    hero_subtitle:
      "A complete AI farming ecosystem—from soil salinity & leaf disease checks to weather alerts, fertilizer planning, voice assistance, and an interactive Mandi Bargaining Simulator.",
    nav_dashboard: "Dashboard",
    nav_chatbot: "AI Chatbot & Voice",
    nav_disease: "Disease Detection",
    nav_soil: "Soil & Salinity",
    nav_fertilizer: "Fertilizer & Manure",
    nav_bargaining: "Bargaining Simulator",
    nav_mandi: "Mandi Intelligence",
    nav_weather: "Smart Weather",
    nav_planner: "Crop Planner",
    nav_profit: "Profit Calculator",
    nav_water: "Water Management",
    nav_expert: "KVK Expert Help",
    nav_profile: "Profile & History",
    voice_btn: "Speak",
    chat_placeholder: "Ask any farming question or tap mic to speak...",
    send_btn: "Send",
  },
  hi: {
    hero_title: "समझदारी से खेती करें, लागत घटाएं और सही मंडी भाव पाएं",
    hero_subtitle:
      "भारतीय किसानों के लिए संपूर्ण एआई कृषि प्लेटफ़ॉर्म—मिट्टी व खारापन जांच, फसल रोग पहचान, मौसम चेतावनी, खाद सलाह, वॉइस सहायक और मोलभाव सिम्युलेटर।",
    nav_dashboard: "डैशबोर्ड",
    nav_chatbot: "एआई चैट और आवाज़",
    nav_disease: "रोग पहचान (फोटो)",
    nav_soil: "मिट्टी व लवणता",
    nav_fertilizer: "खाद व जैविक उर्वरक",
    nav_bargaining: "मोलभाव सिम्युलेटर",
    nav_mandi: "मंडी भाव",
    nav_weather: "स्मार्ट मौसम",
    nav_planner: "फसल योजना",
    nav_profit: "लाभ कैलकुलेटर",
    nav_water: "जल प्रबंधन",
    nav_expert: "KVK विशेषज्ञ मदद",
    nav_profile: "प्रोफ़ाइल व इतिहास",
    voice_btn: "बोलें",
    chat_placeholder: "अपना खेती सवाल लिखें या माइक दबाकर बोलें...",
    send_btn: "भेजें",
  },
  kn: {
    hero_title: "ಬುದ್ಧಿವಂತ ಕೃಷಿ ಮಾಡಿ, ಖರ್ಚು ಕಡಿಮೆ ಮಾಡಿ ಮತ್ತು ನ್ಯಾಯಯುತ ಬೆಲೆ ಪಡೆಯಿರಿ",
    hero_subtitle:
      "ಭಾರತೀಯ ರೈತರಿಗಾಗಿ ಸಂಪೂರ್ಣ AI ಕೃಷಿ ವೇದಿಕೆ—ಮಣ್ಣಿನ ಉಪ್ಪಿನಾಂಶ ಪರೀಕ್ಷೆ, ಬೆಳೆ ರೋಗ ಪತ್ತೆ, ಹವಾಮಾನ ಎಚ್ಚರಿಕೆ, ಗೊಬ್ಬರ ಮಾರ್ಗದರ್ಶಿ, ಧ್ವನಿ ಸಹಾಯಕ ಮತ್ತು ಚೌಕಾಶಿ ತರಬೇತಿ.",
    nav_dashboard: "ಡ್ಯಾಶ್‌ಬೋರ್ಡ್",
    nav_chatbot: "AI ಚಾಟ್ ಮತ್ತು ಧ್ವನಿ",
    nav_disease: "ಬೆಳೆ ರೋಗ ಪತ್ತೆ",
    nav_soil: "ಮಣ್ಣು ಮತ್ತು ಉಪ್ಪಿನಾಂಶ",
    nav_fertilizer: "ಗೊಬ್ಬರ ಸಹಾಯಕ",
    nav_bargaining: "ಚೌಕಾಶಿ ತರಬೇತಿ",
    nav_mandi: "ಮಂಡಿ ದರಗಳು",
    nav_weather: "ಸ್ಮಾರ್ಟ್ ಹವಾಮಾನ",
    nav_planner: "ಬೆಳೆ ಯೋಜನೆ",
    nav_profit: "ಲಾಭ ಲೆಕ್ಕಾಚಾರ",
    nav_water: "ನೀರಿನ ನಿರ್ವಹಣೆ",
    nav_expert: "KVK ತಜ್ಞರ ಸಹಾಯ",
    nav_profile: "ಪ್ರೊಫೈಲ್ ಮತ್ತು ಇತಿಹಾಸ",
    voice_btn: "ಮಾತನಾಡಿ",
    chat_placeholder: "ನಿಮ್ಮ ಕೃಷಿ ಪ್ರಶ್ನೆಯನ್ನು ಟೈಪ್ ಮಾಡಿ ಅಥವಾ ಮೈಕ್ ಒತ್ತಿ ಮಾತನಾಡಿ...",
    send_btn: "ಕಳುಹಿಸಿ",
  },
};

export function t(lang, key) {
  return (TRANSLATIONS[lang] && TRANSLATIONS[lang][key]) || TRANSLATIONS.en[key] || key;
}
