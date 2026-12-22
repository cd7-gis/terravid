# TerraVida

> This single README is bilingual: Spanish first and the complete English reference below.

![Logotipo de TerraVida](frontend/src/assets/logo_terravida.webp)

## Capturas de la aplicación / Application screenshots

Estas capturas muestran el flujo real de TerraVida: ubicar una parcela, analizarla, leer los indicadores, consultar el contexto territorial, revisar incendios, aprender con AgroTIPs y consultar las fuentes. Las imágenes son demostrativas de la interfaz; los valores de un análisis deben interpretarse junto con su fecha, fuente, calidad y limitaciones.

These screenshots show TerraVida's actual flow: locate a plot, analyze it, read indicators, inspect territorial context, review fire-related change, learn with AgroTIPs and consult sources. Screenshots demonstrate the interface; analysis values must be read together with their date, source, quality and limitations.

### 1. Ubicar y analizar una parcela / Locate and analyze a plot

![Encabezado, idioma y accesibilidad / Header, language and accessibility](docs/screenshots/01-header-accessibility.png)

![Editor de parcela y mapa / Plot editor and map](docs/screenshots/02-parcel-editor-map.png)

![Resumen del análisis / Analysis summary](docs/screenshots/03-analysis-summary.png)

![Asistente contextual / Contextual assistant](docs/screenshots/04-ai-assistant.png)

![Descargas / Downloads](docs/screenshots/05-download-results.png)

### 2. Indicadores y contexto territorial / Indicators and territorial context

![Indicadores / Indicators](docs/screenshots/06-indicators-overview.png)

![Contexto del territorio / Territorial context](docs/screenshots/07-territorial-context.png)

![Cómo funciona / How it works](docs/screenshots/08-how-it-works.png)

![Cómo funciona en pantalla pequeña / How it works on a small screen](docs/screenshots/09-how-it-works-mobile.png)

![Capas territoriales / Territorial layers](docs/screenshots/10-territorial-layers.png)

![Metodología de índices / Index methodology](docs/screenshots/11-methodology-indexes.png)

![Fórmulas y explicación técnica / Formulas and technical explanation](docs/screenshots/12-index-formulas.png)

### 3. Cambios asociados a incendios / Fire-related change

![Metodología de incendios / Fire methodology](docs/screenshots/13-fire-methodology.png)

![Datos geoespaciales / Geospatial data](docs/screenshots/14-geospatial-data.png)

![Página de incendios / Fire page](docs/screenshots/15-fire-page.png)

![Mapa de comparación / Comparison map](docs/screenshots/16-fire-map.png)

![Interpretación del cambio / Change interpretation](docs/screenshots/17-fire-interpretation.png)

![Resultado de incendios / Fire result](docs/screenshots/18-fire-result.png)

### 4. Orientación, fuentes y ayuda / Guidance, sources and help

![AgroTIPs / AgroTIPs](docs/screenshots/19-agrotips-header.png)

![Consejos prácticos / Practical tips](docs/screenshots/20-agrotips-cards.png)

![Más consejos / More tips](docs/screenshots/21-agrotips-more.png)

![Fuentes verificables / Verifiable sources](docs/screenshots/22-sources.png)

![Acerca de TerraVida / About TerraVida](docs/screenshots/23-about.png)

![Ayuda / Help](docs/screenshots/24-help.png)

![Ayuda sobre capas territoriales / Territorial-layer help](docs/screenshots/25-help-territorial.png)

## Understand your land. Adapt to a changing climate.

TerraVida acerca observaciones satelitales y contexto climático a pequeños productores, ayudándoles a comprender cambios en sus terrenos y priorizar inspecciones de campo. La herramienta no sustituye al agricultor, la asistencia técnica ni el conocimiento local.

## El problema y la propuesta

Interpretar índices de vegetación, nubosidad y precipitación puede ser difícil sin herramientas geoespaciales. TerraVida convierte esos datos en indicadores comprensibles, una prioridad explicada y una orientación preventiva. Su propósito es apoyar la observación responsable del territorio agrícola colombiano, con énfasis inicial en caficultores y pequeños productores.

**Beneficio potencial:** menor barrera para consultar información territorial y preparar una inspección. No se presenta como impacto demostrado en comunidades: todavía no existe una evaluación formal con usuarios ni validación agronómica de campo.

### ¿Por qué importa para una familia campesina?

Una familia puede necesitar una primera lectura de su parcela, pero no siempre puede pagar un análisis profesional, contratar un levantamiento cartográfico o interpretar por sí sola un mapa técnico. TerraVida reduce esa primera barrera: permite delimitar el terreno, consultar observaciones satelitales y entender qué muestran —y qué no muestran— antes de decidir qué revisar en campo o qué preguntar a un técnico.

TerraVida **no reemplaza** a un agrónomo, una organización campesina ni el conocimiento de quien trabaja la tierra. Su promesa es más concreta y responsable: ofrecer una primera caracterización accesible, trazable y útil para que la familia no tenga que empezar desde cero. Una señal satelital no es una sentencia; es una pregunta mejor formulada para la visita al cultivo.

El mismo resultado tiene tres niveles de utilidad:

- **Productor o familia:** una explicación en lenguaje cotidiano sobre la fecha, las zonas observadas, la calidad de los datos y qué conviene mirar directamente.
- **Estudiante:** una forma de relacionar valores, bandas, índices y fórmulas con un caso territorial real, sin ocultar la incertidumbre ni presentar un índice como diagnóstico.
- **Profesional o técnico:** una preevaluación documentada con indicadores, cobertura, histórico, contexto topográfico y limitaciones que puede ahorrar tiempo de revisión inicial y orientar la conversación con la comunidad. No sustituye la visita, el muestreo ni la recomendación profesional.

### Fuentes elegidas y límites de alcance

TerraVida no necesita conectar todas las fuentes disponibles para ser útil. En esta versión utiliza **Sentinel‑2 L2A** como fuente óptica principal por sus bandas multiespectrales y su resolución espacial adecuada para una primera lectura de parcelas; **NASA POWER** como contexto meteorológico regional; y **Copernicus DEM GLO‑30** para contexto de elevación y relieve. Cada fuente conserva su significado y sus limitaciones: no se mezclan para inventar una certeza mayor.

Landsat, MapBiomas, vías, ríos, suelos, geología e hidrogeología no se presentan como evidencia integrada en el análisis actual. Algunas aparecen como fuentes candidatas en el catálogo, pero no participan en el resultado hasta contar con un conector, estadísticas por parcela, fecha, calidad y pruebas reproducibles. Es preferible declarar ese límite que mostrar una capa bonita sin poder explicar qué dato aporta.

Cuando está disponible, TerraVida también identifica el municipio y departamento de la parcela mediante la geometría completa y la capa Municipio del MGN 2024 del DANE. Si la parcela toca o cruza un límite, lo informa como ambiguo; no inventa una ubicación por el nombre de la parcela.

## Cómo funciona

1. El usuario delimita una parcela en el mapa, con coordenadas o GeoJSON.
2. El Módulo 2 consulta escenas Sentinel y contexto de precipitación con controles de calidad.
3. Calcula indicadores deterministas como NDVI, GNDVI, NDRE y EVI; cuando existe historial suficiente, calcula comparaciones históricas.
4. El Módulo 3 asigna prioridad y genera una explicación estructurada. La respuesta se valida y dispone de fallback determinista.
5. El resultado orienta qué revisar en campo y muestra sus limitaciones.

