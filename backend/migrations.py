"""Versioned, data-preserving schema migrations.

Version 8 is the baseline schema. Each later entry is applied once, in order,
inside a single transaction that also records its version. A database that is
unversioned, older than the baseline, or newer than this code is refused and
left untouched; nothing here ever drops data.
"""


class SchemaError(RuntimeError):
    """The database cannot be migrated; it has not been modified."""


BASELINE_VERSION = 8

BASELINE = """
CREATE TABLE IF NOT EXISTS schema_versions(version INTEGER PRIMARY KEY);
CREATE TABLE IF NOT EXISTS profiles(
  id TEXT PRIMARY KEY, nickname TEXT NOT NULL COLLATE NOCASE UNIQUE,
  club_json TEXT NOT NULL, statistics_json TEXT NOT NULL, created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(
  token_hash TEXT PRIMARY KEY, profile_id TEXT NOT NULL REFERENCES profiles(id), expires REAL NOT NULL, kind TEXT NOT NULL DEFAULT 'device');
CREATE TABLE IF NOT EXISTS deleted_sessions(
  token_hash TEXT PRIMARY KEY, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS matches(
  id INTEGER PRIMARY KEY AUTOINCREMENT, state_json TEXT NOT NULL, updated REAL NOT NULL);
CREATE TABLE IF NOT EXISTS participants(
  match_id INTEGER NOT NULL REFERENCES matches(id), side INTEGER NOT NULL CHECK(side IN (1,2)),
  profile_id TEXT REFERENCES profiles(id), PRIMARY KEY(match_id,side));
CREATE TABLE IF NOT EXISTS events(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, profile_id TEXT NOT NULL REFERENCES profiles(id),
  packet_json TEXT NOT NULL, created REAL NOT NULL);
CREATE INDEX IF NOT EXISTS events_by_profile ON events(profile_id,seq);
CREATE TABLE IF NOT EXISTS commands(
  profile_id TEXT NOT NULL REFERENCES profiles(id), request_id TEXT NOT NULL,
  request_hash TEXT NOT NULL, response_json TEXT NOT NULL, PRIMARY KEY(profile_id,request_id));
CREATE TABLE IF NOT EXISTS match_results(
  match_id INTEGER NOT NULL REFERENCES matches(id), profile_id TEXT NOT NULL REFERENCES profiles(id),
  outcome TEXT NOT NULL, PRIMARY KEY(match_id,profile_id));
CREATE TABLE IF NOT EXISTS turns(
  match_id INTEGER NOT NULL REFERENCES matches(id), turn INTEGER NOT NULL,
  record_json TEXT NOT NULL, PRIMARY KEY(match_id,turn));
CREATE TABLE IF NOT EXISTS challenges(
  id INTEGER PRIMARY KEY AUTOINCREMENT, host TEXT NOT NULL REFERENCES profiles(id),
  guest TEXT NOT NULL REFERENCES profiles(id), stadium INTEGER NOT NULL,
  status TEXT NOT NULL, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS chat_messages(
  id INTEGER PRIMARY KEY AUTOINCREMENT, sender TEXT NOT NULL REFERENCES profiles(id),
  recipient TEXT REFERENCES profiles(id), match_id INTEGER REFERENCES matches(id),
  message TEXT NOT NULL, created REAL NOT NULL, language TEXT);
CREATE TABLE IF NOT EXISTS spectators(
  profile_id TEXT PRIMARY KEY REFERENCES profiles(id),
  match_id INTEGER NOT NULL REFERENCES matches(id));


CREATE TABLE IF NOT EXISTS accounts(
  username TEXT PRIMARY KEY COLLATE NOCASE,
  profile_id TEXT NOT NULL UNIQUE REFERENCES profiles(id),
  salt TEXT NOT NULL, password_hash TEXT NOT NULL, iterations INTEGER NOT NULL,
  created REAL NOT NULL, recovery_hash TEXT);
CREATE TABLE IF NOT EXISTS auth_attempts(
  bucket TEXT PRIMARY KEY, failures INTEGER NOT NULL, reset_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS matchmaking_queue(
  profile_id TEXT PRIMARY KEY REFERENCES profiles(id), stadiums_json TEXT NOT NULL,
  joined REAL NOT NULL, heartbeat REAL NOT NULL, tournament_id TEXT);


CREATE TABLE IF NOT EXISTS presence(
  profile_id TEXT PRIMARY KEY REFERENCES profiles(id), seen REAL NOT NULL,
  language TEXT NOT NULL DEFAULT 'en');
CREATE TABLE IF NOT EXISTS friendships(
  requester TEXT NOT NULL REFERENCES profiles(id), target TEXT NOT NULL REFERENCES profiles(id),
  status TEXT NOT NULL CHECK(status IN ('pending','accepted')), created REAL NOT NULL,
  PRIMARY KEY(requester,target), CHECK(requester<>target));
CREATE TABLE IF NOT EXISTS blocks(
  owner TEXT NOT NULL REFERENCES profiles(id), target TEXT NOT NULL REFERENCES profiles(id),
  created REAL NOT NULL, PRIMARY KEY(owner,target), CHECK(owner<>target));
CREATE TABLE IF NOT EXISTS chat_subscriptions(
  profile_id TEXT NOT NULL REFERENCES profiles(id), language TEXT NOT NULL,
  PRIMARY KEY(profile_id,language));
CREATE TABLE IF NOT EXISTS replay_access(
  profile_id TEXT NOT NULL REFERENCES profiles(id), match_id INTEGER NOT NULL REFERENCES matches(id),
  PRIMARY KEY(profile_id,match_id));

CREATE TABLE IF NOT EXISTS reports(
  id INTEGER PRIMARY KEY AUTOINCREMENT, reporter TEXT NOT NULL REFERENCES profiles(id),
  target TEXT NOT NULL REFERENCES profiles(id), reason TEXT NOT NULL, created REAL NOT NULL);

CREATE TABLE IF NOT EXISTS tournaments(
  id INTEGER PRIMARY KEY, settings_json TEXT NOT NULL, phase TEXT NOT NULL,
  final_entries_json TEXT, finalized REAL);
CREATE TABLE IF NOT EXISTS tournament_participants(
  tournament_id INTEGER NOT NULL REFERENCES tournaments(id),
  profile_id TEXT NOT NULL REFERENCES profiles(id), joined REAL NOT NULL,
  PRIMARY KEY(tournament_id,profile_id));
CREATE TABLE IF NOT EXISTS tournament_watchers(profile_id TEXT PRIMARY KEY REFERENCES profiles(id));
CREATE TABLE IF NOT EXISTS tournament_intentions(
  tournament_id INTEGER NOT NULL REFERENCES tournaments(id) ON DELETE CASCADE,
  profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE,
  created REAL NOT NULL, PRIMARY KEY(tournament_id,profile_id));
CREATE TABLE IF NOT EXISTS tournament_rewards(
  tournament_id INTEGER NOT NULL REFERENCES tournaments(id), profile_id TEXT NOT NULL REFERENCES profiles(id),
  reward INTEGER NOT NULL, balances_json TEXT NOT NULL, awarded REAL NOT NULL,
  PRIMARY KEY(tournament_id,profile_id));
CREATE TABLE IF NOT EXISTS profile_roles(profile_id TEXT PRIMARY KEY REFERENCES profiles(id), role TEXT NOT NULL CHECK(role IN ('player','moderator','admin')));
CREATE TABLE IF NOT EXISTS sanctions(profile_id TEXT NOT NULL REFERENCES profiles(id),kind TEXT NOT NULL,expires REAL,reason TEXT NOT NULL,actor TEXT REFERENCES profiles(id),PRIMARY KEY(profile_id,kind));
CREATE TABLE IF NOT EXISTS moderation_audit(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT,target TEXT NOT NULL REFERENCES profiles(id),action TEXT NOT NULL,reason TEXT NOT NULL,expires REAL,created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS cosmetic_unlocks(profile_id TEXT NOT NULL REFERENCES profiles(id),item_id TEXT NOT NULL,created REAL NOT NULL,PRIMARY KEY(profile_id,item_id));
CREATE TABLE IF NOT EXISTS economy_ledger(id INTEGER PRIMARY KEY AUTOINCREMENT,profile_id TEXT NOT NULL REFERENCES profiles(id),item_id TEXT NOT NULL,amount_json TEXT NOT NULL,created REAL NOT NULL);
CREATE TABLE IF NOT EXISTS seasons(id INTEGER PRIMARY KEY,settings_json TEXT NOT NULL,closed REAL);
CREATE TABLE IF NOT EXISTS season_rankings(season_id INTEGER NOT NULL REFERENCES seasons(id),profile_id TEXT NOT NULL REFERENCES profiles(id),statistics_json TEXT NOT NULL,PRIMARY KEY(season_id,profile_id));
CREATE TABLE IF NOT EXISTS tournament_rounds(tournament_id INTEGER NOT NULL REFERENCES tournaments(id),round INTEGER NOT NULL,phase TEXT NOT NULL,eligible_json TEXT NOT NULL,PRIMARY KEY(tournament_id,round));
CREATE TABLE IF NOT EXISTS admin_settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS admin_events(id INTEGER PRIMARY KEY AUTOINCREMENT,actor TEXT NOT NULL REFERENCES profiles(id),action TEXT NOT NULL,details TEXT NOT NULL,created REAL NOT NULL);
CREATE INDEX IF NOT EXISTS chat_by_match ON chat_messages(match_id,id);
CREATE INDEX IF NOT EXISTS chat_by_pair ON chat_messages(sender,recipient,id);
"""

