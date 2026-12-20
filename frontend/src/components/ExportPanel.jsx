import { useEffect, useState } from "react";
import { createExport, downloadExport, getExportOptions } from "../services/api";
import { exportTranslations } from "../i18n/exportTranslations";

export default function ExportPanel({ analysisId, language, t }) {
  const copy = exportTranslations[language === "en" ? "en" : "es"];
  const [options, setOptions] = useState([]);
  const [indicator, setIndicator] = useState("NDVI");
  const [availableIndicators, setAvailableIndicators] = useState(["NDVI", "GNDVI", "NDRE", "EVI"]);
  const [busy, setBusy] = useState(null);
  const [message, setMessage] = useState("");
  useEffect(() => {
    let active = true;
    if (!analysisId) return undefined;
    getExportOptions(analysisId).then((data) => { if (active) { const indicators = data.available_indicators || ["NDVI", "GNDVI", "NDRE", "EVI"]; setOptions(data.available_formats || []); setAvailableIndicators(indicators); setIndicator((current) => indicators.includes(current) ? current : (indicators.includes("RGB") ? "RGB" : indicators[0])); } }).catch(() => { if (active) setMessage(copy.unavailable); });
    return () => { active = false; };
  }, [analysisId, language]);
  const label = (format) => ({ png: copy.png, geotiff: copy.geotiff, pdf: copy.pdf, csv: copy.csv }[format] || format);
  const start = async (format) => {
    if (busy) return;
    setBusy(format); setMessage("");
    try {
      const record = await createExport({ analysis_id: analysisId, format, indicator });
      if (record.status !== "completed") throw new Error(record.error_message || copy.failed);
      const { blob, filename } = await downloadExport(record.export_id);
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a"); anchor.href = url; anchor.download = filename; anchor.click(); URL.revokeObjectURL(url);
      setMessage(copy.completed);
    } catch (error) { setMessage(error?.message || copy.failed); }
    finally { setBusy(null); }
  };
  if (!analysisId) return null;
  const rasterOptions = options.some((option) => option.format === "png" || option.format === "geotiff");
  const hasRgb = availableIndicators.includes("RGB");
  return <section className="export-panel" aria-labelledby="export-title"><h2 id="export-title">{copy.title}</h2><p>{copy.intro}</p>{rasterOptions && <label className="export-indicator">{copy.selectIndicator}<select value={indicator} onChange={(event) => setIndicator(event.target.value)} disabled={Boolean(busy)}>{availableIndicators.map((item) => <option key={item} value={item}>{item === "RGB" ? copy.rgb : item}</option>)}</select></label>}{rasterOptions && !hasRgb && <p className="export-message" role="status">{copy.rgbUnavailable}</p>}<div className="export-options">{options.map((option) => <button type="button" className="export-option" key={option.format} disabled={Boolean(busy)} onClick={() => start(option.format)}><strong>{busy === option.format ? copy.generating : label(option.format)}</strong><span>{copy.descriptions[option.format]}</span></button>)}</div>{message && <p className="export-message" role="status">{message}</p>}</section>;
}
