import inspectPlotImage from "../assets/tips/inspect-plot.svg";
import runoffImage from "../assets/tips/runoff.svg";
import soilCoverImage from "../assets/tips/soil-cover.svg";
import plantingPlanImage from "../assets/tips/planting-plan.svg";
import compostImage from "../assets/tips/compost.svg";
import biodiversityImage from "../assets/tips/biodiversity.svg";
import localFoodImage from "../assets/tips/local-food.svg";
import repairImage from "../assets/tips/repair.svg";
import greenSpaceImage from "../assets/tips/green-space.svg";
import observeNatureImage from "../assets/tips/observe-nature.svg";

const tipImages = [soilCoverImage, compostImage, biodiversityImage, runoffImage, localFoodImage, repairImage, greenSpaceImage, observeNatureImage];
const routeImages = [inspectPlotImage, runoffImage, soilCoverImage, plantingPlanImage];
const territorialSources = {
  es: [
    ["MapBiomas Colombia", "Cobertura y uso anual del suelo a 30 m; sirve como contexto y debe contrastarse en predios pequeños.", "https://colombia.mapbiomas.org/iniciativas-y-productos/cobertura-y-uso-del-suelo/"],
    ["IGAC · datos abiertos", "Cartografía oficial y datos geográficos de Colombia; la escala y fecha dependen del producto consultado.", "https://www.igac.gov.co/datos-abiertos"],
    ["Copernicus DEM GLO-30", "Modelo digital de superficie global de 30 m para contexto de elevación; no es un levantamiento topográfico predial.", "https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM"],
    ["IDEAM", "Fuente institucional para información hidrológica y meteorológica; la disponibilidad debe comprobarse por producto.", "https://www.ideam.gov.co/"],
    ["Servicio Geológico Colombiano", "Fuente institucional para geología e hidrogeología; potencial regional no equivale a agua disponible en el predio.", "https://www.sgc.gov.co/"],
  ],
  en: [
    ["MapBiomas Colombia", "Annual 30 m land-cover and land-use maps; they provide context and should be checked against small plots.", "https://colombia.mapbiomas.org/iniciativas-y-productos/cobertura-y-uso-del-suelo/"],
    ["IGAC · open data", "Official Colombian geographic data; scale and date depend on the selected product.", "https://www.igac.gov.co/datos-abiertos"],
    ["Copernicus DEM GLO-30", "A 30 m global digital surface model for elevation context; it is not a plot-level survey.", "https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM"],
    ["IDEAM", "Institutional source for hydrological and meteorological information; availability must be checked per product.", "https://www.ideam.gov.co/"],
    ["Colombian Geological Survey", "Institutional source for geology and hydrogeology; regional potential does not prove water availability on a plot.", "https://www.sgc.gov.co/"],
  ],
};

