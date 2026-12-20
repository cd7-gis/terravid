# Datos y archivos geoespaciales

## Disponible

La aplicación dispone de `POST /geodatos` y de la página **Datos geoespaciales** para cargar un archivo y consultar su inventario. Se verifican GeoJSON, GeoTIFF/TIFF y se identifican PNG/JPEG como imágenes visuales sin georreferenciación. ZIP se descomprime en un directorio aislado después de validar rutas, enlaces simbólicos, cantidad de archivos, tamaño total y ratio de compresión. Los componentes `.shp`, `.shx` y `.dbf` se marcan como conjunto incompleto si falta alguno.

Rasterio es la única biblioteca especializada reutilizada en esta fase para inspeccionar rásteres. Fiona, GeoPandas, Pillow y rio-cogeo no están instaladas; por eso no se anuncian conversiones vectoriales, creación de COG ni edición de imágenes.

## No disponible todavía

No se reproyectan, recortan ni convierten archivos automáticamente. No se añaden capas de usuario al mapa y no se presenta un PNG/JPEG como capa geográfica. Los originales permanecen aislados y el inventario comunica el estado de procesamiento.

## English

The **Geospatial data** page and `POST /geodatos` upload a file and return an inventory. GeoJSON and GeoTIFF/TIFF are inspected; PNG/JPEG are identified as visual images without georeferencing. ZIP extraction validates traversal paths, symlinks, file count, total uncompressed size and compression ratio. Vector and raster transformations, COG creation and user-layer map display are not advertised because the required optional libraries are not installed.
