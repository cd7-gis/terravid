const references = [
  { label: "Rouse et al. (1974) — NASA CR-144661", url: "https://ntrs.nasa.gov/citations/19750020419" },
  { label: "Tucker (1979) — Remote Sensing of Environment 8(2), 127–150", url: "https://doi.org/10.1016/0034-4257(79)90013-0" },
  { label: "Huete (1988) — A Soil-Adjusted Vegetation Index", url: "https://doi.org/10.1016/0034-4257(88)90106-X" },
  { label: "Huete et al. (2002) — MODIS vegetation indices", url: "https://doi.org/10.1016/S0034-4257(02)00096-2" },
  { label: "Copernicus Sentinel-2 mission", url: "https://sentinel.esa.int/web/sentinel/missions/sentinel-2" },
  { label: "Copernicus Data Space — Sentinel-2", url: "https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2" },
  { label: "MapBiomas Colombia — cobertura y uso del suelo", url: "https://colombia.mapbiomas.org/iniciativas-y-productos/cobertura-y-uso-del-suelo/" },
  { label: "IGAC — datos abiertos geoespaciales", url: "https://www.igac.gov.co/datos-abiertos" },
  { label: "Copernicus DEM — documentación del modelo global", url: "https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM" },
  { label: "IDEAM — información hidrológica y meteorológica", url: "https://www.ideam.gov.co/" },
  { label: "Servicio Geológico Colombiano — geología e hidrogeología", url: "https://www.sgc.gov.co/" },
];

