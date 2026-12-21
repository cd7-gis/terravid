# TerraVida — Blueprint / Arquitectura

Este documento es la referencia visual de la arquitectura pública de TerraVida. La interfaz guía al usuario; FastAPI coordina el análisis; Python calcula y decide la prioridad; Gemini redacta; el validador comprueba; y SQLite conserva la trazabilidad.

## 1. Arquitectura general

```mermaid
flowchart LR
  UI[React + Vite + Tailwind + Leaflet]
  API[FastAPI]
  STAC[Earth Search STAC<br/>Sentinel-2 L2A]
  POWER[NASA POWER<br/>contexto regional]
  GEM[Gemini 2.5 Flash-Lite<br/>explicación contextual]
  DB[(SQLite<br/>análisis, consultas y auditoría)]
  MAP[Esri World Imagery<br/>mapa base]
  UI --> API
  UI --> MAP
  API --> STAC
  API --> POWER
  API --> GEM
  API --> DB
  STAC --> API
  POWER --> API
  GEM --> API
  DB --> API
```

## 2. Secuencia de análisis y explicación

```mermaid
sequenceDiagram
  actor Productor as Usuario
  participant Front as React/Leaflet
  participant Api as FastAPI
  participant Catalogo as Earth Search STAC
  participant Raster as Sentinel-2 + GDAL/rasterio overview
  participant Lluvia as NASA POWER
  participant Py as Python determinista
  participant Gemini as Gemini
  participant Val as Validador
  participant Db as SQLite
  Productor->>Front: Coordenadas o GeoJSON de la parcela
  Front->>Api: POST /analizar
  Api->>Catalogo: Buscar escenas disponibles
  Catalogo-->>Api: Escenas y activos
  Api->>Raster: Leer bandas, recortar y alinear la grilla
  Raster-->>Py: SCL, bandas, índices y calidad
  Api->>Lluvia: Solicitar contexto regional
  Lluvia-->>Api: Ventanas de precipitación
  Py->>Db: Persistir análisis y analysis_id
  Db-->>Front: JSON con resultados y limitaciones
  Productor->>Front: Pregunta contextual e idioma
  Front->>Api: POST /explicar (result_analysis, idioma)
  Api->>Py: Calcular prioridad y construir hechos
  Py->>Gemini: Solicitar explicación estructurada
  Gemini-->>Val: Respuesta del modelo
  Val->>Val: Verificar esquema, cifras, unidades y límites
  Val->>Db: Registrar query_id y auditoría
  Db-->>Front: Respuesta validada o fallback identificado
```

## 3. IA responsable y fallback

```mermaid
flowchart TD
  A[Hechos persistidos del análisis] --> B[Python decide prioridad y prepara contexto]
  B --> C[Gemini redacta en el idioma y audiencia elegidos]
  C --> D{¿Respuesta estructurada y respaldada?}
  D -->|Sí| E[Validador acepta]
  D -->|No| F[Registrar rechazo y motivo seguro]
  F --> G[Alternativa determinista identificada como fallback]
  E --> H[Auditoría SQLite]
  G --> H
  H --> I[Frontend muestra origen, validación y limitaciones]
  J[Proveedor no disponible: 429/503 o error de configuración] --> K[Reintentos limitados]
  K -->|Disponible| C
  K -->|Sigue fallando| G
  N[Python decide; Gemini redacta; validador verifica; auditoría registra]
```

## 4. Estados de prioridad

```mermaid
stateDiagram-v2
  [*] --> sin_datos
  sin_datos: Sin datos suficientes
  informacion_parcial: Información parcial
  baja: Prioridad baja
  media: Prioridad media
  alta: Prioridad alta
  sin_datos --> informacion_parcial: Hay observación válida, falta contexto o histórico
  informacion_parcial --> baja: NDVI normal y sin señales relevantes
  informacion_parcial --> media: NDVI bajo o señales que requieren revisión
  informacion_parcial --> alta: Cambio fuerte y evidencia suficiente
  baja --> alta: Nueva evidencia consistente
  media --> alta: Cambio confirmado por comparación válida
  alta --> media: Revisión aporta contexto adicional
```

## 5. Contratos principales

```mermaid
classDiagram
  class AnalysisRequest {
    +geometry
    +parcel_id
    +start_date
    +end_date
  }
  class AnalysisResult {
    +analysis_id
    +parcel_id
    +parcel_version_id
    +geometry_hash
    +indices
    +quality
    +territorial_context
    +limitations
  }
  class ExplanationRequest {
    +analysis_id
    +audiencia
    +idioma
    +question
  }
  class ExplicacionAlerta {
    +query_id
    +origen
    +validacion
    +respuesta
    +evidencias_utilizadas
    +observaciones_campo
    +limitaciones
    +no_puede_concluir
  }
  class AuditoriaRegistro {
    +query_id
    +analysis_id
    +proveedor_solicitado
    +proveedor_real
    +estado_final
    +latencia_ms
    +error_seguro
  }
  AnalysisRequest --> AnalysisResult : produce
  AnalysisResult --> ExplanationRequest : contexto
  ExplanationRequest --> ExplicacionAlerta : genera
  ExplicacionAlerta --> AuditoriaRegistro : registra
```

El README enlaza este blueprint desde el estado de entrega. Las etiquetas de los diagramas se mantienen en español para coincidir con la interfaz y el guion de demo.
