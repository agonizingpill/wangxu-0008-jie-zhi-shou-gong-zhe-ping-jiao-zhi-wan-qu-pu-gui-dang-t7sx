CREATE TABLE coupon_start_verifications (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    study_id bigint NOT NULL REFERENCES bend_studies(id),
    orientation text NOT NULL CHECK (orientation IN ('original', 'reversed')),
    evidence text NOT NULL CHECK (length(btrim(evidence)) >= 2),
    verified_by bigint NOT NULL REFERENCES users(id),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX coupon_start_verifications_study ON coupon_start_verifications(study_id, id);

ALTER TABLE bend_reconstruction
    ADD COLUMN orientation text NOT NULL DEFAULT 'original'
    CHECK (orientation IN ('original', 'reversed'));
ALTER TABLE bend_reconstruction DROP CONSTRAINT bend_reconstruction_pkey;
ALTER TABLE bend_reconstruction ADD PRIMARY KEY (study_id, coupon_code, orientation);

ALTER TABLE mounting_dossiers
    ADD COLUMN accepted_orientation text CHECK (accepted_orientation IN ('original', 'reversed')),
    ADD COLUMN acceptance_basis text,
    ADD COLUMN orientation_rmse jsonb,
    ADD COLUMN start_verification_id bigint REFERENCES coupon_start_verifications(id);