export const methodologyContent = {
  es: {
    eyebrow: "TerraVida · método científico",
    title: "Índices espectrales y metodología",
    intro: "TerraVida transforma reflectancias de Sentinel-2 en indicadores temáticos. Estos valores describen una respuesta espectral observada; no son diagnósticos agronómicos ni sustituyen la visita al cultivo.",
    basicsTitle: "Cómo se obtiene un indicador",
    basics: ["Sentinel-2 aporta bandas espectrales de distinta resolución espacial.", "Las bandas se escalan a reflectancia dividiendo los valores de entrada entre 10 000.", "Se excluyen clases SCL 0, 1, 3, 8, 9, 10 y 11; las clases 4, 5, 6 y 7 no se excluyen automáticamente.", "Las bandas se alinean en la cuadrícula de procesamiento y los valores no finitos o divisiones por cero se convierten en NoData.", "La resolución efectiva depende del área y queda registrada en cada análisis; remuestrear no crea nueva información espacial."],
    implemented: "Indicadores implementados",
    notImplemented: "SAVI no está implementado en TerraVida y no se muestra como resultado.",
    variable: "Variables",
    bands: "Bandas y resolución",
    interpretation: "Interpretación responsable",
    limitations: "Limitaciones",
    rangesTitle: "Rango matemático e interpretación",
    references: "Referencias",
    ranges: {
      NDVI: "Bajo reflectancias no negativas y denominador positivo, el rango matemático es −1 a 1. Negativo significa mayor respuesta relativa del rojo; cerca de cero significa respuestas parecidas, no ausencia absoluta de vegetación.",
      GNDVI: "Bajo las mismas condiciones, el rango matemático es −1 a 1. Describe contraste NIR-verde; no es un umbral universal de vigor.",
      NDRE: "Con reflectancias no negativas y denominador positivo, el rango matemático es −1 a 1. Su lectura depende especialmente de resolución, máscara y fecha.",
      EVI: "No tiene un límite universal −1 a 1 para esta formulación. Un denominador cercano a cero puede producir valores negativos o superiores a 1 y exige revisar los datos.",
      VCI: "Si el NDVI está entre el mínimo y máximo histórico, el resultado queda entre 0 y 100. Puede salir de ese intervalo si la observación está fuera del historial; sin historia suficiente queda NoData.",
    },
    items: [
      { name: "NDVI", full: "Índice de vegetación de diferencia normalizada", formula: "NDVI = (NIR − Red) / (NIR + Red)", variables: "NIR = B08; Red = B04. La división es adimensional y se invalida si el denominador es cero.", bands: "Sentinel-2 B08 (10 m nativos) y B04 (10 m nativos). Se calculan en la cuadrícula de 10 m cuando la resolución efectiva del análisis es 10 m.", interpretation: "Ayuda a describir contraste entre la respuesta del infrarrojo cercano y del rojo, relacionado con la vegetación observada.", limitations: "Puede verse afectado por suelo expuesto, agua, sombras, atmósfera, nubosidad, fecha, fenología y mezcla de coberturas. El rango matemático ideal es aproximadamente −1 a 1, pero no es un umbral universal de salud." },
      { name: "GNDVI", full: "Índice de vegetación de diferencia normalizada verde", formula: "GNDVI = (NIR − Green) / (NIR + Green)", variables: "NIR = B08; Green = B03. Es adimensional y se invalida si el denominador es cero.", bands: "Sentinel-2 B08 y B03, ambas nativas de 10 m. Usa la misma cuadrícula de procesamiento que NDVI.", interpretation: "Complementa la lectura de vegetación usando la respuesta en la banda verde.", limitations: "No debe interpretarse aislado. Su respuesta depende de cobertura, estructura del dosel, suelo, atmósfera, fecha y calidad de la escena." },
      { name: "NDRE", full: "Índice de diferencia normalizada del borde rojo", formula: "NDRE = (NIR estrecho − RedEdge) / (NIR estrecho + RedEdge)", variables: "NIR estrecho = B8A; RedEdge = B05. La fórmula implementada usa específicamente B8A y B05.", bands: "Sentinel-2 B8A y B05, nativas de 20 m. La salida usa la resolución efectiva registrada y puede implicar remuestreo; no equivale a obtener detalle nuevo.", interpretation: "Aporta contraste entre infrarrojo cercano estrecho y borde rojo para observar variaciones espectrales de la vegetación.", limitations: "La comparación depende de resolución, máscara SCL, fecha, estructura del cultivo, suelo y atmósfera. No es un diagnóstico de nitrógeno, enfermedad o riego." },
      { name: "EVI", full: "Índice de vegetación mejorado", formula: "EVI = 2.5 × (NIR − Red) / (NIR + 6 × Red − 7.5 × Blue + 1)", variables: "NIR = B08; Red = B04; Blue = B02. Los coeficientes y el término constante son los usados por el código.", bands: "Sentinel-2 B08, B04 y B02, nativas de 10 m. Se calcula en la cuadrícula de 10 m cuando corresponde a la resolución efectiva.", interpretation: "Complementa índices normalizados incorporando la banda azul y coeficientes de corrección de fondo y atmósfera de la formulación EVI.", limitations: "Los coeficientes no eliminan las limitaciones de reflectancia, atmósfera, suelo, saturación, fecha o calidad. No debe usarse como umbral universal." },
      { name: "VCI", full: "Índice de condición de la vegetación", formula: "VCI = 100 × (NDVI actual − NDVI mínimo histórico) / (NDVI máximo histórico − NDVI mínimo histórico)", variables: "Se calcula por píxel a partir del NDVI actual y observaciones históricas comparables; requiere al menos 12 observaciones históricas válidas.", bands: "No es una banda adicional. Usa NDVI derivado de Sentinel-2 y conserva la resolución del procesamiento.", interpretation: "Compara el NDVI actual con el mínimo y máximo históricos disponibles para el mismo píxel.", limitations: "Si no hay suficientes observaciones o el rango histórico es cero, el píxel queda como NoData y el promedio puede ser null. No representa por sí solo una condición agronómica absoluta." },
    ],
  },
  en: {
    eyebrow: "TerraVida · scientific method",
    title: "Spectral indices and methodology",
    intro: "TerraVida transforms Sentinel-2 reflectance into thematic indicators. These values describe an observed spectral response; they are not agronomic diagnoses and do not replace a field visit.",
    basicsTitle: "How an indicator is produced",
    basics: ["Sentinel-2 provides spectral bands with different native spatial resolutions.", "Input values are scaled to reflectance by dividing them by 10,000.", "SCL classes 0, 1, 3, 8, 9, 10 and 11 are excluded; classes 4, 5, 6 and 7 are not automatically excluded.", "Bands are aligned to the processing grid and non-finite values or zero denominators become NoData.", "Effective resolution depends on plot area and is recorded in each analysis; resampling does not create new spatial information."],
    implemented: "Implemented indicators", notImplemented: "SAVI is not implemented in TerraVida and is not shown as a result.", variable: "Variables", bands: "Bands and resolution", interpretation: "Responsible interpretation", limitations: "Limitations", rangesTitle: "Mathematical range and interpretation", references: "References",
    ranges: {
      NDVI: "With non-negative reflectance and a positive denominator, the mathematical range is −1 to 1. Negative means relatively stronger red response; near zero means similar responses, not absolute absence of vegetation.",
      GNDVI: "Under the same conditions, the mathematical range is −1 to 1. It describes NIR-green contrast; it is not a universal vigor threshold.",
      NDRE: "With non-negative reflectance and a positive denominator, the mathematical range is −1 to 1. Interpretation depends particularly on resolution, masking and date.",
      EVI: "This formulation has no universal −1 to 1 limit. A denominator near zero can produce negative or above-1 values and requires data review.",
      VCI: "If NDVI lies between its historical minimum and maximum, the result is between 0 and 100. It can leave that interval outside the historical range; insufficient history becomes NoData.",
    },
    items: [
      { name: "NDVI", full: "Normalized Difference Vegetation Index", formula: "NDVI = (NIR − Red) / (NIR + Red)", variables: "NIR = B08; Red = B04. The ratio is dimensionless and invalid when the denominator is zero.", bands: "Sentinel-2 B08 and B04, natively 10 m. It uses the 10 m grid when the analysis effective resolution is 10 m.", interpretation: "Describes contrast between near-infrared and red response, related to observed vegetation.", limitations: "Affected by exposed soil, water, shadows, atmosphere, clouds, date, phenology and mixed cover. The ideal mathematical range is approximately −1 to 1, not a universal health threshold." },
      { name: "GNDVI", full: "Green Normalized Difference Vegetation Index", formula: "GNDVI = (NIR − Green) / (NIR + Green)", variables: "NIR = B08; Green = B03. It is dimensionless and invalid when the denominator is zero.", bands: "Sentinel-2 B08 and B03, both natively 10 m. It uses the same processing grid as NDVI.", interpretation: "Complements vegetation observation using the green-band response.", limitations: "It should not be interpreted alone. Response depends on cover, canopy structure, soil, atmosphere, date and scene quality." },
      { name: "NDRE", full: "Normalized Difference Red Edge Index", formula: "NDRE = (narrow NIR − RedEdge) / (narrow NIR + RedEdge)", variables: "Narrow NIR = B8A; RedEdge = B05. The implementation specifically uses B8A and B05.", bands: "Sentinel-2 B8A and B05, natively 20 m. Output uses the recorded effective resolution and may involve resampling; this does not create new detail.", interpretation: "Provides contrast between narrow near-infrared and red-edge response.", limitations: "Comparison depends on resolution, SCL mask, date, crop structure, soil and atmosphere. It is not a nitrogen, disease or irrigation diagnosis." },
      { name: "EVI", full: "Enhanced Vegetation Index", formula: "EVI = 2.5 × (NIR − Red) / (NIR + 6 × Red − 7.5 × Blue + 1)", variables: "NIR = B08; Red = B04; Blue = B02. Coefficients and constant are those used by the code.", bands: "Sentinel-2 B08, B04 and B02, natively 10 m. It uses the 10 m grid when applicable to effective resolution.", interpretation: "Complements normalized indices by including blue reflectance and the EVI correction coefficients.", limitations: "Coefficients do not remove limitations from reflectance, atmosphere, soil, saturation, date or quality. It is not a universal threshold." },
      { name: "VCI", full: "Vegetation Condition Index", formula: "VCI = 100 × (current NDVI − historical minimum) / (historical maximum − historical minimum)", variables: "Uses current NDVI and comparable historical observations per pixel; at least 12 valid historical observations are required.", bands: "It is not an additional band. It uses Sentinel-2-derived NDVI at the processing resolution.", interpretation: "Compares current NDVI with available historical minimum and maximum for the same pixel.", limitations: "With insufficient history or a zero historical range, the pixel is NoData and the mean may be null. It is not an absolute agronomic condition." },
    ],
  },
};

