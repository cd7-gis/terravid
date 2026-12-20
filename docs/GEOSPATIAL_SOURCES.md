# Catálogo inicial de fuentes geoespaciales

## Estado de esta fase

Esta es la **Fase 1: inventario y catálogo**. El endpoint `GET /fuentes-geoespaciales` describe fuentes candidatas, pero ninguna participa todavía en `POST /analizar` ni en las respuestas del asistente. No se presentan capas visuales como evidencia científica hasta que exista un conector probado y estadísticas calculadas sobre la geometría activa.

| Fuente | Uso previsto | Estado | Restricción principal |
| --- | --- | --- | --- |
| MapBiomas Colombia | Cobertura, uso y cambios históricos | Catalogada, no integrada | 30 m; no identifica automáticamente el cultivo y puede ser insuficiente para predios pequeños. |
| IGAC | Suelos, relieve, hidrografía y cartografía oficial | Catalogada, no integrada | Escala y fecha varían por producto; una unidad de suelo no sustituye laboratorio. |
| Copernicus DEM GLO-30 | Elevación y derivados topográficos | Catalogada, no integrada | Es un modelo de superficie; no es topografía predial local. |
| IDEAM | Hidrología, meteorología, cuencas y estaciones | Candidata por verificar | Debe comprobarse producto, cobertura, fecha y método de consulta. |
| Servicio Geológico Colombiano | Geología e hidrogeología | Candidata por verificar | Potencial hidrogeológico regional no equivale a agua disponible en la parcela. |
| OpenStreetMap | Vías y caminos como contexto de accesibilidad | Candidata por verificar | Cobertura y actualidad son variables; no informa transitabilidad. |

## Qué falta antes de la Fase 2

1. Elegir un producto concreto por fuente, no solo la institución.
2. Verificar acceso real, licencia, cobertura de Chinchiná y sistema de referencia.
3. Definir recorte por geometría activa, control de CRS, NoData y resolución.
4. Implementar estadísticas zonales con trazabilidad y pruebas.
5. Persistir fuente, versión, fecha, parámetros, cobertura válida y errores.

## English

This is **Phase 1: inventory and catalog**. `GET /fuentes-geoespaciales` describes candidate sources, but no source participates yet in `POST /analizar` or assistant responses. A visual layer will not be presented as scientific evidence until a tested connector and parcel-level statistics exist.

The same sources and limitations listed above apply. Before Phase 2, TerraVida must select a concrete product per institution, verify access, license, coverage, CRS and resolution, then implement tested parcel-based zonal statistics and traceable provenance.
