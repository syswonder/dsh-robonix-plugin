"""Check the recorded campus job against sampled positions and an exhaustive packing oracle."""
import hashlib
import itertools
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(filename):
    return json.loads((ROOT / filename).read_text())


def require(value, description):
    if not value:
        raise ValueError(description)


def check(robot, job):
    record = read(robot + '.json')
    trace = read(robot + '.trace.json')
    require(record['passed'] and record['robot'] == robot, 'failed run')
    report = json.loads(record['result']['details'])
    pending = report['pending_handoffs']
    deferred = report['deferred_ids']
    orders = job['orders']
    require(sorted(pending + deferred) == sorted(o['id'] for o in orders), 'order accounting')
    chosen = [o for o in orders if o['id'] in pending]
    weight = sum(o['weight'] for o in chosen)
    require(weight == report['packed_weight'] <= job['capacity'], 'capacity')
    best = max(sum(o['priority'] for o in subset)
               for n in range(len(orders)+1) for subset in itertools.combinations(orders, n)
               if sum(o['weight'] for o in subset) <= job['capacity'])
    require(sum(o['priority'] for o in chosen) == best, 'suboptimal load')
    require({s['id']: sorted(s['order_ids']) for s in report['stops']} ==
            {s['id']: sorted(o['id'] for o in chosen if o['stop'] == s['id'])
             for s in job['stops']}, 'stop assignment')
    require(record['door_floors'] == [1, 2, 1], 'floor sequence')
    require(len(trace) == record['samples'], 'incomplete trace')
    for p in trace:
        lift=p['lift']
        if lift['moving']:
            require(lift['door']=='closed' and abs(p['x']-6.6)<.24, 'unsafe ride')
        if 5.45 < p['x'] < 5.8:
            require(not lift['moving'] and lift['door']=='open', 'door crossing')
    pickup = job['waypoints']['pickup']['x']
    targets = [(1, pickup), (1, 6.6), (2, 6.6), (2, 4.), (2, 3.5), (2, 6.6), (1, 6.6), (1, pickup)]
    i = 0
    for floor, x in targets:
        def near(p):
            return (not p['lift']['moving'] and p['lift']['floor'] == floor and
                    abs(p['z'] - trace[0]['z'] - (floor-1)*3.4) < .12 and
                    math.hypot(p['x']-x,p['y']) < .16)
        i = next((k+2 for k in range(i,len(trace)-1) if near(trace[k]) and near(trace[k+1])), None)
        require(i is not None, f'missing samples near {floor}F x={x}')
    require(near(trace[-1]), 'return')
    print(robot, record['plan'], f'priority={best}, load={weight}, samples={len(trace)}')
    return record


if __name__ == '__main__':
    a, b = (check(r,read('job.json')) for r in ('tiago','go2'))
    require(a['plan'] != b['plan'], 'plan reused')
    for key in ['skill_sha256','source_sha256']:
        require(a[key] == b[key], key)
    kit = ROOT.parents[1]/'kit'
    digest = hashlib.sha256()
    inputs = [kit/'channels.py', *(kit/'skill').rglob('*'), *(ROOT/'skill').glob('*.py')]
    for path in sorted((p for p in inputs if p.is_file() and '__pycache__' not in p.parts),
                       key=lambda p: str(p.relative_to(kit if kit in p.parents else ROOT))):
        name = str(path.relative_to(kit if kit in path.parents else ROOT))
        digest.update(name.encode()+b'\0'+path.read_bytes())
    require(a['skill_sha256']==digest.hexdigest(), 'recorded code differs from example')
    print('Verified', a['skill_sha256'])
