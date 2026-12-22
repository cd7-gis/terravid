import { useEffect, useState } from "react";
import { approximateAreaHa, approximatePerimeterM, downloadGeoJSON, polygonFromLatLngs, removeVertex, ringFromGeometry, validateGeoJSON } from "../utils/geometry";
import { downloadParcelGeoJSON } from "../services/api";
import GuiaParcela from "./GuiaParcela";

function demoPolygon(lat, lon) { const d = 0.00045; return { type: "Polygon", coordinates: [[[lon - d, lat - d], [lon + d, lat - d], [lon + d, lat + d], [lon - d, lat + d], [lon - d, lat - d]]] }; }

export default function FormularioParcela({ onSubmit, onSaveParcel, loading, t, geometry, onGeometryChange, onDrawModeChange, language, onParcelIdChange, parcelId, parcelVersion, selectedVertex, onSelectedVertexChange, parcels = [], onParcelSelect }) {
  const [mode, setMode] = useState("coordinates");
  const [form, setForm] = useState({ parcela_id: "naranjal_demo_02", lat: "4.98", lon: "-75.65", geojson: "" });
  const [error, setError] = useState("");
  useEffect(() => { if (parcelId && parcelId !== form.parcela_id) setForm((current) => ({ ...current, parcela_id: parcelId })); }, [parcelId]);
  useEffect(() => {
    // A saved parcel changes the map geometry and version asynchronously.
    // Keep the coordinate form aligned so submitting in coordinate mode does
    // not recreate the previous parcel around the old default point.
    if (!parcelVersion?.version_id || !geometry?.coordinates?.[0]?.length) return;
    const ring = geometry.coordinates[0].slice(0, -1);
    if (!ring.length) return;
    const lat = ring.reduce((sum, [, value]) => sum + Number(value), 0) / ring.length;
    const lon = ring.reduce((sum, [value]) => sum + Number(value), 0) / ring.length;
    if (!Number.isFinite(lat) || !Number.isFinite(lon)) return;
    setForm((current) => ({ ...current, lat: lat.toFixed(6), lon: lon.toFixed(6) }));
  }, [geometry, parcelVersion?.version_id]);
  const update = (key, value) => setForm((current) => ({ ...current, [key]: value }));
  const selectMode = (next) => { setMode(next); setError(""); if (next !== "draw") onDrawModeChange(null); else onDrawModeChange("polygon"); };
  const loadGeoJSON = () => { try { const parsed = JSON.parse(form.geojson); if (!validateGeoJSON(parsed)) throw new Error(); onGeometryChange(parsed); setError(""); } catch { setError(t("errors.geojson")); } };
  const updateVertexCoordinate = (index, axis, value) => {
    const numeric = Number(value);
    if (!Number.isFinite(numeric) || (axis === "lon" && (numeric < -180 || numeric > 180)) || (axis === "lat" && (numeric < -90 || numeric > 90))) { setError(axis === "lon" ? t("errors.longitude") : t("errors.latitude")); return; }
    const points = ringFromGeometry(geometry);
    if (!points[index]) return;
    const next = points.map(([lat, lon], pointIndex) => pointIndex === index ? [axis === "lat" ? numeric : lat, axis === "lon" ? numeric : lon] : [lat, lon]);
    const updated = polygonFromLatLngs(next);
    if (!updated || !validateGeoJSON(updated)) { setError(t("errors.geojson")); return; }
    onGeometryChange(updated); setError(""); onSelectedVertexChange?.(index);
  };
  const removeTableVertex = (index) => {
    const updated = removeVertex(geometry, index);
    if (!updated) { setError(t("errors.vertices")); return; }
    onGeometryChange(updated); onSelectedVertexChange?.(null); setError("");
  };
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
    <h2>{t("formTitle")}</h2>{parcels.length > 0 && <label className="parcel-selector">{t("parcelSelector")}<select value={parcelId} onChange={(event) => onParcelSelect?.(event.target.value)}><option value="">{t("newParcel")}</option>{parcels.map((parcel) => <option key={parcel.parcel_id} value={parcel.parcel_id}>{parcel.name || parcel.parcel_id}</option>)}</select></label>}<GuiaParcela language={language} />
    <label>{t("parcelId")}<input value={form.parcela_id} onChange={(e) => { update("parcela_id", e.target.value); onParcelIdChange?.(e.target.value); }} placeholder={t("parcelIdPlaceholder")} /></label>
    <div className="tabs" role="tablist"><button type="button" className={mode === "coordinates" ? "selected" : ""} onClick={() => selectMode("coordinates")}>{t("coordinates")}</button><button type="button" className={mode === "geojson" ? "selected" : ""} onClick={() => selectMode("geojson")}>{t("geojson")}</button><button type="button" className={mode === "draw" ? "selected" : ""} onClick={() => selectMode("draw")}>{t("draw")}</button></div>
    {mode === "coordinates" && <><div className="two-fields"><label>{t("latitude")}<input inputMode="decimal" value={form.lat} onChange={(e) => update("lat", e.target.value)} /></label><label>{t("longitude")}<input inputMode="decimal" value={form.lon} onChange={(e) => update("lon", e.target.value)} /></label></div><p className="hint">{t("demoGeometry")}</p></>}
    {mode === "geojson" && <><label><span className="sr-only">{t("geojson")}</span><textarea rows="6" value={form.geojson} onChange={(e) => update("geojson", e.target.value)} placeholder={t("geojsonPlaceholder")} /></label><div className="inline-actions"><button type="button" className="secondary-button" onClick={loadGeoJSON}>{t("importGeoJSON")}</button>{geometry && <button type="button" className="secondary-button" onClick={parcelVersion ? downloadPersisted : () => downloadGeoJSON(geometry)}>{t("exportGeoJSON")}</button>}</div></>}
    {mode === "draw" && <p className="hint">{t("drawHintForm")}</p>}
    {geometry && <><div className="area-badge">⌗ {t("estimatedArea")}: {approximateAreaHa(geometry)?.toFixed(3) ?? t("unavailable")} ha · {t("perimeter")}: {approximatePerimeterM(geometry)?.toFixed(1) ?? t("unavailable")} m</div><section className="vertex-table-section" aria-labelledby="vertex-table-title"><h3 id="vertex-table-title">{t("parcelEditor.vertexTable")}</h3><div className="vertex-table" role="table"><div className="vertex-row vertex-header" role="row"><span>{t("parcelEditor.vertex")}</span><span>{t("longitude")}</span><span>{t("latitude")}</span><span className="sr-only">{t("parcelEditor.actions")}</span></div>{ringFromGeometry(geometry).map(([lat, lon], index) => <div className={selectedVertex === index ? "vertex-row selected" : "vertex-row"} role="row" key={`table-vertex-${index}`} onClick={() => onSelectedVertexChange?.(index)}><strong>V{index + 1}</strong><input aria-label={`${t("longitude")} V${index + 1}`} inputMode="decimal" value={lon.toFixed(6)} onChange={(event) => updateVertexCoordinate(index, "lon", event.target.value)} /><input aria-label={`${t("latitude")} V${index + 1}`} inputMode="decimal" value={lat.toFixed(6)} onChange={(event) => updateVertexCoordinate(index, "lat", event.target.value)} /><button type="button" className="table-action" onClick={(event) => { event.stopPropagation(); removeTableVertex(index); }} disabled={ringFromGeometry(geometry).length <= 3}>{t("parcelEditor.delete")}</button></div>)}</div></section><div className="inline-actions"><button type="button" className="secondary-button" onClick={saveParcel} disabled={!onSaveParcel}>{t("parcelEditor.saveParcel")}</button>{parcelVersion && <button type="button" className="secondary-button" onClick={downloadPersisted}>{t("parcelEditor.downloadParcel")}</button>}</div></>}
    {error && <div className="form-error" role="alert">{error}</div>}
    <button className="primary-button" type="submit" disabled={loading}>{loading ? t("analyzing") : t("analyze")}</button>
    <p className="hint">{t("inputHint")}</p>
  </form>;
}
