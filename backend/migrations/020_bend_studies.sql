CREATE TABLE reference_bend_profiles (
    code text PRIMARY KEY,
    construction text NOT NULL CHECK (construction IN ('washi','mulberry')),
    resistance real[] NOT NULL CHECK (cardinality(resistance)=8 AND 0 <= ALL(resistance) AND 40 >= ALL(resistance))
);
CREATE TABLE bend_studies (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    edition_id bigint NOT NULL REFERENCES screen_editions(id),
    job_id bigint NOT NULL UNIQUE REFERENCES jobs(id),
    left_coupon text NOT NULL REFERENCES bend_coupons(code),
    right_coupon text NOT NULL REFERENCES bend_coupons(code),
    requested_by bigint NOT NULL REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (left_coupon,right_coupon)
);
CREATE TABLE bend_reconstruction (
    study_id bigint REFERENCES bend_studies(id),
    coupon_code text REFERENCES bend_coupons(code),
    weights real[] NOT NULL CHECK (cardinality(weights)=2),
    recreated real[] NOT NULL CHECK (cardinality(recreated)=8),
    rmse real NOT NULL CHECK (rmse >= 0),
    PRIMARY KEY (study_id,coupon_code)
);
