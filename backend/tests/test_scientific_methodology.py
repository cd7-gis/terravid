import numpy as np

from analysis.indices import calculate_indices


def test_all_implemented_indices_match_documented_formulas_after_reflectance_scaling():
    bands = {
        "B02": np.array([[1000.0]], dtype="float32"),
        "B03": np.array([[2000.0]], dtype="float32"),
        "B04": np.array([[3000.0]], dtype="float32"),
        "B05": np.array([[2500.0]], dtype="float32"),
        "B08": np.array([[7000.0]], dtype="float32"),
        "B8A": np.array([[6000.0]], dtype="float32"),
    }
    result = calculate_indices(bands, np.array([[4]], dtype="uint8"))
    b02, b03, b04, b05, b08, b8a = (0.1, 0.2, 0.3, 0.25, 0.7, 0.6)
    assert np.isclose(result["ndvi"][0, 0], (b08 - b04) / (b08 + b04))
    assert np.isclose(result["gndvi"][0, 0], (b08 - b03) / (b08 + b03))
    assert np.isclose(result["ndre"][0, 0], (b8a - b05) / (b8a + b05))
    assert np.isclose(result["evi"][0, 0], 2.5 * (b08 - b04) / (b08 + 6 * b04 - 7.5 * b02 + 1))


def test_zero_denominator_is_nodata_and_scl_class_four_remains_valid():
    bands = {key: np.zeros((1, 2), dtype="float32") for key in ("B02", "B03", "B04", "B05", "B08", "B8A")}
    scl = np.array([[4, 9]], dtype="uint8")
    result = calculate_indices(bands, scl)
    assert result["valid_10m"].tolist() == [[True, False]]
    assert np.isnan(result["ndvi"][0, 0])
    assert np.isnan(result["ndvi"][0, 1])
