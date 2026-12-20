# Plan de pruebas

## Módulo 1 completado

- `/health` responde sin red.
- `/ready` informa dependencias sin sondearlas por defecto.
- La configuración de Mistral ausente no rompe el arranque.
- El almacenamiento local se inicializa.
- `/ready` no ejecuta sondas externas.
- Las comprobaciones administrativas actualizan estado y fecha solo con llamada explícita.
- Adaptadores STAC, NASA POWER y Mistral se prueban con mocks.

## Pendiente

La prioridad, Mistral, interfaz y modo offline pertenecen a módulos posteriores.

Las pruebas reales de proveedores deben vivir en una suite `integration` separada y ejecutarse solo bajo solicitud explícita. Nunca forman parte del conjunto unitario automático.

## Evidencia externa proporcionada por el propietario

- **VERIFICADO — Planetary Computer STAC:** consulta anónima exitosa; devolvió 5 escenas Sentinel-2 L2A. Primera escena: `S2B_MSIL2A_20241228T152659_R025_T18NVL_20241228T190651`.
- **VERIFICADO — NASA POWER:** respuesta HTTP 200 para `PRECTOTCORR`, periodo 2024-01-01 a 2024-01-31; devolvió 31 días.
- **PENDIENTE CERRADO:** firma y lectura de activo Sentinel-2, verificada posteriormente por el propietario.
- **PENDIENTE CERRADO:** llamada real de Mistral, verificada posteriormente por el propietario. La clave no se rotó ni se almacenó en el repositorio.

Estas evidencias iniciales fueron ampliadas con las verificaciones posteriores documentadas abajo.

### Evidencia posterior reportada por el propietario

- **VERIFICADO — descarga Sentinel-2:** activo `S2B_...`, B04 firmado, raster `10980x10980`, CRS `EPSG:32618`.
- **VERIFICADO — Mistral real:** HTTP 200, modelo `ministral-8b-2512`, contenido `ok`. La clave no se almacena en el repositorio.

La evidencia fue ejecutada en la máquina del propietario y se refleja sin secretos en `backend/verification_state.json`.

## Módulo 2

- Validación de Polygon/MultiPolygon, anillos cerrados, Colombia y área EPSG:9377.
- Límites configurados: 0.1 ha mínimo y 500 ha máximo; una geometría fuera de rango es geométricamente válida pero se rechaza con error explicativo.
- Índices NDVI, GNDVI, NDRE y EVI con máscara SCL y resoluciones nativas documentadas.
- Histórico insuficiente devuelve VCI y anomalía como `null`.
- NASA POWER informa ventanas, días esperados/disponibles/faltantes y no suma periodos incompletos.
- Sentinel-1 mantiene VV/VH y cambios por separado en dB.
- Caché SQLite con hash geométrico normalizado, parámetros científicos, versión y TTL de 24 horas.

### Correcciones verificadas unitariamente

- **VERIFICADO:** búsqueda histórica separa el límite de sondas (`STAC_MAX_ITEMS=5`) del análisis (`ANALYSIS_MAX_ITEMS=100`), usa `eo:cloud_cover < 80` configurable y agrega margen geométrico de 100 m. El conteo distingue candidatas STAC de observaciones válidas tras SCL.
- **VERIFICADO:** precipitación acepta cobertura igual o superior al 80%, suma únicamente días disponibles y devuelve metadatos de días esperados/disponibles/faltantes; por debajo de 80% devuelve `null`.
- **NO VERIFICADO:** nueva integración real de `/analizar` para `naranjal_demo_02` después de estos cambios; requiere ejecución desde la máquina con acceso a Planetary Computer y NASA POWER.

## Módulo 3

- P01–P08: reglas deterministas de prioridad.
- V01–V09: esquema, cifras, fechas, referencias, contenido prohibido, consistencia e idioma.
- F01–F06: explicación válida, reintento, fallback por fallo/timeout/401 y auditoría SQLite.
- Las pruebas reales de Mistral permanecen separadas y no se ejecutan automáticamente.

## Rendimiento de `/analizar`

- **VERIFICADO unitariamente:** `ANALYSIS_MAX_ITEMS`, `limit=250`, reintentos STAC, workers configurables, timeout por activo y niveles de overview quedan configurados en el adaptador.
- **NO VERIFICADO:** tiempo real posterior al fix en `naranjal_demo_02`; requiere medición desde la máquina del propietario.
- **NO VERIFICADO:** ausencia de `NotGeoreferencedWarning` en una descarga real; el lector rechaza datasets sin CRS o transform válidos antes de enmascarar.

## English

This plan separates unit, integration, external-service and browser checks. Results must be classified as VERIFIED, FAILED, NOT VERIFIED or NOT APPLICABLE. The current code has backend unit coverage and a successful frontend build, but the live `naranjal_demo_02` timing and a real browser/provider run remain explicit integration evidence, not assumptions. The STAC adapter, cache isolation, native 10 m/20 m grids and SCL quality mask are covered by regression tests. External probes remain opt-in and are never silently replaced by simulated success.

