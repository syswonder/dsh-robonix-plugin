"""Sunset stargazing route from Club Street to the second-floor lounge."""
from robonix_api import Ok, Skill
from stargazer_mcp import RouteAction, RouteState

from .logic import next_action

provider = Skill(id="stargazer", namespace="robonix/skill/stargazer")


@provider.on_init
def init(cfg: dict):
    return Ok()


@provider.mcp("robonix/skill/stargazer/next_action")
def route(msg: RouteState) -> RouteAction:
    """Choose a step for outside, lobby, cabin or lounge given lift floor, motion and door (open or closed)."""
    return RouteAction(action=next_action(msg.stage, msg.floor, msg.moving, msg.door))


if __name__ == "__main__":
    provider.run()
