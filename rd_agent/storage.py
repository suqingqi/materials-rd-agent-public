"""Local SQLite evidence store: immutable records, atomic imports, exact filters."""
import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from .contracts import Evidence, Measurement, Origin, Sample

SCHEMA_VERSION = 1

class RecordConflict(ValueError):
    """Existing record ID has different content; never overwrite silently."""

def canonical_json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)

def decode_sample(payload):
    d = json.loads(payload)
    d['origin'] = Origin(d['origin'])
    if d['composition_evidence'] is not None:
        d['composition_evidence'] = Evidence(**d['composition_evidence'])
    properties = []
    for p in d['properties']:
        p['origin'] = Origin(p['origin'])
        if p['evidence'] is not None:
            p['evidence'] = Evidence(**p['evidence'])
        properties.append(Measurement(**p))
    d['properties'] = tuple(properties)
    return Sample(**d)

class Store:
    def __init__(self, path):
        self.path = Path(path).resolve()
        with closing(self._connect()) as con, con:
            version = con.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0, SCHEMA_VERSION):
                raise ValueError(f'unsupported database schema: {version}')
            if version == 0:
                # Never initialize an unrelated SQLite database.
                if con.execute("SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' LIMIT 1").fetchone():
                    raise ValueError('not an empty or recognized RD Agent database')
                con.executescript('''BEGIN;
                    CREATE TABLE records (
                        record_id TEXT PRIMARY KEY, sample_id TEXT NOT NULL,
                        origin TEXT NOT NULL, matrix TEXT NOT NULL,
                        payload TEXT NOT NULL, sha256 TEXT NOT NULL);
                    CREATE INDEX records_scope ON records(origin,matrix,sample_id);
                    CREATE TABLE import_runs (
                        id INTEGER PRIMARY KEY, imported_at TEXT NOT NULL,
                        source TEXT NOT NULL, batch_sha256 TEXT NOT NULL,
                        inserted INTEGER NOT NULL, unchanged INTEGER NOT NULL);
                    PRAGMA user_version=1;
                    COMMIT;''')
            # Fail closed if a user_version-only unrelated database was supplied.
            con.execute('SELECT record_id,payload,sha256 FROM records LIMIT 0')
            con.execute('SELECT id,source FROM import_runs LIMIT 0')

    def _connect(self):
        return sqlite3.connect(self.path, timeout=10)

    def import_samples(self, samples, source):
        if not isinstance(source,str) or not source.strip():
            raise ValueError('import source required')
        prepared = {}
        for sample in samples:
            if not isinstance(sample,Sample): raise ValueError('Sample required')
            payload = canonical_json(asdict(sample))
            # Re-validate nested mutable objects before persistence.
            sample = decode_sample(payload)
            digest = hashlib.sha256(payload.encode()).hexdigest()
            if sample.record_id in prepared:
                raise ValueError('duplicate ID within import batch: '+sample.record_id)
            prepared[sample.record_id] = (sample,payload,digest)
        if not prepared: raise ValueError('empty import batch')
        fingerprint = hashlib.sha256(canonical_json([(k,v[2]) for k,v in sorted(prepared.items())]).encode()).hexdigest()
        inserted = unchanged = 0
        with closing(self._connect()) as con, con:
            con.execute('BEGIN IMMEDIATE')
            for sample,payload,digest in prepared.values():
                existing = con.execute('SELECT payload,sha256 FROM records WHERE record_id=?',(sample.record_id,)).fetchone()
                if existing:
                    if existing != (payload,digest): raise RecordConflict('different record content: '+sample.record_id)
                    unchanged += 1
                else:
                    con.execute('INSERT INTO records VALUES (?,?,?,?,?,?)',(sample.record_id,sample.sample_id,sample.origin.value,sample.matrix,payload,digest))
                    inserted += 1
            run = con.execute('INSERT INTO import_runs(imported_at,source,batch_sha256,inserted,unchanged) VALUES (?,?,?,?,?)',(datetime.now(timezone.utc).isoformat(),source,fingerprint,inserted,unchanged))
            run_id=run.lastrowid
        return {'run_id':run_id,'inserted':inserted,'unchanged':unchanged,'batch_sha256':fingerprint}

    def query(self, *, origin=None, matrix=None, sample_id=None, record_id=None):
        filters=[]; args=[]
        if origin is not None:
            origin = Origin(origin).value
        for field,value in [('origin',origin),('matrix',matrix),('sample_id',sample_id),('record_id',record_id)]:
            if value is not None:
                if not isinstance(value,str) or not value.strip(): raise ValueError(f'{field} must be nonempty text')
                filters.append(field+'=?'); args.append(value)
        sql='SELECT record_id,sample_id,origin,matrix,payload,sha256 FROM records'
        if filters: sql+=' WHERE '+' AND '.join(filters)
        sql+=' ORDER BY record_id'
        with closing(self._connect()) as con:
            rows=con.execute(sql,args).fetchall()
        result=[]
        for rid,sid,org,mat,payload,digest in rows:
            if hashlib.sha256(payload.encode()).hexdigest()!=digest: raise ValueError('record integrity check failed: '+rid)
            s=decode_sample(payload)
            if (s.record_id,s.sample_id,s.origin.value,s.matrix)!=(rid,sid,org,mat): raise ValueError('record index mismatch: '+rid)
            result.append(s)
        return result

    def history(self):
        with closing(self._connect()) as con:
            con.row_factory=sqlite3.Row
            return [dict(row) for row in con.execute('SELECT * FROM import_runs ORDER BY id')]