## Arquitectura y uso de IA

Frontend React/Vite + Leaflet · Backend FastAPI · STAC Earth Search · NASA POWER · SQLite.

Cada análisis exitoso recibe un `analysis_id` impredecible y se persiste en SQLite antes de responder. `POST /explicar` acepta únicamente ese identificador; recupera el resultado almacenado, verifica su esquema y caducidad, y construye los hechos en el backend. El tiempo de vida se configura con `ANALYSIS_RESULT_TTL_SECONDS` y es de 24 horas por defecto. Los resultados enviados por el navegador no son fuente científica válida y se rechazan.

Los índices y controles de calidad son deterministas. La IA, cuando está habilitada, recibe resultados estructurados para redactar una explicación comprensible; no diagnostica enfermedades, no predice el clima, no identifica causas no demostradas y no prescribe cantidades de agua o tratamientos. Si el proveedor falla, la explicación determinista mantiene la trazabilidad.

El **Asistente TerraVida** está ligado a un `analysis_id` mediante `POST /analisis/{analysis_id}/preguntar`. Recupera la evidencia almacenada en el backend, permite preguntas guiadas o libres y devuelve respuesta, evidencias, verificaciones de campo y limitaciones en un esquema validado. Si Gemini o Mistral no están disponibles, muestra una alternativa determinista identificada como tal. La consulta se audita con parcela, versión geométrica, proveedor real, estado de validación y tiempo de respuesta. No existe memoria conversacional ni contexto territorial ficticio.

### Cómo se integra y cómo se valida la IA

TerraVida no le entrega a la IA una pregunta aislada ni le permite consultar libremente la base de datos. El flujo es:

```text
análisis persistido
      ↓
recuperación por analysis_id y versión de geometría
      ↓
contexto de hechos, fuentes, fechas, calidad y limitaciones
      ↓
Gemini (si está configurado) o alternativa determinista
      ↓
esquema estructurado + validador de TerraVida
      ↓
auditoría SQLite + respuesta al frontend
```

1. **Se recupera la evidencia correcta.** `POST /analisis/{analysis_id}/preguntar` busca el análisis persistido y comprueba que siga disponible. El contexto incluye la parcela, `parcel_version_id`, `geometry_hash`, indicadores, fechas, cobertura válida, fuentes, lluvia regional, DEM, incendios cuando corresponda y limitaciones. Una pregunta no puede cambiar esos hechos ni traer evidencia de otra parcela.
2. **Se adapta la explicación, no la evidencia.** El campo `audiencia` acepta `productor`, `estudiante` o `profesional`. El productor recibe palabras cotidianas y qué observar; el estudiante recibe bandas, fórmulas y metodología; el profesional recibe fuentes, fechas, cobertura, incertidumbre e hipótesis por verificar. Los tres modos parten del mismo análisis y no deben producir diagnósticos contradictorios.
3. **Gemini recibe reglas explícitas.** El servicio solicita JSON conforme a un esquema estricto y ordena usar únicamente hechos verificables. Se le prohíbe inventar cifras, fechas o fuentes, diagnosticar enfermedades, confirmar incendios por un índice, atribuir causas no demostradas o recomendar dosis, tratamientos y cantidades de riego. La lluvia de NASA POWER debe conservarse como contexto regional, no como medición exacta de la parcela.
4. **Se valida la respuesta fuera del modelo.** Pydantic comprueba que estén presentes los campos obligatorios: respuesta, evidencias utilizadas, observaciones de campo, limitaciones y aquello que no puede concluir. Después, el validador comprueba que cada evidencia citada exista en el catálogo del contexto, que las cifras correspondan a la variable correcta y que las unidades sean compatibles.
5. **Las aproximaciones numéricas son controladas.** Se aceptan redondeos razonables, por ejemplo `0.858` para una evidencia `0.858656...` o `1359 m` para `1359.513 m`, mediante tolerancias explícitas por indicador y unidad. No se acepta una cifra por parecerse a cualquier otro valor: una cifra debe coincidir con una única evidencia y con su contexto (`NDVI`, elevación, pendiente, cobertura, lluvia, etc.).
6. **Se rechazan afirmaciones peligrosas.** La validación bloquea frases que presenten una enfermedad, plaga, incendio, causa espectral, lluvia local o tratamiento como hecho sin evidencia. También rechaza el uso de fuentes catalogadas pero no integradas, como MapBiomas, vías, ríos, suelos, geología o hidrogeología.
7. **El fallback es transparente.** Si Gemini no está configurado, devuelve error, responde con HTTP 429/503 después de reintentos limitados o entrega JSON inválido, TerraVida registra el motivo de forma segura y produce una respuesta determinista. El frontend la etiqueta como **Alternativa determinista**; nunca se presenta como respuesta de Gemini.
8. **Todo queda trazado.** Cada consulta genera `query_id` y conserva `analysis_id`, parcela, versión geométrica, proveedor solicitado, proveedor realmente usado, estado de llamada, estado de validación, tiempo de respuesta, evidencias, respuesta y error seguro del proveedor. No se guardan API keys ni tokens.

### Qué significa “IA fundamentada” en TerraVida

La IA se utiliza para traducir evidencia científica a una explicación útil, adaptada al público y conectada con observaciones de campo. No calcula por su cuenta NDVI, pendiente o lluvia; esos valores vienen del análisis determinista. Tampoco sustituye al profesional: convierte los resultados en una primera lectura comprensible y deja claro qué falta comprobar.

Para la demo de ForgeHacks, la evidencia mínima que debe mostrarse es: una pregunta contextual, el `analysis_id`, el `query_id`, `origen=gemini` y `validacion=accepted` cuando Gemini responde y supera las reglas; y una segunda prueba con `origen=plantilla`, `validacion=fallback` cuando el proveedor no está disponible. Esa diferencia demuestra que la IA es real, verificable y responsable, y que el respaldo no se disfraza de generación externa.

## Blueprint / Arquitectura

Esta es la arquitectura de referencia de TerraVida. La interfaz guía al usuario; FastAPI coordina el análisis; Python calcula y decide la prioridad; Gemini redacta; el validador comprueba; y SQLite conserva la trazabilidad.

### 1. Arquitectura general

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

### 2. Secuencia de análisis y explicación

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

### 3. IA responsable y fallback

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
  N[Principio: Python decide; Gemini redacta; validador verifica; auditoría registra]
