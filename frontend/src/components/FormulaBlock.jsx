export default function FormulaBlock({ formula, label }) {
  const value = String(formula || "").trim() || "Fórmula no disponible";
  return <div className="formula-block" role="img" aria-label={`${label || "Formula"}: ${value}`}><code>{value}</code><span className="formula-fallback">{value}</span></div>;
}
