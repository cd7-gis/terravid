import { useEffect, useState } from "react";
import SelectorIdioma from "./SelectorIdioma";
import AccessibilityBar from "./AccessibilityBar";
import logo from "../assets/logo_terravida.webp";

const icons = {
  analyze: ["M4 5h16v14H4z", "M7 15l3-3 2 2 4-5"],
  how: ["M5 4h14v16H5z", "M8 8h8", "M8 12h8", "M8 16h5"],
  methodology: ["M5 4h14v16H5z", "M8 8h8", "M8 12h8", "M8 16h5"],
  geodata: ["M4 6h16v12H4z", "M7 14l3-4 3 3 2-2 3 3"],
  fires: ["M12 3c2 3 5 4 5 8a5 5 0 1 1-10 0c0-2 1-4 3-6 0 2 1 3 2 4 1-2 1-4 0-6z"],
  agrotips: ["M12 20V9", "M12 11C8 11 6 9 6 6c3 0 6 1 6 5", "M12 14c4 0 6-2 6-5-3 0-6 1-6 5"],
  about: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "M12 10v6", "M12 7h.01"],
  help: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "M9.5 9a2.5 2.5 0 1 1 4.2 1.8c-1.1.8-1.7 1.2-1.7 2.7", "M12 17h.01"]
};

function NavIcon({ name }) {
  return <svg className="nav-icon" viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">{icons[name].map((path, index) => <path key={index} d={path} />)}</svg>;
}

export default function Navegacion({ page, setPage, language, setLanguage, t }) {
  const [open, setOpen] = useState(false);
  const items = [["analyze", t("nav.analyze")], ["how", t("nav.how")], ["methodology", t("nav.methodology")], ["geodata", t("nav.geodata")], ["fires", t("nav.fires")], ["agrotips", t("nav.agrotips") || "AgroTIPs"], ["about", t("nav.about")], ["help", t("nav.help")]];
  useEffect(() => { const close = (event) => { if (event.key === "Escape") setOpen(false); }; window.addEventListener("keydown", close); return () => window.removeEventListener("keydown", close); }, []);
  const menuLabel = language === "en" ? "Open navigation" : "Abrir navegación";
  const closeLabel = language === "en" ? "Close navigation" : "Cerrar navegación";
  return <>
    <header className="topbar">
      <button type="button" className="brand brand-home" aria-label={language === "en" ? "Go to TerraVida home" : "Ir al inicio de TerraVida"} onClick={() => setPage("analyze")}><img className="brand-logo" src={logo} alt="" /><div><strong>{t("appName")}</strong><small>{t("tagline")}</small></div></button>
      <nav className="topbar-icon-nav" aria-label={language === "en" ? "Quick navigation" : "Navegación rápida"}>{items.map(([key, label]) => <button key={key} type="button" className={page === key ? "active" : ""} aria-label={label} title={label} onClick={() => setPage(key)}><NavIcon name={key} />{page === key && <span className="sr-only">{language === "en" ? "Current page" : "Página actual"}</span>}</button>)}</nav>
      <div className="topbar-tools" aria-label={language === "en" ? "Language and accessibility controls" : "Controles de idioma y accesibilidad"}><SelectorIdioma language={language} onChange={setLanguage} t={t} /><AccessibilityBar language={language} /></div>
      <button type="button" className="menu-trigger" aria-label={open ? closeLabel : menuLabel} title={open ? closeLabel : menuLabel} aria-expanded={open} aria-controls="terravida-side-nav" onClick={() => setOpen((value) => !value)}><span className="menu-trigger-icon">{open ? "×" : "☰"}</span><span className="sr-only">{language === "en" ? "Menu" : "Menú"}</span></button>
    </header>
    <div className={`nav-scrim ${open ? "visible" : ""}`} aria-hidden="true" onClick={() => setOpen(false)} />
    <aside id="terravida-side-nav" className={`side-nav ${open ? "open" : ""}`} aria-label={language === "en" ? "Main navigation" : "Navegación principal"}>
      <div className="side-nav-head"><div><span className="eyebrow">TerraVida</span><strong>{language === "en" ? "Explore the platform" : "Explora la plataforma"}</strong></div><button type="button" className="side-nav-close" aria-label={closeLabel} onClick={() => setOpen(false)}>×</button></div>
      <nav className="side-nav-links">{items.map(([key, label]) => <button key={key} className={page === key ? "active" : ""} onClick={() => { setPage(key); setOpen(false); }}><NavIcon name={key} /><span>{label}</span>{page === key && <span className="nav-current" aria-hidden="true" />}</button>)}</nav>
      <div className="side-nav-footer"><span className="side-nav-hint">{language === "en" ? "Language and accessibility controls are also available in the top bar." : "Los controles de idioma y accesibilidad también están en la barra superior."}</span></div>
    </aside>
  </>;
}