```

### 4. Estados de prioridad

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

### 5. Contratos principales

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

English readers can use this section as the canonical architecture reference; labels remain in Spanish to match the product interface and the public demo.

## Impacto social y climático

### Social Impact — Technology for Smallholder Farmers

- Acerca información geoespacial a productores con barreras de acceso tecnológico.
- Facilita la comprensión de cambios que merecen observación.
- Apoya la preparación de inspecciones agrícolas.
- Puede fortalecer capacidades digitales y la relación informada con el territorio.

Estos son beneficios potenciales de la funcionalidad disponible, no resultados de una evaluación de impacto.

### Climate Impact — Supporting Agricultural Adaptation

TerraVida puede ayudar a observar variaciones de vegetación, consultar contexto histórico de precipitación y recordar prácticas preventivas de conservación. No es pronóstico meteorológico ni alerta oficial. La adaptación requiere contexto local, observación de campo y asistencia técnica.

## AgroTIPs y rutas de acción

La interfaz incluye un catálogo breve y bilingüe de acciones sobre suelo vivo, agua, biodiversidad, consumo y territorio. Cada consejo evita promesas universales y diferencia una acción concreta de su beneficio esperado.

Las rutas disponibles son: **revisar mi parcela**, **prepararme para lluvias**, **mejorar el suelo y conservar el agua** y **planificar una siembra**. La planificación no recomienda automáticamente un cultivo: ayuda a reunir ubicación, clima, agua, suelo, pendiente, temporada, mercado y asistencia técnica.

### Cambios asociados a incendios

Disponible con limitaciones: el módulo compara dos periodos Sentinel-2 L2A mediante B08 y B12 y calcula NBR pre/post, dNBR, RdNBR y RBR. Persiste el resultado y la versión geométrica, pero no es una alerta en tiempo real ni confirma incendios. No hay conexión activa a Landsat ni a focos de calor externos y no se aplican umbrales universales de severidad. Consulta [Análisis de incendios](docs/FIRES.md).

La integridad espacial se comprueba antes de procesar: si la geometría visible no coincide con `parcel_version_id`, la solicitud se rechaza explícitamente. Los resultados de incendios incluyen `parcel_version_id`, `geometry_hash` y metadatos de las cuadrículas pre/post; no se reutiliza silenciosamente una geometría distinta.

### Datos geoespaciales y archivos

Disponible con limitaciones: **Datos geoespaciales** permite cargar archivos y consultar inventario. Se verifican GeoJSON y GeoTIFF/TIFF; PNG/JPEG se identifican como imágenes sin georreferenciación; ZIP se inspecciona con límites contra ZIP Slip y bombas de descompresión. Las transformaciones, conversiones vectoriales y capas de usuario todavía no están disponibles porque no existen las bibliotecas opcionales necesarias. Consulta [Datos geoespaciales](docs/GEODATA.md).

La sección tiene una finalidad práctica: ayuda a comprobar un archivo recibido de un técnico o creado en otra herramienta antes de usarlo. Muestra el formato, el estado y el CRS cuando existe, para detectar archivos equivocados o sin referencia espacial. No es necesaria para analizar una parcela sencilla: el productor puede dibujarla o seleccionarla directamente en **Revisar mi cultivo**.

## Limitaciones y uso responsable

- La disponibilidad, nubosidad y calidad de las escenas pueden limitar el resultado.
- Los índices de vegetación no son diagnósticos de enfermedades.
- Un cambio detectado no demuestra su causa.
- NASA POWER aporta contexto meteorológico de escala de datos, no mediciones exactas de cada parcela ni pronósticos locales.
- El historial puede ser insuficiente para VCI o anomalías.
- La resolución limita el análisis de parcelas pequeñas.
- Las recomendaciones son orientativas y no prescripciones agronómicas.
- La herramienta no reemplaza asistencia técnica ni una visita al terreno.
- El piloto tiene alcance territorial y validación de campo limitados.

## Fuentes de datos y referencias verificables

- [Copernicus Sentinel-2](https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2) — misión institucional para observación de vegetación, suelo y agua.
- [NASA POWER documentation](https://power.larc.nasa.gov/docs/) — datos meteorológicos y solares para análisis y agroclimatología; revisar resolución, latencia y alcance antes de interpretar.
- [Earth Search STAC](https://earth-search.aws.element84.com/v1) — catálogo STAC público utilizado por el adaptador del proyecto.
- [Ley 99 de 1993](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php/norma.php?i=297) — marco colombiano del sector ambiental y del SINA.
- [Decreto 1076 de 2015](https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=78153) — Decreto Único Reglamentario del Sector Ambiente y Desarrollo Sostenible.
- [IGAC: especificaciones técnicas de cartografía básica](https://www.igac.gov.co/el-igac/areas-estrategicas/direccion-de-gestion-de-informacion-geografica/especificaciones-tecnicas-para-la-generacion-de-cartografia-basica) — referencia institucional relacionada con las Resoluciones 471 y 529 de 2020.
- [IGAC: procedimiento que cita la Resolución 197 de 2022](https://www.igac.gov.co/sites/default/files/listadomaestro/PC-CAR-04%20V2%20Control%20Terrestre.pdf) — modificación de las especificaciones anteriores.

Las referencias institucionales no convierten a TerraVida en cartografía oficial, certificada u homologada por IGAC. La normativa colombiana no se presenta como aplicable automáticamente a otros países.

## Imágenes y créditos

AgroTIPs usa iconos tipográficos locales en lugar de fotografías externas. Así se evita incorporar material con licencia incierta o enlaces temporales. El mapa usa las atribuciones configuradas para Esri. Si se incorporan fotografías en el futuro, deberán registrarse licencia, autor, procedencia, texto alternativo y optimización.

## Estado actual

Implementado: mapa y delimitación GeoJSON, análisis Módulo 2 con Sentinel-2 L2A mediante AWS Earth Search STAC, prioridad y explicación Módulo 3, validaciones, fallback, bilingüismo, panel de indicadores, AgroTIPs, fuentes y rutas informativas. El contexto topográfico del DEM Copernicus GLO-30 está integrado por parcela y muestra estadísticas de elevación, pendiente, orientación, relieve, cobertura, fuente y limitaciones cuando el análisis lo contiene.

Experimental o pendiente: validación con productores, validación científica de campo, series históricas más completas, historial de inspecciones, fuentes meteorológicas de mayor resolución e integración con organizaciones agrícolas.

## Roadmap

1. **Validación en campo:** pruebas con pequeños productores, comprensión, usabilidad y comparación con observaciones de campo.
2. **Inteligencia climática:** series más completas y fuentes meteorológicas mejor contextualizadas.
3. **Seguimiento agrícola:** historial de parcelas, inspecciones y comparación temporal.
4. **Escalabilidad:** ampliación territorial validada, más cultivos, idiomas e instituciones.

## Ejecutar

```powershell
cd frontend
npm install
npm run dev
```

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload
```

No pegues claves en el repositorio. Las comprobaciones externas y las pruebas de integración deben ejecutarse explícitamente; no forman parte de la compilación del frontend.

La respuesta de `POST /analizar` conserva sus campos e incorpora `analysis_id`. Para solicitar una explicación:

```json
{"analysis_id":"ID_DEVUELTO_POR_ANALIZAR","idioma":"es-CO"}
```

La auditoría SQLite vincula cada explicación con su `analysis_id`. Un análisis inexistente devuelve `404`, uno expirado `410` y un identificador inválido `422`.

## Exportar resultados

Los análisis con artefactos raster disponibles pueden exportarse como PNG o GeoTIFF; todos los resultados persistidos pueden generar CSV y PDF. El PNG es un mapa temático del ráster real, con rampa de color, NoData, fecha, CRS, fuente y contorno de la parcela cuando existe una versión geométrica persistida. El PDF incorpora el mapa NDVI disponible. Consulta la [documentación de exportaciones](docs/EXPORTS.md) y la [metodología científica](docs/SCIENTIFIC_METHODOLOGY.md).