# Add new entries at the end: (version, SQL script or callable taking the connection).
MIGRATIONS = [
    (9, """
CREATE INDEX IF NOT EXISTS matches_active ON matches(id) WHERE COALESCE(json_extract(state_json,'$.phase'),'')!='ended';
CREATE INDEX IF NOT EXISTS matches_by_tournament ON matches(json_extract(state_json,'$.tournament')) WHERE json_extract(state_json,'$.tournament') IS NOT NULL;
CREATE INDEX IF NOT EXISTS challenges_pending ON challenges(expires) WHERE status='pending';
CREATE INDEX IF NOT EXISTS tournaments_unfinished ON tournaments(id) WHERE phase!='ended';
CREATE INDEX IF NOT EXISTS rounds_unfinished ON tournament_rounds(tournament_id) WHERE phase!='finished';
CREATE INDEX IF NOT EXISTS presence_by_seen ON presence(seen);
"""),
]

LATEST_VERSION = MIGRATIONS[-1][0] if MIGRATIONS else BASELINE_VERSION


def current_version(db):
    exists = db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='schema_versions'").fetchone()
    return db.execute("SELECT MAX(version) FROM schema_versions").fetchone()[0] if exists else None


def can_migrate(version):
    return version is not None and BASELINE_VERSION <= version <= LATEST_VERSION


