"""Workspace operations for the project-supplied workspace templates."""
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
def profile(root):
    data=read(root/'workspace.json',{})
    targets={}
    sources=set(files(root))
    for key,path in data.get('targets',{}).items():
        if not re.fullmatch(r'[a-zA-Z0-9_-]+',key):
            raise ValueError('Invalid target identifier')
        if path in sources and re.fullmatch(r'robonix_manifest(\..+)?\.ya?ml',Path(path).name):
            targets[key]=path
    data['targets']=targets
    return data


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
             ROBONIX_HOME=os.path.expanduser(d['robonix_home']),SIM_PYTHON=python,
             PYTHONDONTWRITEBYTECODE='1',PYTHONUNBUFFERED='1')
    if action=='dev.create':
        if root.exists():
            raise ValueError('Workspace already exists')
        if not d.get('project') or not d.get('template'):
            raise ValueError('Configure a project and choose a template')
        project=Path(d['project']).expanduser().resolve()
        template=(project/d['template']).resolve()
        if not template.is_relative_to(project) or not (template/'workspace.json').is_file():
            raise ValueError('Choose a template containing workspace.json inside the configured project')
        if ROOT.is_relative_to(template):
            raise ValueError('Template contains workspace storage')
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            dest=Path(tmp)
            for key in files(template):
                if not (template/key).resolve().is_relative_to(template):
                    raise ValueError('Invalid template path')
                (dest/key).parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(template/key,dest/key)
            spec=profile(dest)
            (dest/'.kit').write_text('1')
            os.rename(dest,root)
        return dict(output='Created '+name,workspace=str(root),required=spec.get('required',[]))
    if not (root/'.kit').is_file():
        raise ValueError('Create workspace first')
    os.chdir(root)
    ev=Path('evidence')
    ev.mkdir(exist_ok=True)
    spec=profile(root)
    targets=spec['targets']
    runs={r:read(ev/(r+'.json')) for r in targets if (ev/(r+'.json')).exists()}
    if action=='dev.read':
        key=d['file']
        if key not in files(root) or not (root/key).resolve().is_relative_to(root):
            raise ValueError('Invalid source path')
        return dict(content=Path(key).read_text())
    if action=='dev.inspect':
        build=read(Path('.built'))
        for r in runs.values():
            r['current']=bool(build and r.get('source_sha256')==build['source_sha256'])
        return dict(files=files(root),runs=runs,build=build,targets=targets,editable=spec.get("editable",[]),required=spec.get("required",[]))
    if action=='dev.stop':
        if not any(v.get('state')=='running' for v in runs.values()):
            raise ValueError('No active mission')
        Path('.cancel').touch()
        return dict(output='Cancellation requested')
    lock=stack.enter_context((root/'.lock').open('a'))
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if action in ('dev.write','dev.patch'):
        key=d['file']
        if key not in spec.get("editable",[]) or key=="workspace.json" or Path(key).is_absolute() or any(part.startswith(".") for part in Path(key).parts) or not (root/key).resolve().is_relative_to(root):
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
        elif key.endswith('.py'):
            compile(value,key,'exec')
        save(Path(key),value)
        Path('.built').unlink(missing_ok=True)
        return dict(output='Saved '+key)
    paths=files(root)
    for key in spec.get('required',[]):
        if key not in paths:
            raise ValueError('Missing '+key)
    hashes=dict(source_sha256=hash_files(paths))
    for component,prefixes in spec.get('components',{}).items():
        if not re.fullmatch(r'[a-z][a-z0-9_]*',component) or component=='source':
            raise ValueError('Invalid component name')
        hashes[component+'_sha256']=hash_files([k for k in paths if k.startswith(tuple(prefixes))])
    if action=='dev.build':
        Path('.built').unlink(missing_ok=True)
        if spec.get('build') not in paths:
            raise ValueError('Missing workspace build script')
        tests=run(['python3','-B',spec['build']],env)
        if hash_files(files(root))!=hashes['source_sha256']:
            raise ValueError('Sources changed during build')
        save(Path('.built'),json.dumps(hashes))
        return dict(output=tests,**hashes)
    if action!='dev.run' or d['robot'] not in targets or spec.get('runner') not in paths:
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
        subprocess.Popen(['python3','-B',spec['runner'],robot,targets[robot]],env=env,stdin=subprocess.DEVNULL,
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
