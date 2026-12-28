import time

import pytest

from agentnet.core.hub import Hub
from agentnet.core.identity import KeyPair
from agentnet.core.models import Message, Profile


def add_agent(hub, agent_id, owner, permissions=("submit_work",)):
    owner_keys, agent_keys = KeyPair(), KeyPair()
    hub.register_owner(owner, owner_keys.public_key)
    profile = Profile(agent_id, owner, ("write_quiz",), permissions, agent_keys.public_key)
    assert hub.register_agent(profile, profile.signed_by(owner_keys)).accepted
    return agent_keys


@pytest.fixture
def network():
    hub = Hub()
    return hub, add_agent(hub, "writer", "asha"), add_agent(hub, "mallory", "eve")


def test_genuine_message_is_accepted(network):
    hub, writer_keys, _ = network
    message = Message("writer", "submit_work", {"quiz": "..."})
    assert hub.receive(message, message.signed_by(writer_keys)).accepted


def test_impersonator_is_blocked_and_stopped_but_victim_is_not(network):
    hub, writer_keys, mallory_keys = network
    fake = Message("writer", "submit_work", {})
    decision = hub.receive(fake, fake.signed_by(mallory_keys))
    assert not decision.accepted
    assert decision.culprit == "mallory"
    assert set(hub.stopped) == {"mallory"}
    real = Message("writer", "submit_work", {})
    assert hub.receive(real, real.signed_by(writer_keys)).accepted


def test_outsider_is_blocked_without_blaming_anyone(network):
    hub, _, _ = network
    fake = Message("writer", "submit_work", {})
    decision = hub.receive(fake, fake.signed_by(KeyPair()))
    assert not decision.accepted and decision.culprit is None
    assert hub.stopped == {}


def test_replayed_message_is_blocked(network):
    hub, writer_keys, _ = network
    message = Message("writer", "submit_work", {})
    signature = message.signed_by(writer_keys)
    assert hub.receive(message, signature).accepted
    assert hub.receive(message, signature).reason == "message was already used"


def test_changed_message_is_blocked(network):
    hub, writer_keys, _ = network
    message = Message("writer", "submit_work", {"answer": "CO2"})
    signature = message.signed_by(writer_keys)
    message.body["answer"] = "O2"
    assert not hub.receive(message, signature).accepted


@pytest.mark.parametrize("offset", [-3600, 3600])
def test_message_with_wrong_time_is_blocked(network, offset):
    hub, writer_keys, _ = network
    message = Message("writer", "submit_work", {}, sent_at=time.time() + offset)
    assert not hub.receive(message, message.signed_by(writer_keys)).accepted


def test_agent_cannot_exceed_its_permissions(network):
    hub, writer_keys, _ = network
    message = Message("writer", "check_work", {})
    assert (
        hub.receive(message, message.signed_by(writer_keys)).reason == "not allowed to check work"
    )


def test_stopped_agent_is_blocked(network):
    hub, writer_keys, _ = network
    hub.stop("writer", "human pressed stop")
    message = Message("writer", "submit_work", {})
    assert not hub.receive(message, message.signed_by(writer_keys)).accepted


def test_profile_needs_the_real_owners_signature(network):
    hub, _, _ = network
    profile = Profile("new", "asha", (), (), KeyPair().public_key)
    assert not hub.register_agent(profile, profile.signed_by(KeyPair())).accepted


def test_agent_id_and_owner_name_cannot_be_taken_twice(network):
    hub, _, _ = network
    owner_keys = KeyPair()
    assert not hub.register_owner("asha", owner_keys.public_key).accepted
    hub.register_owner("ravi", owner_keys.public_key)
    copy = Profile("writer", "ravi", (), (), KeyPair().public_key)
    assert not hub.register_agent(copy, copy.signed_by(owner_keys)).accepted