def _apply(db, version, step):
    try:
        if callable(step):
            db.execute("BEGIN IMMEDIATE")
            step(db)
            db.execute("INSERT INTO schema_versions VALUES(?)", (version,))
            db.execute("COMMIT")
        else:
            db.executescript("BEGIN IMMEDIATE;\n" + step + "\nINSERT INTO schema_versions VALUES(%d);\nCOMMIT;" % version)
    except BaseException:
        if db.in_transaction:
            db.execute("ROLLBACK")
        raise


def migrate(db):
    """Bring the database to LATEST_VERSION, creating it when it is empty."""
    version = current_version(db)
    if version is None:
        tables = db.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone()[0]
        if tables:
            raise SchemaError("Database has tables but no schema version; it was left unchanged")
        db.executescript("CREATE TABLE IF NOT EXISTS schema_versions(version INTEGER PRIMARY KEY);")
        _apply(db, BASELINE_VERSION, BASELINE)
        version = BASELINE_VERSION
    elif version > LATEST_VERSION:
        raise SchemaError("Database schema %d is newer than this server supports (%d); it was left unchanged" % (version, LATEST_VERSION))
    elif version < BASELINE_VERSION:
        raise SchemaError("Database schema %d is older than the oldest migratable version (%d); it was left unchanged" % (version, BASELINE_VERSION))
    for number, step in MIGRATIONS:
        if number > version:
            _apply(db, number, step)
            version = number
