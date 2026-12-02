-- Heliocentric osculating elements (J2000 ecliptic), one row per SPK-ID.

CREATE TABLE IF NOT EXISTS catalogue_meta (
    key TEXT PRIMARY KEY NOT NULL,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS tno_objects (
    spkid TEXT PRIMARY KEY NOT NULL,
    full_name TEXT NOT NULL,
    designation TEXT,
    semimajor_axis_au REAL NOT NULL,
    eccentricity REAL NOT NULL,
    inclination_deg REAL NOT NULL,
    ascending_node_deg REAL NOT NULL,
    argument_of_perihelion_deg REAL NOT NULL,
    perihelion_au REAL NOT NULL,
    longitude_of_perihelion_deg REAL NOT NULL,
    epoch_jd REAL NOT NULL,
    data_source TEXT NOT NULL,
    sbdb_perihelion_au REAL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_tno_objects_a ON tno_objects (semimajor_axis_au);
CREATE INDEX IF NOT EXISTS idx_tno_objects_q ON tno_objects (perihelion_au);