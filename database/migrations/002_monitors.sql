BEGIN IMMEDIATE;
CREATE TABLE monitors(
 id INTEGER PRIMARY KEY AUTOINCREMENT,owner INTEGER NOT NULL REFERENCES users,name TEXT NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 70),
 url TEXT NOT NULL,interval INTEGER NOT NULL CHECK(typeof(interval)='integer' AND interval BETWEEN 10 AND 86400),
 timeout INTEGER NOT NULL CHECK(typeof(timeout)='integer' AND timeout BETWEEN 1 AND 30 AND timeout<=interval),
 expected INTEGER NOT NULL CHECK(typeof(expected)='integer' AND expected BETWEEN 100 AND 599),
 paused INTEGER DEFAULT 0,due INTEGER DEFAULT 0,busy INTEGER DEFAULT 0,revision INTEGER DEFAULT 0);
CREATE INDEX due_monitors ON monitors(paused,busy,due);
CREATE INDEX ownership ON monitors(owner,id);
CREATE TABLE checks(id INTEGER PRIMARY KEY,monitor INTEGER REFERENCES monitors ON DELETE CASCADE,
 checked INTEGER DEFAULT(unixepoch()),ms INTEGER NOT NULL,code INTEGER NOT NULL,online INTEGER NOT NULL);
CREATE INDEX recent ON checks(monitor,id DESC);
CREATE TABLE incidents(id INTEGER PRIMARY KEY,monitor INTEGER REFERENCES monitors ON DELETE CASCADE,
 started INTEGER DEFAULT(unixepoch()),recovered INTEGER);
CREATE UNIQUE INDEX one_open ON incidents(monitor) WHERE recovered IS NULL;
CREATE INDEX incident_history ON incidents(monitor,id DESC);
CREATE TRIGGER record_result AFTER INSERT ON checks BEGIN
 INSERT OR IGNORE INTO incidents(monitor) SELECT NEW.monitor WHERE NEW.online=0;
 UPDATE incidents SET recovered=NEW.checked WHERE monitor=NEW.monitor AND recovered IS NULL AND NEW.online=1;
 DELETE FROM checks WHERE monitor=NEW.monitor AND id IN (SELECT id FROM checks WHERE monitor=NEW.monitor ORDER BY id DESC LIMIT -1 OFFSET 500);
 DELETE FROM incidents WHERE monitor=NEW.monitor AND recovered IS NOT NULL AND id IN (SELECT id FROM incidents WHERE monitor=NEW.monitor ORDER BY id DESC LIMIT -1 OFFSET 100);
END;
PRAGMA user_version=2;
COMMIT;
