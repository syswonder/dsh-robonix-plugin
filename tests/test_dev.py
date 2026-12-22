import tempfile
import json
import unittest
from pathlib import Path
from unittest.mock import patch
import os
from remote import dev


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(os.chdir, Path.cwd())
        patcher = patch.object(dev, 'ROOT', Path(self.tmp.name).resolve())
        patcher.start()
        self.addCleanup(patcher.stop)
        self.d = dict(name='sample', simPython='/usr/bin/python3',rbnx='true',robonix_home='/tmp')
        self.root = dev.ROOT/'sample'
        (self.root/'skill').mkdir(parents=True)
        (self.root/'.kit').touch()
        (self.root/'workspace.json').write_text(json.dumps(dict(
            targets={'cart':'robonix_manifest.cart.yaml'},editable=['skill/provider.py'])))

    def test_example_targets_follow_installed_manifests(self):
        self.assertEqual(dev.main('dev.inspect', self.d)['targets'], {})
        (self.root/'robonix_manifest.cart.yaml').touch()
        self.assertEqual(dev.main('dev.inspect', self.d)['targets'],
                         {'cart': 'robonix_manifest.cart.yaml'})

    def test_custom_template(self):
        src=dev.ROOT/'project'/'template'
        src.mkdir(parents=True)
        (src/'workspace.json').write_text(json.dumps(dict(targets={'rover':'robonix_manifest.yaml'},
            editable=['service.py'],required=['service.py'],build='check.py',runner='run.py')))
        (src/'robonix_manifest.yaml').touch()
        (src/'check.py').write_text('print("checked")')
        args=dict(self.d,name='other',project=str(src.parent),template='template')
        dev.main('dev.create',args)
        self.assertEqual(dev.main('dev.inspect',args)['targets'],{'rover':'robonix_manifest.yaml'})
        dev.main('dev.write',dict(args,file='service.py',content='x=1'))
        self.assertEqual(dev.main('dev.build',args)['output'].strip(),'checked')
        with self.assertRaises(ValueError):
            dev.main('dev.create',dict(args,name='bad',template='..'))

    def test_scope(self):
        for key in ('../escape.py','skill/../mission.py','boot.sh','mission.py'):
            with self.assertRaises(ValueError):
                dev.main('dev.write',dict(self.d,file=key,content='pass'))
        with self.assertRaises(ValueError):
            dev.main('dev.inspect',dict(self.d,name='..'))

    def test_atomic_edit(self):
        data = dict(self.d,file='skill/provider.py',content='n = 1')
        dev.main('dev.write',data)
        Path('.built').write_text('{}')
        with self.assertRaises(SyntaxError):
            dev.main('dev.patch',dict(data,before='1',content='('))
        self.assertTrue(Path('.built').exists())
        dev.main('dev.patch',dict(data,before='1',content='2'))
        self.assertEqual(dev.main('dev.read',data)['content'],'n = 2')
        self.assertFalse(Path('.built').exists())
        with self.assertRaises(ValueError):
            dev.main('dev.patch',dict(data,before='1',content='3'))
