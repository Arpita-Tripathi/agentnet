"""Commands:

python -m agentnet demo                      make a quiz from the biology notes
python -m agentnet demo SUBJECT              biology, civics, geography, history or physics
python -m agentnet demo NOTES_FILE SUBJECT   make a quiz from your own notes
python -m agentnet attack NAME               run one attack
python -m agentnet recall                    show earlier bad work being called back
python -m agentnet dashboard                 watch and stop agents in the browser
python -m agentnet config                    show the AI settings
"""

import os
import sys
from pathlib import Path

import uvicorn

from agentnet.ai import AIError, make_ai
from agentnet.config import Config, load_config
from agentnet.core.hub import Hub
from agentnet.dashboard.server import create_app
from agentnet.examples import SUBJECTS, load_notes
from agentnet.jobs.recall import do_job
from agentnet.network import build_network
from agentnet.stories import ATTACKS
from agentnet.stories.recall_story import run_recall_story


def print_log(hub: Hub, first_line: int = 0) -> None:
    print("\nWHAT THE HUB DID")
    for decision in hub.log[first_line:]:
        mark = "OK     " if decision.accepted else "BLOCKED"
        print(f"  {mark} {decision.agent_id}: {decision.reason}")


def run_demo(ai, notes: str, subject: str) -> None:
    hub, agents = build_network(ai)
    print("AI:", ai.name)
    result = do_job(hub, agents["researcher"], agents, notes, subject)

    print_log(hub)
    print("\nQUIZ")
    for number, item in enumerate(result.work.quiz if result.work else [], start=1):
        print(f"  {number}. {item['question']}\n     Answer: {item['answer']}")
    print("\nTRUST")
    for agent_id, trust in hub.trust.items():
        print(f"  {agent_id}: {trust}")
    print("\nRESULT:", "PASSED" if result.passed else "REJECTED")
    for problem in result.problems:
        print("  -", problem)


def run_attack(ai, name: str) -> None:
    print("AI:", ai.name)
    report = ATTACKS[name](ai)
    hub, bad_agent = report.hub, report.bad_agent
    print(f"ATTACK: {name}")
    print(f"TRIED: {report.tried}")
    print_log(hub, report.first_log_line)
    print(f"\nTRUST of {bad_agent}: {report.trust_before} -> {hub.trust[bad_agent]}")
    if bad_agent in hub.stopped:
        print(f"STOPPED: {hub.stopped[bad_agent]}")
    if bad_agent in hub.flagged:
        print(f"FLAGGED: {hub.flagged[bad_agent]}")
    print("\nRESULT:", "ATTACK STOPPED" if report.stopped else "ATTACK GOT THROUGH")


def run_recall(ai) -> None:
    print("AI:", ai.name)
    hub, start, trust_before = run_recall_story(ai)
    print("STORY: sneaky-writer did 2 jobs that passed. Now it is caught on job 3.")
    print_log(hub, start)
    print("\nFINISHED WORK")
    for work in hub.library:
        print(f"  quiz {work.work_id} by {work.worker}: {work.status}, used by {work.used_by}")
    print("\nTRUST")
    for agent_id, before in trust_before.items():
        print(f"  {agent_id}: {before} -> {hub.trust[agent_id]}")


def run_dashboard(ai) -> None:
    """A hosting service sets PORT. On a laptop, only this computer can open the page."""
    host, port = "127.0.0.1", 8000
    if hosted_port := os.getenv("PORT"):
        host, port = "0.0.0.0", int(hosted_port)
        print("Port", port)
    else:
        print(f"Open http://{host}:{port} (press Ctrl+C here to close)")
    uvicorn.run(create_app(ai), host=host, port=port, log_level="warning")


def show_config(config: Config) -> None:
    print("AI provider:", config.provider)
    print("API key:", "found (hidden)" if config.api_key else "not set")
    print("Model:", config.model or "default")


def main() -> None:
    sys.stdout.reconfigure(errors="replace")  # some terminals cannot show every character
    try:
        config = load_config()
        match sys.argv[1:]:
            case ["demo"]:
                run_demo(make_ai(config), load_notes(), "biology")
            case ["demo", subject] if subject in SUBJECTS:
                run_demo(make_ai(config), load_notes(subject), subject)
            case ["demo", notes_file, subject]:
                notes = Path(notes_file).read_text(encoding="utf-8")
                run_demo(make_ai(config), notes, subject)
            case ["attack", name] if name in ATTACKS:
                run_attack(make_ai(config), name)
            case ["recall"]:
                run_recall(make_ai(config))
            case ["dashboard"]:
                run_dashboard(make_ai(config))
            case ["config"]:
                show_config(config)
            case _:
                sys.exit(f"{__doc__}\nAttack names: {', '.join(ATTACKS)}")
    except (AIError, OSError, ValueError) as error:
        sys.exit(f"Error: {error}")
