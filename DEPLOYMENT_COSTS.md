# Costos y límites del MVP

La arquitectura inicial evita GEE y no requiere tarjeta para el catálogo STAC público, NASA POWER o SQLite local. Esto no constituye una garantía de disponibilidad o de ausencia de cambios en las políticas de los proveedores.

Controles implementados en el Módulo 1:

- timeout de red configurable;
- máximo de resultados STAC configurable;
- no hay consultas externas automáticas al iniciar;
- Mistral es opcional y su salida máxima está limitada;
- persistencia local sin servicio de pago.

Antes de producción deberán añadirse caché por parámetros, rate limiting por usuario y monitoreo de cuotas.

