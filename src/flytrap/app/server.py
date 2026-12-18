"""The app's localhost API (DEC-047). Run it with scripts/app/serve.py, which picks the engine backend."""
import base64
import binascii
import json
import re
from dataclasses import asdict
from functools import lru_cache

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from flytrap.app import circuit, dating, dating_chat, dating_grid, dating_text, faces, info, knobs, layout, live, mind, saved
from flytrap.core import params
from flytrap.core.config import RESULTS, ROOT

EYE = RESULTS / "app" / "eye"        # written by scripts/app/export_eye.py

HOST, PORT = "127.0.0.1", 8765
MANIFEST_NAME = re.compile(r"^[\w.-]+\.json$")


class RunRequest(BaseModel):
    state: dict = Field(default_factory=dict)
    cues: dict[str, float] = Field(default_factory=dict)
    seed: int = 0


@lru_cache(maxsize=1)
def _layout() -> dict:
    return layout.brain_layout()


@lru_cache(maxsize=1)
def _saved() -> list:
    return saved.saved_rates()


@lru_cache(maxsize=1)
def _mind() -> dict:
    return mind.mind_payload(_saved())


@lru_cache(maxsize=4)
def _eye(scene: str) -> dict:
    return json.loads((EYE / f"{scene}.json").read_text(encoding="utf-8"))


class ScoreRequest(BaseModel):
    layer: str
    photos: list[str]                      # base64, exactly three (the page averages one person's photos)


class CrowdRequest(BaseModel):
    step: int
    draw: int = 0


class RoundRequest(BaseModel):
    males: list[dict]
    her: dict


class ChatRequest(BaseModel):
    him: dict
    her: dict
    history: list[dict] = Field(default_factory=list)
    reply: str = ""
    change: dict | None = None


FACE_SCRIPT = "scripts/app/fetch_face_models.py"


def _grid_ready() -> bool:
    try:
        dating._grid()
        return True
    except FileNotFoundError:
        return False


def _dating(call):
    """Runs one dating call: bad input 422, a male not matched 409, a missing grid 503 naming its script."""
    try:
        return call()
    except dating_chat.NotMatched as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=503, detail=f"{e} (run {dating_grid.SCRIPT})") from e
    except (KeyError, TypeError, ValueError) as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


def _validated(req: RunRequest):
    try:
        return knobs.validate(req.state, req.cues)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