const content = {
  es: {
    title: "AgroTIPs — Pequeñas acciones, grandes cambios",
    intro: "Ideas breves para observar, conservar y adaptarse mejor. Son orientaciones generales: el contexto del suelo, el clima y el cultivo siempre importa.",
    actionTitle: "¿Qué puedo hacer ahora?",
    actions: [
      ["Revisar mi parcela", "Compara el cambio observado con una inspección de campo: fecha, calidad de datos, zonas afectadas y condiciones visibles."],
      ["Prepararme para lluvias", "Revisa drenajes, escorrentías, suelo descubierto, caminos y protección de fuentes de agua. NASA POWER aporta contexto histórico, no pronóstico local."],
      ["Mejorar el suelo y conservar el agua", "Considera cobertura vegetal, materia orgánica y manejo de escorrentía según tu suelo y asistencia técnica local."],
      ["Planificar una siembra", "Reúne ubicación, altitud, clima, agua, suelo, pendiente, exposición solar, temporada, mercado y asistencia técnica antes de elegir."],
    ],
    tips: [
      ["Suelo vivo", "Cobertura vegetal", "Mantener el suelo cubierto puede ayudar a reducir el impacto de la lluvia y conservar humedad; evalúa especies y manejo local.", "Acción: identifica una zona de suelo desnudo y revisa si puede cubrirse sin competir con el cultivo.", "Dificultad: baja"],
      ["Suelo vivo", "Compostaje", "La materia orgánica puede contribuir a la estructura del suelo, pero su efecto depende del material, dosis y condiciones locales.", "Acción: separa residuos orgánicos y consulta una guía local de compostaje seguro.", "Dificultad: media"],
      ["Semillas y biodiversidad", "Árboles nativos y polinizadores", "Conservar diversidad puede favorecer hábitats y servicios ecosistémicos; selecciona especies compatibles con el territorio.", "Acción: registra qué flores, árboles o polinizadores ya están presentes.", "Dificultad: baja"],
      ["Agua y clima", "Captación y escorrentía", "Observar por dónde corre el agua ayuda a priorizar mantenimiento preventivo, sin sustituir un diseño técnico.", "Acción: recorre la parcela después de una lluvia y anota puntos de acumulación o erosión.", "Dificultad: baja"],
      ["Alimentación consciente", "Productos locales y de temporada", "Preferir alimentos locales puede conectar consumo, productores y territorio; no es una regla universal para todas las familias.", "Acción: pregunta por la temporada y procedencia en tu mercado cercano.", "Dificultad: baja"],
      ["Consumo responsable", "Reparar y reutilizar", "Prolongar la vida útil de equipos y materiales puede reducir compras y residuos.", "Acción: repara, dona o reutiliza antes de reemplazar.", "Dificultad: baja"],
      ["Territorios y ciudades", "Movilidad y zonas verdes", "Caminar, usar transporte público y cuidar zonas verdes son acciones contextuales que conectan bienestar y territorio.", "Acción: elige un trayecto caminable o identifica una zona verde para proteger.", "Dificultad: baja"],
      ["Reconexión", "Observar la naturaleza", "Registrar especies y cambios del entorno fortalece la atención sobre el territorio, sin necesidad de identificar todo de inmediato.", "Acción: realiza una caminata breve sin recolectar ni alterar especies.", "Dificultad: baja"],
    ],
    sourceTitle: "Fundamento y fuentes verificables",
    sources: [
      ["Copernicus Sentinel-2", "Misión de observación de la superficie terrestre, con aplicaciones de vegetación, suelo y agua.", "https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2"],
      ["NASA POWER", "Datos meteorológicos y solares de escala global para análisis y agroclimatología; no es un pronóstico local.", "https://power.larc.nasa.gov/docs/"],
      ["Ley 99 de 1993", "Marco colombiano del sector ambiental y del SINA.", "https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php/norma.php?i=297"],
      ["Decreto 1076 de 2015", "Decreto Único Reglamentario del Sector Ambiente y Desarrollo Sostenible.", "https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php?i=78153"],
      ["IGAC: especificaciones cartográficas", "Las resoluciones 471 y 529 de 2020 y 197 de 2022 son referencias técnicas de cartografía básica oficial; no oficializan TerraVida.", "https://www.igac.gov.co/el-igac/areas-estrategicas/direccion-de-gestion-de-informacion-geografica/especificaciones-tecnicas-para-la-generacion-de-cartografia-basica"],
    ],
    disclaimer: "TerraVida no diagnostica enfermedades, no prescribe tratamientos y no reemplaza la asistencia técnica. Una alerta indica que conviene observar; no demuestra una causa.",
    credit: "Las tarjetas usan iconos tipográficos, no fotografías externas. Así se evitan licencias o enlaces inestables.",
  },
  en: {
    title: "AgroTIPs — Small actions, meaningful change",
    intro: "Short ideas to observe, conserve and adapt. Soil, climate and crop context always matters.", actionTitle: "What can I do now?",
    actions: [["Inspect my plot", "Compare the observed change with a field check: date, data quality, affected areas and visible conditions."], ["Prepare for rain", "Review drainage, runoff, bare soil, roads and water-source protection. NASA POWER provides historical context, not a local forecast."], ["Improve soil and conserve water", "Consider cover, organic matter and runoff management according to local soil conditions and technical advice."], ["Plan a planting", "Collect location, elevation, climate, water, soil, slope, sun exposure, season, market and technical advice before choosing." ]],
    tips: [["Living soil", "Vegetative cover", "Cover can help reduce rainfall impact and conserve moisture; assess species and local management.", "Action: identify bare soil and check whether it can be covered without competing with the crop.", "Difficulty: low"], ["Living soil", "Composting", "Organic matter may support soil structure, depending on material, rate and local conditions.", "Action: separate organic material and consult a local safe-composting guide.", "Difficulty: medium"], ["Seeds and biodiversity", "Native trees and pollinators", "Diversity can support habitats and ecosystem services; choose species suited to the territory.", "Action: record existing flowers, trees or pollinators.", "Difficulty: low"], ["Water and climate", "Runoff observation", "Seeing where water flows can help prioritize preventive maintenance, without replacing technical design.", "Action: walk the plot after rain and note pooling or erosion.", "Difficulty: low"], ["Responsible food", "Local and seasonal food", "Local food can connect consumers, producers and territory; it is not a universal rule for every household.", "Action: ask about season and origin at a nearby market.", "Difficulty: low"], ["Responsible consumption", "Repair and reuse", "Extending equipment and material life can reduce purchases and waste.", "Action: repair, donate or reuse before replacing.", "Difficulty: low"], ["Territories and cities", "Mobility and green space", "Walking, public transport and caring for green spaces connect wellbeing and territory.", "Action: choose a walkable route or identify a green space to protect.", "Difficulty: low"], ["Reconnection", "Observe nature", "Recording species and environmental changes builds attention to place without needing immediate identification.", "Action: take a short walk without collecting or disturbing species.", "Difficulty: low"]],
    sourceTitle: "Verified foundations and sources", sources: [["Copernicus Sentinel-2", "Land-observation mission supporting vegetation, soil and water applications.", "https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-2"], ["NASA POWER", "Global meteorological and solar data for analysis and agroclimatology; not a local forecast.", "https://power.larc.nasa.gov/docs/"], ["Colombian Law 99 of 1993", "Colombia's environmental-sector and SINA framework.", "https://www.funcionpublica.gov.co/eva/gestornormativo/norma.php/norma.php?i=297"], ["IGAC cartographic specifications", "Resolutions 471 and 529 of 2020 and 197 of 2022 are technical references for official base cartography; they do not make TerraVida official.", "https://www.igac.gov.co/el-igac/areas-estrategicas/direccion-de-gestion-de-informacion-geografica/especificaciones-tecnicas-para-la-generacion-de-cartografia-basica"]], disclaimer: "TerraVida does not diagnose disease, prescribe treatments or replace technical assistance. An alert means that observation may be worthwhile; it does not prove a cause.", credit: "Cards use typographic icons rather than external photographs, avoiding unstable links and licensing ambiguity.",
  },
};

