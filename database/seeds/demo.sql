BEGIN;
INSERT INTO monitors(owner,name,url,interval,timeout,expected,paused)
 SELECT id,'Example website','https://example.com/',60,5,200,1 FROM users;
WITH RECURSIVE seq(n) AS (VALUES(0) UNION ALL SELECT n+1 FROM seq WHERE n<23)
INSERT INTO checks(monitor,checked,ms,code,online)
SELECT id,unixepoch()-(24-n)*60,80+(n*47)%120,CASE n WHEN 18 THEN 503 ELSE 200 END,n!=18 FROM monitors,seq ORDER BY n;
COMMIT;
