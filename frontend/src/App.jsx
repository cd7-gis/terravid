import { useEffect, useMemo, useState } from "react";
import Navegacion from "./components/Navegacion";
import AnalizarPage from "./pages/AnalizarPage";
import ComoFuncionaPage from "./pages/ComoFuncionaPage";
import AcercaDePage from "./pages/AcercaDePage";
import AyudaPage from "./pages/AyudaPage";
import AgroTipsPage from "./pages/AgroTipsPage";
import MetodologiaPage from "./pages/MetodologiaPage";
import GeoDataPage from "./pages/GeoDataPage";
import IncendiosPage from "./pages/IncendiosPage";
import AccessibilityBar from "./components/AccessibilityBar";
import { analyzePlot, explainAnalysis, createParcel, getParcel } from "./services/api";
import { ApiError } from "./services/api";
import { translations } from "./i18n/translations";

const readLanguage = () => { try { return localStorage.getItem("terravid-language") || "es-CO"; } catch { return "es-CO"; } };
export default function App() {
  const [language, setLanguageState] = useState(readLanguage);
  const [page, setPage] = useState("analyze");
  const [loading, setLoading] = useState(false);
  const [geometry, setGeometry] = useState(null);
  const [drawMode, setDrawMode] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [analysisId, setAnalysisId] = useState(null);
  const [parcelId, setParcelId] = useState("naranjal_demo_02");
  const [parcelVersion, setParcelVersion] = useState(null);
  const [explanation, setExplanation] = useState(null);
  const [error, setError] = useState("");
  useEffect(() => { const handler = (event) => setError(event.detail || t("errors.analysis")); window.addEventListener("terravid-parcel-error", handler); return () => window.removeEventListener("terravid-parcel-error", handler); }, [language]);
  useEffect(() => { getParcel(parcelId).then((saved) => { const version = saved.current_version; if (version?.geometry_json) { setGeometry(JSON.parse(version.geometry_json)); setParcelVersion(version); } }).catch(() => { /* La parcela puede no existir todavía. */ }); }, []);
  const t = (path) => path.split(".").reduce((object, key) => object?.[key], translations[language]);
  const setLanguage = (next) => { setLanguageState(next); try { localStorage.setItem("terravid-language", next); } catch { /* storage is optional */ } };
  const readableError = (requestError, fallback) => {
    if (!(requestError instanceof ApiError)) return fallback;
    if (requestError.kind === "validation") return `${t("errors.validation")} ${requestError.detail || ""}`.trim();
    if (requestError.status === 410) return t("errors.expired");
    if (requestError.kind === "server") return t("errors.server");
    if (requestError.kind === "network_or_cors") return t("errors.network");
    return `${fallback} ${requestError.detail || ""}`.trim();
  };
  const onAnalyze = async (payload, nextGeometry, isDemo) => {
    setLoading(true); setError(""); setGeometry(nextGeometry); setAnalysis(null); setAnalysisId(null); setExplanation(null);
    try {
      const savedParcel = await createParcel({ parcel_id: payload.parcela_id, name: payload.parcela_id, geometry: nextGeometry });
      setParcelVersion(savedParcel.current_version);
      const result = await analyzePlot({ ...payload, parcel_version_id: savedParcel.current_version.version_id });
      if (!result?.analysis_id) throw new ApiError("El backend no devolvió un identificador de análisis.", { kind: "server", status: 500 });
      setAnalysis(result);
      const currentAnalysisId = result.analysis_id;
      setAnalysisId(currentAnalysisId);
      try { setExplanation(await explainAnalysis({ analysis_id: currentAnalysisId, idioma: language })); }
      catch (explanationError) { setError(readableError(explanationError, t("errors.explanation"))); }
    } catch (requestError) {
      setError(readableError(requestError, t("errors.analysis")));
    } finally { setLoading(false); }
  };
  const onGeometryConfirm = async (nextGeometry) => {
    if (!parcelId.trim()) throw new Error(t("errors.required"));
    const savedParcel = await createParcel({ parcel_id: parcelId.trim(), name: parcelId.trim(), geometry: nextGeometry });
    setGeometry(nextGeometry); setParcelVersion(savedParcel.current_version);
    return savedParcel.current_version;
  };
  const onSaveParcel = async (nextGeometry) => {
    if (!parcelId.trim()) throw new Error(t("errors.required"));
    const savedParcel = await createParcel({ parcel_id: parcelId.trim(), name: parcelId.trim(), geometry: nextGeometry });
    setParcelVersion(savedParcel.current_version); setGeometry(nextGeometry);
    return savedParcel.current_version;
  };
  const pageProps = useMemo(() => ({ t }), [language]);
  return <div className="app-shell"><Navegacion page={page} setPage={setPage} language={language} setLanguage={setLanguage} t={t} /><AccessibilityBar language={language} />{page === "analyze" && <AnalizarPage {...pageProps} onNavigate={setPage} onAnalyze={onAnalyze} onSaveParcel={onSaveParcel} loading={loading} geometry={geometry} onGeometryChange={setGeometry} onGeometryConfirm={onGeometryConfirm} drawMode={drawMode} onDrawModeChange={setDrawMode} analysis={analysis} explanation={explanation} error={error} language={language} onParcelIdChange={setParcelId} parcelId={parcelId} parcelVersion={parcelVersion} />}{page === "how" && <ComoFuncionaPage {...pageProps} />}{page === "methodology" && <MetodologiaPage language={language} />}{page === "geodata" && <GeoDataPage language={language} />}{page === "fires" && <IncendiosPage language={language} geometry={geometry} parcelId={parcelId} parcelVersion={parcelVersion} />}{page === "about" && <AcercaDePage {...pageProps} />}{page === "help" && <AyudaPage {...pageProps} />}{page === "agrotips" && <AgroTipsPage {...pageProps} language={language} />}<footer>TerraVida · {t("supportNote")}</footer></div>;
}