export default function AgroTipsPage({ t, language }) {
  const copy = content[language === "en" ? "en" : "es"];
  const sources = [...copy.sources, ...territorialSources[language === "en" ? "en" : "es"]];
  return <main className="info-page agrotips-page">
    <div className="page-heading"><span className="eyebrow">TerraVida · {language === "en" ? "Climate adaptation" : "Adaptación climática"}</span><h1>{copy.title}</h1><p>{copy.intro}</p></div>
    <section className="action-route-section"><h2>{copy.actionTitle}</h2><div className="route-grid">{copy.actions.map(([title, text], index) => <article className="route-card" key={title}><img className="tip-image route-image" src={routeImages[index]} alt="" aria-hidden="true" /><span className="route-index" aria-hidden="true">{String(index + 1).padStart(2, "0")}</span><h3>{title}</h3><p>{text}</p></article>)}</div></section>
    <section className="tips-section"><div className="section-heading"><h2>{language === "en" ? "Practical tips" : "Consejos prácticos"}</h2><p>{language === "en" ? "A small, curated catalogue with context—not a universal prescription." : "Un catálogo pequeño y seleccionado, con contexto; no son prescripciones universales."}</p></div><div className="tips-grid">{copy.tips.map(([category, title, text, action, difficulty], index) => <article className="tip-card" key={title}><img className="tip-image" src={tipImages[index]} alt="" aria-hidden="true" /><span className="eyebrow">{category}</span><h3>{title}</h3><p>{text}</p><strong>{action}</strong><small>{difficulty}</small></article>)}</div></section>
    <section className="source-section"><h2>{copy.sourceTitle}</h2><div className="source-list">{sources.map(([title, text, url]) => <article className="source-card" key={title}><h3>{title}</h3><p>{text}</p><a href={url} target="_blank" rel="noreferrer">{language === "en" ? "Open source" : "Consultar fuente oficial"} ↗</a></article>)}</div></section>
    <div className="support-note"><strong>{copy.disclaimer}</strong><p>{copy.credit}</p></div>
  </main>;
}
