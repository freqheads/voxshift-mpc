"""Actual-plugin tests for the concept skin, presets, meters and old projects."""
from contextlib import contextmanager
import base64
import ctypes as C
import json
from pathlib import Path
import sys
import unittest

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'comparison'))
from candidate_host import Dispatch, EP, DEFAULTS, render
from run import CANDIDATE

PROGRAMS = [[0,0,0,0,0,0,100,0], [-3,-12,-3,0,0,15,55,0], [-3,12,2,0,0,5,35,0],
            [0,0,-3,0,0,10,100,0], [-3,0,0,0,1,35,100,0], [-3,0,0,0,2,25,100,0], [-3,-5,0,1,0,10,100,0]]
RANGES = [(-24,12),(-12,12),(-12,12),(0,1),(0,2),(0,100),(0,100),(0,1)]


@contextmanager
def loaded(path=CANDIDATE, rate=48000, block=128):
    events, cache = [], {}

    @Dispatch
    def callback(effect, op, index, value, pointer, opt):
        if op == 1: return 2400
        if op == 16: return rate
        if op == 17: return max(128, block)
        if op == 0:
            events.append((index, float(opt)))
            cache[index] = float(opt)
        return 0

    library = C.CDLL(str(path))
    entry = library.VSTPluginMain;entry.argtypes=[Dispatch];entry.restype=EP
    effect = entry(callback);e=effect.contents
    d = lambda op,index=0,value=0,ptr=None,opt=0: e.dispatcher(effect,op,index,value,ptr,opt)
    for _ in range(2):
        d(10,opt=rate);d(11,value=max(block,128));d(0)
    d(2,value=0);d(12,value=1)
    try:
        yield effect,d,events,cache
    finally:
        d(12,value=0);d(1)


def process(effect, source, block=128):
    result = np.empty_like(source)
    ptrs = C.POINTER(C.c_float)*2
    for start in range(0,len(source),block):
        frames=min(block,len(source)-start)
        ins=np.ascontiguousarray(source[start:start+frames].T)
        outs=np.zeros_like(ins)
        effect.contents.processReplacing(effect,ptrs(*(a.ctypes.data_as(C.POINTER(C.c_float)) for a in ins)),
                                         ptrs(*(a.ctypes.data_as(C.POINTER(C.c_float)) for a in outs)),frames)
        result[start:start+frames]=outs.T
    return result


def chunk(dispatch):
    pointer=C.c_void_p()
    size=dispatch(23,ptr=C.byref(pointer))
    return C.string_at(pointer,size)


def restore(dispatch,data):
    buffer=C.create_string_buffer(data)
    return dispatch(24,value=len(data),ptr=buffer)


@unittest.skipUnless(CANDIDATE.exists(),'Build the native plugin first')
class ConceptPluginTests(unittest.TestCase):
    def test_original_controls_and_preset_routes(self):
        with loaded() as (effect,d,events,cache):
            e=effect.contents
            self.assertEqual(e.numParams,11)
            for i in range(8): self.assertEqual(d(26,index=i),1)
            for i in (8,9,10): self.assertEqual(d(26,index=i),0)
            for index,values in enumerate(PROGRAMS):
                e.setParameter(effect,10,index/6)
                self.assertEqual(d(3),index)
                for i,(value,(low,high)) in enumerate(zip(values,RANGES)):
                    self.assertAlmostEqual(e.getParameter(effect,i),(value-low)/(high-low),places=6)
            d(2,value=1)
            self.assertAlmostEqual(e.getParameter(effect,10),1/6,places=6)

    def test_edited_preset_state_is_byte_exact(self):
        with loaded() as (effect,d,events,cache):
            e=effect.contents;e.setParameter(effect,10,1/6)
            e.setParameter(effect,1,.67231);e.setParameter(effect,0,.31234)
            expected=[e.getParameter(effect,i) for i in range(11)]
            before=chunk(d)
            e.setParameter(effect,10,5/6)
            restore(d,before)
            process(effect,np.zeros((256,2),dtype='float32'))
            self.assertEqual([e.getParameter(effect,i) for i in range(11)],expected)
            self.assertEqual(d(3),1)
            self.assertEqual(chunk(d),before)

    def test_actual_legacy_project_controls_restore(self):
        fixture=json.loads((ROOT/'tests/fixtures/voxshift-0.1.0-state.json').read_text())
        with loaded() as (effect,d,events,cache):
            restore(d,base64.b64decode(fixture['chunk_base64']))
            process(effect,np.zeros((256,2),dtype='float32'))
            np.testing.assert_array_equal([effect.contents.getParameter(effect,i) for i in range(8)],fixture['normalized'])

    def test_stereo_meters_notify_and_decay_without_control_automation(self):
        for rate in (44100,48000,96000):
            for block in (32,128,512):
                with self.subTest(rate=rate,block=block), loaded(rate=rate,block=block) as (effect,d,events,cache):
                    events.clear()
                    t=np.arange(round(.4*rate))/rate
                    tone=np.column_stack([.5*np.sin(2*np.pi*997*t),.125*np.sin(2*np.pi*997*t)]).astype('float32')
                    process(effect,tone,block)
                    self.assertGreater(cache[8],.8);self.assertGreater(cache[9],.6)
                    self.assertGreater(cache[8]-cache[9],.15)
                    process(effect,np.zeros((3*rate,2),dtype='float32'),block)
                    self.assertEqual(cache[8],0);self.assertEqual(cache[9],0)
                    self.assertEqual(set(i for i,v in events),{8,9})
                    self.assertTrue(100<=sum(i==8 for i,v in events)<=105)

    @unittest.skipUnless((ROOT/'.sdk-tools/voxshift-before-concept.dylib').exists(),'Previous Mac build not available')
    def test_audio_matches_previous_actual_plugin_exactly(self):
        source=np.random.default_rng(42).normal(0,.1,(24000,2)).astype('float32')
        old=ROOT/'.sdk-tools/voxshift-before-concept.dylib'
        for settings in ({},{'Pitch':-12,'Formant':-3,'Drive':50,'Mix':55}, {'Mode':2,'Drive':25}, {'Bypass':1}):
            controls={**DEFAULTS,**settings}
            a,_=render(old,source,48000,128,controls)
            b,_=render(CANDIDATE,source,48000,128,controls)
            np.testing.assert_array_equal(a,b)