La aplicación incluye la página bilingüe **Índices y metodología**, donde se explican las fórmulas implementadas, bandas, resolución, VCI y limitaciones. SAVI no está implementado y no se presenta como resultado.

En la pantalla principal las tarjetas están orientadas al productor y no muestran ecuaciones. En **Índices y metodología**, cada ficha se despliega al hacer clic en su encabezado y contiene la fórmula, variables, bandas, procedimiento, interpretación y limitaciones. Los índices de incendios NBR, dNBR, RdNBR y RBR también se documentan allí.

Las parcelas se guardan independientemente de los análisis y cada edición confirmada crea una versión geométrica inmutable. El análisis conserva la versión utilizada y el GeoJSON persistido puede descargarse sin ejecutar un análisis. Consulta [Parcelas y versiones](docs/PARCELS.md).

## Metodología científica

### Qué observa TerraVida

La teledetección registra la respuesta de una superficie en bandas espectrales. Un índice combina reflectancias para describir una relación espectral concreta; no identifica por sí solo una enfermedad, una causa ni la salud universal de un cultivo. TerraVida usa Sentinel-2 L2A y documenta la fecha, fuente, calidad y resolución efectiva de cada análisis.

### Índices implementados

Las funciones reales están en `backend/analysis/indices.py`, en `calculate_indices`; el VCI está en `backend/analysis/anomalies.py`, en `vci_per_pixel`.

| Índice | Fórmula efectiva | Bandas y resolución nativa | Dominio e interpretación prudente |
| --- | --- | --- | --- |
| NDVI — Normalized Difference Vegetation Index | `(B08 - B04) / (B08 + B04)` | B08 NIR y B04 rojo, 10 m | Con reflectancias no negativas y denominador positivo, rango matemático `[-1, 1]`. Valores negativos indican mayor respuesta relativa del rojo; cercanos a cero indican respuestas parecidas, no ausencia absoluta de vegetación. |
| GNDVI — Green Normalized Difference Vegetation Index | `(B08 - B03) / (B08 + B03)` | B08 NIR y B03 verde, 10 m | Bajo los mismos supuestos, `[-1, 1]`. Describe contraste NIR-verde y depende de cobertura, suelo, fecha y calidad. |
| NDRE — Normalized Difference Red Edge Index | `(B8A - B05) / (B8A + B05)` | B8A NIR estrecho y B05 borde rojo, 20 m | Bajo reflectancias no negativas y denominador positivo, `[-1, 1]`. No equivale a un diagnóstico de nitrógeno, enfermedad o riego. |
| EVI — Enhanced Vegetation Index | `2.5 * (B08 - B04) / (B08 + 6*B04 - 7.5*B02 + 1)` | B08 NIR, B04 rojo y B02 azul, 10 m | No se afirma un límite universal `[-1, 1]`: el denominador puede acercarse a cero y la formulación puede producir valores negativos o superiores a 1. Esos casos requieren revisar reflectancia, máscara y denominador. |
| VCI — Vegetation Condition Index | `100 * (NDVI - mínimo histórico) / (máximo histórico - mínimo histórico)` | NDVI actual e histórico comparable | Requiere al menos 12 observaciones históricas válidas por píxel. Si el rango histórico es cero o falta historia, queda como NoData/null; fuera del intervalo histórico puede salir de `0–100`. |

SAVI no está implementado y no se anuncia como capacidad. No se aplican umbrales arbitrarios de “cultivo bueno” o “cultivo malo”.

### Tratamiento radiométrico, calidad y resolución

Los valores de las bandas se convierten a reflectancia dividiendo entre `10 000`; no se aplica un offset adicional en el código. Las clases SCL excluidas son `0, 1, 3, 8, 9, 10 y 11`; las clases 4, 5, 6 y 7 no se excluyen automáticamente. Divisiones por cero, valores no finitos y píxeles inválidos se convierten en NoData. Las bandas nativas de 10 m y 20 m se alinean en la cuadrícula de procesamiento, con vecino más cercano para SCL y remuestreo continuo para reflectancia cuando corresponde. Remuestrear a 10 m no crea detalle espacial nuevo. La resolución efectiva se registra en el resultado.

La rampa PNG usa `[-1, 1]` como intervalo visual para los mapas de índices normalizados; esta normalización visual no modifica los valores originales y no se aplica como rango científico universal al EVI o VCI. El PNG es una imagen temática; el GeoTIFF conserva los valores numéricos y la referencia espacial.

### Referencias científicas

