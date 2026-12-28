"""Stories that run on the real network: the attacks and Recall."""

from agentnet.stories.bad_work import bad_work
from agentnet.stories.fake_owners import fake_owners
from agentnet.stories.fake_reviews import fake_reviews
from agentnet.stories.impersonation import impersonation

ATTACKS = {
    "impersonation": impersonation,
    "fake-reviews": fake_reviews,
    "bad-work": bad_work,
    "fake-owners": fake_owners,  # our own extra, it partly gets through
}
