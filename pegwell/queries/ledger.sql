-- name: add_movement
INSERT INTO movements (batch, item_id, request_id, kind, quantity, by_user, at, reverses)
VALUES (:batch, :item_id, :request_id, :kind, :quantity, :by_user, :at, :reverses);

-- name: movements_in_batch
SELECT * FROM movements WHERE batch = :batch AND reverses IS NULL ORDER BY id;

-- name: reversals_of_batch
SELECT COUNT(*) FROM movements
WHERE reverses IN (SELECT id FROM movements WHERE batch = :batch);

-- name: later_movements
SELECT COUNT(*) FROM movements m
WHERE m.batch <> :batch
  AND m.request_id IN (SELECT request_id FROM movements WHERE batch = :batch)
  AND m.id > (SELECT MAX(id) FROM movements WHERE batch = :batch);

-- name: ledger_totals
-- Net units handed out and net units brought back, once reversed rows cancel out.
SELECT
  COALESCE(SUM(CASE WHEN m.kind = 'out' AND m.reverses IS NULL THEN m.quantity
                    WHEN m.kind = 'in' AND m.reverses IS NOT NULL THEN -m.quantity END), 0) AS handed_out,
  COALESCE(SUM(CASE WHEN m.kind = 'in' AND m.reverses IS NULL THEN m.quantity
                    WHEN m.kind = 'out' AND m.reverses IS NOT NULL THEN -m.quantity END), 0) AS brought_back
FROM movements m WHERE m.request_id = :request_id;
