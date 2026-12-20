import { educationContent } from "../data/education";

export default function AcercaDePage({ language }) {
  const content = educationContent[language === "en" ? "en" : "es"].about;
  return <main className="info-page education-page"><div className="page-heading"><span className="eyebrow">TerraVida</span><h1>{content.title}</h1><p>{content.intro}</p></div><div className="about-sections">{content.sections.map(([title, text]) => <section className="info-card about-section" key={title}><h2>{title}</h2><p>{text}</p></section>)}</div></main>;
}
