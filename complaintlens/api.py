"""The web server: a thin layer that turns HTTP requests into calls to the functions above.

    uv run uvicorn complaintlens.api:app        then open http://127.0.0.1:8000
"""

import json
from contextlib import asynccontextmanager
from datetime import date

import numpy as np
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from complaintlens import store
from complaintlens.category import categories
from complaintlens.config import DATA, EMBEDDINGS, RESULTS, WEB
from complaintlens.embed import embed
from complaintlens.extract import find_facts, find_names
from complaintlens.pipeline import CannotAnalyze, analyze
from complaintlens.search import most_similar

memory: dict = {}  # the vectors stay in memory: searching 30 000 of them takes milliseconds


@asynccontextmanager
async def lifespan(_: FastAPI):
    with store.connect() as db:
        added = db.execute("SELECT vector FROM complaints WHERE vector IS NOT NULL ORDER BY row")
        extra = [np.frombuffer(r["vector"], dtype=np.float32) for r in added]
    vectors = np.load(EMBEDDINGS)
    memory["vectors"] = np.vstack([vectors, *extra]) if extra else vectors
    memory["average"] = vectors.mean(0)
    memory["centres"] = np.load(DATA / "problem_centres.npy")
    embed(["warm up"]), find_names(["warm up"]), categories()  # load the models now, not on first click
    yield


app = FastAPI(title="ComplaintLens", lifespan=lifespan)


class Complaint(BaseModel):
    text: str = Field(max_length=20_000)


CARD = "row, id, date, category, issue, company, state, text, language, level, score, problem"


def _cards(db, found: list[tuple[int, float]]) -> list[dict]:
    """Complaint cards for search results, in the same order, with their similarity."""
    marks = ",".join("?" * len(found))
    sql = f"SELECT {CARD} FROM complaints WHERE row IN ({marks})"
    rows = {r["row"]: store.as_dict(r) for r in db.execute(sql, [i for i, _ in found])}
    return [{**rows[i], "similarity": round(s, 3)} for i, s in found if i in rows]


def _fingerprint(vector: np.ndarray) -> list[int]:
    """What makes this vector different from the average complaint, from -100 to 100, to draw it."""
    difference = vector - memory["average"]
    return (100 * difference / np.abs(difference).max()).round().astype(int).tolist()


@app.get("/api/overview")
def overview() -> dict:
    with store.connect() as db:
        one = lambda sql: db.execute(sql).fetchone()[0]
        return {
            "complaints": one("SELECT count(*) FROM complaints"),
            "companies": one("SELECT count(DISTINCT company) FROM complaints"),
            "first": one("SELECT min(date) FROM complaints"),
            "last": one("SELECT max(date) FROM complaints"),
            "levels": dict(map(tuple, db.execute("SELECT level, count(*) FROM complaints GROUP BY 1"))),
            "categories": [dict(r) for r in db.execute(
                "SELECT category AS name, count(*) AS count, sum(level = 'High') AS high"
                " FROM complaints GROUP BY 1 ORDER BY 2 DESC")],
            "alerts": [store.as_dict(r) for r in db.execute(
                "SELECT * FROM alerts ORDER BY week DESC, z DESC")],
            "problems": [store.as_dict(r) for r in db.execute("SELECT * FROM problems ORDER BY size DESC")],
        }


@app.get("/api/problems/{problem}")
def one_problem(problem: int) -> dict:
    with store.connect() as db:
        row = db.execute("SELECT * FROM problems WHERE id = ?", (problem,)).fetchone()
        if row is None:
            raise HTTPException(404, "This problem does not exist.")
        top = lambda col: [dict(r) for r in db.execute(
            f"SELECT {col} AS name, count(*) AS count FROM complaints"
            f" WHERE problem = ? AND {col} != '' GROUP BY 1 ORDER BY 2 DESC LIMIT 5", (problem,))]
        alerts = db.execute("SELECT * FROM alerts WHERE kind = 'problem' AND key = ? ORDER BY week DESC",
                            (str(problem),))
        all_weeks = [json.loads(r["weeks"]) for r in db.execute("SELECT weeks FROM problems")]
        return {**store.as_dict(row), "all_weeks": [sum(w) for w in zip(*all_weeks, strict=True)], "alerts": [store.as_dict(a) for a in alerts],
                "companies": top("company"), "issues": top("issue"), "categories": top("category")}


