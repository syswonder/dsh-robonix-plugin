"""Build this example and check its generated provider before running it."""
import os
from pathlib import Path
import re
import subprocess

def run(*args):
    subprocess.run(args, check=True)

run('python3','-B','execute.py','--generate')
run('rbnx','build','-f','robonix_manifest.yaml','--no-update-check')
root=Path.cwd()
api=subprocess.check_output(['rbnx','path','robonix-api'],text=True).strip()
os.environ['PYTHONPATH']=os.pathsep.join([api,str(root),str(root/'skill'),
    str(root/'skill/rbnx-build/codegen/proto_gen'),str(root/'skill/rbnx-build/codegen/robonix_mcp_types')])
run('python3','-B','-c','from provider import provider, guide')
tests=subprocess.run(['python3','-B','-m','unittest','discover','-s','skill','-v'],
                     stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
print(tests.stdout)
tests.check_returncode()
if not re.search(r'Ran [1-9]',tests.stdout):
    raise ValueError('No skill tests discovered')
