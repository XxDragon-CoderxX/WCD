-- Brings a database made before December 16, 2026 up to date. schema.sql holds the same parts for new
-- ones, and a test checks that the two agree. Nothing already saved is changed.

ALTER TABLE users ADD COLUMN membership TEXT NOT NULL DEFAULT 'member'
  CHECK (membership IN ('asked', 'member', 'refused'));

-- What stewards decided, kept the same way: undo adds a row that reverses an earlier one.
CREATE TABLE decisions (
  id INTEGER PRIMARY KEY,
  batch TEXT NOT NULL UNIQUE,
  kind TEXT NOT NULL CHECK (kind IN ('approve', 'decline', 'confirm', 'refuse')),
  request_id INTEGER REFERENCES requests(id),
  user_id INTEGER REFERENCES users(id),     -- the person who asked to join a group
  by_user INTEGER NOT NULL REFERENCES users(id),
  at TEXT NOT NULL,
  reverses INTEGER UNIQUE REFERENCES decisions(id),
  CHECK ((request_id IS NULL) <> (user_id IS NULL))
);

CREATE TRIGGER decisions_no_update BEFORE UPDATE ON decisions
BEGIN SELECT RAISE(ABORT, 'Decisions cannot be changed. Add a reversing one.'); END;

CREATE TRIGGER decisions_no_delete BEFORE DELETE ON decisions
BEGIN SELECT RAISE(ABORT, 'Decisions cannot be erased. Add a reversing one.'); END;

-- The name to show for each account. Until a steward confirms that someone belongs to a group,
-- stewards see the person's own name, and other borrowers see only "A new borrower".
CREATE VIEW borrowers AS
SELECT u.id, u.name AS person, u.membership, u.organization_id, o.name AS organization,
  CASE u.membership WHEN 'member' THEN o.name ELSE u.name END AS who,
  CASE u.membership WHEN 'member' THEN o.name ELSE 'A new borrower' END AS public_name
FROM users u JOIN organizations o ON o.id = u.organization_id;
