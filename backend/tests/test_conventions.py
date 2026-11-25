from planet_nine.conventions import (
    longitude_of_perihelion_deg,
    normalise_angle_deg,
    perihelion_distance_au,
)


def test_normalise_angle():
    assert normalise_angle_deg(370.0) == 10.0
    assert normalise_angle_deg(-10.0) == 350.0


def test_longitude_of_perihelion():
    assert longitude_of_perihelion_deg(318.0, 113.0) == 71.0


def test_perihelion_distance():
    assert perihelion_distance_au(100.0, 0.2) == 80.0