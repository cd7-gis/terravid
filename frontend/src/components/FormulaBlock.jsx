export default function FormulaBlock({ formula, label }) {
  const value = String(formula || "").trim() || "Fórmula no disponible";
  return <div className="formula-block" aria-label={`${label || "Formula"}: ${value}`}><code>{value}</code><span className="sr-only">Texto alternativo de la fórmula: {value}</span></div>;
}