- Rouse et al. (1974), *Monitoring the vernal advancement and retrogradation of natural vegetation*, NASA CR-144661: https://ntrs.nasa.gov/citations/19750020419.
- Tucker (1979), *Red and photographic infrared linear combinations for monitoring vegetation*, Remote Sensing of Environment 8(2), DOI [10.1016/0034-4257(79)90013-0](https://doi.org/10.1016/0034-4257(79)90013-0).
- Huete (1988), *A Soil-Adjusted Vegetation Index*, Remote Sensing of Environment, DOI [10.1016/0034-4257(88)90106-X](https://doi.org/10.1016/0034-4257(88)90106-X).
- Huete et al. (2002), *Overview of the radiometric and biophysical performance of the MODIS vegetation indices*, Remote Sensing of Environment, DOI [10.1016/S0034-4257(02)00096-2](https://doi.org/10.1016/S0034-4257(02)00096-2).
- [Misión Copernicus Sentinel-2](https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2).

La ficha interactiva bilingüe está disponible en **Índices y metodología**. La especificación ampliada está en [SCIENTIFIC_METHODOLOGY.md](docs/SCIENTIFIC_METHODOLOGY.md).

## Scientific methodology — English

### What TerraVida observes

Remote sensing records how a surface responds in spectral bands. An index combines reflectance to describe a specific spectral relationship; it cannot by itself identify disease, cause or universal crop health. TerraVida uses Sentinel-2 L2A and records the date, source, quality and effective resolution of each analysis.

### Implemented indices

The actual functions are in `backend/analysis/indices.py`, `calculate_indices`; VCI is in `backend/analysis/anomalies.py`, `vci_per_pixel`.

| Index | Effective formula | Bands and native resolution | Domain and cautious interpretation |
| --- | --- | --- | --- |
| NDVI — Normalized Difference Vegetation Index | `(B08 - B04) / (B08 + B04)` | B08 NIR and B04 red, 10 m | With non-negative reflectance and a positive denominator, mathematical range `[-1, 1]`. Negative values mean relatively stronger red response; values near zero mean similar responses, not absolute absence of vegetation. |
| GNDVI — Green Normalized Difference Vegetation Index | `(B08 - B03) / (B08 + B03)` | B08 NIR and B03 green, 10 m | Under the same assumptions, `[-1, 1]`. It describes NIR-green contrast and depends on cover, soil, date and quality. |
| NDRE — Normalized Difference Red Edge Index | `(B8A - B05) / (B8A + B05)` | B8A narrow NIR and B05 red edge, 20 m | With non-negative reflectance and a positive denominator, `[-1, 1]`. It is not a nitrogen, disease or irrigation diagnosis. |
| EVI — Enhanced Vegetation Index | `2.5 * (B08 - B04) / (B08 + 6*B04 - 7.5*B02 + 1)` | B08 NIR, B04 red and B02 blue, 10 m | No universal `[-1, 1]` limit is asserted: the denominator can approach zero and the formulation can produce negative or above-1 values. These cases require review of reflectance, masking and denominator. |
| VCI — Vegetation Condition Index | `100 * (NDVI - historical minimum) / (historical maximum - historical minimum)` | Current NDVI and comparable history | Requires at least 12 valid historical observations per pixel. With zero historical range or insufficient history it becomes NoData/null; outside the historical interval it may leave `0–100`. |

SAVI is not implemented and is not advertised as a capability. No arbitrary “poor/good crop” thresholds are applied.

### Radiometric treatment, quality and resolution

Band values are converted to reflectance by dividing by `10,000`; the code applies no additional offset. Excluded SCL classes are `0, 1, 3, 8, 9, 10 and 11`; classes 4, 5, 6 and 7 are not automatically excluded. Zero denominators, non-finite values and invalid pixels become NoData. Native 10 m and 20 m bands are aligned to the processing grid, using nearest neighbour for SCL and continuous resampling for reflectance when needed. Resampling to 10 m does not create new spatial detail. Effective resolution is recorded in the result.

PNG uses `[-1, 1]` as a visual interval for normalized-index maps; this visual stretch does not modify original values and is not a universal scientific range for EVI or VCI. PNG is a thematic image; GeoTIFF preserves numeric values and spatial reference.

### Scientific references

The references above are the same sources used by the Spanish documentation: Rouse et al. (1974), Tucker (1979), Huete (1988), Huete et al. (2002), and the Copernicus Sentinel-2 mission. DOI and institutional links are listed in the Spanish section and in [SCIENTIFIC_METHODOLOGY.md](docs/SCIENTIFIC_METHODOLOGY.md).

## Capturas de pantalla / Screenshots

Las rutas quedan reservadas para futuras capturas verificadas. No se incluyen imágenes simuladas.

The paths are reserved for future verified screenshots. No simulated images are included.

- `docs/images/platform/`
- `docs/images/map/`
- `docs/images/plots/`
- `docs/images/editor/`
- `docs/images/results/`
- `docs/images/methodology/`
- `docs/images/exports/`
- `docs/images/pdf/`

## English overview and operation

TerraVida brings satellite observations and climate context closer to smallholder farmers. It helps users understand observed changes in a plot and prepare a field inspection. It does not replace local knowledge, technical assistance or an agronomic diagnosis.

### Fire-related change analysis

Available with limitations: the module compares two Sentinel-2 L2A periods using B08 and B12 and calculates pre/post NBR, dNBR, RdNBR and RBR. The result and plot geometry version are persisted, but this is not a real-time alert and does not confirm fires. Landsat and external thermal-hotspot feeds are not connected, and no universal severity thresholds are applied. See [fire analysis](docs/FIRES.md).

Spatial integrity is checked before processing: if the visible geometry does not match `parcel_version_id`, the request is rejected explicitly. Fire results include `parcel_version_id`, `geometry_hash`, and pre/post grid metadata; a different geometry is never silently reused.

### Geospatial data and files

Available with limitations: **Geospatial data** uploads files and returns an inventory. GeoJSON and GeoTIFF/TIFF are inspected; PNG/JPEG are identified as unreferenced visual images; ZIP files are safely inspected with traversal and decompression-bomb limits. Transformations, vector conversions and user map layers are not available yet because the optional libraries are not installed. See [geospatial data](docs/GEODATA.md).

The page has a practical purpose: it helps check a file received from a technician or created in another tool before using it. It reports format, status and CRS when available, helping detect the wrong file or a file without spatial reference. It is not required for a simple plot analysis: a producer can draw or select the plot directly in **Review my crop**.

### Problem and solution

Vegetation indices, cloud cover and rainfall are difficult to interpret without geospatial tools. TerraVida combines a user-delimited plot, Sentinel-2 observations, NASA POWER context and deterministic quality controls. Module 3 assigns an inspection priority and creates a structured explanation with a deterministic fallback.

### Why this matters for a smallholder family

A family may need a first reading of its plot but may not be able to pay for a professional assessment, commission a mapping survey or interpret a technical map on its own. TerraVida lowers that first barrier: it lets people delimit the land, consult satellite observations and understand what they do—and do not—show before deciding what to inspect in the field or what to ask a technician.

TerraVida **does not replace** an agronomist, a farmers' organization or local knowledge. Its promise is more precise and responsible: provide an accessible, traceable and useful first characterization so the family does not have to start from zero. A satellite signal is not a verdict; it is a better question for the field visit.

The same result has three levels of value:

- **Producer or family:** a plain-language explanation of the date, observed zones, data quality and what to check directly.
- **Student:** a way to connect values, bands, indices and formulas with a real territorial case, without hiding uncertainty or treating an index as a diagnosis.
- **Professional or technician:** a documented pre-assessment with indicators, coverage, history, topographic context and limitations that can save time in an initial review and improve the conversation with the community. It does not replace field visits, sampling or professional recommendations.

### Selected sources and scope limits

TerraVida does not need to connect every available source to be useful. This version uses **Sentinel-2 L2A** as its main optical source because of its multispectral bands and spatial resolution for a first plot reading; **NASA POWER** as regional meteorological context; and **Copernicus DEM GLO-30** for elevation and relief context. Each source keeps its own meaning and limitations; they are not combined to manufacture greater certainty.

Landsat, MapBiomas, roads, rivers, soils, geology and hydrogeology are not presented as integrated evidence in the current analysis. Some appear as candidate sources in the catalogue, but they do not participate in results until a connector, parcel-level statistics, date, quality controls and reproducible tests exist. It is better to state that limit than to display a layer whose contribution cannot be explained.

The **TerraVida Assistant** is tied to an `analysis_id` through `POST /analisis/{analysis_id}/preguntar`. It retrieves stored evidence from the backend, supports guided or free questions, and returns an answer, evidence, field checks and limitations in a validated schema. If Gemini or Mistral is unavailable, it displays a clearly identified deterministic alternative. Each query is audited with plot, geometry version, actual provider, validation status and response time. There is no persistent conversational memory or invented territorial context.

### Features

- Plot location by coordinates, GeoJSON or map drawing.
- Persisted plots and immutable geometry versions.
- Analysis traceability through `analysis_id` and `parcel_version_id`.
- NDVI, GNDVI, NDRE and EVI derived from Sentinel-2 L2A.
- VCI only when comparable history is sufficient.
- Bilingual interface, accessibility controls, AgroTIPs and technical evidence.
- CSV, PNG thematic maps, GeoTIFF numeric rasters and PDF technical reports.

### Architecture and configuration

The frontend uses React, Vite, React Leaflet and Leaflet. The backend uses FastAPI, SQLite, NumPy, Rasterio, Shapely and PyProj. Earth Search provides the STAC catalogue and NASA POWER provides meteorological context. The main environment variables are documented in `backend/.env.example`; secrets remain local and must not be committed.

### Installation

```powershell
cd frontend
npm install
npm run dev
```

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload
```

The main endpoints are `POST /analizar`, `POST /explicar`, `POST /exportaciones`, `GET /exportaciones/{export_id}/descargar` and the plot persistence endpoints under `/parcelas`. External checks and integration tests are explicit; they are not run by the frontend build.

### Exports and responsible use

CSV contains indicator statistics and metadata. PNG is a thematic visual representation with a colour ramp, NoData, analysis metadata and a plot outline when available. GeoTIFF contains numeric raster values, CRS and transform for GIS software. PDF is a technical report with the same analysis metadata and the available NDVI map. None of these products is an original satellite scene or an agronomic diagnosis.

On the main screen, result cards are designed for producers and do not show equations. In **Indices and method**, click an index heading to expand its formula, variables, bands, procedure, interpretation and limitations. Fire-related indices NBR, dNBR, RdNBR and RBR are documented there as well.

### Limitations

Clouds, scene availability, spatial resolution, seasonal context and insufficient historical observations can limit results. A detected change does not prove its cause. NASA POWER is contextual meteorological data, not an exact plot measurement or local forecast. TerraVida requires field verification and does not prescribe treatments, doses or irrigation quantities.

### Data sources, contributing and licence

The principal sources are Copernicus Sentinel-2, Earth Search STAC and NASA POWER; institutional and scientific references are listed above and in `docs/SCIENTIFIC_METHODOLOGY.md`. Contributions should preserve scientific traceability, bilingual documentation, tests and the prohibition on committing secrets. No licence text was present in the existing repository; a project licence should be added by the repository owner before public distribution.

## Estado de entrega para ForgeHacks

TerraVida presenta una aplicación funcional para observar parcelas, consultar evidencia satelital, interpretar indicadores, revisar contexto territorial y formular preguntas al asistente. La entrega distingue claramente entre funciones activas y fuentes catalogadas para una fase posterior. La demo, el guion y la arquitectura están documentados en [DEMO_SCRIPT.md](DEMO_SCRIPT.md), [DEVPOST_SUBMISSION.md](DEVPOST_SUBMISSION.md) y [ARCHITECTURE.md](ARCHITECTURE.md).

El proyecto comunica sus límites de forma explícita: NASA POWER aporta contexto regional; el histórico puede ser insuficiente; los índices no son diagnósticos; el DEM no demuestra fertilidad ni disponibilidad de agua; y la interpretación debe contrastarse con observación de campo y asistencia técnica.

### Declaración de uso de IA

La IA de TerraVida recibe hechos calculados y persistidos, no inventa observaciones. Gemini redacta explicaciones contextualizadas; el validador comprueba esquema, cifras, fechas, prioridad y hechos respaldados. Si el proveedor falla, se muestra una alternativa determinista identificada como tal. La demo debe enseñar esta diferencia y no presentar una plantilla como IA generativa.

---

# TerraVida — Complete English reference

![TerraVida logo](frontend/src/assets/logo_terravida.webp)

## Understand your land. Adapt to a changing climate.

TerraVida brings satellite observations and climate context closer to smallholder farmers. It helps them understand observed changes in a plot and prepare a field inspection. It does not replace local knowledge, technical assistance or an agronomic diagnosis.

## Problem and proposal

Vegetation indices, cloud conditions, rainfall and territorial information are difficult to interpret without geospatial tools. TerraVida turns verified observations into understandable indicators, an explained inspection priority and responsible field guidance. Its initial focus is Colombian smallholders and coffee-growing communities.

The potential benefit is a lower barrier to accessing territorial information and preparing a field inspection. This is not a measured social impact: user validation and agronomic field validation are still pending.

## How it works

1. The user draws, loads or selects a parcel geometry.
2. Module 2 queries Sentinel-2 L2A observations through the public AWS Earth Search STAC catalog and retrieves NASA POWER rainfall context.
3. TerraVida applies quality controls and calculates deterministic NDVI, GNDVI, NDRE and EVI indicators. VCI and anomalies require sufficient comparable history.
4. Module 3 assigns an inspection priority and produces a structured explanation. The answer is validated and has a clearly identified deterministic fallback.
5. The result shows dates, quality, sources, limitations and what to verify in the field.

## Satellite and sensor connection

The optical analysis is connected to:

- Satellite mission: Copernicus Sentinel-2.
- Product: Sentinel-2 L2A.
- Catalog and access: AWS Earth Search STAC.
- Bands used: B02 blue, B03 green, B04 red, B05 red edge, B08 NIR and B8A narrow NIR, plus SCL quality classification.

The interface identifies the source as **AWS Earth Search STAC** and the sensor/product as **Sentinel-2 L2A** when those metadata are present in the analysis. NASA POWER is a separate regional meteorological source; it is not a satellite image of the parcel.

## AI assistant and traceability

The TerraVida Assistant is linked to an `analysis_id` through `POST /analisis/{analysis_id}/preguntar`. The backend retrieves the stored analysis, constructs the evidence context and validates the response. Gemini, when enabled and available, explains the evidence in accessible language. It must not invent figures, sources, diagnoses, causes, treatments or local forecasts.

If the external provider fails validation or is unavailable, TerraVida returns a clearly labelled deterministic alternative. Each query records the parcel, geometry version, analysis, provider requested, actual provider, validation status and response time in SQLite. There is no invented conversational memory.

### How the AI is integrated and validated

TerraVida does not send an isolated question to a model and does not give the model unrestricted database access. The pipeline is:

```text
persisted analysis → analysis_id and geometry-version retrieval
→ evidence facts, sources, dates, quality and limitations
→ Gemini or deterministic fallback
→ strict structured schema and TerraVida validator
→ SQLite audit and frontend response
```

The backend first retrieves the persisted result and builds a bounded context containing the plot, `parcel_version_id`, `geometry_hash`, indicators, dates, valid coverage, sources, regional rainfall, DEM context, fire comparison when available and limitations. The model cannot replace those facts or retrieve evidence from another plot.

The `audiencia` field supports three modes: `productor` uses everyday Colombian rural language and field observations; `estudiante` explains bands, formulas, methodology and limitations; `profesional` summarizes sources, dates, coverage, uncertainty and hypotheses requiring verification. The evidence is the same in all three modes.

Gemini is requested to return JSON matching a strict Pydantic schema. TerraVida then validates required fields, evidence keys, numerical claims, units and prohibited statements outside the model. Rounded values are accepted only through explicit, limited tolerances and only when the number matches one clearly associated fact. Unsupported diagnoses, causes, local-rain claims, treatments, doses, invented sources and claims about non-integrated layers are rejected.

Gemini HTTP 429 and 503 responses receive limited incremental retries. If the provider remains unavailable, returns invalid JSON or fails validation, TerraVida records the safe error and returns a clearly labelled deterministic fallback. The frontend never presents that fallback as Gemini.

Every question receives a `query_id` and records `analysis_id`, plot, geometry version, requested provider, actual provider, call status, validation status, latency, evidence keys, response and a sanitized provider error. API keys and tokens are not persisted. This is the central AI-for-social-good argument: the model explains evidence, while the scientific calculations, evidence boundaries and safety checks remain controlled by TerraVida.

## Territorial layers

Copernicus DEM GLO-30 is integrated for parcel-level topographic context. TerraVida can calculate elevation statistics, derived slope, mean aspect, relief, valid coverage, resolution, source and limitations. It is a digital surface model and does not by itself prove soil quality, erosion, drainage, water availability or agricultural suitability.

MapBiomas land cover, roads, rivers, soils, geology and hydrogeology are catalogued sources or future candidates, not current analysis inputs. They must not be described as integrated until an official file has been downloaded, validated, clipped to the parcel and used to calculate traceable statistics.

When available, TerraVida also identifies the parcel's municipality and department from the complete geometry using the DANE MGN 2024 Municipality layer. If the parcel touches or crosses a boundary, it is reported as ambiguous; no location is invented from the parcel name.

## Fires and exports

The fire module compares two Sentinel-2 L2A periods using B08 and B12 and calculates NBR, dNBR, RdNBR and RBR. It is not a real-time alert and does not confirm a fire by itself.

Persisted analyses can export CSV and PDF. Raster exports are available only when the corresponding artifacts exist. NDVI, GNDVI, NDRE and EVI exports are thematic maps. An RGB true-colour image uses B04 red, B03 green and B02 blue and is clipped to the parcel only when those bands were stored for that analysis.

## Responsible use and limitations

- Vegetation indices are not disease, nutrition, irrigation or overall crop-health diagnoses.
- A spectral change does not prove its cause.
- NASA POWER is regional meteorological context, not a parcel measurement or local forecast.
- VCI and anomalies remain unavailable when comparable history is insufficient.
- Resolution, clouds, date, geometry and valid coverage affect the result.
- A territorial layer does not automatically establish productive suitability.
- TerraVida does not replace field inspection or technical assistance.

## Data sources

- [Copernicus Sentinel-2](https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2)
- [AWS Earth Search STAC](https://earth-search.aws.element84.com/v1)
- [NASA POWER documentation](https://power.larc.nasa.gov/docs/)
- [Copernicus DEM](https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM)
- [MapBiomas Colombia](https://colombia.mapbiomas.org/)
- [IGAC open geospatial data](https://www.igac.gov.co/datos-abiertos/datos-abiertos-geoespaciales)
- [OpenStreetMap](https://www.openstreetmap.org/)

Catalogued sources do not automatically participate in an analysis. TerraVida records source status and limitations explicitly.

## Run locally

```powershell
cd frontend
npm install
npm run dev
```

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --reload
```

Never commit `.env`, API keys, private credentials, local databases or generated caches. See the scientific documentation under `docs/`.

## Scientific documentation

See [SCIENTIFIC_METHODOLOGY.md](docs/SCIENTIFIC_METHODOLOGY.md), [GEOSPATIAL_SOURCES.md](docs/GEOSPATIAL_SOURCES.md), [TERRITORIAL_PHASE2_INCREMENT1.md](docs/TERRITORIAL_PHASE2_INCREMENT1.md) and [ASSISTANT_LOCAL_SETUP.md](docs/ASSISTANT_LOCAL_SETUP.md).

## ForgeHacks delivery overview

TerraVida primarily fits **AI for Social Good**: it helps smallholder farmers access understandable satellite evidence and decide what to check in the field. ForgeHacks weights real-world impact, technical implementation and AI use, innovation, execution, and presentation equally. The public submission materials are prepared in [DEVPOST_SUBMISSION.md](DEVPOST_SUBMISSION.md), with the demo flow in [DEMO_SCRIPT.md](DEMO_SCRIPT.md) and the system blueprint in [ARCHITECTURE.md](ARCHITECTURE.md). See the [official rules and judging criteria](https://forgehacks-december-2026.devpost.com/rules).

### AI-use statement

TerraVida's AI receives calculated, persisted facts rather than inventing observations. Gemini writes contextual explanations; the validator checks schema, figures, dates, priority and supported facts. If the provider fails, the interface labels a deterministic alternative. The demo must show this distinction and must not present a template as generative AI.

## Uso de inteligencia artificial y asistencia de programación

Durante el desarrollo de TerraVida se utilizó **OpenAI Codex** como herramienta de asistencia de programación. Codex apoyó la exploración del código existente, la propuesta e implementación de cambios acotados, la identificación de errores, la preparación de pruebas y la revisión de documentación técnica.

El uso de Codex fue supervisado por el desarrollador, quien definió los objetivos, orientó las modificaciones, revisó los resultados y ejecutó las verificaciones. Las decisiones científicas —reglas de prioridad, límites de calidad, validación contra alucinaciones y manejo de datos faltantes— fueron definidas por el desarrollador y no delegadas a la IA.

La asistencia de programación no sustituye la responsabilidad del desarrollador sobre el código, las decisiones de diseño ni el funcionamiento del proyecto. Las funcionalidades deben evaluarse según su implementación real y las pruebas disponibles: 129 pruebas backend aprobadas y verificaciones de integración con datos reales de Sentinel-2 sobre café en Chinchiná, Caldas.

- **Herramienta de asistencia de programación:** OpenAI Codex
- **Proveedor:** OpenAI
- **Documentación:** [OpenAI Codex](https://openai.com/codex/)

Gemini 2.5 Flash-Lite se utiliza dentro de la aplicación como proveedor de explicaciones en lenguaje natural para el Módulo 3. No es una herramienta de asistencia de programación, sino un componente del producto. Su salida pasa por el validador determinista antes de mostrarse al usuario.

## Gobernanza de ingeniería y gestión de decisiones — Prelint

Prelint se utiliza como una herramienta complementaria de gobernanza de ingeniería y contexto arquitectónico. Su función es ayudar al equipo a mantener coherencia entre las decisiones técnicas, el código, la documentación, las revisiones y el roadmap; no es un componente del pipeline geoespacial ni del asistente que usa el productor.

### Integración de trabajo

- **GitHub:** el repositorio `cd7-gis/terravid` se vinculó con Prelint para apoyar el flujo externo de revisión de pull requests, según la configuración disponible en la aplicación.
- **Codex mediante MCP:** se registró el servidor MCP de Prelint en `https://app.prelint.com/mcp` y la gestión depende de la autenticación y permisos configurados fuera de este repositorio. No se guardan credenciales ni registros privados de Prelint en el código fuente.

### Qué ayudó a organizar

La gobernanza de decisiones ayudó a separar fuentes geoespaciales integradas de fuentes únicamente catalogadas, aclarar los contratos de `/explicar` y `/analisis/{analysis_id}/preguntar`, distinguir `auditoria_id` de `query_id`, documentar las limitaciones regionales de NASA POWER y depurar afirmaciones que no tenían evidencia suficiente. También permitió mantener separadas las capacidades implementadas, las capacidades parciales y las ideas del roadmap.

Prelint contribuye a que arquitectura, implementación y documentación no se contradigan silenciosamente. La revisión de pull requests sigue siendo un punto de control del equipo, pero Prelint no reemplaza los tests, GitHub, Codex, la revisión humana ni la validación científica.

### Límites y responsabilidad

Prelint no escribió ni modificó el código de TerraVida, no ejecutó las pruebas automatizadas, no verificó científicamente los resultados satelitales y no garantiza que el software esté libre de errores. Una decisión registrada externamente tampoco demuestra por sí sola que una funcionalidad esté implementada. El desarrollador debe comprobar cada afirmación contra el código, las pruebas, los datos y la experiencia real de la aplicación.

## AI coding assistance and product AI

During TerraVida's development, **OpenAI Codex** was used as a programming-assistance tool for code exploration, scoped implementation, error investigation, test preparation and technical documentation review.

Codex use was supervised by the developer. The developer defined the objectives, guided changes, reviewed outputs and ran the verification steps. Scientific decisions—priority rules, quality limits, anti-hallucination validation and missing-data handling—were defined by the developer rather than delegated to the coding assistant.

The coding assistant does not replace developer responsibility for the code, design decisions or product behavior. The project should be evaluated through its actual implementation and available evidence: 129 backend tests passed and integration checks were performed with real Sentinel-2 data for coffee in Chinchiná, Caldas.

- **Programming-assistance tool:** OpenAI Codex
- **Provider:** OpenAI
- **Documentation:** [OpenAI Codex](https://openai.com/codex/)

Gemini 2.5 Flash-Lite is used inside TerraVida as the natural-language explanation provider for Module 3. It is a product component, not a programming-assistance tool. Its output is passed through the deterministic validator before it is shown to users.

## Engineering Governance and Decision Management with Prelint

Prelint was used as an external engineering-governance and architectural-context layer during TerraVida's development. It helped the team inspect pending decisions, identify contradictions and keep the architecture, implementation, documentation and roadmap aligned. Prelint is not part of TerraVida's geospatial analysis pipeline and is not the AI assistant exposed to producers.

### 1. Integration Architecture

TerraVida used two independent Prelint integrations:

- **GitHub App:** the `cd7-gis/terravid` repository was connected to Prelint so that its engineering context could participate in the pull-request review workflow, according to the application's external configuration.
- **Codex through MCP:** Prelint was registered as an MCP server at `https://app.prelint.com/mcp`. OAuth authentication and the permissions `prelint:read`, `prelint:write` and `offline_access` were configured outside this repository. No credentials or private Prelint records are committed here.

The GitHub integration supports repository review. The MCP integration allows an engineering agent to consult and manage the project's decision context, subject to the permissions available in the external service. They have different responsibilities and should not be treated as the same integration.

### 2. GitHub and MCP Integration

The integration was used as a development-governance workflow rather than as an automatic code-generation system. The team connected the repository, enabled the external review path and consulted the decision context from Codex. Decisions were then checked against TerraVida's source code, schemas, tests and documentation before being kept, replaced or rejected.

### 3. Decision Discovery and Contradiction Resolution

Prelint exposed pending decisions and contradictions in the project's engineering knowledge. They were reviewed manually instead of being accepted or rejected automatically.

One important contradiction concerned geospatial sources. Copernicus DEM GLO-30 is integrated for parcel-level topographic statistics, while Landsat, MapBiomas, roads, rivers, soils, geology and hydrogeology are currently catalogued sources rather than active analysis layers. These statements are compatible once “catalogued” and “integrated” are treated as different states.

Another contradiction concerned the assistant API. The implementation review established that:

- `POST /explicar` receives `analysis_id` and `idioma`, retrieves the persisted analysis, builds the evidence context in the backend and records an `auditoria_id`.
- `POST /analisis/{analysis_id}/preguntar` receives the user question, language, audience and optional `fire_analysis_id`, and records a `query_id` for the conversational request.
- The producer, student and professional audiences belong to `/preguntar`; they must not be attributed to `/explicar`.

### 4. Engineering Decisions Reviewed

The review covered the following areas:

- **Scientific and geospatial sources:** Sentinel-2 L2A is used as satellite evidence; Sentinel-1 RTC is an optional radar backup; Copernicus DEM GLO-30 provides topographic context; DANE MGN 2024 provides administrative context; NASA POWER provides regional meteorological context. Esri and Leaflet support mapping and visualisation, not parcel-level scientific evidence by themselves.
- **Source status:** catalogued sources are not presented as integrated sources unless they participate in the calculation pipeline.
- **Scientific limits:** NASA POWER is regional context, not a direct parcel rainfall measurement. Satellite indices require field interpretation and do not independently diagnose disease, irrigation need or agronomic cause.
- **Implemented versus planned work:** field validation with smallholder producers, broader crops and languages, institutional expansion, historical scaling and additional territorial layers remain distinct from the features currently implemented.
- **Unsupported claims:** a general statement that 30–60 candidate scenes are usual over 24 months was rejected because no reproducible query supported that range. It was not kept as a project fact.
- **Traceability:** integration tests, external-provider checks, simulated responses, local evidence and human field validation were kept as different types of evidence.

### 5. Decision Validation Workflow

Each decision followed this engineering workflow:

1. Identify the claim, contradiction or pending decision.
2. Determine which TerraVida component it affects.
3. Compare it with the implementation, schemas, tests and documentation.
4. Classify it as contradictory, complementary, obsolete or insufficiently supported.
5. Keep both decisions, replace an obsolete decision, accept a supported decision or reject an unproven claim.
6. Review the resulting decision state for consistency with the current product.

This process turned scattered or potentially conflicting context into decisions that better reflect the actual TerraVida implementation.

### 6. Final Governance State

The project owner reviewed the pending decisions in Prelint and left the visible panel without pending items. That final state is evidence of the status shown during the review, not a complete historical record and not a count of accepted, replaced or rejected decisions. The decision records remain in the external Prelint platform unless exported files are added to the repository.

Final Prelint status evidence:

![Prelint — final status with no pending alerts](docs/screenshots/prelint-all-clear.png)

### 7. Engineering Value

Prelint adds value by preserving architectural decisions outside the transient context of an agent conversation, making previous decisions available for later review, reducing contradictions between agents, documentation and code, and distinguishing technical facts, current constraints, active decisions and future plans. It can also help pull-request reviews consider previously established engineering context.

It is a governance aid, not an automatic coherence guarantee. The team must continue to verify decisions against the repository, tests, data and the running application.

### 8. Scope and Limitations

Prelint did not implement TerraVida features, replace automated tests, execute or scientifically validate satellite analyses, certify index accuracy, replace code review or replace human judgment. An accepted Prelint decision does not prove that a feature is implemented. The GitHub App and MCP integrations have different responsibilities, and the external platform does not replace the repository's source of truth.

### Instalación rápida

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn main:app --port 8000
```

En otra terminal:

```powershell
cd frontend
npm install
npm run dev
```

Variables principales: `VITE_API_URL=http://127.0.0.1:8000`, `GEMINI_API_KEY` como secreto local, `GEMINI_ENABLED=true`, `LLM_PROVIDER=gemini` y `SQLITE_PATH=./terravid.sqlite3`. Nunca se publican las claves reales.

### Ejemplo reproducible de Naranjal

El artefacto guardado de `naranjal_demo_02` registra NDVI medio `0.811336...`, 100% de píxeles válidos y calidad `suficiente`. El ejemplo completo está en `backend/docs/respuesta_final.json`. La evidencia guardada de `/explicar` debe leerse con honestidad: el archivo disponible registra fallback por HTTP 404 de Gemini; por tanto, `origen=gemini` y `validacion=accepted` quedan **NO VERIFICADOS** en ese artefacto y no se presentan como resultado real.

### Limitaciones conocidas y trabajo futuro

- NASA POWER aporta contexto regional de aproximadamente 50–55 km, no una medición exacta de la parcela.
- VCI y anomalías requieren un histórico comparable suficiente.
- La interpretación debe contrastarse con observación de campo y asistencia técnica.
- MapBiomas, vías, ríos, suelos, geología e hidrogeología siguen siendo fuentes catalogadas, no capas activas del análisis.
- El siguiente paso de producto es desplegar una demo pública y ejecutar una prueba E2E visible con Gemini real, conservando `analysis_id`, `query_id`, proveedor, validación y auditoría.
