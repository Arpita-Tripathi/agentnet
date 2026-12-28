from dataclasses import replace

import pytest

from agentnet.agents.roles import Researcher
from agentnet.ai import SavedAI
from agentnet.core.trust import points_for_good_work
from agentnet.examples import load_notes
from agentnet.jobs.recall import do_job
from agentnet.network import build_network, join
from agentnet.stories import ATTACKS


@pytest.fixture
def finished_job():
    hub, agents = build_network(SavedAI())
    do_job(hub, agents["researcher"], agents, load_notes(), "biology")
    return hub, agents


@pytest.mark.parametrize("name", ["impersonation", "fake-reviews", "bad-work"])
def test_attack_is_stopped(name):
    assert ATTACKS[name](SavedAI()).stopped


def test_points_shrink_and_same_owner_earns_nothing():
    assert points_for_good_work(60, False, 0) == 6
    assert points_for_good_work(60, False, 1) == 3
    assert points_for_good_work(60, True, 0) == 0


def test_repeat_jobs_earn_less(finished_job):
    hub, agents = finished_job
    assert hub.trust["biology-writer"] == 33
    do_job(hub, agents["researcher"], agents, load_notes(), "biology")
    assert hub.trust["biology-writer"] == 34.5


def test_real_review_is_saved_but_trust_does_not_change(finished_job):
    hub, agents = finished_job
    before = dict(hub.trust)
    assert agents["researcher"].review(hub, "biology-writer", 0, "Clear questions").accepted
    assert hub.trust == before and len(hub.reviews) == 1


def test_fake_praise_does_not_flag_a_rival(finished_job):
    hub, agents = finished_job
    assert not agents["history-writer"].review(hub, "biology-writer", None, "Great").accepted
    assert set(hub.flagged) == {"history-writer"}


def test_edited_or_removed_receipt_is_noticed(finished_job):
    hub, _ = finished_job
    book = hub.receipt_book
    assert book.is_unchanged()
    original = book.receipts[0]
    book.receipts[0] = replace(original, trust_change=50)
    assert not book.is_unchanged()
    del book.receipts[0], book.signatures[0]
    assert not book.is_unchanged()


def test_fake_owners_gain_a_little_but_not_more():
    """This attack partly gets through. WRITEUP.pdf explains why."""
    report = ATTACKS["fake-owners"](SavedAI())
    assert not report.stopped
    assert report.hub.trust["star-writer"] == 40  # six jobs would give 48 without the limit


def test_verified_owners_can_give_more_than_the_limit():
    hub, agents = build_network(SavedAI())
    for number in range(6):
        client = Researcher(f"client-{number}", f"school-{number}", "biology", SavedAI())
        join(hub, client.profile.owner, client, verified=True)
        do_job(hub, client, agents, load_notes(), "biology")
    assert hub.trust["biology-writer"] == 48
