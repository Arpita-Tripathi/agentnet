"""The dashboard server: the page, its state and its buttons."""

import os
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from agentnet.dashboard.session import Session
from agentnet.examples import SUBJECTS
from agentnet.stories import ATTACKS

WEB_FOLDER = Path(__file__).parent / "web"
MAX_TOPIC = 40  # letters. The page has the same limits.
MAX_NOTES = 5000


class OwnNotes(BaseModel):
    subject: str
    notes: str


def create_app(ai, seconds_per_step: float = 0.4) -> FastAPI:
    app = FastAPI(title="Agent network")
    session = Session(ai, seconds_per_step)
    app.state.session = session
    hosts = ["127.0.0.1", "localhost", "testserver"]
    if public_host := os.getenv("RENDER_EXTERNAL_HOSTNAME"):  # set by Render when deployed
        hosts.append(public_host)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    @app.middleware("http")
    async def only_this_page(request: Request, call_next):
        """Other websites open in the same browser must not press our buttons."""
        origin = request.headers.get("origin")
        if request.method == "POST" and origin and urlsplit(origin).netloc != request.url.netloc:
            return JSONResponse({"detail": "This request came from another website."}, 403)
        return await call_next(request)

    @app.get("/")
    def page() -> FileResponse:
        return FileResponse(WEB_FOLDER / "index.html")

    @app.get("/api/state")
    def state() -> dict:
        return session.state()

    @app.post("/api/run/{story}")
    def run(story: str, subject: str = "biology") -> dict:
        if story not in ("quiz", "recall", *ATTACKS) or subject not in SUBJECTS:
            raise HTTPException(404, "There is no such run.")
        session.run(story, subject)
        return session.state()

    @app.post("/api/quiz")
    def quiz_from_own_notes(own: OwnNotes) -> dict:
        subject, notes = own.subject.strip().lower(), own.notes.strip()
        if not subject or not notes:
            raise HTTPException(400, "Write a topic and paste some notes first.")
        if len(subject) > MAX_TOPIC or len(notes) > MAX_NOTES:
            raise HTTPException(
                400, f"Use up to {MAX_TOPIC} letters for the topic and {MAX_NOTES} for the notes."
            )
        session.run("quiz", subject, notes)
        return session.state()

    @app.post("/api/talk")
    def talk() -> dict:
        session.run("talk", "")
        return session.state()

    @app.post("/api/network/{action}")
    def network(action: str) -> dict:
        if action == "stop":
            session.hub.stop_network()
        elif action == "resume":
            session.hub.resume_network()
        else:
            raise HTTPException(404, "Use stop or resume.")
        return session.state()

    @app.post("/api/agents/{agent_id}/{action}")
    def agent(agent_id: str, action: str) -> dict:
        if agent_id not in session.hub.agents or action not in ("stop", "clear"):
            raise HTTPException(404, "There is no such agent or action.")
        if action == "stop":
            session.hub.stop(agent_id, "a person pressed stop")
        else:
            session.hub.clear(agent_id)
        return session.state()

    @app.post("/api/works/{work_id}/{action}")
    def work(work_id: int, action: str) -> dict:
        held = next((w for w in session.hub.library if w.work_id == work_id), None)
        if held is None or action not in ("keep", "remove"):
            raise HTTPException(404, "There is no such quiz or action.")
        if held.status != "on hold" or session.is_running():
            raise HTTPException(409, "This quiz is not waiting for a decision.")
        session.hub.settle_held_work(held, keep=action == "keep")
        return session.state()

    app.mount("/web", StaticFiles(directory=WEB_FOLDER), name="web")
    return app
