"""A local waypoint controller over the official Robonix navigation contracts."""
import json
import threading
import time
import uuid
from contextlib import ExitStack
from robonix_api import Ok, Service
import eosnav_pb2 as ext
import navigation_pb2 as nav
import map_pb2 as maps
from channels import call, connect
from navigation import Navigator

ID = 'eos_navigation'
BASE = 'primitive/eos/'
GO = 'robonix/service/navigation/navigate'
provider = Service(id=ID, namespace='robonix/service')
lock = threading.Lock()
cancel = threading.Event()
job = dict(id='', state='IDLE', detail='')


def sense():
    return call(ID, BASE+'sense', {'input': {'include_scan': False}}).output


class Base:
    def sense(self):
        if cancel.is_set():
            raise InterruptedError('Cancelled')
        p = self.reader.call({'input': {'include_scan': True}}, timeout=2).output
        return dict(x=p.x, y=p.y, yaw=p.yaw, scan=p.scan,
                    lift=dict(moving=p.moving, floor=p.floor) if p.has_lift else None)

    def twist(self, v, w):
        if not self.writer.call({'input': {'linear': v, 'angular': w}}, timeout=2).output.accepted:
            raise RuntimeError('Velocity rejected')


base = Base()
mapper = Navigator(base)


@provider.on_init
def init(config):
    return Ok()


@provider.grpc('robonix/service/map/get_pose')
def pose(req):
    p = sense()
    return maps.GetPose_Response(ok=True, x=p.x, y=p.y, theta=p.yaw, frame_id='map')


@provider.grpc('robonix/service/eos/map')
def occupancy(req):
    with lock:
        if req.input.update and job['state'] != 'RUNNING':
            with connect(ID, BASE+'sense') as base.reader:
                cancel.clear()
                mapper.observe()
        return ext.Map_Response(output=ext.MapOutput(snapshot=json.dumps(mapper.snapshot())))


@provider.grpc('robonix/service/eos/elevator')
def lift(req):
    target = req.input.floor
    if target not in (1, 2):
        raise ValueError('Unknown floor')
    with lock:
        if job['state'] == 'RUNNING':
            raise RuntimeError('Base must be stopped')
        if not call(ID, BASE+'lift', {'input': {'floor': target}}).output.accepted:
            raise RuntimeError('Lift request rejected')
        end = time.monotonic()+40
        while time.monotonic() < end:
            p = sense()
            if p.has_lift and p.floor == target and not p.moving and p.door == 'open':
                return ext.Elevator_Response(output=ext.ElevatorOutput(floor=p.floor, moving=p.moving, door=p.door))
            time.sleep(.1)
    raise TimeoutError('Lift not ready')


def drive(x, y):
    try:
        with ExitStack() as stack:
            base.reader = stack.enter_context(connect(ID, BASE+'sense'))
            base.writer = stack.enter_context(connect(ID, BASE+'twist'))
            end = mapper.navigate(x, y)
        state, detail = 'SUCCEEDED', json.dumps(end)
    except Exception as exc:
        state, detail = ('CANCELLED' if cancel.is_set() else 'FAILED'), str(exc)
    with lock:
        job.update(state=state, detail=detail)
    print(state, detail, flush=True)


@provider.grpc(GO)
def navigate(req):
    pt = req.goal.pose.position
    with lock:
        if job['state'] == 'RUNNING' or req.goal.header.frame_id != 'map':
            return nav.Navigate_Response(accepted=False, detail='Busy or unsupported frame')
        cancel.clear()
        job.update(id=uuid.uuid4().hex, state='RUNNING', detail='')
        threading.Thread(target=drive, args=(pt.x, pt.y), daemon=True).start()
        return nav.Navigate_Response(accepted=True, run_id=job['id'])


@provider.grpc(GO+'/status')
def status(req):
    with lock:
        known = bool(job['id']) and req.run_id in ('', job['id'])
        return nav.GetNavigationStatus_Response(known=known, state=job['state'] if known else 'UNKNOWN',
                                                 detail=job['detail'] if known else '')


@provider.grpc(GO+'/cancel')
def stop(req):
    with lock:
        ok = job['state'] == 'RUNNING' and req.run_id in ('', job['id'])
        if ok:
            cancel.set()
        return nav.CancelNavigation_Response(accepted=ok)


if __name__ == '__main__':
    provider.run()
