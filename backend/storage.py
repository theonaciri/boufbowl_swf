"""SQLite state, authenticated device sessions, ordered delivery and retry safety."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import secrets
import sqlite3
import threading
import time
import uuid
from backend.migrations import migrate
from backend.results import POLICY_VERSION, result_kind, fresh_statistics, credit


class ServiceError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


# Matches that are still running. Partial index matches_active serves exactly this text.
ACTIVE_MATCH = "COALESCE(json_extract(state_json,'$.phase'),'')!='ended'"


class Store:
    def __init__(self, path):
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.changed = threading.Condition(self.lock)
        self.waiters = {}
        self.pending_notifications = set()
        self.commit_callbacks = []
        # Called after every committed transaction; the service uses it to
        # recompute its next timer instead of polling state.
        self.on_commit = None
        self.closed = False
        self.db = sqlite3.connect(str(path), check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript("""
            PRAGMA foreign_keys=ON;
            PRAGMA journal_mode=WAL;
            PRAGMA busy_timeout=10000;
            PRAGMA cache_size=-4096;
        """)
        try:
            migrate(self.db)
        except BaseException:
            self.db.close()
            raise
        from backend.tracking import init_schema
        init_schema(self.db)
        from backend.matchmaking_metrics import init_schema as init_matchmaking_metrics
        init_matchmaking_metrics(self.db)

    @contextmanager
    def transaction(self):
        callbacks = []
        with self.lock:
            if self.closed: raise ServiceError("SERVICE_STOPPING", "Server is shutting down")
            self.db.execute("BEGIN IMMEDIATE")
            self.pending_notifications = set()
            self.commit_callbacks = []
            try:
                yield
            except BaseException:
                self.db.execute("ROLLBACK")
                raise
            else:
                self.db.execute("COMMIT")
                if self.on_commit:
                    self.on_commit()
                for profile in self.pending_notifications:
                    self.notify(profile)
                callbacks = self.commit_callbacks
            finally:
                self.pending_notifications = set()
                self.commit_callbacks = []
        # Simulation must never keep the database locked while waiting on Bun.
        for callback in callbacks:
            callback()

    @contextmanager
    def watch(self, profile):
        """Register before checking the cursor, under the same lock as commit."""
        with self.lock:
            condition, count = self.waiters.get(profile, (threading.Condition(self.lock), 0))
            self.waiters[profile] = (condition, count + 1)
            try:
                yield condition
            finally:
                _, count = self.waiters[profile]
                if count == 1:
                    del self.waiters[profile]
                else:
                    self.waiters[profile] = (condition, count - 1)

    def notify(self, profile):
        if profile in self.waiters:
            self.waiters[profile][0].notify_all()

    def wake_all(self):
        with self.lock:
            for condition, _ in self.waiters.values():
                condition.notify_all()

    def after_commit(self, callback):
        self.commit_callbacks.append(callback)

    @staticmethod
    def digest(value):
        return hashlib.sha256(value.encode()).hexdigest()

    def create_profile(self, nickname, club):
        if not isinstance(nickname, str) or not 1 <= len(nickname.strip()) <= 30 or any(ord(c) < 32 for c in nickname):
            raise ServiceError("INVALID_NAME", "Choose a player name of 1–30 characters")
        identity = str(uuid.uuid4())
        nickname = nickname.strip()
        if self.db.execute("SELECT 1 FROM profiles WHERE nickname=?", (nickname,)).fetchone():
            nickname = nickname[:25] + " " + identity[:4]
        stats = fresh_statistics()
        self.db.execute("INSERT INTO profiles VALUES(?,?,?,?,?)",
                        (identity, nickname, json.dumps(club), json.dumps(stats), time.time()))
        return identity, self.issue_session(identity)

    def issue_session(self, identity, kind='device'):
        self.check_sanctions(identity)
        token = secrets.token_urlsafe(32)
        self.db.execute("INSERT INTO sessions(token_hash,profile_id,expires,kind) VALUES(?,?,?,?)",
                        (self.digest(token), identity, time.time() + 365 * 86400, kind))
        return token

    def session_kind(self, token):
        return self.db.execute('SELECT kind FROM sessions WHERE token_hash=?', (self.digest(token),)).fetchone()[0]

    def authenticate(self, token):
        with self.lock:
            if self.closed:
                raise ServiceError("SERVICE_STOPPING", "Server is shutting down")
            if not isinstance(token, str) or not 16 <= len(token) <= 128:
                raise ServiceError("SESSION_INVALID", "A valid device session is required")
            row = self.db.execute("SELECT profile_id FROM sessions WHERE token_hash=? AND expires>?",
                                  (self.digest(token), time.time())).fetchone()
            if not row:
                deleted = self.db.execute("SELECT 1 FROM deleted_sessions WHERE token_hash=? AND expires>?",
                                          (self.digest(token), time.time())).fetchone()
                if deleted:
                    raise ServiceError("SESSION_DELETED", "Ce profil a été supprimé. Aucune reconnexion automatique n’est possible.")
                raise ServiceError("SESSION_INVALID", "Device session expired or unknown")
            self.check_sanctions(row["profile_id"])
            return row["profile_id"]

    def check_sanctions(self, identity):
        row=self.db.execute("SELECT kind,reason FROM sanctions WHERE profile_id=? AND kind IN ('ban','kick') AND (expires IS NULL OR expires>?) ORDER BY kind LIMIT 1",(identity,time.time())).fetchone()
        if row:raise ServiceError('PLAYER_BANNED' if row['kind']=='ban' else 'PLAYER_KICKED',row['reason'])

    def profile(self, identity):
        row = self.db.execute("SELECT * FROM profiles WHERE id=?", (identity,)).fetchone()
        if not row:
            raise ServiceError("PROFILE_UNKNOWN", "Unknown profile")
        return {"id": identity, "nickname": row["nickname"], "club": json.loads(row["club_json"]),
                "statistics": json.loads(row["statistics_json"])}

    def save_club(self, identity, club):
        self.db.execute("UPDATE profiles SET club_json=? WHERE id=?", (json.dumps(club), identity))

    def save_match(self, match):
        self.db.execute("UPDATE matches SET state_json=?,updated=? WHERE id=?",
                        (json.dumps(match), time.time(), match["id"]))

    def match(self, identity):
        row = self.db.execute("SELECT state_json FROM matches WHERE id=?", (identity,)).fetchone()
        if not row:
            raise ServiceError("MATCH_UNKNOWN", "Unknown match")
        return json.loads(row["state_json"])

    def active_match(self, profile):
        rows = self.db.execute("SELECT m.state_json FROM matches m JOIN participants p ON p.match_id=m.id "
                               "WHERE p.profile_id=? ORDER BY m.id DESC", (profile,)).fetchall()
        for row in rows:
            match = json.loads(row["state_json"])
            if match["phase"] != "ended":
                return match
        return None

    def emit(self, profile, packet):
        self.emit_many((profile,), packet)

    def emit_many(self, profiles, packet):
        profiles = tuple(dict.fromkeys(p for p in profiles if p is not None))
        if not profiles:
            return
        now = time.time()
        payload = json.dumps({"created_at": now, **packet})
        self.db.executemany("INSERT INTO events(profile_id,packet_json,created) VALUES(?,?,?)",
                            ((profile, payload, now) for profile in profiles))
        if self.db.in_transaction:
            self.pending_notifications.update(profiles)
        else:
            with self.lock:
                for profile in profiles:
                    self.notify(profile)

    def poll(self, profile, cursor):
        if not isinstance(cursor, int) or isinstance(cursor, bool) or cursor < 0:
            raise ServiceError("INVALID_CURSOR", "Event cursor must be a nonnegative integer")
        rows = self.db.execute("SELECT seq,packet_json FROM events WHERE profile_id=? AND seq>? ORDER BY seq LIMIT 32",
                               (profile, cursor)).fetchall()
        return [{"seq": row["seq"], **json.loads(row["packet_json"])} for row in rows]

    def reward(self, match, side):
        profile = match["profiles"][side - 1]
        if profile is None:
            return
        score = match["score"]
        outcome = "draws" if score[0] == score[1] else "wins" if score[side - 1] > score[2 - side] else "defeats"
        inserted = self.db.execute("INSERT OR IGNORE INTO match_results VALUES(?,?,?)", (match["id"], profile, outcome)).rowcount
        if inserted:
            statistics = self.profile(profile)["statistics"]
            kind=result_kind(match)
            if kind=='ranked':
                lifetime=statistics.setdefault('lifetime_ranked',{'wins':0,'draws':0,'defeats':0})
                lifetime[outcome]+=1
            if kind=='ranked' and match.get('season_id') is not None and statistics.get('season_id')!=match['season_id']:
                row=self.db.execute('SELECT statistics_json FROM season_rankings WHERE season_id=? AND profile_id=?',(match['season_id'],profile)).fetchone()
                historical=json.loads(row[0]) if row else {'wins':0,'draws':0,'defeats':0,'rating':1000}
                credit(historical,kind,outcome)
                self.db.execute('INSERT OR REPLACE INTO season_rankings VALUES(?,?,?)',(match['season_id'],profile,json.dumps(historical)))
            else:credit(statistics,kind,outcome)
            self.db.execute("UPDATE profiles SET statistics_json=? WHERE id=?", (json.dumps(statistics), profile))

    def backup(self, destination):
        with self.lock, sqlite3.connect(str(destination)) as target:
            self.db.backup(target)

    def close(self):
        with self.changed:
            if not self.closed:
                self.closed = True
                self.db.close()
            self.changed.notify_all()
            self.wake_all()
