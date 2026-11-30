-- migrate:up
-- tracks the decision responsible for automatically closing another card (Aayush)
ALTER TABLE entity_matches
    ADD COLUMN closed_by_match_id uuid
    REFERENCES entity_matches(id) ON DELETE SET NULL;

-- migrate:down
ALTER TABLE entity_matches
    DROP COLUMN closed_by_match_id;
