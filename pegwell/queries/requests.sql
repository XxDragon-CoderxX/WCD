-- name: add_request
INSERT INTO requests (user_id, purpose, pickup_date, return_date, status, created_at, decided_by)
VALUES (:user_id, :purpose, :pickup, :back, :status, :at, :decided_by);

-- name: add_request_line
INSERT INTO request_lines (request_id, item_id, quantity) VALUES (:request_id, :item_id, :quantity);

-- name: request_by_id
SELECT r.*, u.name AS person, o.name AS who
FROM requests r JOIN users u ON u.id = r.user_id JOIN organizations o ON o.id = u.organization_id
WHERE r.id = :id;

-- name: request_lines
SELECT l.request_id, l.item_id, l.quantity, i.name, i.slug, i.art,
  COALESCE((SELECT SUM(CASE m.kind WHEN 'out' THEN m.quantity ELSE -m.quantity END)
            FROM movements m WHERE m.request_id = l.request_id AND m.item_id = l.item_id), 0) AS still_out
FROM request_lines l JOIN items i ON i.id = l.item_id
WHERE l.request_id = :request_id ORDER BY i.id;

-- name: requests_by_status
SELECT r.*, u.name AS person, o.name AS who
FROM requests r JOIN users u ON u.id = r.user_id JOIN organizations o ON o.id = u.organization_id
WHERE r.status = :status ORDER BY r.created_at, r.id;

-- name: requests_for_user
SELECT r.*, u.name AS person, o.name AS who
FROM requests r JOIN users u ON u.id = r.user_id JOIN organizations o ON o.id = u.organization_id
WHERE r.user_id = :user_id ORDER BY r.pickup_date, r.id;

-- name: set_status
UPDATE requests SET status = :status WHERE id = :id;

-- name: decide_request
UPDATE requests SET status = :status, decided_by = :by_user, decline_reason = :reason WHERE id = :id;

-- name: set_return_date
UPDATE requests SET return_date = :back WHERE id = :id;

-- name: add_turned_away
INSERT INTO turned_away (item_id, pickup_date, return_date, short, at)
VALUES (:item_id, :pickup, :back, :short, :at);

-- name: join_waitlist
INSERT INTO waitlist (user_id, item_id, pickup_date, return_date, quantity, created_at)
VALUES (:user_id, :item_id, :pickup, :back, :quantity, :at)
ON CONFLICT (user_id, item_id, pickup_date, return_date)
DO UPDATE SET quantity = excluded.quantity, told_at = NULL;

-- name: open_waitlist
SELECT w.*, i.name, i.slug FROM waitlist w JOIN items i ON i.id = w.item_id
WHERE w.told_at IS NULL AND w.pickup_date >= :today ORDER BY w.created_at, w.id;

-- name: waitlist_for_user
SELECT w.*, i.name, i.slug FROM waitlist w JOIN items i ON i.id = w.item_id
WHERE w.user_id = :user_id AND w.told_at IS NULL AND w.pickup_date >= :today
ORDER BY w.pickup_date;

-- name: leave_waitlist
DELETE FROM waitlist WHERE id = :id AND user_id = :user_id;

-- name: mark_waitlist_told
UPDATE waitlist SET told_at = :at WHERE id = :id;
