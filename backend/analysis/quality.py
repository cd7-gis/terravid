def valid_percentage(valid_mask, denominator_mask=None) -> float:
    total = int(denominator_mask.sum()) if denominator_mask is not None else valid_mask.size
    return float(valid_mask.sum() * 100 / total) if total else 0.0


def classify_quality(percent: float, insufficient_threshold: float = 20.0) -> str:
    if percent < insufficient_threshold:
        return "insuficiente"
    if percent < 60.0:
        return "limitada"
    return "suficiente"
