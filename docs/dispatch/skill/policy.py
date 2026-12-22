"""Campus dispatch: validation, packing, route and evidence checks."""
import json
import math

PICKUP, GROUND, UPSTAIRS, CABIN, RETURN = 'pickup', 'ground', 'upstairs', 'cabin', 'return'


class JobError(ValueError):
    pass


def _obj(value, name):
    if not isinstance(value, dict):
        raise JobError(f'{name} must be an object')
    return value


def _text(value, name):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise JobError(f'{name} must be a non-empty trimmed string')
    return value


def _int(value, name, minimum=None):
    if type(value) is not int or (minimum is not None and value < minimum):
        raise JobError(f'{name} must be an integer' + (f' >= {minimum}' if minimum is not None else ''))
    return value


def _num(value, name, low=-1000, high=1000):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
        raise JobError(f'{name} must be finite and within [{low}, {high}]')
    return float(value)


def _pose(value, name, floor, center):
    _obj(value, name)
    if set(value) != {'floor', 'x', 'y'} or _int(value['floor'], f'{name}.floor') != floor:
        raise JobError(f'{name} must be on floor {floor}')
    x, y = _num(value['x'], f'{name}.x'), _num(value['y'], f'{name}.y')
    if math.hypot(x - center[0], y - center[1]) > 0.001:
        raise JobError(f'{name} must use the supplied building pose')
    return {'floor': floor, 'x': center[0], 'y': center[1]}


def validate_job(raw):
    """Validate a fresh request; planning never revalidates normalized jobs."""
    _obj(raw, 'job')
    if set(raw) != {'schema_version', 'id', 'capacity', 'upper_floor', 'waypoints', 'stops', 'orders'}:
        raise JobError('job has missing or unknown fields')
    if _int(raw['schema_version'], 'schema_version') != 1:
        raise JobError('unsupported job schema')
    job_id = _text(raw['id'], 'id')
    capacity = _int(raw['capacity'], 'capacity', 1)
    upper = _int(raw['upper_floor'], 'upper_floor')
    if upper != 2:
        raise JobError('the supplied building has exactly two floors')
    wp = _obj(raw['waypoints'], 'waypoints')
    if set(wp) != {PICKUP, GROUND, UPSTAIRS, CABIN}:
        raise JobError('waypoints require pickup, ground, upstairs, cabin')
    pickup = _obj(wp[PICKUP], 'waypoints.pickup')
    if set(pickup) != {'x', 'y'}:
        raise JobError('pickup requires x and y')
    pickup = {name: _num(pickup[name], f'waypoints.pickup.{name}') for name in ('x', 'y')}
    if pickup['y'] != 0 or not 2.1 <= pickup['x'] <= 3.2:
        raise JobError('pickup must lie inside the supplied building beyond the automatic door')
    ground = _pose(wp[GROUND], 'waypoints.ground', 1, (4.6, 0))
    upstairs = _pose(wp[UPSTAIRS], 'waypoints.upstairs', 2, (4.6, 0))
    cabin = _obj(wp[CABIN], 'waypoints.cabin')
    if set(cabin) != {GROUND, UPSTAIRS}:
        raise JobError('cabin requires the two supplied floor poses')
    cabin = {key: _pose(cabin[key], f'waypoints.cabin.{key}', floor, (6.6, 0))
             for key, floor in ((GROUND, 1), (UPSTAIRS, 2))}
    stops = raw['stops']
    if not isinstance(stops, list) or not stops:
        raise JobError('stops must be a non-empty list of distinct points')
    normalized_stops = []
    for index, item in enumerate(stops):
        label = f'stops[{index}]'
        _obj(item, label)
        if set(item) != {'id', 'point'}:
            raise JobError(f'{label} requires id and point')
        ident = _text(item['id'], f'{label}.id')
        if ident in (PICKUP, GROUND, UPSTAIRS, CABIN, RETURN) or any(stop['id'] == ident for stop in normalized_stops):
            raise JobError('stop IDs must be distinct and not reserved')
        _obj(item['point'], f'{label}.point')
        if set(item['point']) != {'x', 'y'}:
            raise JobError('stop point requires x and y')
        point = {name: _num(item['point'][name], f'{label}.point.{name}') for name in ('x', 'y')}
        if point['y'] != 0 or not -3 <= point['x'] <= 4:
            raise JobError('handoff must lie on the supplied upstairs corridor short of the lift gate')
        if any(math.hypot(point['x'] - other['point']['x'], point['y'] - other['point']['y']) < 0.01 for other in normalized_stops):
            raise JobError('handoff coordinates must be distinct')
        normalized_stops.append({'id': ident, 'point': point})
    orders = raw['orders']
    if not isinstance(orders, list) or not orders:
        raise JobError('orders must be a non-empty list')
    normalized_orders, seen = [], set()
    for index, item in enumerate(orders):
        label = f'orders[{index}]'
        _obj(item, label)
        if set(item) != {'id', 'stop', 'weight', 'priority'}:
            raise JobError(f'{label} requires id, stop, weight, priority')
        ident = _text(item['id'], f'{label}.id')
        if ident in seen:
            raise JobError(f'duplicate order ID: {ident}')
        seen.add(ident)
        stop_id = _text(item['stop'], f'{label}.stop')
        if stop_id not in {stop['id'] for stop in normalized_stops}:
            raise JobError(f'unknown stop for order {ident}')
        normalized_orders.append({'id': ident, 'stop': stop_id, 'weight': _int(item['weight'], f'{label}.weight', 1),
                                  'priority': _int(item['priority'], f'{label}.priority')})
    return {'id': job_id, 'capacity': capacity, 'upper_floor': upper,
            'waypoints': {PICKUP: pickup, GROUND: ground, UPSTAIRS: upstairs, CABIN: cabin},
            'stops': normalized_stops, 'orders': normalized_orders}


