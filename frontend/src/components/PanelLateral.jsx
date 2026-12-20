import { useState } from "react";
import BotonVoz from "./BotonVoz";
import SemaforoPrioridad from "./SemaforoPrioridad";
import AgroTipsContext from "./AgroTipsContext";
import TechnicalInterpretation from "./TechnicalInterpretation";
import ProfessionalOrientation from "./ProfessionalOrientation";
import ExportPanel from "./ExportPanel";
import AsistenteAnalisis from "./AsistenteAnalisis";

const shown = (v, t) => v === null || v === undefined ? t("unavailable") : typeof v === "number" ? v.toFixed(3) : v;
const sourceWith = (analysis, term) => (analysis?.fuentes || []).find((source) => [source?.fuente, source?.coleccion, source?.sensor].some((value) => String(value || "").toLowerCase().includes(term)));
const qualityLabel = (value, language, t) => ({ suficiente: language === "en" ? "Sufficient" : "Suficiente", insuficiente: language === "en" ? "Insufficient" : "Insuficiente" }[value] || shown(value, t));
const originLabel = (origin, language) => ({ gemini: language === "en" ? "AI-generated explanation" : "Explicación generada mediante IA", mistral: language === "en" ? "AI-generated explanation" : "Explicación generada mediante IA", plantilla: language === "en" ? "Deterministic alternative" : "Alternativa determinista" }[origin] || null);

function TerritorialEvidence({ context, language }) {
  const layers = Array.isArray(context?.layers) ? context.layers : [];
  const integrated = layers.filter((layer) => layer?.status === "integrada");
  const en = language === "en";
  const text = en ? { title: "Territorial context", location: "Plot location", country: "Country", department: "Department", municipality: "Municipality", ambiguous: "The plot intersects more than one municipality", unavailableLocation: "Administrative location is not available for this analysis", available: "Available for this plot", pending: "No territorial layer was processed for this analysis", elevation: "Mean elevation", median: "Elevation median", slope: "Mean slope", slopeP90: "Slope P90", relief: "Relief range", aspect: "Main orientation", coverage: "Valid coverage", resolution: "Resolution", source: "Source", limitations: "Limitations", missing: "No verified value available" } : { title: "Contexto del territorio", location: "Ubicación de la parcela", country: "País", department: "Departamento", municipality: "Municipio", ambiguous: "La parcela intersecta más de un municipio", unavailableLocation: "No fue posible determinar la ubicación administrativa de este análisis", available: "Disponible para esta parcela", pending: "No se procesó una capa territorial en este análisis", elevation: "Elevación media", median: "Mediana de elevación", slope: "Pendiente media", slopeP90: "Pendiente P90", relief: "Rango del relieve", aspect: "Orientación principal", coverage: "Cobertura válida", resolution: "Resolución", source: "Fuente", limitations: "Limitaciones", missing: "No hay un valor verificado disponible" };
  const value = (raw, unit = "") => raw == null ? text.missing : `${raw}${unit}`;
  const admin = context?.administrative;
  return <section className="territorial-evidence" aria-labelledby="territorial-evidence-title"><h3 id="territorial-evidence-title">{text.title}</h3><div className="territorial-location"><strong>{text.location}</strong>{admin?.administrative_status === "identificada" ? <div className="metric-grid"><div className="metric"><span>{text.municipality}</span><strong>{admin.municipality}</strong></div><div className="metric"><span>{text.department}</span><strong>{admin.department}</strong></div><div className="metric"><span>{text.country}</span><strong>{admin.country}</strong></div></div> : admin?.administrative_status === "ambigua" ? <p className="hint">{text.ambiguous}: {admin.intersected_municipalities?.join(", ") || text.missing}.</p> : <p className="hint">{text.unavailableLocation}</p>}{admin?.source_name && <p className="territorial-source"><strong>{text.source}:</strong> {admin.source_name} · {admin.source_version}</p>}</div>{integrated.length === 0 && <p className="hint">{text.pending}</p>}{integrated.map((layer) => { const v = layer.indicators || {}; return <article className="territorial-layer" key={layer.id}><div className="territorial-layer-heading"><strong>{layer.name}</strong><span>{text.available}</span></div><div className="metric-grid"><div className="metric"><span>{text.elevation}</span><strong>{value(v.elevation_mean_m, " m")}</strong></div><div className="metric"><span>{text.median}</span><strong>{value(v.elevation_median_m, " m")}</strong></div><div className="metric"><span>{text.slope}</span><strong>{value(v.slope_mean_deg, "°")}</strong></div><div className="metric"><span>{text.slopeP90}</span><strong>{value(v.slope_p90_deg, "°")}</strong></div><div className="metric"><span>{text.relief}</span><strong>{value(v.relief_range_m, " m")}</strong></div><div className="metric"><span>{text.aspect}</span><strong>{value(v.aspect_mean_deg, "°")}</strong></div><div className="metric"><span>{text.coverage}</span><strong>{value(layer.valid_coverage_percent, "%")}</strong></div><div className="metric"><span>{text.resolution}</span><strong>{value(layer.resolution_m, " m")}</strong></div></div><p className="territorial-source"><strong>{text.source}:</strong> {layer.source || text.missing}</p>{layer.producer_context?.length > 0 && <ul>{layer.producer_context.map((item) => <li key={item}>{item}</li>)}</ul>}{layer.limitations?.length > 0 && <div><strong>{text.limitations}</strong><ul>{layer.limitations.map((item) => <li key={item}>{item}</li>)}</ul></div>}</article>; })}</section>;
}

