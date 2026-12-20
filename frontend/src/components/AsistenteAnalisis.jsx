import { useState } from "react";
import { askAnalysis } from "../services/api";

const copy = {
  es: {
    title: "Asistente TerraVida", intro: "Pregúntale a TerraVida sobre lo que observamos en tu parcela. Te explicaremos los datos disponibles y qué conviene verificar en campo.",
    suggestions: ["¿Qué observó TerraVida en mi parcela?", "¿Qué significan estos resultados?", "¿Qué debería revisar en campo?", "¿Qué información falta para entender mejor mi parcela?", "¿Qué cambios se observan entre las fechas analizadas?", "¿Qué datos provienen del satélite y cuáles son interpretaciones?", "¿Qué cambio espectral se observa entre las fechas del incendio?"],
    placeholder: "Escribe una pregunta sobre este análisis", ask: "Preguntar", loading: "Consultando y validando la respuesta…", evidence: "Ver datos utilizados", hide: "Ocultar datos utilizados", field: "Qué observar en campo", limits: "Limitaciones", cannot: "Qué no puede concluir", unavailable: "No hay respuesta disponible.", audience: "Tipo de explicación", audienceOptions: { productor: "Para mí como productor", estudiante: "Para aprender", profesional: "Lectura técnica" }, origin: { gemini: "IA Gemini", mistral: "IA Mistral", plantilla: "Alternativa determinista" }
  },
  en: {
    title: "TerraVida Assistant", intro: "Ask TerraVida about what we observed in your plot. We will explain the available data and what to verify in the field.",
    suggestions: ["What did TerraVida observe in my plot?", "What do these results mean?", "What should I check in the field?", "What information is missing to better understand my plot?", "What changes are observed between the analyzed dates?", "Which data comes from the satellite and which is interpretation?", "What spectral change is observed between the fire-related dates?"],
    placeholder: "Write a question about this analysis", ask: "Ask", loading: "Querying and validating the answer…", evidence: "View data used", hide: "Hide data used", field: "What to observe in the field", limits: "Limitations", cannot: "What it cannot conclude", unavailable: "No answer available.", audience: "Explanation level", audienceOptions: { productor: "For me as a producer", estudiante: "For learning", profesional: "Technical reading" }, origin: { gemini: "Gemini AI", mistral: "Mistral AI", plantilla: "Deterministic alternative" }
  }
};

export default function AsistenteAnalisis({ analysis, language }) {
  const text = copy[language === "en" ? "en" : "es"];
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [showFacts, setShowFacts] = useState(false);
  const [audience, setAudience] = useState("productor");
  if (!analysis?.analysis_id) return null;
  const capabilities = answer?.capacidades || { observacion: true, comparacion_temporal: false, incendios: false, territorio: false };
  const suggestions = [text.suggestions[0], text.suggestions[1], text.suggestions[2], text.suggestions[3]];
  if (capabilities.comparacion_temporal) suggestions.push(text.suggestions[4]);
  if (capabilities.incendios) suggestions.push(text.suggestions[6]);
  const submit = async (event, suggested = null) => {
    event?.preventDefault();
    const value = (suggested ?? question).trim();
    if (!value) return;
    setQuestion(value); setBusy(true); setError(""); setAnswer(null); setShowFacts(false);
    try { setAnswer(await askAnalysis(analysis.analysis_id, { pregunta: value, idioma: language === "en" ? "en" : "es-CO", audiencia: audience, ...(analysis.fire_analysis_id ? { fire_analysis_id: analysis.fire_analysis_id } : {}) })); }
    catch (requestError) { setError(requestError?.detail || requestError?.message || text.unavailable); }
    finally { setBusy(false); }
  };
  const output = answer?.respuesta?.respuesta;
  const origin = text.origin[answer?.origen] || (answer?.origen || "");
  return <section className="assistant-card" aria-labelledby="assistant-title">
    <div className="assistant-heading"><span className="eyebrow">TerraVida · IA explicable</span><h2 id="assistant-title">{text.title}</h2><p>{text.intro}</p></div>
    <div className="assistant-suggestions">{suggestions.map((item) => <button type="button" className="assistant-chip" key={item} onClick={(event) => submit(event, item)} disabled={busy}>{item}</button>)}</div>
    <label className="assistant-audience">{text.audience}<select value={audience} onChange={(event) => setAudience(event.target.value)} disabled={busy} aria-label={text.audience}>{Object.entries(text.audienceOptions).map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
    <form className="assistant-form" onSubmit={submit}><input aria-label={text.placeholder} value={question} maxLength={500} onChange={(event) => setQuestion(event.target.value)} placeholder={text.placeholder} /><button type="submit" disabled={busy || !question.trim()}>{busy ? text.loading : text.ask}</button></form>
    {busy && <p className="assistant-status" role="status">{text.loading}</p>}
    {error && <p className="alert error-alert" role="alert">{error}</p>}
    {answer && <div className="assistant-answer"><div className="assistant-origin">{origin}</div>{answer.provider_error && <p className="assistant-provider-note" role="status">{language === "en" ? "The external provider did not pass validation; this answer is clearly marked as a deterministic alternative." : "El proveedor externo no superó la validación; esta respuesta está identificada como una alternativa determinista."}</p>}<p>{output || text.unavailable}</p>{answer.respuesta?.que_observar_en_campo?.length > 0 && <><h3>{text.field}</h3><ul>{answer.respuesta.que_observar_en_campo.map((item) => <li key={item}>{item}</li>)}</ul></>}{answer.respuesta?.limitaciones?.length > 0 && <><h3>{text.limits}</h3><ul>{answer.respuesta.limitaciones.map((item) => <li key={item}>{item}</li>)}</ul></>}{answer.respuesta?.que_no_puede_concluir?.length > 0 && <><h3>{text.cannot}</h3><ul>{answer.respuesta.que_no_puede_concluir.map((item) => <li key={item}>{item}</li>)}</ul></>}{<button type="button" className="evidence-toggle" onClick={() => setShowFacts((value) => !value)}>{showFacts ? text.hide : text.evidence}</button>}{showFacts && <pre className="assistant-facts">{JSON.stringify(answer.datos_utilizados, null, 2)}</pre>}</div>}
  </section>;
}
