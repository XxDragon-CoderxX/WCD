-- name: use_wal
PRAGMA journal_mode = WAL;

-- name: use_foreign_keys
PRAGMA foreign_keys = ON;

-- name: use_fast_sync
PRAGMA synchronous = NORMAL;

-- name: begin_write
BEGIN IMMEDIATE;

-- name: begin_read
BEGIN DEFERRED;

-- name: commit
COMMIT;

-- name: rollback
ROLLBACK;

-- name: has_membership
SELECT COUNT(*) FROM pragma_table_info('users') WHERE name = 'membership';

-- name: get_meta
SELECT value FROM meta WHERE key = :key;

-- name: set_meta
INSERT INTO meta (key, value) VALUES (:key, :value)
ON CONFLICT (key) DO UPDATE SET value = excluded.value;

-- name: use_form_key
INSERT INTO form_keys (key, result, at) VALUES (:key, :result, :at)
ON CONFLICT (key) DO NOTHING;

-- name: form_key_result
SELECT result FROM form_keys WHERE key = :key;

-- name: set_form_key_result
UPDATE form_keys SET result = :result WHERE key = :key;
