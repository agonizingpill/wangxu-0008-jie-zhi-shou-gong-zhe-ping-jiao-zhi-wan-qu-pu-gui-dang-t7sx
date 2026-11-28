CREATE TABLE screen_editions (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    accession text NOT NULL,
    edition integer NOT NULL CHECK (edition > 0),
    workshop text NOT NULL,
    construction text NOT NULL CHECK (construction IN ('washi', 'mulberry')),
    opened_by bigint REFERENCES users(id),
    opened_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (accession,edition)
);
CREATE TABLE bend_coupons (
    code text PRIMARY KEY,
    edition_id bigint NOT NULL REFERENCES screen_editions(id),
    side text NOT NULL CHECK (side IN ('left','right')),
    cycle integer NOT NULL CHECK (cycle BETWEEN 1 AND 50),
    resistance real[] NOT NULL CHECK (cardinality(resistance)=8 AND 0 <= ALL(resistance) AND 40 >= ALL(resistance)),
    recorded_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (edition_id,side,cycle)
);
