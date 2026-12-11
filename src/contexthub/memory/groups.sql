CREATE TABLE groups (
    group_id text PRIMARY KEY,
    type text NOT NULL CHECK (type IN ('duplicate','complement','contradiction','temporal_related')),
    members text[] NOT NULL CHECK (cardinality(members) >= 2)
);
CREATE INDEX groups_members ON groups USING gin(members);
