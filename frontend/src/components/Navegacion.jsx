import SelectorIdioma from "./SelectorIdioma";
import logo from "../assets/logo_terravida.webp";

export default function Navegacion({ page, setPage, language, setLanguage, t }) {
  const items = [["analyze", t("nav.analyze")], ["how", t("nav.how")], ["methodology", t("nav.methodology")], ["geodata", t("nav.geodata")], ["fires", t("nav.fires")], ["agrotips", t("nav.agrotips") || "AgroTIPs"], ["about", t("nav.about")], ["help", t("nav.help")]];
  return <header className="topbar">
    <div className="brand"><img className="brand-logo" src={logo} alt="TerraVida" /><div><strong>{t("appName")}</strong><small>{t("tagline")}</small></div></div>
    <nav aria-label="Main navigation">{items.map(([key, label]) => <button key={key} className={page === key ? "active" : ""} onClick={() => setPage(key)}>{label}</button>)}</nav>
    <SelectorIdioma language={language} onChange={setLanguage} t={t} />
  </header>;
}
