import { useEffect, useState } from "react";

const defaults = { theme: "light", contrast: false, textScale: 1 };
const readPrefs = () => { try { return { ...defaults, ...JSON.parse(localStorage.getItem("terravid-accessibility") || "{}")} } catch { return defaults; } };

export default function AccessibilityBar({ language }) {
  const [prefs, setPrefs] = useState(readPrefs);
  const en = language === "en";
  const copy = en ? { label: "Accessibility", light: "Light background", dark: "Dark background", smaller: "Smaller text", larger: "Larger text", normal: "Normal text", contrast: "High contrast" } : { label: "Accesibilidad", light: "Fondo claro", dark: "Fondo oscuro", smaller: "Reducir texto", larger: "Aumentar texto", normal: "Tamaño normal", contrast: "Alto contraste" };
  useEffect(() => {
    try { localStorage.setItem("terravid-accessibility", JSON.stringify(prefs)); } catch { /* preferences are optional */ }
    const root = document.documentElement;
    root.dataset.theme = prefs.theme;
    root.dataset.contrast = prefs.contrast ? "high" : "normal";
    root.dataset.textScale = String(prefs.textScale);
  }, [prefs]);
  const update = (change) => setPrefs((current) => ({ ...current, ...change }));
  return <div className="accessibility-bar" aria-label={copy.label} role="group">
    <span className="accessibility-label">Aa</span>
    <button type="button" aria-label={copy.light} title={copy.light} className={prefs.theme === "light" ? "active" : ""} onClick={() => update({ theme: "light" })}>L</button>
    <button type="button" aria-label={copy.dark} title={copy.dark} className={prefs.theme === "dark" ? "active" : ""} onClick={() => update({ theme: "dark" })}>D</button>
    <button type="button" aria-label={copy.smaller} title={copy.smaller} disabled={prefs.textScale <= 0.875} onClick={() => update({ textScale: Math.max(0.875, prefs.textScale - 0.125) })}>A−</button>
    <button type="button" aria-label={copy.larger} title={copy.larger} disabled={prefs.textScale >= 1.25} onClick={() => update({ textScale: Math.min(1.25, prefs.textScale + 0.125) })}>A+</button>
    <button type="button" aria-label={copy.normal} title={copy.normal} onClick={() => update({ textScale: 1 })}>A</button>
    <button type="button" aria-label={copy.contrast} title={copy.contrast} className={prefs.contrast ? "active" : ""} onClick={() => update({ contrast: !prefs.contrast })}>HC</button>
  </div>;
}
