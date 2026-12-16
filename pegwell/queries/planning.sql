-- name: event_types
SELECT id, slug, name, description FROM event_types ORDER BY position;

-- name: add_event_type
INSERT INTO event_types (slug, name, description, position)
VALUES (:slug, :name, :description, :position);

-- name: rules_for_event
-- Rules that count another item run last, because they need that item's answer first.
SELECT ru.*, i.name, i.slug, i.art, i.quantity AS owned, oi.name AS of_item_name,
  s.short_name AS source_name, s.url AS source_url, s.locator AS source_locator
FROM rules ru
JOIN items i ON i.id = ru.item_id
JOIN event_types e ON e.id = ru.event_type_id
LEFT JOIN items oi ON oi.id = ru.of_item_id
LEFT JOIN sources s ON s.slug = ru.source
WHERE e.slug = :event AND i.active = 1
ORDER BY ru.formula = 'per_item', ru.id;

-- name: add_rule
INSERT INTO rules (event_type_id, item_id, formula, number, places, of_item_id, condition, reason, source)
VALUES (:event_type_id, :item_id, :formula, :number, :places, :of_item_id, :condition, :reason, :source);

-- name: sources
SELECT * FROM sources ORDER BY mla, slug;

-- name: add_source
INSERT INTO sources (slug, claim, figure, figure_label, short_name, mla, url, locator, used_on, verified)
VALUES (:slug, :claim, :figure, :figure_label, :short_name, :mla, :url, :locator, :used_on, :verified);

-- name: busiest_items
SELECT i.name, i.slug, COUNT(*) AS loans, SUM(l.quantity) AS units
FROM request_lines l
JOIN requests r ON r.id = l.request_id
JOIN items i ON i.id = l.item_id
WHERE r.status IN ('out', 'returned') AND r.pickup_date >= :since
GROUP BY i.id ORDER BY loans DESC, units DESC, i.name LIMIT 8;

-- name: idle_items
SELECT i.name, i.slug, (
    SELECT MAX(r.pickup_date) FROM request_lines l JOIN requests r ON r.id = l.request_id
    WHERE l.item_id = i.id AND r.status IN ('out', 'returned')) AS last_loan
FROM items i
WHERE i.active = 1 AND NOT EXISTS (
  SELECT 1 FROM request_lines l JOIN requests r ON r.id = l.request_id
  WHERE l.item_id = i.id AND r.status IN ('out', 'returned') AND r.pickup_date >= :since)
ORDER BY last_loan IS NOT NULL, last_loan, i.name;

-- name: turned_away_items
SELECT i.name, i.slug, COUNT(*) AS times, MAX(t.short) AS most_short, MAX(t.at) AS last_at
FROM turned_away t JOIN items i ON i.id = t.item_id
WHERE t.at >= :since GROUP BY i.id ORDER BY times DESC, i.name;
