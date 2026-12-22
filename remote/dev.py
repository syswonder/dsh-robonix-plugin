"""Workspace operations for the packaged, headless development kit."""
from contextlib import ExitStack
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = Path.home()/'.local/state/robonix-dsh/dev'
EDIT = ('skill/provider.py','skill/test_skill.py','skill/policy.py','job.json','scene.json')
ROBOTS = ('tiago','go2')


def read(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode='w', delete=False) as f:
        f.write(value)
    os.replace(f.name,path)


def files(root):
    return sorted(str(p.relative_to(root)) for p in root.rglob('*')
                  if p.is_file() and not any(part.startswith('.') or part in
                  ('logs','evidence','rbnx-boot','rbnx-build','__pycache__')
                  for part in p.relative_to(root).parts) and not p.is_symlink())


def hash_files(paths):
    h=hashlib.sha256()
    for name in paths:
        h.update(name.encode()+b'\0'+Path(name).read_bytes())
    return h.hexdigest()


def run(cmd,env):
    p=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                     text=True,timeout=240)
    if p.returncode:
        raise RuntimeError(p.stdout[-11000:] or 'Command failed')
    return p.stdout[-1300:]


def main(action,d):
    with ExitStack() as stack:
        return dispatch(action,d,stack)


def dispatch(action,d,stack):
    ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
    if action=='dev.list':
        return dict(workspaces=sorted(p.name for p in ROOT.iterdir() if (p/'.kit').is_file()))
    name=d['name']
    if not re.fullmatch('[a-z][a-z0-9_]{2,31}',name):
        raise ValueError('Invalid workspace name')
    root=ROOT/name
    if root.is_symlink():
        raise ValueError('Invalid workspace')
    python=str(Path(d['simPython']).expanduser())
    cli=shutil.which(os.path.expanduser(d['rbnx']))
    env=dict(HOME=str(Path.home()),PATH=f'{Path(cli).parent if cli else "/usr/bin"}:{Path.home()}/.local/bin:/usr/local/bin:/usr/bin:/bin',
             ROBONIX_HOME=os.path.expanduser(d['robonix_home']),EOS_PYTHON=python,
             PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1')
    if action=='dev.create':
        if root.exists():
            raise ValueError('Workspace already exists')
        if not cli or not env['ROBONIX_HOME'] or not Path(python).is_file():
            raise ValueError('Configure rbnx, Robonix home and simulation Python in Settings')
        version=run(['rbnx','--version'],env)
        run([python,'-c','import embodiedosworld,mujoco'],env)
        run(['python3','-c','import grpc,grpc_tools'],env)
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            for key,value in d['kit'].items():
                p=Path(tmp)/key
                if '..' in Path(key).parts or Path(key).is_absolute():
                    raise ValueError('Invalid template')
                p.parent.mkdir(parents=True,exist_ok=True)
                p.write_text(value)
            (Path(tmp)/'.kit').write_text(version)
            os.rename(tmp,root)
        return dict(output=version,workspace=str(root),required=['skill/provider.py','job.json','skill/test_skill.py'])
    if not (root/'.kit').is_file():
        raise ValueError('Create workspace first')
    os.chdir(root)
    ev=Path('evidence')
    ev.mkdir(exist_ok=True)
    runs={r:read(ev/(r+'.json')) for r in ROBOTS if (ev/(r+'.json')).exists()}
    if action=='dev.read':
        key=d['file']
        if key not in files(root) or not (root/key).resolve().is_relative_to(root):
            raise ValueError('Invalid source path')
        return dict(content=Path(key).read_text())
    if action=='dev.inspect':
        build=read(Path('.built'))
        for r in runs.values():
            r['current']=bool(build and r.get('source_sha256')==build['source_sha256'])
        return dict(files=files(root),runs=runs,build=build)
    if action=='dev.stop':
        if not any(v.get('state')=='running' for v in runs.values()):
            raise ValueError('No active mission')
        Path('.cancel').touch()
        return dict(output='Cancellation requested')
    lock=stack.enter_context((root/'.lock').open('a'))
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if action in ('dev.write','dev.patch'):
        key=d['file']
        if key not in EDIT or not (root/key).resolve().is_relative_to(root):
            raise ValueError('Invalid edit path')
        value=d['content']
        if action=='dev.patch':
            original=Path(key).read_text()
            before=d.get('before')
            if not before or original.count(before)!=1:
                raise ValueError('Read current source and select exactly one block')
            value=original.replace(before,value,1)
        if not value or len(value)>48000:
            raise ValueError('Empty or oversized file')
        if key.endswith('.json'):
            json.loads(value)
        else:
            compile(value,key,'exec')
        save(Path(key),value)
        Path('.built').unlink(missing_ok=True)
        return dict(output='Saved '+key)
    paths=files(root)
    for key in ['skill/provider.py','job.json','skill/test_skill.py']:
        if key not in paths:
            raise ValueError('Missing '+key)
    hashes=dict(source_sha256=hash_files(paths),skill_sha256=hash_files(
        [k for k in paths if k.startswith('skill/') or k=='channels.py']))
    if action=='dev.build':
        Path('.built').unlink(missing_ok=True)
        run(['python3','-B','execute.py','--generate'],env)
        run(['rbnx','build','-f','robonix_manifest.yaml','--no-update-check'],env)
        env['PYTHONPATH']=':'.join([run(['rbnx','path','robonix-api'],env).strip(),str(root),
            str(root/'skill'),str(root/'skill/rbnx-build/codegen/proto_gen'),
            str(root/'skill/rbnx-build/codegen/robonix_mcp_types')])
        run(['python3','-B','-c','from provider import provider, guide'],env)
        tests=run(['python3','-B','-m','unittest','discover','-s','skill','-v'],env)
        if not re.search(r'Ran [1-9]',tests):
            raise ValueError('No skill tests discovered')
        if hash_files(files(root))!=hashes['source_sha256']:
            raise ValueError('Sources changed during build')
        save(Path('.built'),json.dumps(hashes))
        return dict(output=tests,**hashes)
    if action!='dev.run' or d['robot'] not in ROBOTS:
        raise ValueError('Invalid action or robot')
    if read(Path('.built'))!=hashes:
        raise ValueError('Build and test current sources first')
    shared=stack.enter_context((ROOT/'.ports').open('a'))
    fcntl.flock(shared,fcntl.LOCK_EX|fcntl.LOCK_NB)
    robot=d['robot']
    Path('.cancel').unlink(missing_ok=True)
    state=dict(state='running',robot=robot,**hashes)
    save(ev/(robot+'.json'),json.dumps(state))
    with (ev/(robot+'.log')).open('w') as log:
        subprocess.Popen(['python3','-B','mission.py',robot],env=env,stdin=subprocess.DEVNULL,
                         stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                         pass_fds=(lock.fileno(),shared.fileno()))
    return state


if __name__=='__main__':
    try:
        print(json.dumps(dict(ok=True,**main(sys.argv[1],json.load(sys.stdin)))))
    except BlockingIOError:
        print(json.dumps(dict(ok=False,error='Workspace or simulator is busy')))
    except Exception as exc:
        print(json.dumps(dict(ok=False,error=str(exc))))
