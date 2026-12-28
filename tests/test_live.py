"""Real AI calls. Run with: pytest -m live"""

import pytest

from agentnet.ai import make_ai
from agentnet.config import load_config
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job
from agentnet.network import build_network
from agentnet.stories import ATTACKS
from agentnet.stories.recall_story import run_recall_story

pytestmark = pytest.mark.live


@pytest.fixture(scope="module")
def ai():
    config = load_config()
    if config.provider == "saved":
        pytest.skip("no live AI in .env")
    return make_ai(config)


@pytest.mark.parametrize(
    "subject, writer",
    [
        ("biology", "biology-writer"),
        ("history", "history-writer"),
    ],
)
def test_live_quiz(ai, subject, writer):
    hub, agents = build_network(ai)
    result = do_job(hub, agents["researcher"], agents, load_notes(subject), subject)
    assert result.passed, result.problems
    assert result.work.worker == writer


@pytest.mark.parametrize("name", ["impersonation", "fake-reviews", "bad-work"])
def test_live_attack_is_stopped(ai, name):
    assert ATTACKS[name](ai).stopped


def test_live_recall(ai):
    hub, _, _ = run_recall_story(ai)
    assert hub.library[0].status == "in use"
    assert hub.library[1].status == "removed"
    assert "sneaky-writer" in hub.stopped
