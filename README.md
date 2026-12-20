# TerraVida

## Understand your land. Adapt to a changing climate.

TerraVida acerca observaciones satelitales y contexto climático a pequeños productores, ayudándoles a comprender cambios en sus terrenos y priorizar inspecciones de campo. La herramienta no sustituye al agricultor, la asistencia técnica ni el conocimiento local.

## El problema y la propuesta

Interpretar índices de vegetación, nubosidad y precipitación puede ser difícil sin herramientas geoespaciales. TerraVida convierte esos datos en indicadores comprensibles, una prioridad explicada y una orientación preventiva. Su propósito es apoyar la observación responsable del territorio agrícola colombiano, con énfasis inicial en caficultores y pequeños productores.

**Beneficio potencial:** menor barrera para consultar información territorial y preparar una inspección. No se presenta como impacto demostrado en comunidades: todavía no existe una evaluación formal con usuarios ni validación agronómica de campo.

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

Implementado: mapa y delimitación GeoJSON, análisis Módulo 2, prioridad y explicación Módulo 3, validaciones, fallback, bilingüismo, panel de indicadores, AgroTIPs, fuentes y rutas informativas.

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

Los análisis con artefactos raster disponibles pueden exportarse como PNG o GeoTIFF; todos los resultados persistidos pueden generar CSV y PDF. Las exportaciones se solicitan mediante `analysis_id` y se descargan desde el backend. Consulta la [documentación de exportaciones](docs/EXPORTS.md) para los endpoints y limitaciones.

## ForgeHacks December 2026 — Development Contribution

Durante esta intervención se mejoraron la presentación del producto, la navegación del frontend, la delimitación de parcelas, la explicación de indicadores, el catálogo AgroTIPs, las rutas informativas, las fuentes y la comunicación de impacto y limitaciones. No se modificaron los cálculos geoespaciales, los contratos API, el motor de prioridades ni el validador.
