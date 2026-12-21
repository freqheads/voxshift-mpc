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

ROOT = Path(__file__).resolve().parents[2]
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
    @unittest.skipUnless((ROOT/'plugins/VoxShift/skins/TUI.json').exists(),'Generate the skin first')
    def test_skin_press_targets_write_native_modes_and_presets(self):
        page=json.loads((ROOT/'plugins/VoxShift/skins/TUI.json').read_text())['pageData']
        definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
        targets=[entry for entry in definitions['Concept surface']['componentsData']
                 if ' hit ' in entry['componentData']['name']]
        self.assertEqual(len(targets),17)
        with loaded() as (effect,dispatch,events,cache):
            for entry in targets:
                name=entry['componentData']['name'];data=entry['componentData']['data']
                parameter=int(entry['handle remapping']['map'][0]['value'].split()[-1])
                if parameter==10:
                    selected=int(name.split()[-1]);effect.contents.setParameter(effect,10,selected/6)
                value=data['buttonId']/(data['numButtonsInGroup']-1)
                effect.contents.setParameter(effect,parameter,value)
                with self.subTest(target=name):
                    self.assertAlmostEqual(effect.contents.getParameter(effect,parameter),value,places=6)
                    if parameter==10:
                        self.assertEqual(dispatch(3),data['buttonId'])
                        for index,(physical,(low,high)) in enumerate(zip(PROGRAMS[data['buttonId']],RANGES)):
                            self.assertAlmostEqual(effect.contents.getParameter(effect,index),(physical-low)/(high-low),places=6)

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
    def test_mode_and_preset_press_targets_cover_faces_and_captions(self):
        root=ROOT/'plugins/VoxShift/skins'
        page=json.loads((root/'TUI.json').read_text())['pageData']
        definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
        entries=definitions['Concept surface']['componentsData']
        layout=json.loads((root/'concept-layout.json').read_text())

        def target_at(x,y,selected=0):
            # Firmware dispatches a press to the last visible component at it.
            for entry in reversed(entries):
                handles=entry['bounds'].get('additionalInvalidatingHandles',[])
                if handles and handles!=[f'IndexedEnabling/{selected}/7/Data']:continue
                left,top,width,height=map(int,entry['bounds']['bounds'].split())
                if left<=x<left+width and top<=y<top+height:return entry
            self.fail('No touch target')

        for name,parameter,choices in [('transpose',4,3),('quantize',4,3),('robot',4,3),('previous',10,7),('next',10,7)]:
            left,top,width,height=layout['buttons'][name]
            points=[(left+1,top+1),(left+width-1,top+height-1),(left+width/2,top+height/2)]
            for selected in range(7) if parameter==10 else [0]:
                for point in points:
                    with self.subTest(name=name,selected=selected,point=point):
                        entry=target_at(*point,selected)
                        data=entry['componentData']['data']
                        target=(selected+(-1 if name=='previous' else 1))%7 if parameter==10 else ['transpose','quantize','robot'].index(name)
                        self.assertEqual(entry['componentData']['type'],'Button')
                        self.assertEqual(entry['bounds']['acceptsHWFocus'],'No')
                        self.assertEqual(entry['handle remapping']['map'],[{'key':'Data','value':f'Parameter {parameter}'}])
                        self.assertEqual((data['buttonId'],data['numButtonsInGroup']),(target,choices))
                        self.assertEqual((data['onImage'],data['offImage']),('hit.png','hit.png'))
        actions=definitions['readout-Preset']['actions']
        self.assertIn({'version':1,'onAction':'Mouse Down','handler':'Show Overlay','handleName':'Data','additionalData':'preset menu'},actions)

    def test_control_and_native_animation_bounds_fit_the_panel(self):
        root=ROOT/'plugins/VoxShift/skins'
        layout=json.loads((root/'concept-layout.json').read_text())
        for group in ('knobs','readouts','buttons','meters'):
            for x,y,w,h in layout[group].values():
                self.assertTrue(x>=0 and y>=0 and x+w<=1280 and y+h<=628)
        for pointer in layout['pointers'].values():
            x,y,w,h=pointer['bounds']
            self.assertEqual(Image.open(root/pointer['image']).size,(w,h))
            self.assertTrue(x>=0 and y>=0 and x+w<=1280 and y+h<=628)
        cap=Image.open(root/layout['fader_thumb']['image'])
        self.assertEqual(cap.size,tuple(layout['fader_thumb']['size']))
        self.assertLess(cap.width,layout['fader'][2])
        self.assertLess(cap.height,layout['fader'][3])

    def test_static_art_is_original_outside_composited_controls(self):
        root=ROOT/'plugins/VoxShift/skins'
        layout=json.loads((root/'concept-layout.json').read_text())
        original=np.asarray(Image.open(ROOT/'mpc-skin/artwork-input/concept.png').convert('RGBA').resize((1280,628),Image.Resampling.LANCZOS))
        background=np.asarray(Image.open(root/'concept-panel.png').convert('RGBA'))
        keep=np.ones((628,1280),dtype=bool)
        # The same cleaned control surfaces now live once in the panel instead
        # of being repeated in each film-strip frame. Their pixel reconstruction
        # is checked separately against the original animation references.
        boxes=[box for group in ('readouts','knobs','buttons','meters') for box in layout[group].values()]
        boxes.append(layout['fader'])
        for x,y,w,h in boxes:keep[max(0,y-4):y+h+4,max(0,x-4):x+w+4]=False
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
