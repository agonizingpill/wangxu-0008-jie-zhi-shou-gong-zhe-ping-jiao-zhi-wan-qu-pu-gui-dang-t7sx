CREATE TABLE mounting_dossiers (
    edition_id bigint PRIMARY KEY REFERENCES screen_editions(id),
    study_id bigint UNIQUE NOT NULL REFERENCES bend_studies(id),
    catalog_ref text NOT NULL UNIQUE,
    opened_by bigint NOT NULL REFERENCES users(id),
    reviewed_by bigint NOT NULL REFERENCES users(id),
    issued_at timestamptz NOT NULL DEFAULT now(),
    CHECK (opened_by <> reviewed_by)
);
