export default function SelectorIdioma({ language, onChange, t }) {
  return <div className="language-switcher" aria-label={language === "en" ? "Language selector" : "Selector de idioma"}>
    <button className={language === "es-CO" ? "active" : ""} onClick={() => onChange("es-CO")}>Español</button>
    <span aria-hidden="true">|</span>
    <button className={language === "en" ? "active" : ""} onClick={() => onChange("en")}>English</button>
  </div>;
}
