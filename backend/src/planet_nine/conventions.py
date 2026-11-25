"""
Canonical orbital conventions for this project.

All observational comparisons to the published Planet Nine / ETNO literature assume
heliocentric osculating elements in the J2000.0 ecliptic frame, consistent with
JPL Small-Body Database field definitions (i, om, w in degrees).
"""

from __future__ import annotations

import math

FRAME_J2000_ECLIPTIC = "J2000 ecliptic"

# JPL SBDB: argument of perihelion (w), longitude of ascending node (om), both degrees.
ElementKey = str


def normalise_angle_deg(angle: float) -> float:
    """Map an angle in degrees to [0, 360)."""
    return angle % 360.0


def longitude_of_perihelion_deg(argument_of_perihelion_deg: float, ascending_node_deg: float) -> float:
    """
    Longitude of perihelion (varpi) in degrees: pi = w + Omega.

    Used in Batygin & Brown (2016) clustering analyses alongside Omega and w.
    """
    return normalise_angle_deg(argument_of_perihelion_deg + ascending_node_deg)


def perihelion_distance_au(semimajor_axis_au: float, eccentricity: float) -> float:
    """q = a (1 - e)."""
    return semimajor_axis_au * (1.0 - eccentricity)


def semimajor_axis_au_from_perihelion(perihelion_au: float, eccentricity: float) -> float:
    """a = q / (1 - e); raises if e >= 1."""
    if eccentricity >= 1.0:
        raise ValueError("eccentricity must be less than 1 for a bound Keplerian orbit")
    return perihelion_au / (1.0 - eccentricity)


def inclination_rad(inclination_deg: float) -> float:
    return math.radians(inclination_deg)