import { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import { GeoJSON, ImageOverlay, MapContainer, Marker, Polygon, TileLayer, Tooltip, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { insertVertex, polygonFromLatLngs, rectangleFromPoints, removeVertex, ringFromGeometry, translateGeometry, validateGeoJSON } from "../utils/geometry";

function FitGeometry({ geometry, enabled }) {
  const map = useMap();
  const lastGeometry = useRef(null);
  useEffect(() => {
    if (!enabled || !geometry) return;
    const signature = JSON.stringify(geometry);
    if (signature === lastGeometry.current) return;
    const bounds = L.geoJSON(geometry).getBounds();
    if (bounds.isValid()) map.fitBounds(bounds, { padding: [24, 24] });
    lastGeometry.current = signature;
  }, [enabled, geometry, map]);
  return null;
}
const vertexIcon = (index, selected = false, midpoint = false) => L.divIcon({ className: midpoint ? "parcel-midpoint" : selected ? "parcel-vertex selected" : "parcel-vertex", html: midpoint ? "" : `<span>${index + 1}</span>`, iconSize: midpoint ? [12, 12] : [24, 24], iconAnchor: midpoint ? [6, 6] : [12, 12] });

function DrawingLayer({ geometry, drawMode, onGeometryChange, onModeChange, onGeometryConfirm, showReference, t, selectedVertex, onSelectedVertexChange, imageOverlay }) {
  const map = useMap();
  const [points, setPoints] = useState([]); const [active, setActive] = useState(false);
  const [editing, setEditing] = useState(false); const [editMode, setEditMode] = useState("edit");
  const [draft, setDraft] = useState(geometry); const [original, setOriginal] = useState(null);
  const [selected, setSelected] = useState(null); const [history, setHistory] = useState([]);
  const [moveAnchor, setMoveAnchor] = useState(null); const [moveBase, setMoveBase] = useState(null); const [saving, setSaving] = useState(false);
  useEffect(() => { if (!editing) setDraft(geometry); }, [geometry, editing]);
  useEffect(() => { const handleClick = (event) => { if (!drawMode || !active) return; const next = [...points, [event.latlng.lat, event.latlng.lng]]; if (drawMode === "rectangle" && next.length === 2) { onGeometryChange(rectangleFromPoints(next[0], next[1])); setPoints([]); setActive(false); onModeChange(null); } else setPoints(next); }; map.on("click", handleClick); return () => map.off("click", handleClick); }, [active, drawMode, map, onGeometryChange, onModeChange, points]);
  useEffect(() => { if (!moveAnchor || !moveBase) return undefined; const move = (event) => { const next = translateGeometry(moveBase, event.latlng.lat - moveAnchor.lat, event.latlng.lng - moveAnchor.lng); setDraft(next); onGeometryChange(next); }; const finish = () => { setMoveAnchor(null); setMoveBase(null); map.dragging.enable(); }; map.on("mousemove", move); map.on("mouseup", finish); return () => { map.off("mousemove", move); map.off("mouseup", finish); map.dragging.enable(); }; }, [map, moveAnchor, moveBase, onGeometryChange]);
  const start = (mode) => { onModeChange(mode); setPoints([]); setActive(true); };
  const finish = () => { if (points.length >= 3) onGeometryChange(polygonFromLatLngs(points)); setPoints([]); setActive(false); onModeChange(null); };
  const clear = () => { setPoints([]); setActive(false); onGeometryChange(null); onModeChange(null); setEditing(false); };
  const startEdit = () => { if (!geometry) return; setOriginal(JSON.parse(JSON.stringify(geometry))); setDraft(JSON.parse(JSON.stringify(geometry))); setHistory([]); setSelected(null); setEditing(true); setEditMode("edit"); };
  const apply = (next) => { if (!next || !validateGeoJSON(next)) return; setHistory((items) => [...items.slice(-19), draft]); setDraft(next); onGeometryChange(next); };
  const updateVertex = (index, event) => { const next = [...ringFromGeometry(draft)]; next[index] = [event.target.getLatLng().lat, event.target.getLatLng().lng]; apply(polygonFromLatLngs(next)); setSelected(index); };
  const addAt = (index, event) => { apply(insertVertex(draft, index, [event.latlng.lng, event.latlng.lat])); setSelected(index); };
  const removeSelected = () => { if (selected === null) return; const next = removeVertex(draft, selected); if (next) { apply(next); setSelected(null); } };
  const undo = () => { const previous = history.at(-1); if (!previous) return; setHistory((items) => items.slice(0, -1)); setDraft(previous); onGeometryChange(previous); };
  const cancel = () => { if (original) onGeometryChange(original); setDraft(original); setOriginal(null); setHistory([]); setSelected(null); setEditing(false); };
  const confirm = async () => { if (!draft || !validateGeoJSON(draft) || saving) return; setSaving(true); try { if (onGeometryConfirm) await onGeometryConfirm(draft); setOriginal(null); setHistory([]); setSelected(null); setEditing(false); } catch (error) { window.dispatchEvent(new CustomEvent("terravid-parcel-error", { detail: error?.message })); } finally { setSaving(false); } };
  const existing = ringFromGeometry(draft || geometry);
  const midpoints = useMemo(() => existing.map(([lat, lon], index) => { const next = existing[(index + 1) % existing.length]; return { index: index + 1, lat: (lat + next[0]) / 2, lon: (lon + next[1]) / 2 }; }), [existing]);
  const startMove = (event) => { if (editing && editMode === "move") { setMoveAnchor(event.latlng); setMoveBase(draft); map.dragging.disable(); } };
  return <>
    <FitGeometry geometry={geometry} enabled={!editing && !active && !drawMode} />
    {showReference && <><TileLayer attribution="Tiles © Esri — Reference" url="https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}" opacity={0.95} zIndex={400} interactive={false} /><TileLayer attribution="Tiles © Esri — Reference" url="https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}" opacity={0.9} zIndex={401} interactive={false} /></>}
    {!editing && geometry && <GeoJSON data={geometry} pathOptions={{ color: "#1e8e78", weight: 3, fillOpacity: 0.16 }} />}
    {imageOverlay?.url && imageOverlay?.bounds && <ImageOverlay url={imageOverlay.url} bounds={imageOverlay.bounds} opacity={0.78} interactive={false} zIndex={450} />}
    {points.length > 0 && <Polygon positions={points} pathOptions={{ color: "#F5C542", dashArray: "5 5", fillOpacity: 0.08 }} />}
    {!active && existing.map(([lat, lon], index) => <Marker key={`vertex-${index}-${lat}-${lon}`} position={[lat, lon]} icon={vertexIcon(index, selectedVertex === index || selected === index)} draggable={editing && editMode === "edit"} eventHandlers={{ click: () => { setSelected(index); onSelectedVertexChange?.(index); if (editing && editMode === "delete" && existing.length > 3) { const next = removeVertex(draft, index); if (next) { apply(next); setSelected(null); onSelectedVertexChange?.(null); } } }, dragend: (event) => updateVertex(index, event) }}><Tooltip direction="top" offset={[0, -10]}>{`V${index + 1}: ${lon.toFixed(6)}, ${lat.toFixed(6)}`}</Tooltip></Marker>)}
    {editing && editMode === "insert" && midpoints.map((point) => <Marker key={`mid-${point.index}`} position={[point.lat, point.lon]} icon={vertexIcon(point.index, false, true)} eventHandlers={{ click: (event) => addAt(point.index, event) }} />)}
    <div className="map-tools" role="group" aria-label={t("drawingTools")}>
      <button type="button" onClick={(event) => { event.stopPropagation(); start("rectangle"); }} className={drawMode === "rectangle" ? "selected" : ""}>{t("rectangle")}</button><button type="button" onClick={(event) => { event.stopPropagation(); start("polygon"); }} className={drawMode === "polygon" ? "selected" : ""}>{t("polygon")}</button>{drawMode === "polygon" && active && <button type="button" onClick={(event) => { event.stopPropagation(); finish(); }} disabled={points.length < 3}>{t("finish")}</button>}
      {geometry && !editing && <button type="button" onClick={(event) => { event.stopPropagation(); startEdit(); }}>{t("parcelEditor.edit")}</button>}
      {editing && <><button type="button" className={editMode === "edit" ? "selected" : ""} onClick={() => setEditMode("edit")}>{t("parcelEditor.vertices")}</button><button type="button" className={editMode === "insert" ? "selected" : ""} onClick={() => setEditMode("insert")}>{t("parcelEditor.insert")}</button><button type="button" className={editMode === "delete" ? "selected" : ""} onClick={() => setEditMode("delete")}>{t("parcelEditor.delete")}</button><button type="button" className={editMode === "move" ? "selected" : ""} onClick={() => setEditMode("move")}>{t("parcelEditor.move")}</button><button type="button" onClick={undo} disabled={!history.length}>{t("parcelEditor.undo")}</button><button type="button" onClick={removeSelected} disabled={selected === null || existing.length <= 3}>{t("parcelEditor.removeSelected")}</button><button type="button" onClick={cancel}>{t("parcelEditor.cancel")}</button><button type="button" onClick={confirm} disabled={saving}>{saving ? t("parcelEditor.saving") : t("parcelEditor.confirm")}</button></>}
      <button type="button" onClick={(event) => { event.stopPropagation(); clear(); }}>{t("clearDrawing")}</button><button type="button" onClick={(event) => { event.stopPropagation(); map.setView([4.98, -75.65], 13); }}>{t("centerMap")}</button>
    </div>
    {editing && draft && <Polygon positions={existing} pathOptions={{ color: "#1e8e78", weight: 3, fillOpacity: 0.12 }} eventHandlers={{ mousedown: startMove }} />}
    {active && <div className="draw-instruction">{t("drawHint")}</div>}
  </>;
}

export default function MapaLeaflet({ geometry, t, drawMode, onGeometryChange, onModeChange, onGeometryConfirm, selectedVertex, onSelectedVertexChange, imageOverlay }) {
  const [showReference, setShowReference] = useState(true);
  return <div className="map-wrap"><MapContainer center={[4.98, -75.65]} zoom={13} scrollWheelZoom className="map"><TileLayer attribution="Tiles © Esri" url="https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}" /><DrawingLayer geometry={geometry} drawMode={drawMode} onGeometryChange={onGeometryChange} onModeChange={onModeChange} onGeometryConfirm={onGeometryConfirm} showReference={showReference} t={t} selectedVertex={selectedVertex} onSelectedVertexChange={onSelectedVertexChange} imageOverlay={imageOverlay} /></MapContainer><button type="button" className="reference-toggle" onClick={() => setShowReference((visible) => !visible)}>{showReference ? "▣" : "□"} {t("mapReferences")}</button>{!geometry && <div className="map-note">{t("mapDemo")}</div>}</div>;
}
