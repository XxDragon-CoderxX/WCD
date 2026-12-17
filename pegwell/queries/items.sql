-- name: active_items
SELECT i.*, s.name AS shelf, s.position AS shelf_position
FROM items i JOIN shelves s ON s.id = i.shelf_id
WHERE i.active = 1
ORDER BY s.position, i.id;

-- name: all_items
SELECT i.*, s.name AS shelf, s.position AS shelf_position
FROM items i JOIN shelves s ON s.id = i.shelf_id
ORDER BY s.position, i.id;

-- name: item_by_slug
SELECT i.*, s.name AS shelf, s.position AS shelf_position
FROM items i JOIN shelves s ON s.id = i.shelf_id
WHERE i.slug = :slug;

-- name: item_by_id
SELECT i.*, s.name AS shelf, s.position AS shelf_position
FROM items i JOIN shelves s ON s.id = i.shelf_id
WHERE i.id = :id;

-- name: shelves
SELECT id, name, position FROM shelves ORDER BY position;

-- name: add_shelf
INSERT INTO shelves (name, position) VALUES (:name, :position);

-- name: add_item
INSERT INTO items (slug, name, shelf_id, art, quantity, cleaning_days, size, weight, carriers,
                   fits_in_car, included, notes, bulk, home_position, active)
VALUES (:slug, :name, :shelf_id, :art, :quantity, :cleaning_days, :size, :weight, :carriers,
        :fits_in_car, :included, :notes, :bulk, :home_position, :active);

-- name: update_item
UPDATE items SET name = :name, shelf_id = :shelf_id, art = :art, quantity = :quantity,
  cleaning_days = :cleaning_days, size = :size, weight = :weight, carriers = :carriers,
  fits_in_car = :fits_in_car, included = :included, notes = :notes, active = :active
WHERE id = :id;

-- name: open_bookings
-- Everything that holds stock. A loan that is out holds only the units not yet back.
SELECT l.item_id, r.id AS request_id, r.status, r.pickup_date, r.return_date, b.public_name AS who,
  CASE WHEN r.status = 'out' THEN COALESCE((
    SELECT SUM(CASE m.kind WHEN 'out' THEN m.quantity ELSE -m.quantity END)
    FROM movements m WHERE m.request_id = r.id AND m.item_id = l.item_id), 0)
  ELSE l.quantity END AS quantity
FROM request_lines l
JOIN requests r ON r.id = l.request_id
JOIN borrowers b ON b.id = r.user_id
WHERE r.status IN ('waiting', 'approved', 'out')
ORDER BY r.pickup_date, r.id;

-- name: open_repairs
SELECT r.id, r.item_id, r.quantity, r.reason, r.opened_at, i.name, i.slug, i.art
FROM repairs r JOIN items i ON i.id = r.item_id
WHERE r.closed_at IS NULL ORDER BY r.opened_at, r.id;

-- name: open_repair
INSERT INTO repairs (item_id, quantity, reason, opened_at, closed_at, batch)
VALUES (:item_id, :quantity, :reason, :at, NULL, :batch);

-- name: close_repair
UPDATE repairs SET closed_at = :at WHERE id = :id AND closed_at IS NULL;

-- name: cancel_repairs_in_batch
-- Undo. Closing a repair at the very moment it was opened means it never happened.
UPDATE repairs SET closed_at = opened_at WHERE batch = :batch AND closed_at IS NULL;

-- name: open_repair_in_batch
-- Only a repair a steward added by hand. One found at check-in is undone with its check-in.
SELECT item_id, opened_at FROM repairs r WHERE batch = :batch AND closed_at IS NULL
  AND NOT EXISTS (SELECT 1 FROM movements m WHERE m.batch = r.batch);

-- name: finished_repairs
SELECT r.id, r.quantity, r.reason, r.opened_at, r.closed_at, i.name
FROM repairs r JOIN items i ON i.id = r.item_id
WHERE r.closed_at > r.opened_at ORDER BY r.closed_at DESC, r.id DESC LIMIT 50;

-- name: repair_by_id
SELECT id, item_id, quantity, closed_at FROM repairs WHERE id = :id;

-- name: last_loans
SELECT r.id, r.pickup_date, r.return_date, r.status, l.quantity, b.public_name AS who
FROM request_lines l
JOIN requests r ON r.id = l.request_id
JOIN borrowers b ON b.id = r.user_id
WHERE l.item_id = :item_id AND r.status IN ('out', 'returned')
ORDER BY r.pickup_date DESC, r.id DESC LIMIT 5;

-- name: rules_with_source_for_item
SELECT DISTINCT ru.reason, s.slug, s.short_name, s.claim, s.url, s.locator
FROM rules ru JOIN sources s ON s.slug = ru.source
WHERE ru.item_id = :item_id LIMIT 1;

-- name: add_wish
INSERT INTO wishes (text, asked, last_asked_at) VALUES (:text, 1, :at)
ON CONFLICT (text) DO UPDATE SET asked = asked + 1, last_asked_at = excluded.last_asked_at;

-- name: wishes
SELECT text, asked, last_asked_at FROM wishes ORDER BY asked DESC, last_asked_at DESC LIMIT 20;
