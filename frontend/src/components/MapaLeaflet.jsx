import { useEffect, useState } from "react";
import L from "leaflet";
import { GeoJSON, MapContainer, Marker, Polygon, TileLayer, useMap } from "react-leaflet";
import "leaflet/dist/leaflet.css";
import { polygonFromLatLngs, rectangleFromPoints, ringFromGeometry } from "../utils/geometry";

function FitGeometry({ geometry }) {
  const map = useMap();
  useEffect(() => { if (geometry) map.fitBounds(L.geoJSON(geometry).getBounds(), { padding: [24, 24] }); }, [geometry, map]);
  return null;
}

function DrawingLayer({ geometry, drawMode, onGeometryChange, onModeChange, showReference, t }) {
  const map = useMap();
  const [points, setPoints] = useState([]);
  const [active, setActive] = useState(false);
  useEffect(() => {
    const handleClick = (event) => {
      if (!drawMode || !active) return;
      const next = [...points, [event.latlng.lat, event.latlng.lng]];
      if (drawMode === "rectangle" && next.length === 2) { onGeometryChange(rectangleFromPoints(next[0], next[1])); setPoints([]); setActive(false); }
      else setPoints(next);
    };
    map.on("click", handleClick);
    return () => map.off("click", handleClick);
  }, [active, drawMode, map, onGeometryChange, points]);
  const start = (mode) => { onModeChange(mode); setPoints([]); setActive(true); };
  const finish = () => { if (points.length >= 3) onGeometryChange(polygonFromLatLngs(points)); setPoints([]); setActive(false); };
  const clear = () => { setPoints([]); setActive(false); onGeometryChange(null); onModeChange(null); };
  const existing = ringFromGeometry(geometry);
  const updateVertex = (index, event) => { const next = [...existing]; next[index] = [event.target.getLatLng().lat, event.target.getLatLng().lng]; onGeometryChange(polygonFromLatLngs(next)); };
  return <>
    {showReference && <><TileLayer attribution="Tiles © Esri — Reference" url="https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Boundaries_and_Places/MapServer/tile/{z}/{y}/{x}" opacity={0.95} zIndex={400} interactive={false} /><TileLayer attribution="Tiles © Esri — Reference" url="https://services.arcgisonline.com/ArcGIS/rest/services/Reference/World_Transportation/MapServer/tile/{z}/{y}/{x}" opacity={0.9} zIndex={401} interactive={false} /></>}
    {points.length > 0 && <Polygon positions={points} pathOptions={{ color: "#F5C542", dashArray: "5 5", fillOpacity: 0.08 }} />}
    {existing.map(([lat, lon], index) => <Marker key={`${lat}-${lon}-${index}`} position={[lat, lon]} draggable eventHandlers={{ dragend: (event) => updateVertex(index, event) }} />)}
    <div className="map-tools" role="group" aria-label={t("drawingTools")}>
      <button type="button" onClick={(event) => { event.stopPropagation(); start("rectangle"); }} className={drawMode === "rectangle" ? "selected" : ""}>{t("rectangle")}</button>
      <button type="button" onClick={(event) => { event.stopPropagation(); start("polygon"); }} className={drawMode === "polygon" ? "selected" : ""}>{t("polygon")}</button>
      {drawMode === "polygon" && active && <button type="button" onClick={(event) => { event.stopPropagation(); finish(); }} disabled={points.length < 3}>{t("finish")}</button>}
      <button type="button" onClick={(event) => { event.stopPropagation(); clear(); }}>{t("clearDrawing")}</button>
      <button type="button" onClick={(event) => { event.stopPropagation(); map.setView([4.98, -75.65], 13); }}>{t("centerMap")}</button>
    </div>
    {active && <div className="draw-instruction">{t("drawHint")}</div>}
  </>;
}

export default function MapaLeaflet({ geometry, t, drawMode, onGeometryChange, onModeChange }) {
  const [showReference, setShowReference] = useState(true);
  return <div className="map-wrap">
    <MapContainer center={[4.98, -75.65]} zoom={13} scrollWheelZoom className="map">
      <TileLayer attribution="Tiles © Esri" url="https://services.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}" />
      <DrawingLayer geometry={geometry} drawMode={drawMode} onGeometryChange={onGeometryChange} onModeChange={onModeChange} showReference={showReference} t={t} />
      <Marker position={[4.98, -75.65]} />
      {geometry && <><GeoJSON data={geometry} pathOptions={{ color: "#F5C542", weight: 3, fillOpacity: 0.16 }} /><FitGeometry geometry={geometry} /></>}
    </MapContainer>
    <button type="button" className="reference-toggle" onClick={() => setShowReference((visible) => !visible)}>{showReference ? "▣" : "□"} {t("mapReferences")}</button>
    {!geometry && <div className="map-note">{t("mapDemo")}</div>}
  </div>;
}
