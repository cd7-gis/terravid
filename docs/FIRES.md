# Análisis de cambios asociados a incendios

## Estado

Disponible con limitaciones mediante `POST /incendios/analizar`. El módulo consulta dos periodos Sentinel-2 L2A en AWS Earth Search, lee B08 (NIR) y B12 (SWIR2), los alinea a una cuadrícula de 20 m y calcula NBR pre, NBR post, dNBR, RdNBR y RBR. El resultado queda persistido con un identificador propio y una versión geométrica de parcela.

No es una alerta en tiempo real y no confirma incendios. Un cambio espectral puede deberse también a suelo, humedad, sombras, fenología, nubes o diferencias de adquisición. Requiere verificación de campo o una fuente oficial.

## Convenciones

- `NBR = (NIR - SWIR2) / (NIR + SWIR2)` con NIR=B08 y SWIR2=B12.
- `dNBR = NBR_pre - NBR_post`.
- `RdNBR = dNBR / sqrt(abs(NBR_pre / 1000))`; la división por 1000 es parte explícita de esta convención y se invalida un denominador cercano a cero.
- `RBR = dNBR / (NBR_pre + 1.001)`.

NBR tiene rango `[-1, 1]` bajo reflectancias no negativas y denominador positivo. dNBR puede llegar teóricamente a `[-2, 2]` bajo esos supuestos. RdNBR y RBR no se presentan con un rango universal. No se aplican umbrales de severidad porque no se ha incorporado una clasificación calibrada por ecosistema y fuente bibliográfica.

## Fuentes no conectadas

No hay integración activa de Landsat ni de focos de calor externos. Sentinel-1 se conserva como evidencia radar del Módulo 2, pero no se mezcla con estos índices ópticos.

## English

`POST /incendios/analizar` is available with limitations. It compares two Sentinel-2 L2A periods from AWS Earth Search using B08 and B12 at a 20 m processing grid and calculates NBR pre/post, dNBR, RdNBR and RBR. It is not a real-time alert and does not confirm a fire; field or official-source verification is required. Landsat and external thermal-hotspot feeds are not connected. No severity thresholds are presented.