def route_steps(job, stops):
    """One ground-first tour: pickup, each upstairs point once, return via lift."""
    return [
        {'kind': 'move', 'key': PICKUP, 'floor': 1, 'point': job['waypoints'][PICKUP]},
        {'kind': 'move', 'key': GROUND, 'floor': 1, 'point': job['waypoints'][GROUND]},
        {'kind': 'board', 'floor': 1},
        {'kind': 'cabin_exit', 'floor': 2, 'landing_key': UPSTAIRS},
        *[{'kind': 'move', 'key': stop['id'], 'floor': 2, 'point': stop['point']} for stop in stops],
        {'kind': 'move', 'key': UPSTAIRS, 'floor': 2, 'point': job['waypoints'][UPSTAIRS]},
        {'kind': 'board', 'floor': 2},
        {'kind': 'cabin_exit', 'floor': 1, 'landing_key': GROUND},
        {'kind': 'move', 'key': RETURN, 'floor': 1, 'point': job['waypoints'][PICKUP]},
    ]


def route_invariants_hold(job, steps):
    """Require exactly the expected tour, with handoffs descending in x."""
    ordered_stops = sorted(job['stops'], key=lambda stop: stop['point']['x'], reverse=True)
    expected = [('move', 1, PICKUP), ('move', 1, GROUND), ('board', 1, None),
                ('cabin_exit', 2, UPSTAIRS), *[('move', 2, stop['id']) for stop in ordered_stops],
                ('move', 2, UPSTAIRS), ('board', 2, None), ('cabin_exit', 1, GROUND),
                ('move', 1, RETURN)]
    if not isinstance(steps, list) or len(steps) != len(expected):
        return False
    for step, (kind, floor, key) in zip(steps, expected):
        if not isinstance(step, dict) or step.get('kind') != kind or step.get('floor') != floor:
            return False
        if kind == 'cabin_exit':
            if step.get('landing_key') != key:
                return False
            continue
        if step.get('key') != key:
            return False
        if kind == 'move':
            point = job['waypoints'][PICKUP] if key == RETURN else job['waypoints'].get(key)
            if point is None:
                point = next(stop['point'] for stop in ordered_stops if stop['id'] == key)
            if step.get('point') != point:
                return False
    return True


