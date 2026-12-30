"""The database: one SQLite file with the complaints, the problems and the alerts."""

import json
import sqlite3
from collections.abc import Iterable

from complaintlens.config import DATABASE

SCHEMA = """
CREATE TABLE complaints (
    row INTEGER PRIMARY KEY,          -- position of its vector in data/embeddings.npy
    id TEXT UNIQUE, date TEXT, category TEXT, issue TEXT, company TEXT, state TEXT,
    text TEXT, language TEXT, level TEXT, score INTEGER, reasons TEXT, problem INTEGER,
    vector BLOB                       -- only for complaints added from the app
);
CREATE INDEX by_problem ON complaints(problem, date);
CREATE INDEX by_company ON complaints(company, date);
CREATE INDEX by_score ON complaints(score, date);
CREATE TABLE problems (
    id INTEGER PRIMARY KEY, name TEXT, words TEXT, size INTEGER, category TEXT, main_issue TEXT, weeks TEXT
);
CREATE TABLE alerts (
    kind TEXT, key TEXT, name TEXT,   -- 'problem' and its number, or 'company' and its name
    problem INTEGER,                  -- for a company: the problem most of these complaints are about
    week INTEGER, week_start TEXT, count INTEGER, expected REAL, z REAL, causes TEXT, weeks TEXT
);
CREATE VIRTUAL TABLE words USING fts5(text, content='complaints', content_rowid='row');
CREATE TRIGGER added AFTER INSERT ON complaints BEGIN
    INSERT INTO words(rowid, text) VALUES (new.row, new.text);
END;
CREATE TRIGGER removed AFTER DELETE ON complaints BEGIN
    INSERT INTO words(words, rowid, text) VALUES ('delete', old.row, old.text);
END;
"""


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def as_dict(row: sqlite3.Row) -> dict:
    """A row as a dictionary, with its JSON columns decoded and without its raw vector."""
    d = {k: row[k] for k in row.keys() if k != "vector"}  # noqa: SIM118
    for key in ("reasons", "words", "weeks", "causes"):
        if isinstance(d.get(key), str):
            d[key] = json.loads(d[key])
    return d


def insert(db: sqlite3.Connection, table: str, rows: Iterable[dict]) -> None:
    rows = [{k: json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v
             for k, v in r.items()} for r in rows]
    if rows:
        names = list(rows[0])
        db.executemany(
            f"INSERT INTO {table} ({', '.join(names)}) VALUES ({', '.join(':' + n for n in names)})", rows
        )


def find_by_words(db: sqlite3.Connection, query: str, limit: int) -> list[int]:
    """Classic keyword search (BM25, built into SQLite): rows, best first."""
    words = " OR ".join('"' + w.replace('"', "") + '"' for w in query.split() if w.strip('"'))
    sql = "SELECT rowid FROM words WHERE words MATCH ? ORDER BY bm25(words) LIMIT ?"
    return [r[0] for r in db.execute(sql, (words, limit))] if words else []
