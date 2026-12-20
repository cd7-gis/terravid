export function ringFromGeometry(geometry) {
  if (!geometry || geometry.type !== "Polygon" || !geometry.coordinates?.[0]) return [];
  return geometry.coordinates[0].slice(0, -1).map(([lon, lat]) => [lat, lon]);
}

export function polygonFromLatLngs(points) {
  if (!points || points.length < 3) return null;
  const ring = points.map(([lat, lon]) => [lon, lat]);
  ring.push([...ring[0]]);
  return { type: "Polygon", coordinates: [ring] };
}

export function rectangleFromPoints(first, second) {
  const [lat1, lon1] = first;
  const [lat2, lon2] = second;
  return polygonFromLatLngs([[lat1, lon1], [lat1, lon2], [lat2, lon2], [lat2, lon1]]);
}

export function validateGeoJSON(geometry) {
  if (!geometry || !["Polygon", "MultiPolygon"].includes(geometry.type)) return false;
  const polygons = geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
  if (!Array.isArray(polygons) || !polygons.length) return false;
  return polygons.every((rings) => Array.isArray(rings) && rings.length && rings.every((ring) => {
    if (!Array.isArray(ring) || ring.length < 4) return false;
    if (JSON.stringify(ring[0]) !== JSON.stringify(ring[ring.length - 1])) return false;
    return ring.every((point) => Array.isArray(point) && point.length >= 2 && Number.isFinite(point[0]) && Number.isFinite(point[1]) && point[0] >= -180 && point[0] <= 180 && point[1] >= -90 && point[1] <= 90);
  }));
}

export function approximateAreaHa(geometry) {
  if (!geometry || geometry.type !== "Polygon" || !geometry.coordinates?.[0]) return null;
  const ring = geometry.coordinates[0];
  const lat0 = ring.reduce((sum, [, lat]) => sum + lat, 0) / ring.length;
  const x = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const y = 110540;
  let area = 0;
  for (let index = 0; index < ring.length - 1; index += 1) {
    const [lon1, lat1] = ring[index]; const [lon2, lat2] = ring[index + 1];
    area += (lon1 * x) * (lat2 * y) - (lon2 * x) * (lat1 * y);
  }
  return Math.abs(area) / 2 / 10000;
}

export function approximatePerimeterM(geometry) {
  if (!geometry || geometry.type !== "Polygon" || !geometry.coordinates?.[0]) return null;
  const ring = geometry.coordinates[0];
  const lat0 = ring.reduce((sum, [, lat]) => sum + lat, 0) / ring.length;
  const x = 111320 * Math.cos((lat0 * Math.PI) / 180);
  const y = 110540;
  let perimeter = 0;
  for (let index = 0; index < ring.length - 1; index += 1) {
    const [lon1, lat1] = ring[index]; const [lon2, lat2] = ring[index + 1];
    perimeter += Math.hypot((lon2 - lon1) * x, (lat2 - lat1) * y);
  }
  return perimeter;
}

export function downloadGeoJSON(geometry, filename = "terravid-parcela.geojson") {
  const blob = new Blob([JSON.stringify(geometry, null, 2)], { type: "application/geo+json" });
  const url = URL.createObjectURL(blob); const anchor = document.createElement("a");
  anchor.href = url; anchor.download = filename; anchor.click(); URL.revokeObjectURL(url);
}

export function translateGeometry(geometry, deltaLat, deltaLon) {
  if (!geometry) return geometry;
  const movePoint = ([lon, lat]) => [lon + deltaLon, lat + deltaLat];
  const coordinates = geometry.type === "Polygon"
    ? geometry.coordinates.map((ring) => ring.map(movePoint))
    : geometry.coordinates.map((polygon) => polygon.map((ring) => ring.map(movePoint)));
  return { ...geometry, coordinates };
}

export function insertVertex(geometry, index, point) {
  if (!geometry || geometry.type !== "Polygon") return geometry;
  const ring = geometry.coordinates[0].slice(0, -1);
  ring.splice(index, 0, point);
  ring.push([...ring[0]]);
  return { ...geometry, coordinates: [ring, ...geometry.coordinates.slice(1)] };
}

export function removeVertex(geometry, index) {
  if (!geometry || geometry.type !== "Polygon") return geometry;
  const ring = geometry.coordinates[0].slice(0, -1);
  if (ring.length <= 3) return null;
  ring.splice(index, 1);
  ring.push([...ring[0]]);
  return { ...geometry, coordinates: [ring, ...geometry.coordinates.slice(1)] };
}
