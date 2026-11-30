"""Forecast models. Each takes the history of maps up to the end of day D and returns the forecast for
the 12 two-hourly epochs of day D+1 at every point.

hist[k] is day D-k, shape (12 epochs, n points); hist has 27 days (D-26 .. D).
The four frozen models are exactly those of PROTOCOL.md. The exploratory ones were added in v0.2.0,
after the 2025 test had been scored, and are reported separately as post-hoc.
"""
import numpy as np

WINDOW = 27
CLIP = (0.5, 2.0)
FROZEN = ("persistence", "climatology", "klobuchar", "blend")
EXPLORATORY = ("recurrence27", "mean3")


def persistence(hist):
    return hist[0]


def climatology(hist):
    return np.median(hist, axis=0)


def blend_ratio(hist):
    return float(np.clip(np.nanmean(hist[0]) / np.nanmean(climatology(hist)), *CLIP))


def blend(hist):
    return climatology(hist) * blend_ratio(hist)


def recurrence27(hist):
    """Same epoch 27 days before the target day (one solar rotation): day D-26."""
    return hist[WINDOW - 1]


def mean3(hist):
    """Mean of the same epoch over the last three days."""
    return np.mean(hist[:3], axis=0)


def frozen_forecasts(hist, klob):
    return {"persistence": persistence(hist), "climatology": climatology(hist), "klobuchar": klob, "blend": blend(hist)}


def exploratory_forecasts(hist):
    return {"recurrence27": recurrence27(hist), "mean3": mean3(hist)}
