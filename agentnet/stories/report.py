"""What every attack reports when it ends."""

from dataclasses import dataclass

from agentnet.core.hub import Hub


@dataclass
class Report:
    hub: Hub
    first_log_line: int  # the log before this line is only setup
    bad_agent: str
    tried: str
    trust_before: float
    stopped: bool  # True only if the network stopped the whole attack
