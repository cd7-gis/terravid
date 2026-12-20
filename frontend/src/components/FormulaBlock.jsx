const parts = (formula) => {
  const value = String(formula || "").trim();
  const match = value.match(/^(.*?) = (.*)$/);
  if (!match) return { name: "", body: value };
  return { name: match[1], body: match[2] };
};

export default function FormulaBlock({ formula, label }) {
  const value = String(formula || "").trim() || "Fórmula no disponible";
  const { name, body } = parts(value);
  const fraction = body.match(/^(.*?)\s*\/\s*\((.*?)\)$/);
  return <div className="formula-block" role="img" aria-label={`${label || "Formula"}: ${value}`}><span className="formula-rendered">{name && <span className="formula-name">{name} = </span>}{fraction ? <span className="formula-fraction"><span>{fraction[1]}</span><span>{fraction[2]}</span></span> : <span>{body}</span>}</span><span className="sr-only">{value}</span></div>;
}
