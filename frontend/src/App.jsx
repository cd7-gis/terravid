import { useMemo, useState } from "react";
import Navegacion from "./components/Navegacion";
import AnalizarPage from "./pages/AnalizarPage";
import ComoFuncionaPage from "./pages/ComoFuncionaPage";
import AcercaDePage from "./pages/AcercaDePage";
import AyudaPage from "./pages/AyudaPage";
import AgroTipsPage from "./pages/AgroTipsPage";
import AccessibilityBar from "./components/AccessibilityBar";
import { analyzePlot, explainAnalysis } from "./services/api";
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
  const [explanation, setExplanation] = useState(null);
  const [error, setError] = useState("");
  const t = (path) => path.split(".").reduce((object, key) => object?.[key], translations[language]);
  const setLanguage = (next) => { setLanguageState(next); try { localStorage.setItem("terravid-language", next); } catch { /* storage is optional */ } };
  const readableError = (requestError, fallback) => {
    if (!(requestError instanceof ApiError)) return fallback;
    if (requestError.kind === "validation") return `${t("errors.validation")} ${requestError.detail || ""}`.trim();
    if (requestError.kind === "server") return t("errors.server");
    if (requestError.kind === "network_or_cors") return t("errors.network");
    return `${fallback} ${requestError.detail || ""}`.trim();
  };
  const onAnalyze = async (payload, nextGeometry, isDemo) => {
    setLoading(true); setError(""); setGeometry(nextGeometry); setAnalysis(null); setExplanation(null);
    try {
      const result = await analyzePlot(payload);
      setAnalysis(result);
      try { setExplanation(await explainAnalysis({ parcela_id: payload.parcela_id, resultado_analisis: result, idioma: language })); }
      catch (explanationError) { setError(readableError(explanationError, t("errors.explanation"))); }
    } catch (requestError) {
      setError(readableError(requestError, t("errors.analysis")));
    } finally { setLoading(false); }
  };
  const pageProps = useMemo(() => ({ t }), [language]);
  return <div className="app-shell"><Navegacion page={page} setPage={setPage} language={language} setLanguage={setLanguage} t={t} /><AccessibilityBar language={language} />{page === "analyze" && <AnalizarPage {...pageProps} onNavigate={setPage} onAnalyze={onAnalyze} loading={loading} geometry={geometry} onGeometryChange={setGeometry} drawMode={drawMode} onDrawModeChange={setDrawMode} analysis={analysis} explanation={explanation} error={error} language={language} />}{page === "how" && <ComoFuncionaPage {...pageProps} />}{page === "about" && <AcercaDePage {...pageProps} />}{page === "help" && <AyudaPage {...pageProps} />}{page === "agrotips" && <AgroTipsPage {...pageProps} language={language} />}<footer>TerraVida · {t("supportNote")}</footer></div>;
}
