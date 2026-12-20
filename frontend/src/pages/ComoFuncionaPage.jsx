import { educationContent } from "../data/education";

export default function ComoFuncionaPage({ language }) {
  const content = educationContent[language === "en" ? "en" : "es"].how;
  return <main className="info-page education-page"><div className="page-heading"><span className="eyebrow">TerraVida · {language === "en" ? "workflow" : "recorrido"}</span><h1>{content.title}</h1><p>{content.intro}</p></div><div className="education-timeline">{content.stages.map(([number, title, text]) => <article className="education-stage" key={number}><span className="step-number">{number}</span><div><h2>{title}</h2><p>{text}</p></div></article>)}</div><div className="support-note"><p>{content.note}</p></div></main>;
}
