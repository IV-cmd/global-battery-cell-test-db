CREATE TABLE IF NOT EXISTS lab (
    id      serial PRIMARY KEY,
    name    text NOT NULL UNIQUE,
    country text
);

CREATE TABLE IF NOT EXISTS cell (
    id                serial PRIMARY KEY,
    lab_id            int NOT NULL REFERENCES lab(id),
    label             text NOT NULL,
    chemistry         text NOT NULL,
    maker             text,
    rated_capacity_ah double precision CHECK (rated_capacity_ah > 0),
    UNIQUE (lab_id, label)
);

CREATE TABLE IF NOT EXISTS protocol (
    id                 serial PRIMARY KEY,
    cell_id            int NOT NULL REFERENCES cell(id),
    name               text NOT NULL,
    charge_c_rate      double precision,
    discharge_c_rate   double precision,
    temp_c             double precision,
    UNIQUE (cell_id, name)
);

CREATE TABLE IF NOT EXISTS source_file (
    id               serial PRIMARY KEY,
    lab_id           int NOT NULL REFERENCES lab(id),
    path             text NOT NULL,
    sha256           text NOT NULL,
    importer         text NOT NULL,
    importer_version text NOT NULL,
    imported_at      timestamptz NOT NULL DEFAULT now(),
    UNIQUE (sha256, importer_version)
);

-- allowed range lives here so validation has one source of truth
CREATE TABLE IF NOT EXISTS quantity (
    name      text PRIMARY KEY,
    unit      text NOT NULL,
    min_value double precision NOT NULL,
    max_value double precision NOT NULL
);

CREATE TABLE IF NOT EXISTS cycle (
    id             serial PRIMARY KEY,
    protocol_id    int NOT NULL REFERENCES protocol(id),
    cycle_no       int NOT NULL CHECK (cycle_no >= 0),
    source_file_id int NOT NULL REFERENCES source_file(id) ON DELETE CASCADE,
    UNIQUE (protocol_id, cycle_no)
);

CREATE TABLE IF NOT EXISTS measurement (
    cycle_id  int NOT NULL REFERENCES cycle(id) ON DELETE CASCADE,
    quantity  text NOT NULL REFERENCES quantity(name),
    value     double precision NOT NULL,   -- in the quantity's canonical unit
    orig_unit text NOT NULL,               -- unit the lab used
    PRIMARY KEY (cycle_id, quantity)
);

CREATE TABLE IF NOT EXISTS rejected_row (
    id             serial PRIMARY KEY,
    source_file_id int NOT NULL REFERENCES source_file(id) ON DELETE CASCADE,
    row_ref        text NOT NULL,
    reason         text NOT NULL,
    detail         text
);

INSERT INTO quantity (name, unit, min_value, max_value) VALUES
    ('capacity',            'Ah', 0.001, 1000),   -- 0 means no discharge happened
    ('energy',              'Wh', 0.001, 10000),
    ('mean_voltage',        'V',  0,   6),
    ('internal_resistance', 'Ohm', 0,  10),
    ('temperature',         'C',  -40, 100)
ON CONFLICT (name) DO UPDATE SET
    unit = EXCLUDED.unit, min_value = EXCLUDED.min_value, max_value = EXCLUDED.max_value;
