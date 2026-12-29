"""Independent checks for the local workflow; no Vision service or archived footage required."""
from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

import local_ocr
from memory import read, write, remember
import review
import studio


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_ocr(self):
        rows = [dict(confidence=1,words=[dict(text='£57K/yr',box=[10,10,110,36])])]
        self.assertEqual(len(local_ocr.find(rows,'£57k',True)),1)
        self.assertFalse(local_ocr.find(rows,'£57k'))
        self.assertFalse(local_ocr.find(rows,'£5',True))
        im = self.root/'shot.png'
        Image.new('RGB',(180,60),'white').save(im)
        for observations in [rows+rows,[dict(rows[0],confidence=.4)]]:
            with patch.object(local_ocr,'observe',return_value=(observations,self.root/'cache.json')):
                with self.assertRaisesRegex(ValueError,'ручная проверка'):
                    local_ocr.locate(im,'£57k')

    def test_selection(self):
        lines = [dict(y0=y,y1=y+20,words=[[10,60],[70,130]]) for y in [5,35]]
        self.assertEqual(local_ocr.selection(lines,[[70,5,130,25],[10,35,60,55]]),'1:2-2:1')
        self.assertIsNone(local_ocr.selection(lines,[[10,5,60,25],[10,35,60,55]]))

    def test_compare(self):
        prev,new = [self.root/k for k in ('v1','v2')]
        for i,d in enumerate([prev,new]):
            write(d/'scene.json',dict(pause=i))
            write(d/'meta.json',dict(alpha=False,duration=1,fps=3,regions=[[0,0,100,100]]))
            a = np.zeros((3,108,192,3),np.uint8)
            a[1,80,110] = 200*i
            np.savez_compressed(d/'frames.npz',frames=a)
        with patch.object(review,'movie_frame',return_value=Image.new('RGB',(3840,2160))):
            result = review.compare(prev,new)
        self.assertEqual(result['peak'],1/3)
        self.assertIn('вне ожидаемой',result['warnings'][0])

    def test_memory(self):
        for ep in ('series','film'):
            for i,tag in enumerate(('approved','preview','render')):
                remember(self.root,self.root/'work/versions'/ep/str(i),dict(episode=ep,name='intro',type='translate'),tag)
            state = read(self.root/'work/state'/f'{ep}.json')
            self.assertTrue(state['scenes']['intro']['approved'].endswith(ep+'/0'))
            self.assertTrue(state['scenes']['intro']['render'].endswith(ep+'/2'))

    def test_batch(self):
        config = self.root/'batch.json'
        write(config,dict(episode='new',scenes=[dict(type='bad'),dict(type='salary')]))
        version = self.root/'work/versions/ok/v001'
        write(version/'meta.json',{})
        Image.new('RGB',(720,222)).save(version/'quick.jpg')
        with patch.object(studio,'ROOT',self.root),patch.object(studio,'run',side_effect=[ValueError('bad'),version]),redirect_stdout(io.StringIO()):
            with self.assertRaises(SystemExit):
                studio.batch(config,False)
        report = read(next(self.root.rglob('report.json')))
        self.assertEqual(report[0]['error'],'bad')
        self.assertTrue(report[1]['file'].endswith('quick.jpg'))

    def test_brief(self):
        for phrase,kind in [('выдели и переведи','translate'),('пролистай и переведи','scroll_translate'),
                            ('выдели жёлтым без перевода','highlight'),('просто анимация','custom')]:
            self.assertEqual(studio.choose(phrase),kind)
