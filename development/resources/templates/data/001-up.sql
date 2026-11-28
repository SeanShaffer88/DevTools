PRAGMA foreign_keys = ON;
CREATE TABLE resource_item (id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, enabled INTEGER NOT NULL DEFAULT 1 CHECK(enabled IN (0,1)));
INSERT INTO resource_item (id,name,enabled) VALUES (1,'Example',1);