@unittest.skipUnless((ROOT/'plugins/VoxShift/skins/concept-layout.json').exists(),'Generate the skin first')
class SkinAssetsTests(unittest.TestCase):
    def test_animation_atlases_are_live_and_within_memory_budget(self):
        root=ROOT/'plugins/VoxShift/skins'
        layout=json.loads((root/'concept-layout.json').read_text())
        decoded=0
        for name in ['pitch','formant','drive','mix','output-fader','meter-left','meter-right']:
            im=Image.open(root/(name+'.png'))
            count=25 if name.startswith('meter') else (49 if name=='output-fader' else 65)
            self.assertEqual(im.height%count,0)
            height=im.height//count
            self.assertNotEqual(im.crop((0,0,im.width,height)).tobytes(),im.crop((0,im.height-height,im.width,im.height)).tobytes())
            self.assertLessEqual(im.height,16384)
            decoded+=im.width*im.height*4
        self.assertLess(decoded,64*1024**2)
        for group in ('knobs','readouts','buttons','meters'):
            for x,y,w,h in layout[group].values():
                self.assertTrue(x>=0 and y>=0 and x+w<=1280 and y+h<=628)

    def test_static_art_is_original_outside_cleared_values(self):
        root=ROOT/'plugins/VoxShift/skins'
        layout=json.loads((root/'concept-layout.json').read_text())
        original=np.asarray(Image.open(ROOT/'docs/images/voxshift-skin-concept.png').convert('RGBA').resize((1280,628),Image.Resampling.LANCZOS))
        background=np.asarray(Image.open(root/'concept-panel.png').convert('RGBA'))
        keep=np.ones((628,1280),dtype=bool)
        for x,y,w,h in layout['readouts'].values():keep[max(0,y-4):y+h+4,max(0,x-4):x+w+4]=False
        np.testing.assert_array_equal(original[keep],background[keep])

    def test_every_preset_arrow_wraps_and_meters_are_not_touch_controls(self):
        root=ROOT/'plugins/VoxShift/skins'
        data=json.loads((root/'TUI.json').read_text())['pageData']
        definitions={d['key']:d['value'] for d in data['componentDefinitions']['localComponentDefinitions']}
        entries=definitions['Concept surface']['componentsData']
        arrows=[e for e in entries if ' from ' in e['componentData']['name']]
        self.assertEqual(len(arrows),14)
        for entry in arrows:
            name=entry['componentData']['name'];direction,_,selected=name.split()
            target=(int(selected)+(-1 if direction=='previous' else 1))%7
            self.assertEqual(entry['componentData']['data']['buttonId'],target)
            self.assertEqual(entry['bounds']['additionalInvalidatingHandles'],[f'IndexedEnabling/{selected}/7/Data'])
        for entry in entries:
            if entry['componentData']['name'].startswith('meter-'):
                self.assertEqual(entry['componentData']['type'],'Image')
                self.assertEqual(entry['bounds']['acceptsHWFocus'],'No')


if __name__=='__main__':unittest.main()
