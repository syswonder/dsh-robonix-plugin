"""Local headless simulation for the EOS deployment."""
import argparse
import json
import os
from pathlib import Path

os.environ['EOS_HEADLESS'] = '1'
import simulation

parser = argparse.ArgumentParser()
parser.add_argument('model',choices=['tiago','go2','stop'])
args = parser.parse_args()
simulation.ROOT.mkdir(mode=0o700,parents=True,exist_ok=True)
if args.model=='stop':
    simulation.main('sim.stop',{})
else:
    state=simulation.main('sim.start',dict(simPython=os.environ['EOS_PYTHON'],
        scene='custom',sceneSpec=json.loads(Path('scene.json').read_text()),
        preset='twilight',robot=args.model))
    print(state['robot'],state['z'])
