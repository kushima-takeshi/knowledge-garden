-- 接続と準備の例を確認します。一時テーブルは接続終了時に消えます。
SELECT current_database(), current_user;
CREATE TEMP TABLE reader (id integer PRIMARY KEY, name text);
CREATE TEMP TABLE loan (id integer PRIMARY KEY, reader_id integer, book text);
INSERT INTO reader VALUES (1, '青木');
INSERT INTO loan VALUES (10, 1, '図鑑'), (11, 1, '詩集');
SELECT id, name FROM reader WHERE id = 1;
SELECT id, reader_id, book FROM loan WHERE reader_id = 1 ORDER BY id;
