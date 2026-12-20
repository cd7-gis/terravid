from services.source_catalog import list_sources


def test_source_catalog_is_explicit_about_non_integrated_layers():
    sources = list_sources()
    ids = {source["id"] for source in sources}
    assert {"mapbiomas_colombia_land_cover", "copernicus_dem_global", "ideam_hydrology", "sgc_geology_hydrogeology"} <= ids
    assert next(source for source in sources if source["id"] == "copernicus_dem_global")["participates_in_analysis"] is True
    assert all(source["status"] in {"catalogada_no_integrada", "fuente_candidata_por_verificar", "integrada_parcial"} for source in sources)