def plan_delivery(job):
    """Exact 0/1 knapsack: max priority, then min weight, stable on input order."""
    capacity = job['capacity']
    best = {0: (0, 0, ())}  # weight -> (priority sum, negative weight, chosen indices)
    for index, order in enumerate(job['orders']):
        updates = dict(best)
        for weight, (value, negweight, chosen) in best.items():
            if weight + order['weight'] > capacity:
                continue
            new_weight = weight + order['weight']
            candidate = (value + order['priority'], negweight - order['weight'], chosen + (index,))
            if new_weight not in updates or candidate[:2] > updates[new_weight][:2]:
                updates[new_weight] = candidate
        best = updates
    picked = max(best.values(), key=lambda entry: entry[:2])[2]
    packed = [order for i, order in enumerate(job['orders']) if i in picked]
    deferred = [order for i, order in enumerate(job['orders']) if i not in picked]
    stops = sorted(job['stops'], key=lambda stop: stop['point']['x'], reverse=True)
    steps = route_steps(job, stops)
    assert route_invariants_hold(job, steps), 'invalid planned route'
    return {
        'job_id': job['id'], 'capacity': capacity, 'packed_weight': sum(order['weight'] for order in packed),
        'packed_ids': [order['id'] for order in packed], 'deferred_ids': [order['id'] for order in deferred],
        'handoff_ids': {stop['id']: [order['id'] for order in packed if order['stop'] == stop['id']]
                        for stop in stops}, 'steps': steps,
    }


def position_confirmed(job, pose, *, key, floor, tolerance=0.16):
    """Require ok, map frame, and finite coordinates within tolerance of that stop."""
    if not isinstance(pose, dict) or pose.get('ok') is not True or pose.get('frame_id') != 'map':
        return False
    coords = []
    for name in ('x', 'y'):
        value = pose.get(name)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return False
        coords.append(value)
    if type(floor) is not int or floor not in (1, 2):
        return False
    if key == CABIN:
        expected = job['waypoints'][CABIN][GROUND if floor == 1 else UPSTAIRS]
    elif floor == 1:
        expected = job['waypoints'][PICKUP] if key in (PICKUP, RETURN) else job['waypoints'].get(GROUND)
    elif key == UPSTAIRS:
        expected = job['waypoints'][UPSTAIRS]
    else:
        stop = next((stop for stop in job['stops'] if stop['id'] == key), None)
        expected = stop['point'] if stop is not None else None
    if expected is None:
        return False
    return math.hypot(coords[0] - expected['x'], coords[1] - expected['y']) <= tolerance


def safe_lift_state(reply, floor):
    """Require an actual stopped, open elevator reply at the requested floor."""
    output = getattr(reply, 'output', None)
    if output is None:
        return False
    state_floor = getattr(output, 'floor', None)
    return (type(state_floor) is int and state_floor == floor and getattr(output, 'moving', None) is False
            and getattr(output, 'door', None) == 'open')


def serialize_report(job, plan, **evidence):
    """Report measured stops and explicit pending cargo, never inferred receipts."""
    report = {
        'job_id': job['id'], 'capacity': job['capacity'], 'packed_weight': plan['packed_weight'],
        'deferred_ids': plan['deferred_ids'],
        'stops': [{'id': stop_id, 'order_ids': list(plan['handoff_ids'][stop_id])}
                  for stop_id in plan['handoff_ids']],
        'pending_handoffs': list(plan['packed_ids']),
    }
    report.update(evidence)
    return json.dumps(report, separators=(',', ':'), allow_nan=False)
