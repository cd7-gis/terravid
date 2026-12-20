const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

export class ApiError extends Error {
  constructor(message, { kind = "http", status = null, detail = null } = {}) {
    super(message);
    this.name = "ApiError";
    this.kind = kind;
    this.status = status;
    this.detail = detail;
  }
}

async function post(path, body) {
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch (error) {
    throw new ApiError(error?.message || "No se pudo conectar con el backend", { kind: "network_or_cors" });
  }
  let data = null;
  try { data = await response.json(); } catch { /* backend may return no JSON */ }
  if (!response.ok) {
    const detail = data?.detail || `HTTP_${response.status}`;
    const kind = response.status === 422 ? "validation" : response.status >= 500 ? "server" : "http";
    throw new ApiError(detail, { kind, status: response.status, detail });
  }
  return data;
}

export const analyzePlot = (payload) => post("/analizar", payload);
export const explainAnalysis = (payload) => post("/explicar", payload);
