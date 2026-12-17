-- The numbers on the two dashboards. "Out now" always comes from the ledger of movements.

-- name: out_now
SELECT COUNT(*) AS lines, COUNT(DISTINCT who) AS groups, COALESCE(SUM(units), 0) AS units FROM (
  SELECT b.who, SUM(CASE m.kind WHEN 'out' THEN m.quantity ELSE -m.quantity END) AS units
  FROM movements m JOIN requests r ON r.id = m.request_id JOIN borrowers b ON b.id = r.user_id
  GROUP BY m.request_id, m.item_id HAVING units > 0);

-- name: lines_around
-- One row for each item of each loan, with the days it was really away when that is known.
SELECT r.status, r.pickup_date, r.return_date,
  (SELECT MIN(DATE(m.at)) FROM movements m
   WHERE m.request_id = r.id AND m.item_id = l.item_id AND m.kind = 'out' AND m.reverses IS NULL) AS left_on,
  (SELECT MAX(DATE(m.at)) FROM movements m
   WHERE m.request_id = r.id AND m.item_id = l.item_id AND m.kind = 'in' AND m.reverses IS NULL) AS came_back_on,
  COALESCE((SELECT SUM(CASE m.kind WHEN 'out' THEN m.quantity ELSE -m.quantity END)
   FROM movements m WHERE m.request_id = r.id AND m.item_id = l.item_id), 0) AS still_out
FROM requests r JOIN request_lines l ON l.request_id = r.id
WHERE r.status IN ('approved', 'out', 'returned');

-- name: pickups_and_returns
SELECT :day AS day,
  (SELECT COUNT(*) FROM requests WHERE status IN ('approved', 'out', 'returned') AND pickup_date = :day) AS pickups,
  (SELECT COUNT(*) FROM requests WHERE status IN ('approved', 'out', 'returned') AND return_date = :day) AS returns;

-- name: handed_out_on
SELECT COUNT(DISTINCT r.id) FROM requests r JOIN movements m ON m.request_id = r.id
WHERE r.status IN ('out', 'returned') AND m.kind = 'out' AND m.reverses IS NULL AND DATE(m.at) = :day
  AND NOT EXISTS (SELECT 1 FROM movements undone WHERE undone.reverses = m.id);

-- name: checked_in_on
SELECT COUNT(DISTINCT r.id) FROM requests r JOIN movements m ON m.request_id = r.id
WHERE r.status = 'returned' AND m.kind = 'in' AND m.reverses IS NULL AND DATE(m.at) = :day
  AND NOT EXISTS (SELECT 1 FROM movements undone WHERE undone.reverses = m.id);

-- name: borrowed_before
-- The items a person's group has picked up most often.
SELECT i.*, COUNT(DISTINCT r.id) AS loans
FROM requests r JOIN borrowers b ON b.id = r.user_id
JOIN request_lines l ON l.request_id = r.id JOIN items i ON i.id = l.item_id
WHERE i.active = 1 AND r.status IN ('out', 'returned') AND (r.user_id = :user_id OR (
  b.membership = 'member' AND b.organization_id = (
    SELECT organization_id FROM borrowers WHERE id = :user_id AND membership = 'member')))
GROUP BY i.id ORDER BY loans DESC, MAX(r.pickup_date) DESC, i.id LIMIT 4;

-- name: popular_items
SELECT i.*, COUNT(*) AS loans
FROM request_lines l JOIN requests r ON r.id = l.request_id JOIN items i ON i.id = l.item_id
WHERE i.active = 1 AND r.status IN ('out', 'returned')
GROUP BY i.id ORDER BY loans DESC, i.id LIMIT 4;