def create_app() -> FastAPI:
    app = FastAPI(title="Carcass (localhost)")

    @app.get("/api/status")
    def status():
        engine = "offline" if live.BACKEND is None else ("building" if live.CACHE.building else "ready")
        return {"engine": engine, "cached": [[str(k[0]), k[1], k[2]] for k in live.CACHE.keys()]}

    @app.get("/api/layout")
    def get_layout():
        return _layout()

    @app.get("/api/saved")
    def get_saved(file: str | None = None):
        if file is None:
            return _saved()
        rows = [r for r in _saved() if r["file"] == file]
        if not rows:
            raise HTTPException(status_code=404, detail=f"no saved file {file!r}")
        return rows

    @app.get("/api/mind")
    def get_mind():
        try:
            return _mind()
        except FileNotFoundError as e:
            raise HTTPException(status_code=503, detail=f"missing result file: {e}") from e

    @app.get("/api/reachability")
    def get_reachability():
        try:
            return circuit.reachability()
        except FileNotFoundError as e:
            raise HTTPException(status_code=503, detail=f"missing result file: {e}") from e

    @app.get("/api/summary")
    def get_summaries():
        return {k: p.relative_to(ROOT).as_posix() for k, p in mind.SUMMARIES.items()}

    @app.get("/api/summary/{key}")
    def get_summary(key: str):
        if key not in mind.SUMMARIES:
            raise HTTPException(status_code=404, detail=f"no summary file {key!r}")
        try:
            return mind.summary(key)
        except FileNotFoundError as e:
            raise HTTPException(status_code=503, detail=f"missing result file: {e}") from e

    @app.get("/api/literature")
    def get_literature():
        return info.literature_rows()

    @app.get("/api/manifest/{name}")
    def get_manifest(name: str):
        path = live.RUNS / name
        if not MANIFEST_NAME.match(name) or path.parent != live.RUNS or not path.is_file():
            raise HTTPException(status_code=404, detail=f"no run manifest {name!r}")
        return json.loads(path.read_text(encoding="utf-8"))

    @app.get("/api/neuron/{idx}")
    def get_neuron(idx: int):
        row = layout.neuron(idx)
        if row is None:
            raise HTTPException(status_code=404, detail=f"{idx} is not a model neuron")
        return row

    @app.get("/api/knobs")
    def get_knobs():
        return knobs.knobs()

    @app.get("/api/ledger")
    def get_ledger():
        return info.ledger_rows()

    @app.get("/api/scaffolds")
    def get_scaffolds():
        return info.scaffold_cards()

    @app.get("/api/eye/{scene}")
    def get_eye(scene: str):
        if scene not in live.SCENES or not (EYE / f"{scene}.json").exists():
            raise HTTPException(status_code=404, detail=f"no saved eye view {scene!r}; scenes: {live.SCENES}")
        return _eye(scene)

    @app.post("/api/encounter")
    def post_encounter(req: RunRequest):
        state, cues = _validated(req)
        return live.encounter(state, cues, req.seed)

    @app.post("/api/quickrate")
    def post_quickrate(req: RunRequest):
        state, cues = _validated(req)
        return live.quick_rate(state, cues, first_seed=req.seed)

    @app.get("/api/dating/status")
    def dating_status():
        return {"grid": _grid_ready(), "faces": faces.ready(), "llm": False}

    @app.post("/api/dating/score")
    def dating_score(req: ScoreRequest):
        if not faces.ready():
            raise HTTPException(status_code=503, detail=f"face files missing: run {FACE_SCRIPT}")
        if len(req.photos) != 3:
            raise HTTPException(status_code=422, detail="send exactly three photos of one person")
        for i, p in enumerate(req.photos):
            if len(p) * 3 // 4 > dating_chat.MAX_PHOTO_BYTES:
                raise HTTPException(status_code=413, detail={"reason": "too large", "photo": i})
        try:
            photos = [base64.b64decode(p, validate=True) for p in req.photos]
        except (binascii.Error, ValueError) as e:
            raise HTTPException(status_code=422, detail={"reason": "unreadable", "photo": None}) from e
        try:
            return faces.score(photos, req.layer)
        except faces.FaceError as e:
            raise HTTPException(status_code=422, detail={"reason": e.reason, "photo": e.photo}) from e
        except ValueError as e:
            raise HTTPException(status_code=422, detail=str(e)) from e

    def males_out(pairs, her) -> list[dict]:
        return [{"him": asdict(h), **dating_chat.profile(h), "yes": yes}
                | ({} if h.matched else {"why_not": dating.why_not(h, her)}) for h, yes in pairs]

    @app.get("/api/dating/table")
    def dating_table():
        """Every cell of the saved grid, the level rows, the fly beside each level, her scent steps in Hz and the
        why-not-yet wording: all the page needs to draw a rate (design B)."""
        def run():
            return {"cells": dating.table(), "levels": dating_text.LEVEL_ROWS, "fly": dating_text.FLY_RATES,
                    "female_hz": list(params.get("app.date_female_hz")), "seeds": params.get("app.date_seeds"),
                    "why": {r: {"title": t, "jokes": dating_text.WHY_JOKES[r]} for r, t in dating_text.WHY_REASONS.items()}}
        return _dating(run)

    @app.post("/api/dating/crowd")
    def dating_crowd(req: CrowdRequest):
        def run():
            her = dating_chat.her_of({"step": req.step})
            return {"males": males_out([(h, h.matched) for h in dating.crowd(req.step, req.draw)], her)}
        return _dating(run)

    @app.post("/api/dating/round")
    def dating_round(req: RoundRequest):
        def run():
            her = dating_chat.her_of(req.her)
            return {"males": males_out(dating.next_round([dating_chat.him_of(m) for m in req.males], her), her)}
        return _dating(run)

    @app.post("/api/dating/open")
    def dating_open(req: ChatRequest):
        return _dating(lambda: dating_chat.open_chat(dating_chat.him_of(req.him), dating_chat.her_of(req.her)))

    @app.post("/api/dating/reply")
    def dating_reply(req: ChatRequest):
        def run():
            change = None if req.change is None else dating.Change(**req.change)
            return dating_chat.turn(dating_chat.him_of(req.him), dating_chat.her_of(req.her), req.history, req.reply,
                                    change)
        return _dating(run)

    @app.post("/api/dating/brain")
    def dating_brain(req: ChatRequest):
        if live.BACKEND is None:
            raise HTTPException(status_code=503, detail="the engine is not running (scripts/app/serve.py)")

        def run():
            him, her = dating_chat.him_of(req.him), dating_chat.her_of(req.her)
            if not him.taps:
                raise ValueError("he has not tapped yet")
            seed = (him.seed + him.taps - 1) % params.get("app.date_seeds")
            return live.encounter(dating_grid.state_of(him.motivation),
                                  dating_grid.cues_of(dating.situation(her), her.step), seed)
        return _dating(run)

    return app


def serve(backend, host: str = HOST, port: int = PORT) -> None:
    import uvicorn   # noqa: PLC0415
    live.use_backend(backend)
    uvicorn.run(create_app(), host=host, port=port)
