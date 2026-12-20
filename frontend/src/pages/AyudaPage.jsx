import { educationContent } from "../data/education";

export default function AyudaPage({ language }) {
  const content = educationContent[language === "en" ? "en" : "es"].help;
  const territory = educationContent.territorialSupport[language === "en" ? "en" : "es"];
  return <main className="info-page education-page"><div className="page-heading"><span className="eyebrow">TerraVida · {language === "en" ? "practical guide" : "guía práctica"}</span><h1>{content.title}</h1><p>{content.intro}</p></div><div className="help-sections">{content.groups.map((group) => <section className="help-topic" key={group.title}><h2>{group.title}</h2><div className="help-topic-grid">{group.items.map(([title, text]) => <details className="help-item" key={title}><summary>{title}</summary><p>{text}</p></details>)}</div></section>)}</div><section className="territory-help info-card"><h2>{territory.title}</h2><p>{territory.intro}</p><p>{territory.how}</p><p>{territory.decision}</p></section><section className="glossary-section"><h2>{content.glossaryTitle}</h2><dl>{content.glossary.map(([term, definition]) => <div key={term}><dt>{term}</dt><dd>{definition}</dd></div>)}</dl></section></main>;
}