export default function PanelLateral({ analysis, explanation, error, language, t, onNavigate }) {
  const [open, setOpen] = useState(false);
  if (!analysis && !error) return <aside className="side-panel empty-panel"><p>{t("noResults")}</p></aside>;
  const priority = explanation?.prioridad;
  const exp = explanation?.explicacion;
  const speech = exp ? `${t(`priorityText.${priority}`)}. ${exp.accion_recomendada} ${exp.factores_explicados?.join(" ") || ""}` : "";
  const indicatorKeys = [["ndvi", "ndvi_medio"], ["gndvi", "gndvi_medio"], ["ndre", "ndre_medio"], ["evi", "evi_medio"], ["vci", "vci_medio"]];
  const stac = sourceWith(analysis, "sentinel");
  const power = sourceWith(analysis, "power");
  const sourceName = stac?.fuente || (language === "en" ? "Satellite source unavailable" : "Fuente satelital no disponible");
  const sensorName = stac?.coleccion === "sentinel-2-l2a" ? "Sentinel-2 L2A" : (stac?.sensor || stac?.coleccion || (language === "en" ? "Not available" : "No disponible"));
  const mainLimitation = analysis.limitaciones?.[0] || (language === "en" ? "No limitation reported." : "No se reportó una limitación.");
  return <aside className="side-panel">
    {error && <div className="alert error-alert" role="alert">{error}</div>}
    {analysis && <>
      <section className="results-summary" aria-label={t("statusGeneral")}><section className="status-ribbon">
        <div className="ribbon-status"><span className="eyebrow">{t("statusGeneral")}</span><strong>{t("status.success")}</strong></div>
        <div className="ribbon-priority">{explanation ? <SemaforoPrioridad priority={priority} t={t} /> : <span className="ribbon-muted">{t("unavailable")}</span>}</div>
        <div className="ribbon-meta"><span>{t("lastObservation")}</span><strong>{analysis.fecha_ultima_observacion || t("noDate")}</strong></div>
        <div className="ribbon-meta"><span>{t("quality")}</span><strong>{qualityLabel(analysis.calidad_datos, language, t)}</strong></div>
        <div className="ribbon-recommendation"><span className="eyebrow">{t("recommendation")}</span><strong>{exp?.accion_recomendada || t("unavailable")}</strong></div>
      </section>
      <div className="analysis-result-meta"><div><span>{language === "en" ? "Plot" : "Parcela"}</span><strong>{analysis.parcela_id}</strong></div><div><span>{language === "en" ? "Satellite source" : "Fuente satelital"}</span><strong>{sourceName}</strong></div><div><span>{language === "en" ? "Sensor" : "Sensor"}</span><strong>{sensorName}</strong></div><div><span>{language === "en" ? "Main limitation" : "Limitación principal"}</span><strong>{mainLimitation}</strong></div></div>
      {explanation?.estado_evaluacion && <div className="evaluation-note" role="status"><strong>{language === "en" ? "Evaluation status" : "Estado de evaluación"}:</strong> {({ informacion_insuficiente: language === "en" ? "Insufficient information" : "Información insuficiente", observacion_parcial: language === "en" ? "Partial observation" : "Observación parcial", observacion_con_referencia: language === "en" ? "Observation with available reference" : "Observación con referencia disponible" }[explanation.estado_evaluacion] || explanation.estado_evaluacion)}. {explanation.nota_evaluacion || (language === "en" ? "Agronomic condition is not evaluated automatically." : "La condición agronómica no se evalúa automáticamente.")}</div>}
      {exp ? <section className="recommendation-details">{originLabel(exp.origen, language) && <small className="explanation-origin">{originLabel(exp.origen, language)}</small>}{exp.factores_explicados?.length > 0 && <ul>{exp.factores_explicados.map((factor) => <li key={factor}>{factor}</li>)}</ul>}<BotonVoz text={speech} language={language} t={t} /></section> : <div className="alert">{t("errors.explanation")}</div>}
      <AgroTipsContext analysis={analysis} language={language} onOpen={onNavigate} />
      <AsistenteAnalisis analysis={analysis} language={language} />
      <ExportPanel analysisId={analysis.analysis_id} language={language} t={t} />
      </section>
      <div className="result-detail-grid"><div className="result-primary">
        <TechnicalInterpretation analysis={analysis} language={language} t={t} onNavigate={onNavigate} />
        <ProfessionalOrientation analysis={analysis} language={language} t={t} />
      </div><div className="result-secondary">
      <p className="scientific-note">{t("scientificNote")}</p>
      <button className="evidence-toggle" onClick={() => setOpen(!open)} aria-expanded={open}>{open ? t("hideEvidence") : t("evidence")}</button>
      {open && <section className="evidence">
        <h3>{t("evidenceSatelital")}</h3>
        <div className="indicator-grid">{indicatorKeys.map(([label, key]) => <details className="indicator-card" key={key}><summary><span>{t(label)}</span><strong>{shown(analysis[key], t)}</strong></summary><p>{t(`indicatorHelp.${label}`)}</p></details>)}</div>
        {analysis.vci_medio == null && analysis.anomalia_ndvi_porcentaje == null && <p className="hint">{t("noSeries")}</p>}
        <div className="quality-section"><h3>{t("observationData")}</h3><div className="metric-grid"><div className="metric"><span>{t("validPixels")}</span><strong>{shown(analysis.porcentaje_pixeles_validos, t)}%</strong></div><div className="metric"><span>{t("quality")}</span><strong>{qualityLabel(analysis.calidad_datos, language, t)}</strong></div><div className="metric"><span>{language === "en" ? "Candidate scenes" : "Escenas candidatas"}</span><strong>{shown(stac?.escenas_candidatas, t)}</strong></div><div className="metric"><span>{language === "en" ? "Valid observations" : "Observaciones válidas"}</span><strong>{shown(stac?.observaciones_validas, t)}</strong></div></div></div>
        {power && <div className="quality-section"><h3>{t("rain30")}</h3><p>{shown(power.precipitacion_30_dias ?? analysis.precipitacion_30_dias, t)} mm</p><p className="hint">{power.dias_disponibles != null ? `${language === "en" ? "Available days" : "Días disponibles"}: ${power.dias_disponibles}` : ""}{power.dias_faltantes != null ? ` · ${language === "en" ? "Missing days" : "Días faltantes"}: ${power.dias_faltantes}` : ""}</p></div>}
        {analysis.limitaciones?.length > 0 && <div className="quality-section"><h3>{t("limitations")}</h3><ul>{analysis.limitaciones.map((item) => <li key={item}>{item}</li>)}</ul></div>}
        <TerritorialEvidence context={analysis.territorial_context} language={language} />
      </section>}
      </div></div>
    </>}
  </aside>;
}
