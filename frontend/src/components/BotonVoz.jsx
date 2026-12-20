import { useEffect, useState } from "react";
export default function BotonVoz({ text, language, t }) {
  const [speaking, setSpeaking] = useState(false);
  const supported = typeof window !== "undefined" && "speechSynthesis" in window;
  useEffect(() => () => supported && window.speechSynthesis.cancel(), [supported]);
  if (!supported) return <p className="hint">{t("voiceUnsupported")}</p>;
  const toggle = () => { if (speaking) { window.speechSynthesis.cancel(); setSpeaking(false); return; } const utterance = new SpeechSynthesisUtterance(text); utterance.lang = language === "en" ? "en-US" : "es-CO"; utterance.rate = 1; utterance.onend = () => setSpeaking(false); window.speechSynthesis.speak(utterance); setSpeaking(true); };
  return <button className="secondary-button" onClick={toggle}>{speaking ? `⏹ ${t("stop")}` : `🔊 ${t("listen")}`}</button>;
}
