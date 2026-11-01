CREATE SCHEMA IF NOT EXISTS izev;
CREATE TABLE IF NOT EXISTS izev.manifest (
    resource_id uuid PRIMARY KEY,
    url text NOT NULL,
    sha256 char(64) NOT NULL,
    retrieved timestamptz NOT NULL,
    rows integer NOT NULL CHECK (rows > 0)
);
CREATE TABLE IF NOT EXISTS izev.fact_request (
    resource_id uuid REFERENCES izev.manifest,
    source_row integer CHECK (source_row >= 2),
    request_date date NOT NULL CHECK (request_date BETWEEN '2022-01-01' AND '2024-12-31'),
    province text NOT NULL,
    make text NOT NULL CHECK (make <> ''),
    model text NOT NULL,
    powertrain text NOT NULL CHECK (powertrain IN ('BEV','PHEV')),
    PRIMARY KEY (resource_id, source_row)
);