export { references };

export function interpretIndicator(name, value, language = "es", context = {}) {
  const en = language === "en";
  if (value === null || value === undefined || !Number.isFinite(Number(value))) {
    return en ? "This indicator is not available. Check data quality or the historical information required by the method." : "Este indicador no está disponible. Revisa la calidad de los datos o la información histórica que requiere el método.";
  }
  const number = Number(value);
  const sign = number > 0 ? (en ? "positive" : "positivo") : number < 0 ? (en ? "negative" : "negativo") : (en ? "near zero" : "cercano a cero");
  const base = {
    NDVI: en ? `The value is ${sign}: it describes the contrast between near-infrared B08 and red B04. It is compatible with a vegetation-related spectral response, but it does not confirm crop health.` : `El valor es ${sign}: describe el contraste entre el infrarrojo cercano B08 y el rojo B04. Es compatible con una respuesta espectral relacionada con vegetación, pero no confirma la salud del cultivo.`,
    GNDVI: en ? `The value is ${sign}: it describes the contrast between near-infrared B08 and green B03. It complements NDVI and is not a direct measurement of nitrogen or chlorophyll.` : `El valor es ${sign}: describe el contraste entre el infrarrojo cercano B08 y el verde B03. Complementa al NDVI y no es una medición directa de nitrógeno ni clorofila.`,
    NDRE: en ? `The value is ${sign}: it describes the contrast between narrow near-infrared B8A and red edge B05. Resolution, masking and acquisition date matter for comparison.` : `El valor es ${sign}: describe el contraste entre el infrarrojo cercano estrecho B8A y el borde rojo B05. La resolución, la máscara y la fecha de adquisición importan para compararlo.`,
    EVI: en ? `The value is ${sign}: it uses NIR, red and blue with the implemented correction coefficients. It must not inherit NDVI thresholds; values above 1 require checking the denominator and inputs.` : `El valor es ${sign}: usa infrarrojo cercano, rojo y azul con los coeficientes implementados. No debe heredar umbrales del NDVI; valores superiores a 1 requieren revisar denominador y entradas.`,
    VCI: en ? `The value is ${number < 0 ? "below" : number > 100 ? "above" : "within"} the historical interval used. It is not a percentage of crop health or a probability.` : `El valor está ${number < 0 ? "por debajo" : number > 100 ? "por encima" : "dentro"} del intervalo histórico utilizado. No es un porcentaje de salud del cultivo ni una probabilidad.`,
  };
  const qualityNote = context.quality === "insuficiente" ? (en ? " Data quality is insufficient, so field verification is especially important." : " La calidad de datos es insuficiente, por lo que la verificación en campo es especialmente importante.") : "";
  return `${base[name] || (en ? "No scientific interpretation is available for this indicator." : "No hay una interpretación científica disponible para este indicador.")}${qualityNote}`;
}
