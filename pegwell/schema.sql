-- The whole Pegwell database. Dates are ISO text (2027-04-17), so they sort correctly.
-- "Late" is not stored anywhere: it is worked out from the return date and today.

CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);

CREATE TABLE organizations (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  is_demo INTEGER NOT NULL DEFAULT 0 CHECK (is_demo IN (0, 1))
);

CREATE TABLE users (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('borrower', 'steward')),
  organization_id INTEGER NOT NULL REFERENCES organizations(id),
  -- Someone who types an existing group's name has only 'asked' to join it, until a steward confirms.
  membership TEXT NOT NULL DEFAULT 'member' CHECK (membership IN ('asked', 'member', 'refused'))
);

CREATE TABLE shelves (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  position INTEGER NOT NULL
);

CREATE TABLE items (
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  shelf_id INTEGER NOT NULL REFERENCES shelves(id),
  art TEXT NOT NULL,
  quantity INTEGER NOT NULL CHECK (quantity >= 0),
  cleaning_days INTEGER NOT NULL DEFAULT 0 CHECK (cleaning_days >= 0),
  size TEXT NOT NULL DEFAULT '',
  weight TEXT NOT NULL DEFAULT '',
  carriers INTEGER NOT NULL DEFAULT 1 CHECK (carriers >= 1),
  fits_in_car INTEGER NOT NULL DEFAULT 1 CHECK (fits_in_car IN (0, 1)),
  included TEXT NOT NULL DEFAULT '',
  notes TEXT NOT NULL DEFAULT '',
  bulk INTEGER NOT NULL DEFAULT 1,          -- rough size from 1 to 5, used to rank substitutes
  home_position INTEGER,                    -- place on the home page board, or NULL
  active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

CREATE TABLE requests (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  purpose TEXT NOT NULL DEFAULT '',
  pickup_date TEXT NOT NULL,
  return_date TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'waiting'
    CHECK (status IN ('waiting', 'approved', 'out', 'returned', 'declined', 'cancelled')),
  created_at TEXT NOT NULL,
  decided_by INTEGER REFERENCES users(id),
  decline_reason TEXT NOT NULL DEFAULT '',
  CHECK (return_date >= pickup_date)
);

CREATE TABLE request_lines (
  request_id INTEGER NOT NULL REFERENCES requests(id),
  item_id INTEGER NOT NULL REFERENCES items(id),
  quantity INTEGER NOT NULL CHECK (quantity > 0),
  UNIQUE (request_id, item_id)
);

-- The ledger. Rows are only ever added. Undo adds a row that reverses an earlier one.
CREATE TABLE movements (
  id INTEGER PRIMARY KEY,
  batch TEXT NOT NULL,                      -- everything done by one press of one button
  item_id INTEGER NOT NULL REFERENCES items(id),
  request_id INTEGER NOT NULL REFERENCES requests(id),
  kind TEXT NOT NULL CHECK (kind IN ('out', 'in')),
  quantity INTEGER NOT NULL CHECK (quantity > 0),
  by_user INTEGER NOT NULL REFERENCES users(id),
  at TEXT NOT NULL,
  reverses INTEGER UNIQUE REFERENCES movements(id)
);

CREATE TRIGGER movements_no_update BEFORE UPDATE ON movements
BEGIN SELECT RAISE(ABORT, 'The ledger cannot be changed. Add a reversing movement.'); END;

CREATE TRIGGER movements_no_delete BEFORE DELETE ON movements
BEGIN SELECT RAISE(ABORT, 'The ledger cannot be erased. Add a reversing movement.'); END;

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

CREATE TABLE repairs (
  id INTEGER PRIMARY KEY,
  item_id INTEGER NOT NULL REFERENCES items(id),
  quantity INTEGER NOT NULL CHECK (quantity > 0),
  reason TEXT NOT NULL DEFAULT '',
  opened_at TEXT NOT NULL,
  closed_at TEXT,
  batch TEXT                                -- the check-in that found the damage, if any
);

CREATE TABLE event_types (
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  description TEXT NOT NULL,
  position INTEGER NOT NULL
);

CREATE TABLE sources (
  slug TEXT PRIMARY KEY,
  claim TEXT NOT NULL,
  figure TEXT NOT NULL,                     -- the short form shown on a page
  figure_label TEXT NOT NULL,
  short_name TEXT NOT NULL,
  mla TEXT NOT NULL,
  url TEXT NOT NULL,
  locator TEXT NOT NULL,                    -- page or section
  used_on TEXT NOT NULL,                    -- paths that use it, separated by semicolons
  verified INTEGER NOT NULL CHECK (verified IN (0, 1))
);

CREATE TABLE rules (
  id INTEGER PRIMARY KEY,
  event_type_id INTEGER NOT NULL REFERENCES event_types(id),
  item_id INTEGER NOT NULL REFERENCES items(id),
  formula TEXT NOT NULL CHECK (formula IN ('per_people', 'percent_of_people', 'per_item', 'fixed')),
  number REAL NOT NULL CHECK (number > 0),
  places INTEGER NOT NULL DEFAULT 1 CHECK (places > 0),
  of_item_id INTEGER REFERENCES items(id),
  condition TEXT NOT NULL CHECK (condition IN ('always', 'outdoors', 'indoors', 'food', 'outdoors_food')),
  reason TEXT NOT NULL,
  source TEXT REFERENCES sources(slug)      -- NULL means house rule
);

CREATE TABLE notices (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  text TEXT NOT NULL,
  link TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL,
  read_at TEXT
);

CREATE TABLE turned_away (
  id INTEGER PRIMARY KEY,
  item_id INTEGER NOT NULL REFERENCES items(id),
  pickup_date TEXT NOT NULL,
  return_date TEXT NOT NULL,
  short INTEGER NOT NULL CHECK (short > 0),
  at TEXT NOT NULL
);

-- People waiting for something to come free.
CREATE TABLE waitlist (
  id INTEGER PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id),
  item_id INTEGER NOT NULL REFERENCES items(id),
  pickup_date TEXT NOT NULL,
  return_date TEXT NOT NULL,
  quantity INTEGER NOT NULL CHECK (quantity > 0),
  created_at TEXT NOT NULL,
  told_at TEXT,
  UNIQUE (user_id, item_id, pickup_date, return_date)
);

-- Things people searched for that the pool does not own.
CREATE TABLE wishes (
  id INTEGER PRIMARY KEY,
  text TEXT NOT NULL UNIQUE COLLATE NOCASE,
  asked INTEGER NOT NULL DEFAULT 1,
  last_asked_at TEXT NOT NULL
);

-- One row per submitted form, so a double tap can never create two records.
CREATE TABLE form_keys (
  key TEXT PRIMARY KEY,
  result TEXT NOT NULL,
  at TEXT NOT NULL
);

CREATE INDEX requests_by_status ON requests(status, pickup_date);
CREATE INDEX requests_by_user ON requests(user_id);
CREATE INDEX lines_by_item ON request_lines(item_id);
CREATE INDEX movements_by_request ON movements(request_id, item_id);
CREATE INDEX movements_by_batch ON movements(batch);
CREATE INDEX repairs_open ON repairs(item_id) WHERE closed_at IS NULL;
CREATE INDEX notices_by_user ON notices(user_id, read_at);
