"""Trust score rules and job receipts."""

from dataclasses import asdict, dataclass

from agentnet.core.identity import KeyPair, is_valid_signature

STARTING_TRUST = 30
MOST_POINTS_PER_JOB = 10
MOST_FROM_UNVERIFIED = 10  # all unverified owners together can give an agent this much
PENALTY = 25  # proven: an invented quote, or pretending to be someone
OUTVOTED_PENALTY = 10  # two other agents disagreed, but AI can be wrong
SUSPEND_BELOW = 15


def points_for_good_work(requester_trust: float, same_owner: bool, earlier_jobs: int) -> float:
    """Good work earns more from a trusted requester, and less each time it repeats."""
    if same_owner:
        return 0
    return round(MOST_POINTS_PER_JOB * requester_trust / 100 / (earlier_jobs + 1), 1)


@dataclass(frozen=True)
class Receipt:
    """Proof of one checked job, signed by the hub."""

    receipt_id: int
    job: int
    requester: str
    worker: str
    passed: bool
    problems: tuple[str, ...]
    trust_change: float
    previous_signature: str  # links each receipt to the one before it


class ReceiptBook:
    def __init__(self) -> None:
        self._keys = KeyPair()
        self.receipts: list[Receipt] = []
        self.signatures: list[str] = []

    def add(
        self,
        job: int,
        requester: str,
        worker: str,
        passed: bool,
        problems: list[str],
        change: float,
    ) -> Receipt:
        previous = self.signatures[-1] if self.signatures else ""
        receipt = Receipt(
            len(self.receipts), job, requester, worker, passed, tuple(problems), change, previous
        )
        self.receipts.append(receipt)
        self.signatures.append(self._keys.sign(asdict(receipt)))
        return receipt

    def find(self, receipt_id: int | None) -> Receipt | None:
        return next((r for r in self.receipts if r.receipt_id == receipt_id), None)

    def is_unchanged(self) -> bool:
        """False if any saved receipt was edited, or one was removed from the middle."""
        previous = ""
        for receipt, signature in zip(self.receipts, self.signatures):
            if receipt.previous_signature != previous:
                return False
            if not is_valid_signature(self._keys.public_key, asdict(receipt), signature):
                return False
            previous = signature
        return len(self.receipts) == len(self.signatures)
