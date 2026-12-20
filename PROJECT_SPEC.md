# Alcance vigente

TerraVida Colombia seguirá cuatro módulos. Este repositorio contiene el Módulo 2 y partes operativas de los módulos 3 y 4; el estado de cada función debe verificarse en el README y en las pruebas, no inferirse solo por la existencia de un endpoint.

## Restricción de infraestructura

Google Earth Engine queda fuera del MVP porque requiere un proyecto y una cuenta con permisos que no están disponibles en este entorno. No se simula su comportamiento.

## Módulo 1 y estado actual

- Configuración por entorno.
- FastAPI.
- Catálogo STAC público de AWS Earth Search (Planetary Computer queda como opción configurable).
- NASA POWER como fuente meteorológica sin credencial.
- SQLite local como almacenamiento inicial.
- Cliente Mistral opcional, con presupuesto máximo de salida configurable.
- `/health` y `/ready`.

## English

TerraVida is a Colombian agricultural observation platform. The current repository contains FastAPI configuration, public STAC and NASA POWER access, local SQLite persistence, optional LLM explanation, `/health` and `/ready`. Google Earth Engine is outside the MVP because paid/project permissions are unavailable and its behaviour is not simulated. Scope, external checks and module status must be read as implementation evidence, not as a promise that every catalogued source is integrated.

