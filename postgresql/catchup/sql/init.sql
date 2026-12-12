-- 練習用の表を消し、開始状態（教材4件・記録5件）に戻します。
-- 何度実行しても同じ状態になります。学習の途中でデータがずれたら、これを再実行します。
--
-- docker compose exec -T db psql -U learner -d study_lab -v ON_ERROR_STOP=1 -f - < sql/init.sql

BEGIN;

SET LOCAL client_min_messages TO warning;

DROP TABLE IF EXISTS study_session;
DROP TABLE IF EXISTS resource;

CREATE TABLE resource (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    title text NOT NULL UNIQUE,
    level integer NOT NULL DEFAULT 1 CHECK (level BETWEEN 1 AND 5)
);

CREATE TABLE study_session (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    resource_id bigint NOT NULL REFERENCES resource(id),
    studied_on date NOT NULL,
    minutes integer NOT NULL CHECK (minutes > 0)
);

INSERT INTO resource (title, level) VALUES
    ('SQL基礎', 2),
    ('Java設計', 3),
    ('Docker入門', 1),
    ('DB設計', 2);

INSERT INTO study_session (resource_id, studied_on, minutes) VALUES
    (1, DATE '2026-04-01', 25),
    (1, DATE '2026-04-02', 15),
    (2, DATE '2026-04-02', 40),
    (2, DATE '2026-05-01', 10),
    (4, DATE '2026-03-31', 30);

COMMIT;

SELECT (SELECT COUNT(*) FROM resource) AS resources,
       (SELECT COUNT(*) FROM study_session) AS sessions;
