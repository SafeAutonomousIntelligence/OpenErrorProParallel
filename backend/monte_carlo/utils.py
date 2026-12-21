from statistics import NormalDist


def critical_val_from_confidence_level(level: float) -> float:
    """
    Calculate the critical value for a given two-tailed confidence level.

    Parameters:
        level (float): Confidence level as a decimal (e.g., 0.95 for 95%)

    Returns:
        float: Critical value
    """
    # Two-tailed probability
    p = 1 - (1 - level) / 2
    # Use NormalDist to get inverse CDF
    z = NormalDist().inv_cdf(p)
    return z