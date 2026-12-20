import { useState } from "react";
import { approximateAreaHa, approximatePerimeterM, downloadGeoJSON, validateGeoJSON } from "../utils/geometry";
import { downloadParcelGeoJSON } from "../services/api";
import GuiaParcela from "./GuiaParcela";

function demoPolygon(lat, lon) { const d = 0.00045; return { type: "Polygon", coordinates: [[[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]] }; }

export default function FormularioParcela({ onSubmit, onSaveParcel, loading, t, geometry, onGeometryChange, onDrawModeChange, language, onParcelIdChange, parcelId, parcelVersion }) {
  const [mode, setMode] = useState("coordinates");
  const [form, setForm] = useState({ parcela_id: "naranjal_demo_02", lat: "4.98", lon: "-75.65", geojson: "" });
  const [error, setError] = useState("");
  const update = (key, value) => setForm((current) => ({ ...current, [key]: value }));
  const selectMode = (next) => { setMode(next); setError(""); if (next !== "draw") onDrawModeChange(null); else onDrawModeChange("polygon"); };
  const loadGeoJSON = () => { try { const parsed = JSON.parse(form.geojson); if (!validateGeoJSON(parsed)) throw new Error(); onGeometryChange(parsed); setError(""); } catch { setError(t("errors.geojson")); } };
  const submit = (event) => {
    event.preventDefault(); setError("");
    if (!form.parcela_id.trim()) return setError(t("errors.required"));
    let selected = geometry;
    if (mode === "coordinates") {
      const lat = Number(form.lat); const lon = Number(form.lon);
      if (!Number.isFinite(lat) || !Number.isFinite(lon)) return setError(t("errors.number"));
      if (lat < -90 || lat > 90) return setError(t("errors.latitude")); if (lon < -180 || lon > 180) return setError(t("errors.longitude"));
      selected = demoPolygon(lat, lon); onGeometryChange(selected);
    } else if (!selected || !validateGeoJSON(selected)) return setError(mode === "draw" ? t("errors.draw") : t("errors.geojson"));
    onSubmit({ parcela_id: form.parcela_id.trim(), geometria: selected, cultivo: "cafe" }, selected, mode === "coordinates");
  };
  const downloadPersisted = async () => { try { const { blob, filename } = await downloadParcelGeoJSON(parcelId, parcelVersion?.version_id); const url = URL.createObjectURL(blob); const anchor = document.createElement("a"); anchor.href = url; anchor.download = filename; anchor.click(); URL.revokeObjectURL(url); } catch { setError(t("errors.geojson")); } };
  const saveParcel = async () => { try { await onSaveParcel?.(geometry); setError(""); } catch (saveError) { setError(saveError?.message || t("errors.geojson")); } };
  return <form className="plot-form" onSubmit={submit}>
    <h2>{t("formTitle")}</h2><GuiaParcela language={language} />
    <label>{t("parcelId")}<input value={form.parcela_id} onChange={(e) => { update("parcela_id", e.target.value); onParcelIdChange?.(e.target.value); }} placeholder={t("parcelIdPlaceholder")} /></label>
    <div className="tabs" role="tablist"><button type="button" className={mode === "coordinates" ? "selected" : ""} onClick={() => selectMode("coordinates")}>{t("coordinates")}</button><button type="button" className={mode === "geojson" ? "selected" : ""} onClick={() => selectMode("geojson")}>{t("geojson")}</button><button type="button" className={mode === "draw" ? "selected" : ""} onClick={() => selectMode("draw")}>{t("draw")}</button></div>
    {mode === "coordinates" && <><div className="two-fields"><label>{t("latitude")}<input inputMode="decimal" value={form.lat} onChange={(e) => update("lat", e.target.value)} /></label><label>{t("longitude")}<input inputMode="decimal" value={form.lon} onChange={(e) => update("lon", e.target.value)} /></label></div><p className="hint">{t("demoGeometry")}</p></>}
    {mode === "geojson" && <><label><span className="sr-only">{t("geojson")}</span><textarea rows="6" value={form.geojson} onChange={(e) => update("geojson", e.target.value)} placeholder={t("geojsonPlaceholder")} /></label><div className="inline-actions"><button type="button" className="secondary-button" onClick={loadGeoJSON}>{t("importGeoJSON")}</button>{geometry && <button type="button" className="secondary-button" onClick={parcelVersion ? downloadPersisted : () => downloadGeoJSON(geometry)}>{t("exportGeoJSON")}</button>}</div></>}
    {mode === "draw" && <p className="hint">{t("drawHintForm")}</p>}
    {geometry && <><div className="area-badge">⌗ {t("estimatedArea")}: {approximateAreaHa(geometry)?.toFixed(3) ?? t("unavailable")} ha · {t("perimeter")}: {approximatePerimeterM(geometry)?.toFixed(1) ?? t("unavailable")} m</div><div className="inline-actions"><button type="button" className="secondary-button" onClick={saveParcel} disabled={!onSaveParcel}>{t("parcelEditor.saveParcel")}</button>{parcelVersion && <button type="button" className="secondary-button" onClick={downloadPersisted}>{t("parcelEditor.downloadParcel")}</button>}</div></>}
    {error && <div className="form-error" role="alert">{error}</div>}
    <button className="primary-button" type="submit" disabled={loading}>{loading ? t("analyzing") : t("analyze")}</button>
    <p className="hint">{t("inputHint")}</p>
  </form>;
}
