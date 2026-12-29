"""Fast regression checks without personal footage or a 4K encode."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from check_render import check, layout
from scenes import KINDS, ROOT, effects
import make_insert


class SceneTests(unittest.TestCase):
    def test_examples(self):
        configs = [json.loads(p.read_text()) for p in (ROOT/'presets').glob('*.json')]
        self.assertEqual({c['type'] for c in configs},set(KINDS))
        for c in configs:
            self.assertTrue((ROOT/'episodes'/(c['episode']+'.json')).exists())
        self.assertEqual(make_insert.parser().parse_args(['shot.png']).fps,30)

    def test_marker_holds(self):
        base = Image.new('RGB',(100,10),'white')
        cfg = {'marks':[[1,1,[0,0,100,10]]]}
        samples = [effects(base,cfg,t) for t in [0,1.5,2,7]]
        self.assertEqual(samples[0].getpixel((1,1)),(255,255,255))
        self.assertEqual(samples[1].getpixel((90,1)),(255,255,255))
        self.assertLess(samples[1].getpixel((10,1))[2],200)
        self.assertEqual(samples[2].tobytes(),samples[3].tobytes())

    def test_layout(self):
        mark = [1,.8,[10,20,40,60]]
        self.assertEqual(len(layout(dict(marks=[mark,mark],ratio=.75,boxes=[[-1,1,2,2]]))),3)
        for name in ['emily','twilight']:
            rect = json.loads((ROOT/'episodes'/(name+'.json')).read_text())['pill']
            self.assertTrue(layout(dict(pill=rect,boxes=[rect])))
            self.assertFalse(layout(dict(pill=rect,boxes=[[0,400,3800,1700]])))

    def test_versions(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            image = folder/'shot.png'
            Image.new('RGB',(500,300),'white').save(image)
            config = folder/'demo.json'
            config.write_text(json.dumps(dict(type='salary',episode='emily',image=str(image),bg=str(image),
                                             duration=3,marks=[[1,.4,[10,20,200,60]]])))
            # Isolate generated versions from users' edits.
            import run_scene
            from unittest.mock import patch
            (folder/'episodes').symlink_to(ROOT/'episodes')
            before = Path.cwd()
            try:
                for index in [1,2]:
                    prior = config.read_bytes()
                    with patch.object(run_scene,'ROOT',folder),patch.object(sys,'argv',[
                            'run_scene.py',str(config),'--set',f'marks.0.0={index}']):
                        run_scene.main()
                    self.assertEqual(prior,config.read_bytes())
                    config = folder/'work/versions/demo'/f'v{index:03d}'/'scene.json'
                    self.assertEqual(json.loads(config.read_text())['marks'][0][0],index)
            finally:
                os.chdir(before)

    def test_bad_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'flash.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=black:s=384x216:r=30:d=1',
                            '-vf',"negate=enable='eq(n,12)'",'-c:v','libx264',str(path)],check=True)
            result = check(path,dict(duration=2,fps=25,alpha=True))
            self.assertGreaterEqual(len(result['errors']),4)
            self.assertTrue(any('скачки' in w for w in result['warnings']))
            result = check(path,dict(size=[384,216],duration=1))
            self.assertTrue(any('Пустые' in w for w in result['warnings']))


if __name__=='__main__':
    unittest.main()
