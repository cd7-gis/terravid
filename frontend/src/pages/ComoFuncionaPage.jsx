import { educationContent } from "../data/education";

export default function ComoFuncionaPage({ language }) {
  const content = educationContent[language === "en" ? "en" : "es"].how;
  const territory = educationContent.territorialSupport[language === "en" ? "en" : "es"];
  return <main className="info-page education-page"><div className="page-heading"><span className="eyebrow">TerraVida · {language === "en" ? "workflow" : "recorrido"}</span><h1>{content.title}</h1><p>{content.intro}</p></div><div className="education-timeline">{content.stages.map(([number, title, text]) => <article className="education-stage" key={number}><span className="step-number">{number}</span><div><h2>{title}</h2><p>{text}</p></div></article>)}</div><section className="territory-help info-card"><h2>{territory.title}</h2><p>{territory.intro}</p><p>{territory.how}</p><p>{territory.decision}</p></section><div className="support-note"><p>{content.note}</p></div></main>;
}
