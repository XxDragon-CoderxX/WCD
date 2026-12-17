-- name: user_by_id
SELECT u.*, o.name AS organization FROM users u JOIN organizations o ON o.id = u.organization_id
WHERE u.id = :id;

-- name: user_by_email
SELECT u.*, o.name AS organization FROM users u JOIN organizations o ON o.id = u.organization_id
WHERE u.email = :email;

-- name: all_users
SELECT u.*, o.name AS organization FROM users u JOIN organizations o ON o.id = u.organization_id
ORDER BY u.role DESC, o.name, u.name;

-- name: stewards
SELECT id FROM users WHERE role = 'steward';

-- name: add_organization
INSERT INTO organizations (name, is_demo) VALUES (:name, :is_demo);

-- name: organization_by_name
SELECT id, name FROM organizations WHERE name = :name COLLATE NOCASE;

-- name: count_demo_organizations
SELECT COUNT(*) FROM organizations WHERE is_demo = 1;

-- name: add_user
INSERT INTO users (name, email, password_hash, role, organization_id, membership)
VALUES (:name, :email, :password_hash, :role, :organization_id, :membership);

-- name: set_password
UPDATE users SET password_hash = :password_hash WHERE id = :id;

-- name: add_notice
INSERT INTO notices (user_id, text, link, created_at) VALUES (:user_id, :text, :link, :at);

-- name: unread_notices
SELECT id, text, link, created_at FROM notices
WHERE user_id = :user_id AND read_at IS NULL ORDER BY id DESC;

-- name: mark_notices_read
UPDATE notices SET read_at = :at WHERE user_id = :user_id AND read_at IS NULL;

-- name: people_asking_to_join
SELECT u.id, u.name AS person, o.name AS organization FROM users u JOIN organizations o ON o.id = u.organization_id
WHERE u.membership = 'asked' ORDER BY u.id;

-- name: set_membership
UPDATE users SET membership = :membership WHERE id = :id;

-- name: borrower_groups
-- Groups a new borrower can ask to join. The library's own group is left out.
SELECT o.name FROM organizations o
WHERE NOT EXISTS (SELECT 1 FROM users u WHERE u.organization_id = o.id AND u.role = 'steward')
ORDER BY o.name;
