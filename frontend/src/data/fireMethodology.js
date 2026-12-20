export const fireMethodology = {
  es: {
    title: "Índices de cambio asociados a incendios",
    intro: "Estos índices son los que el backend calcula sobre el mismo ámbito antes y después. Describen cambio espectral; no confirman por sí solos que haya ocurrido un incendio.",
    items: [
      ["NBR", "NBR = (NIR − SWIR2) / (NIR + SWIR2)", "NIR y SWIR2 se obtienen de Sentinel-2 y se escalan a reflectancia. Permite comparar la respuesta relativa de vegetación y superficies alteradas.", "El código usa las bandas NIR y SWIR2 del producto Sentinel-2 L2A. Agua, suelo, sombras, nubes y otros cambios pueden producir respuestas parecidas."],
      ["dNBR", "dNBR = NBR antes − NBR después", "Es la diferencia entre las dos observaciones del mismo ámbito espacial. El signo y la magnitud dependen de la convención implementada y de la calidad de ambas fechas.", "No se aplican umbrales de severidad ni se declara un incendio confirmado. Hace falta contexto, calidad suficiente y verificación independiente."],
      ["RdNBR", "RdNBR = dNBR / √|NBR antes / 1000|", "Es una transformación normalizada que el backend conserva como índice adicional del cambio.", "La normalización depende de la observación anterior. No debe interpretarse como hectáreas afectadas ni como severidad sin una metodología validada para el contexto."],
      ["RBR", "RBR = dNBR / (NBR antes + 1.001)", "Es otra forma normalizada de expresar el cambio relativo calculado por TerraVida.", "No sustituye una clasificación espacial ni una fuente oficial de incendios. Sus valores deben revisarse junto con fechas, cobertura y geometría."]
    ],
    scope: "La comparación usa la geometría de la parcela y una versión geométrica cuando está disponible. Si no hay una imagen o un resultado espacial válido, TerraVida no debe presentar una conclusión automática."
  },
  en: {
    title: "Fire-related change indices",
    intro: "These are the indices calculated by the backend over the same before/after area. They describe spectral change; they do not confirm a fire by themselves.",
    items: [["NBR", "NBR = (NIR − SWIR2) / (NIR + SWIR2)", "NIR and SWIR2 come from Sentinel-2 and are scaled to reflectance. The index compares the relative response of vegetation and altered surfaces.", "The code uses the NIR and SWIR2 bands from Sentinel-2 L2A. Water, soil, shadows, clouds and other changes may produce similar responses."], ["dNBR", "dNBR = NBR before − NBR after", "It is the difference between two observations of the same spatial area. Sign and magnitude depend on the implemented convention and both dates' quality.", "No severity thresholds are applied and no confirmed fire is declared. Context, sufficient quality and independent verification are required."], ["RdNBR", "RdNBR = dNBR / √|NBR before / 1000|", "A normalized transformation retained by the backend as an additional change index.", "Normalization depends on the earlier observation. It must not be read as affected hectares or severity without a validated method for the context."], ["RBR", "RBR = dNBR / (NBR before + 1.001)", "Another normalized way to express the relative change calculated by TerraVida.", "It does not replace spatial classification or an official fire source. Review it with dates, coverage and geometry."]],
    scope: "The comparison uses the plot geometry and its geometry version when available. If no valid image or spatial result exists, TerraVida should not present an automatic conclusion."
  }
};
