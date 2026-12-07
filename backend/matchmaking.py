"""Persistent human queue, bounded searches and rating-aware pairing."""
import json
import secrets
import time
from backend.storage import ServiceError
from backend.matchmaking_metrics import record as record_queue_exit
from tools.game_config import STADIUMS

DEFAULTS={'rating_window':200,'widen_per_second':5,'heartbeat_timeout':90,'search_timeout':300}


class Matchmaking:
    def matchmaking_settings(self):
        return {**DEFAULTS,**self.config['general'].get('matchmaking',{})}

    def leave_queue(self, profile, outcome='other', ended=None):
        entry=self.store.db.execute('SELECT joined,heartbeat,tournament_id FROM matchmaking_queue WHERE profile_id=?',(profile,)).fetchone()
        if entry:
            now=time.time() if ended is None else ended
            if outcome=='expired':
                settings=self.matchmaking_settings()
                now=min(now,entry['heartbeat']+settings['heartbeat_timeout'],entry['joined']+settings['search_timeout'])
            record_queue_exit(self.store.db,entry,outcome,now)
        self.store.db.execute('DELETE FROM matchmaking_queue WHERE profile_id=?',(profile,))

    def join_queue(self, profile, stadiums=None, tournament=None):
        if self.store.active_match(profile):
            raise ServiceError('MATCH_ACTIVE','Finish your current match before searching')
        if tournament is not None:
            settings=self.tournament_config(tournament)
            if not settings['start_time'] <= time.time() < settings['end_time']:
                raise ServiceError('TOURNAMENT_CLOSED','This tournament is outside its configured time window')
            rating=self.store.profile(profile)['statistics']['rating']
            if not settings.get('min_rating',0)<=rating<=settings.get('max_rating',100000):
                raise ServiceError('TOURNAMENT_RATING','Your rating is outside this tournament’s allowed range')
            self.knockout_eligible(profile,settings)
            stadiums=[settings['stadium']]
            tournament=str(settings['id'])
        enabled={i for i,name in enumerate(STADIUMS,1) if self.config['stadiums'][name]['enabled']}
        if tournament is None: stadiums=sorted(enabled)
        if not isinstance(stadiums,list) or not stadiums or any(not isinstance(i,int) or isinstance(i,bool) or i not in enabled for i in stadiums):
            raise ServiceError('INVALID_STADIUM','Choose one or more enabled stadiums')
        if self.spectator_match(profile):
            raise ServiceError('PLAYER_BUSY','Stop spectating before searching')
        self.cancel_challenges(profile)
        now=time.time()
        existing=self.store.db.execute('SELECT tournament_id FROM matchmaking_queue WHERE profile_id=?',(profile,)).fetchone()
        if existing and existing['tournament_id'] != tournament: self.leave_queue(profile,'replaced',now)
        self.store.db.execute('INSERT INTO matchmaking_queue(profile_id,stadiums_json,joined,heartbeat,tournament_id) VALUES(?,?,?,?,?) ON CONFLICT(profile_id) DO UPDATE SET stadiums_json=excluded.stadiums_json,joined=CASE WHEN matchmaking_queue.tournament_id IS excluded.tournament_id THEN matchmaking_queue.joined ELSE excluded.joined END,heartbeat=excluded.heartbeat,tournament_id=excluded.tournament_id',
                              (profile,json.dumps(sorted(set(stadiums))),now,now,tournament))
        if tournament is not None: self.register_tournament(profile,settings)
        self.match_queued_players()

    def match_queued_players(self):
        now=time.time(); settings=self.matchmaking_settings()
        expired=self.store.db.execute('SELECT profile_id,tournament_id FROM matchmaking_queue WHERE heartbeat<? OR joined<?',(now-settings['heartbeat_timeout'],now-settings['search_timeout'])).fetchall()
        for entry in expired:
            if entry['tournament_id'] is not None:self.emit(entry['profile_id'],'TOURNAMENT_OFFER_CANCELED',{})
            self.leave_queue(entry['profile_id'],'expired',now)
        rows=self.store.db.execute('SELECT * FROM matchmaking_queue ORDER BY joined,profile_id').fetchall()
        available=[]
        for row in rows:
            if self.store.active_match(row['profile_id']): self.leave_queue(row['profile_id']);continue
            if row['tournament_id'] is not None:
                try:
                    tournament=self.tournament_config(row['tournament_id'])
                    if not tournament['start_time'] <= now < tournament['end_time']: raise ServiceError('TOURNAMENT_CLOSED','Tournament ended')
                except ServiceError:
                    self.leave_queue(row['profile_id'],'tournament_closed',now);continue
            available.append(row)
        matched=set()
        for i,first in enumerate(available):
            if first['profile_id'] in matched: continue
            rating=self.store.profile(first['profile_id'])['statistics']['rating']
            choices=[]
            for second in available[i+1:]:
                if second['profile_id'] in matched or self.blocked(first['profile_id'], second['profile_id']): continue
                if first['tournament_id'] != second['tournament_id']: continue
                if first['tournament_id'] is not None and not self.knockout_pair_allowed(first['tournament_id'],first['profile_id'],second['profile_id']):continue
                if first['tournament_id'] is None:
                    # Older clients may have queued for disjoint stadiums. Open search
                    # has one shared pool; tournaments retain their configured ground.
                    common=set(range(1,len(STADIUMS)+1))
                else:
                    common=set(json.loads(first['stadiums_json'])) & set(json.loads(second['stadiums_json']))
                common={n for n in common if self.config['stadiums'][STADIUMS[n-1]]['enabled']}
                if not common: continue
                distance=abs(rating-self.store.profile(second['profile_id'])['statistics']['rating'])
                window=settings['rating_window']+settings['widen_per_second']*(now-min(first['joined'],second['joined']))
                if distance<=window: choices.append((distance,second['joined'],second['profile_id'],second,sorted(common)))
            if choices:
                _,_,_,second,stadiums=min(choices,key=lambda c:c[:3])
                stadium=secrets.choice(stadiums)
                self.create_match(first['profile_id'],second['profile_id'],stadium, tournament=int(first['tournament_id']) if first['tournament_id'] is not None else None, source="tournament" if first['tournament_id'] is not None else "matchmaking")
                matched.update((first['profile_id'],second['profile_id']))

    def waiting_stadium_summary(self, profile):
        """Per-stadium counts and distinct other live open-queue players."""
        counts={str(i):0 for i,name in enumerate(STADIUMS,1) if self.config['stadiums'][name]['enabled']}
        now=time.time();settings=self.matchmaking_settings()
        rows=self.store.db.execute(
            "SELECT q.stadiums_json FROM matchmaking_queue q WHERE q.profile_id<>? "
            "AND q.tournament_id IS NULL AND q.heartbeat>=? AND q.joined>=? "
            "AND NOT EXISTS(SELECT 1 FROM blocks b WHERE (b.owner=? AND b.target=q.profile_id) "
            "OR (b.target=? AND b.owner=q.profile_id)) "
            "AND NOT EXISTS(SELECT 1 FROM participants p JOIN matches m ON m.id=p.match_id "
            "WHERE p.profile_id=q.profile_id AND COALESCE(json_extract(m.state_json,'$.phase'),'')!='ended')",
            (profile,now-settings['heartbeat_timeout'],now-settings['search_timeout'],profile,profile))
        total=0
        for entry in rows:
            accepted=counts.keys()
            if accepted:total+=1
            for key in accepted:counts[key]+=1
        return counts,total

    def waiting_stadium_counts(self, profile):
        return self.waiting_stadium_summary(profile)[0]

    def matchmaking_status(self, profile):
        row=self.store.db.execute('SELECT * FROM matchmaking_queue WHERE profile_id=?',(profile,)).fetchone()
        counts,total=self.waiting_stadium_summary(profile)
        playing={str(i):0 for i,name in enumerate(STADIUMS,1) if self.config['stadiums'][name]['enabled']}
        for entry in self.store.db.execute("SELECT json_extract(m.state_json,'$.stadium') AS stadium, COUNT(DISTINCT p.profile_id) AS players FROM matches m JOIN participants p ON p.match_id=m.id JOIN presence pr ON pr.profile_id=p.profile_id WHERE COALESCE(json_extract(m.state_json,'$.phase'),'')!='ended' AND pr.seen >= ? GROUP BY stadium",(time.time()-self.matchmaking_settings()['heartbeat_timeout'],)):
            if str(entry['stadium']) in playing: playing[str(entry['stadium'])]=entry['players']
        return {'status':'waiting' if row else 'idle', 'joined':row['joined'] if row else None,
                'stadiums':json.loads(row['stadiums_json']) if row else [],
                'tournament':row['tournament_id'] if row else None,
                'waiting_players':self.store.db.execute('SELECT COUNT(*) FROM matchmaking_queue').fetchone()[0],
                'waiting_by_stadium':counts,'waiting_opponents':total,'playing_by_stadium':playing}
