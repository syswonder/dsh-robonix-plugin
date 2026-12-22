"""Run one offline deployment and record simulator evidence outside the skill."""
import json
import os
if os.environ.get("SIM_PYTHON"):
    os.environ["EOS_PYTHON"]=os.environ["SIM_PYTHON"]
import math
from pathlib import Path
import socket
import subprocess
import sys
import time

import simulation

robot=sys.argv[1]
base=Path('evidence')/robot
status=base.with_suffix('.json')
state=json.loads(status.read_text())
trace=[]


def save(**fields):
    state.update(fields)
    tmp=base.with_suffix('.tmp')
    tmp.write_text(json.dumps(state))
    tmp.replace(status)


def check():
    if Path('.cancel').exists():
        raise RuntimeError('Cancelled')
    if time.monotonic()-started>300:
        raise TimeoutError('Mission deadline')


def sample():
    raw=simulation.rpc('sim.status',{})
    if not raw or raw['robot']!=robot:
        raise RuntimeError('Unexpected simulator model')
    p={k:raw[k] for k in ('x','y','z','lift')}
    trace.append(dict(t=round(time.monotonic()-started,2),**p))
    if len(trace)%5==1:
        save(phase='executing',position=p)
    return p


def mission():
    manifest=sys.argv[2]
    if Path('rbnx-boot/state.json').exists():
        raise RuntimeError('Existing boot state, refusing to take over')
    for port in (59743,59744,59745,59751,59761,50091,50094):
        with socket.socket() as sock:
            if sock.connect_ex(('127.0.0.1',port))==0:
                raise RuntimeError(f'Port {port} already in use')
    save(phase='starting')
    subprocess.run(['python3','-B','world.py',robot],check=True,timeout=50)
    boot=None
    plan=None
    log=base.with_suffix('.boot')
    try:
        with log.open('w') as f:
            boot=subprocess.Popen(['bash','boot.sh',robot,manifest],stdout=f,stderr=subprocess.STDOUT)
        while 'state dispatch_skill: StateRegistered -> StateInactive' not in log.read_text():
            check()
            if boot.poll() is not None or time.monotonic()-started>80:
                raise RuntimeError(log.read_text()[-900:])
            time.sleep(.4)
        atlas=json.loads(subprocess.check_output(['rbnx','inspect','--server','127.0.0.1:59743'],timeout=10))
        base.with_suffix('.atlas.json').write_text(json.dumps(atlas))
        save(providers=list(atlas['providers']))
        start=sample()
        with base.with_suffix('.run').open('w') as out:
            plan=subprocess.Popen(['python3','-B','execute.py','--timeout','200'],stdout=out,stderr=subprocess.STDOUT)
        while plan.poll() is None:
            check()
            sample()
            time.sleep(.2)
        end=sample()
        output=base.with_suffix('.run').read_text()
        if plan.returncode:
            raise RuntimeError(output[-1600:])
        result=json.loads(output.splitlines()[-1])
        legs=[]
        for p in trace:
            l=p['lift']
            if l['moving']:
                if l['door']!='closed' or math.hypot(p['x']-6.6,p['y'])>.24:
                    raise RuntimeError('Lift safety check failed')
            if 5.45<p['x']<5.8:
                if l['moving'] or l['door']!='open':
                    raise RuntimeError('Door crossing without clearance')
                if not legs or legs[-1]!=l['floor']:
                    legs.append(l['floor'])
        save(end=end,door_floors=legs,rise=max(p['z'] for p in trace)-start['z'],
             result=result,plan=output.split()[1],samples=len(trace))
        if not any(p['lift']['moving'] for p in trace) or state['rise']<3.25 or 2 not in legs:
            raise RuntimeError('No verified cross-floor movement')
    finally:
        if plan and plan.poll() is None:
            plan.terminate()
            plan.wait(timeout=5)
        base.with_suffix('.trace.json').write_text(json.dumps(trace))
        try:
            if boot and boot.poll() is None:
                subprocess.run(['rbnx','shutdown','-f',manifest],timeout=35,check=True)
                boot.wait(timeout=15)
        finally:
            subprocess.run(['python3','-B','world.py','stop'],check=True,timeout=15)


started=time.monotonic()
try:
    mission()
except Exception as exc:
    save(state='failed',passed=False,error=str(exc),phase='stopped')
    raise
else:
    save(state='passed',passed=True,phase='stopped')
