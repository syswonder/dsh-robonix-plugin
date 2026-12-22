"""Check planar goal arrival through a Robonix MCP skill."""
from robonix_api import Ok, Skill
from arrival_mcp import ArrivalResult, PositionCheck

from .logic import arrived

provider = Skill(id="arrival", namespace="robonix/skill/arrival")


@provider.on_init
def init(cfg: dict):
    return Ok()


@provider.mcp("robonix/skill/arrival/check")
def check(msg: PositionCheck) -> ArrivalResult:
    """Check planar goal arrival. Coordinates and non-negative tolerance are in metres."""
    return ArrivalResult(arrived=arrived(msg.x, msg.y, msg.goal_x, msg.goal_y, msg.tolerance))


if __name__ == "__main__":
    provider.run()