@app.get("/api/complaints")
def list_complaints(
    problem: int | None = None, category: str | None = None, level: str | None = None,
    company: str | None = None, order: str = "urgent", page: int = Query(0, ge=0), size: int = Query(50, ge=1, le=100),
) -> dict:
    filters = {"problem": problem, "category": category, "level": level, "company": company}
    used = {k: v for k, v in filters.items() if v is not None}
    where = " AND ".join(f"{k} = :{k}" for k in used) or "1"
    by = "date DESC, score DESC" if order == "recent" else "score DESC, date DESC"
    with store.connect() as db:
        total = db.execute(f"SELECT count(*) FROM complaints WHERE {where}", used).fetchone()[0]
        rows = db.execute(f"SELECT {CARD} FROM complaints WHERE {where} ORDER BY {by}, row DESC"
                          " LIMIT :size OFFSET :start", {**used, "size": size, "start": page * size})
        return {"total": total, "items": [store.as_dict(r) for r in rows]}


@app.get("/api/complaints/{complaint}")
def one_complaint(complaint: str) -> dict:
    with store.connect() as db:
        row = db.execute("SELECT * FROM complaints WHERE id = ?", (complaint,)).fetchone()
        if row is None:
            raise HTTPException(404, "This complaint does not exist.")
        found = most_similar(memory["vectors"][row["row"]], memory["vectors"], 6)
        similar = _cards(db, [(i, s) for i, s in found if i != row["row"]])
        problem = db.execute("SELECT name FROM problems WHERE id = ?", (row["problem"],)).fetchone()
    facts = find_facts(row["text"], find_names([row["text"]])[0])
    return {**store.as_dict(row), "facts": facts, "similar": similar, "problem_name": problem["name"],
            "fingerprint": _fingerprint(memory["vectors"][row["row"]])}


@app.get("/api/search")
def search(q: str = Query(min_length=2, max_length=2000), mode: str = "meaning") -> list[dict]:
    with store.connect() as db:
        if mode == "words":
            return _cards(db, [(i, 0.0) for i in store.find_by_words(db, q, 30)])
        return _cards(db, most_similar(embed([q])[0], memory["vectors"], 30))


@app.post("/api/analyze")
def analyze_text(complaint: Complaint) -> dict:
    try:
        result = analyze(complaint.text, memory["vectors"], memory["centres"])
    except CannotAnalyze as error:
        raise HTTPException(422, str(error)) from error
    result["fingerprint"] = _fingerprint(result.pop("vector"))
    with store.connect() as db:
        result["similar"] = _cards(db, result["similar"])
        name = db.execute("SELECT name FROM problems WHERE id = ?", (result["problem"],)).fetchone()
    return {**result, "problem_name": name["name"]}


@app.post("/api/complaints", status_code=201)
def add_complaint(complaint: Complaint) -> dict:
    """Analyse again on the server (never trust the browser's copy) and store the safe text only."""
    try:
        r = analyze(complaint.text, memory["vectors"], memory["centres"])
    except CannotAnalyze as error:
        raise HTTPException(422, str(error)) from error
    with store.connect() as db:
        row = len(memory["vectors"])
        store.insert(db, "complaints", [{
            "row": row, "id": f"NEW-{row}", "date": date.today().isoformat(),
            "category": r["category"]["name"], "issue": "", "company": "", "state": "",
            "text": r["text"], "language": r["language"]["code"], "level": r["priority"]["level"],
            "score": r["priority"]["score"], "reasons": r["priority"]["reasons"],
            "problem": r["problem"], "vector": r["vector"].tobytes()}])
    memory["vectors"] = np.vstack([memory["vectors"], r["vector"]])
    return {"id": f"NEW-{row}"}


@app.get("/api/results")
def results() -> dict:
    """The JSON files written by the experiments: the screen shows exactly these numbers."""
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(RESULTS.glob("*.json"))}


if WEB.exists():
    app.mount("/assets", StaticFiles(directory=WEB / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def website(path: str) -> FileResponse:
        file = (WEB / path).resolve()
        inside = file.is_relative_to(WEB.resolve()) and file.is_file()
        return FileResponse(file if inside else WEB / "index.html")
