import { methodologyContent, references } from "../data/methodology";
import FormulaBlock from "../components/FormulaBlock";
import { fireMethodology } from "../data/fireMethodology";

export default function MetodologiaPage({ language }) {
  const content = methodologyContent[language === "en" ? "en" : "es"];
  const fire = fireMethodology[language === "en" ? "en" : "es"];
  const clickHint = language === "en" ? "Click an index heading to expand its formula, inputs, interpretation and limitations." : "Haz clic en el encabezado de cada índice para desplegar su fórmula, datos de entrada, interpretación y limitaciones.";
  return <main className="info-page methodology-page">
    <div className="page-heading"><span className="eyebrow">{content.eyebrow}</span><h1>{content.title}</h1><p>{content.intro}</p><p className="methodology-interaction-hint">{clickHint}</p></div>
    <section className="methodology-intro"><h2>{content.basicsTitle}</h2><ul>{content.basics.map((item) => <li key={item}>{item}</li>)}</ul></section>
    <h2 className="methodology-section-title">{content.implemented}</h2>
    <div className="methodology-grid">{content.items.map((item) => <details className="methodology-card" key={item.name}><summary><strong>{item.name}</strong><span>{item.full}</span></summary><div><FormulaBlock formula={item.formula} label={item.name} /><h3>{content.variable}</h3><p>{item.variables}</p><h3>{content.bands}</h3><p>{item.bands}</p><h3>{content.rangesTitle}</h3><p>{content.ranges[item.name]}</p><h3>{content.interpretation}</h3><p>{item.interpretation}</p><h3>{content.limitations}</h3><p>{item.limitations}</p></div></details>)}</div>
    <p className="methodology-note">{content.notImplemented}</p>
    <section className="fire-methodology"><h2>{fire.title}</h2><p>{fire.intro}</p><div className="methodology-grid">{fire.items.map(([name, formula, explanation, limitation]) => <article className="methodology-card fire-method-card" key={name}><header><strong>{name}</strong></header><FormulaBlock formula={formula} label={name} /><h3>{language === "en" ? "What it describes" : "Qué describe"}</h3><p>{explanation}</p><h3>{content.limitations}</h3><p>{limitation}</p></article>)}</div><p className="methodology-note">{fire.scope}</p></section>
    <section className="methodology-references"><h2>{content.references}</h2><ul>{references.map((reference) => <li key={reference.url}><a href={reference.url} target="_blank" rel="noreferrer">{reference.label}</a></li>)}</ul></section>
  </main>;
}
