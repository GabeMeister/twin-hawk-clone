CREATE TABLE players (
	id INTEGER PRIMARY KEY,
	key_hash TEXT NOT NULL UNIQUE,
	name TEXT NOT NULL,
	best_ms INTEGER NOT NULL,
	best_at INTEGER NOT NULL,
	plays INTEGER NOT NULL,
	first_played INTEGER NOT NULL,
	last_played INTEGER NOT NULL
);
CREATE INDEX players_best ON players (best_ms DESC, best_at);
CREATE TABLE used_runs (nonce TEXT PRIMARY KEY, used_at INTEGER NOT NULL);
