"""Offline dispatch MCP: measured navigation, cabin checks, and lift sequencing."""

import json
import time

from channels import call, connect
from robonix_api import Ok, Skill
from starroute_mcp import GuideInput, GuideOutput

from policy import (
    CABIN, GROUND, PICKUP, RETURN, UPSTAIRS,
    plan_delivery, position_confirmed, route_invariants_hold,
    safe_lift_state, serialize_report, validate_job,
)

provider = Skill(id='dispatch_skill', namespace='robonix/skill/dispatch')
NAVIGATE = ('dispatch_skill', 'service/navigation/navigate')
POSE = ('dispatch_skill', 'service/map/get_pose')
LIFT = ('dispatch_skill', 'service/eos/elevator')
NAV_LIMIT = 45.0
LIFT_LIMIT = 45.0
POLL = 0.2


class DispatchError(RuntimeError):
    pass


class Cancelled(DispatchError):
    pass


def _check_cancel(cancel_event):
    if cancel_event is not None and cancel_event.is_set():
        raise Cancelled('dispatch cancelled')


def _wait(seconds, cancel_event):
    _check_cancel(cancel_event)
    if seconds > 0:
        time.sleep(seconds)
    _check_cancel(cancel_event)


def _lift(floor, cancel_event):
    _check_cancel(cancel_event)
    try:
        reply = call(*LIFT, {'input': {'floor': floor}}, timeout=LIFT_LIMIT)
    except Exception as exc:
        _check_cancel(cancel_event)
        raise DispatchError(f'lift floor {floor} request failed or timed out') from exc
    _check_cancel(cancel_event)
    if not safe_lift_state(reply, floor):
        raise DispatchError(f'lift did not finish at floor {floor}, stationary and open')
    return reply.output


def _pose(job, floor, key, cancel_event):
    _check_cancel(cancel_event)
    reply = call(*POSE, {}, timeout=5)
    _check_cancel(cancel_event)
    pose = {'ok': reply.ok, 'frame_id': reply.frame_id, 'x': reply.x, 'y': reply.y}
    if not position_confirmed(job, pose, key=key, floor=floor, tolerance=0.16):
        raise DispatchError(f'pose verification failed at {floor}:{key}')
    return {'key': PICKUP if key == RETURN else key, 'floor': floor, 'x': float(reply.x), 'y': float(reply.y)}


def _verify(job, floor, key, cancel_event):
    # Two readings reduce the risk of accepting one stale interpolation sample.
    _pose(job, floor, key, cancel_event)
    _wait(POLL, cancel_event)
    return _pose(job, floor, key, cancel_event)


def _navigate(point, label, cancel_event):
    _check_cancel(cancel_event)
    expires = time.monotonic() + NAV_LIMIT
    with connect(*NAVIGATE) as channel:
        accepted = False
        try:
            reply = channel.call({'goal': {'header': {'frame_id': 'map'},
                                           'pose': {'position': {'x': point['x'], 'y': point['y']},
                                                    'orientation': {'w': 1.0}}}}, timeout=5)
            accepted = bool(reply.accepted)
            if not accepted:
                raise DispatchError(f'navigation rejected {label}: {reply.detail}')
            while True:
                _check_cancel(cancel_event)
                state = channel.status().state
                if state == 'SUCCEEDED':
                    return
                if state not in ('PENDING', 'RUNNING'):
                    raise DispatchError(f'navigation failed at {label}: {state}')
                remaining = expires - time.monotonic()
                if remaining <= 0:
                    raise DispatchError(f'navigation exceeded {NAV_LIMIT:g}s at {label}')
                _wait(min(POLL, remaining), cancel_event)
        except BaseException:
            # Once accepted, the goal may still be moving; cancel for any local failure.
            if accepted:
                try:
                    channel.cancel()
                except Exception as cancel_error:
                    raise DispatchError(f'could not cancel navigation after failure at {label}') from cancel_error
            raise


@provider.on_init
def init(config):
    return Ok()


@provider.mcp('robonix/skill/dispatch/guide')
def guide(msg: GuideInput) -> GuideOutput:
    cancel_event = getattr(msg, 'cancel_event', None)
    _check_cancel(cancel_event)
    job = validate_job(json.loads(msg.destination))
    plan = plan_delivery(job)
    if not route_invariants_hold(job, plan['steps']):
        raise DispatchError('invalid planned route')
    measured = []
    lift_events = []
    for step in plan['steps']:
        _check_cancel(cancel_event)
        kind = step['kind']
        if kind == 'move':
            key, floor, point = step['key'], step['floor'], step['point']
            _navigate(point, f'{floor}:{PICKUP if key == RETURN else key}', cancel_event)
            measured.append(_verify(job, floor, key, cancel_event))
        elif kind == 'board':
            floor = step['floor']
            landing = GROUND if floor == 1 else UPSTAIRS
            target = job['upper_floor'] if floor == 1 else 1
            _verify(job, floor, landing, cancel_event)
            _lift(floor, cancel_event)  # current-floor request only, on the verified landing
            try:
                _navigate(job['waypoints'][CABIN][landing], f'{floor}:cabin', cancel_event)
            except BaseException:
                # Return the cabin to the landing where this boarding attempt began.
                if cancel_event is None or not cancel_event.is_set():
                    try:
                        _lift(floor, cancel_event)
                    except Exception:
                        pass
                raise
            # Fresh map coordinates must confirm this floor's cabin before leaving it.
            _verify(job, floor, CABIN, cancel_event)
            _lift(target, cancel_event)
            lift_events.append({'from': floor, 'to': target})
        elif kind == 'cabin_exit':
            floor, landing = step['floor'], step['landing_key']
            _navigate(job['waypoints'][landing], f'{floor}:{landing}', cancel_event)
            measured.append(_verify(job, floor, landing, cancel_event))
        else:
            raise DispatchError(f'unsupported planned step: {kind}')
    return GuideOutput(outcome='completed', details=serialize_report(
        job, plan, measured_stops=measured, lift_events=lift_events,
        pending_handoffs=plan['packed_ids'],
    ))


if __name__ == '__main__':
    provider.run()
