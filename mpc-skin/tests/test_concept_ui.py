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
            [0,0,-3,0,0,10,100,0], [-3,0,0,0,1,35,100,0], [-3,0,0,0,2,25,100,0], [-3,-5,-5,1,0,10,100,0]]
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
    def test_declared_button_values_apply_to_native_modes_presets_and_toggles(self):
        # Apply the serialized target values through the native plugin API.
        # This does not simulate firmware touch dispatch or hit-testing.
        page=json.loads((ROOT/'plugins/VoxShift/skins/TUI.json').read_text())['pageData']
        definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
        targets=[entry for entry in definitions['Concept surface']['componentsData']
                 if ' hit ' in entry['componentData']['name'] or
                 entry['componentData']['name'].startswith(('link from ','bypass from '))]
        self.assertEqual(len(targets),19)
        with loaded() as (effect,dispatch,events,cache):
            for entry in targets:
                name=entry['componentData']['name'];data=entry['componentData']['data']
                self.assertEqual(entry['handle remapping']['map'],[])
                expected_parameter=(3 if name=='link hit target' else
                                    7 if name=='bypass hit target' else
                                    10 if ' preset hit ' in name else 4)
                self.assertEqual(data['handleName'],f'Parameter {expected_parameter}')
                parameter=int(data['handleName'].split()[-1])
                if parameter==10:
                    selected=int(name.split()[-1]);effect.contents.setParameter(effect,10,selected/6)
                elif parameter in (3,7):
                    self.assertEqual((data['buttonId'],data['numButtonsInGroup']),(1,1))
                    self.assertEqual(entry['bounds'].get('additionalInvalidatingHandles',[]),[])
                    effect.contents.setParameter(effect,parameter,0)
                # Native group-size1 is a boolean toggle, not a radio choice.
                # This applies its first press through the plugin API only;
                # actual firmware touch dispatch still requires a device.
                value=1 if parameter in (3,7) else data['buttonId']/(data['numButtonsInGroup']-1)
                effect.contents.setParameter(effect,parameter,value)
                with self.subTest(target=name):
                    self.assertAlmostEqual(effect.contents.getParameter(effect,parameter),value,places=6)
                    if parameter in (3,7):
                        for state in (0,1,0):
                            effect.contents.setParameter(effect,parameter,state)
                            self.assertEqual(effect.contents.getParameter(effect,parameter),state)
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

    def test_link_moves_both_visible_controls_and_notifies_the_host(self):
        # Exercise the real VST2 entry points. Atomic parameter writes alone do
        # not prove that the MPC receives the sibling knob's new ring value.
        with loaded() as (effect,d,events,cache):
            e=effect.contents
            def write(index,semitones):
                e.setParameter(effect,index,(semitones+12)/24)
            def pair():
                return tuple(e.getParameter(effect,index) for index in (1,2))
            def expect(pitch,formant):
                for actual,wanted in zip(pair(),(pitch,formant)):
                    self.assertAlmostEqual(-12+24*actual,wanted,places=5)
            def expect_notifications():
                self.assertEqual([index for index,value in events],[1,2])
                for index,value in events:
                    self.assertEqual(value,e.getParameter(effect,index))
                    self.assertEqual(cache[index],value)

            write(1,4);write(2,-2)
            before=pair();e.setParameter(effect,3,1)
            self.assertEqual(pair(),before,'Enabling Link moved the visible controls')
            events.clear();write(1,7)
            expect(7,1);expect_notifications()
            events.clear();write(2,-3)
            expect(3,-3);expect_notifications()

            # Recall is a bulk operation, not two new linked gestures.
            saved_pair=pair();saved=chunk(d)
            write(1,8);expect(8,2)
            restore(d,saved)
            process(effect,np.zeros((256,2),dtype='float32'))
            self.assertEqual(pair(),saved_pair)
            self.assertEqual(chunk(d),saved)

            before=pair();e.setParameter(effect,3,0)
            self.assertEqual(pair(),before,'Disabling Link moved the visible controls')
            formant=pair()[1];write(1,-6)
            self.assertEqual(pair()[1],formant,'Unlinked Pitch moved Formant')
            expect(-6,-3)

    def test_link_joint_stops_do_not_creep_and_reverse_from_the_committed_pair(self):
        with loaded() as (effect,d,events,cache):
            e=effect.contents
            def write(index,semitones):
                e.setParameter(effect,index,(semitones+12)/24)
            def pair():
                return tuple(e.getParameter(effect,index) for index in (1,2))
            def expect(pitch,formant):
                for actual,wanted in zip(pair(),(pitch,formant)):
                    self.assertAlmostEqual(-12+24*actual,wanted,places=5)
            def start(pitch,formant):
                e.setParameter(effect,3,0);write(1,pitch);write(2,formant)
                before=pair();e.setParameter(effect,3,1)
                self.assertEqual(pair(),before)

            start(8,10);write(1,12);expect(10,12)
            stopped=pair()
            for _ in range(3):
                write(1,12)
                self.assertEqual(pair(),stopped,'Repeated overshoot crept beyond the joint stop')
            write(1,9);expect(9,11)
            start(-10,-8);write(2,-12);expect(-12,-10)
            stopped=pair()
            for _ in range(3):
                write(2,-12)
                self.assertEqual(pair(),stopped,'Repeated negative overshoot changed the pair')
            write(2,-9);expect(-11,-9)

    def test_bypass_off_on_off_audio_readback_and_saved_state(self):
        rate=48000;t=np.arange(8192)/rate
        source=np.column_stack([.2*np.sin(2*np.pi*220*t),.13*np.sin(2*np.pi*330*t)]).astype('float32')
        controls={**DEFAULTS,'Pitch':12,'Formant':3,'Drive':75,'Output':-6}
        off,_=render(CANDIDATE,source,rate,128,{**controls,'Bypass':0})
        on,manifest=render(CANDIDATE,source,rate,128,{**controls,'Bypass':1})
        off_again,_=render(CANDIDATE,source,rate,128,{**controls,'Bypass':0})
        np.testing.assert_array_equal(off,off_again)
        self.assertFalse(np.array_equal(off,on),'Bypass did not change the rendered signal')
        latency=manifest['reported_latency_samples']
        self.assertEqual(latency,2048)
        np.testing.assert_array_equal(on[:latency],0)
        # The established Float32 crossfade is effect+(dry-effect)*bypass;
        # even at 1 it can round by an ulp. Check the declared dry alignment
        # within one Float32 epsilon at unity, without gain/delay fitting.
        np.testing.assert_allclose(on[latency:],source[:-latency],
                                   rtol=0,atol=np.finfo(np.float32).eps)
        with loaded() as (effect,d,events,cache):
            e=effect.contents
            for state in (0,1,0):
                e.setParameter(effect,7,state)
                self.assertEqual(e.getParameter(effect,7),state)
                text=C.create_string_buffer(64);d(7,index=7,ptr=C.cast(text,C.c_void_p))
                self.assertEqual(text.value.decode(),'On' if state else 'Off')
            e.setParameter(effect,7,1);saved=chunk(d)
            e.setParameter(effect,7,0);e.setParameter(effect,1,.75)
            restore(d,saved);process(effect,np.zeros((256,2),dtype='float32'))
            self.assertEqual(e.getParameter(effect,7),1)
            self.assertEqual(chunk(d),saved)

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

    def test_clip_requires_an_actual_unity_output_sample_and_keeps_audio_exact(self):
        below=np.nextafter(np.float32(1),np.float32(0))
        above=np.nextafter(np.float32(1),np.float32(2))
        for block in (37,128,511):
            for amplitude in (np.float32(.95),below,np.float32(1),above,np.float32(-1),np.float32(2)):
                with self.subTest(block=block,amplitude=float(amplitude)), loaded(block=block) as (effect,d,events,cache):
                    # Full bypass avoids the existing Output normalization's
                    # tiny trim roundtrip and keeps exact threshold samples.
                    d(12,value=0)
                    effect.contents.setParameter(effect,6,0)
                    effect.contents.setParameter(effect,7,1)
                    d(12,value=1)
                    events.clear()
                    latency=effect.contents.initialDelay
                    source=np.zeros((latency+2*1600+32,2),dtype='float32')
                    source[0]=(amplitude,.25)
                    actual=process(effect,source,block)
                    expected=np.zeros_like(source)
                    expected[latency:]=source[:-latency]
                    np.testing.assert_array_equal(actual,expected)
                    left=[value for parameter,value in events if parameter==8]
                    right=[value for parameter,value in events if parameter==9]
                    clipped=bool(abs(amplitude)>=1)
                    self.assertEqual(any(value==1 for value in left),clipped)
                    self.assertFalse(any(value==1 for value in right))
                    self.assertTrue(all(value<=float(np.float32(.999)) for value in left if value!=1))
                    self.assertTrue(all(value<=float(np.float32(.999)) for value in right))
                    # An isolated clip survives envelope decay until publication,
                    # then clears at the next publication without a new clip.
                    self.assertEqual(left[-1]==1,False)
                    if clipped:
                        self.assertEqual(sum(value==1 for value in left),1)
                    self.assertEqual(set(parameter for parameter,value in events),{8,9})

    def test_clip_latches_are_independent_and_publish_at_the_existing_cadence(self):
        below=np.nextafter(np.float32(1),np.float32(0))
        for rate in (44100,48000,96000):
            interval=round(rate/30)
            for clipped_channel in (0,1):
                with self.subTest(rate=rate,channel=clipped_channel), loaded(rate=rate,block=128) as (effect,d,events,cache):
                    # Consume the host adapter's pending initial program-reset
                    # callback before measuring the publication clock itself.
                    process(effect,np.zeros((1,2),dtype='float32'))
                    d(12,value=0)
                    effect.contents.setParameter(effect,6,0)
                    effect.contents.setParameter(effect,7,1)
                    d(12,value=1)
                    events.clear()
                    source=np.zeros((effect.contents.initialDelay+2*interval+1,2),dtype='float32')
                    source[0]=below
                    source[0,clipped_channel]=1
                    process(effect,source)
                    channels=[[value for parameter,value in events if parameter==index] for index in (8,9)]
                    self.assertTrue(any(value==1 for value in channels[clipped_channel]))
                    self.assertFalse(any(value==1 for value in channels[1-clipped_channel]))
                    self.assertEqual(len(channels[0]),len(source)//interval)
                    self.assertEqual(len(channels[1]),len(source)//interval)

    def test_clip_follows_actual_post_output_gain_and_bypass_samples(self):
        for gain,bypass in ((-6,0),(6,0),(6,1)):
            with self.subTest(gain=gain,bypass=bypass), loaded() as (effect,d,events,cache):
                d(12,value=0)
                effect.contents.setParameter(effect,6,0)
                effect.contents.setParameter(effect,0,(gain+24)/36)
                effect.contents.setParameter(effect,7,bypass)
                d(12,value=1)
                events.clear()
                source=np.zeros((effect.contents.initialDelay+3200+32,2),dtype='float32')
                source[0]=(1.5,.75)
                actual=process(effect,source)
                for channel,parameter in enumerate((8,9)):
                    expected=bool(np.any(np.abs(actual[:,channel])>=1))
                    reported=any(value==1 for index,value in events if index==parameter)
                    self.assertEqual(reported,expected)

    def test_reset_discards_unpublished_clip_latches_on_both_channels(self):
        with loaded() as (effect,d,events,cache):
            d(12,value=0)
            effect.contents.setParameter(effect,6,0)
            effect.contents.setParameter(effect,7,1)
            d(12,value=1)
            events.clear()
            # Delay the impulse into the middle of a publication interval,
            # then reset after it reached the output but before its report.
            source=np.zeros((effect.contents.initialDelay+1,2),dtype='float32')
            source[0]=(1.25,-1.25)
            actual=process(effect,source)
            np.testing.assert_array_equal(actual[-1],source[0])
            self.assertFalse(any(value==1 for parameter,value in events))
            d(12,value=0)
            d(12,value=1)
            self.assertEqual((cache[8],cache[9]),(0,0))
            events.clear()
            process(effect,np.zeros((1600,2),dtype='float32'))
            self.assertEqual(events,[(8,0.),(9,0.)])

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
    def test_button_targets_cover_faces_and_captions(self):
        root=ROOT/'plugins/VoxShift/skins'
        page=json.loads((root/'TUI.json').read_text())['pageData']
        definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
        entries=definitions['Concept surface']['componentsData']
        layout=json.loads((root/'concept-layout.json').read_text())

        def target_at(x,y,gate=None):
            # Inspect declared stacking/coverage only; this is not a substitute
            # for verifying the firmware's actual input dispatch on hardware.
            for entry in reversed(entries):
                handles=entry['bounds'].get('additionalInvalidatingHandles',[])
                if handles and handles!=[gate]:continue
                left,top,width,height=map(int,entry['bounds']['bounds'].split())
                if left<=x<left+width and top<=y<top+height:return entry
            self.fail('No touch target')

        for name,parameter,choices in [('link',3,2),('bypass',7,2),('transpose',4,3),('quantize',4,3),('robot',4,3),('previous',10,7),('next',10,7)]:
            left,top,width,height=layout['buttons'][name]
            points=[(left+1,top+1),(left+width-1,top+height-1),(left+width/2,top+height/2)]
            for selected in range(choices) if parameter in (3,7,10) else [0]:
                gate=f'IndexedEnabling/{selected}/{choices}/Parameter {parameter}' if parameter==10 else None
                for point in points:
                    with self.subTest(name=name,selected=selected,point=point):
                        entry=target_at(*point,gate)
                        data=entry['componentData']['data']
                        target=((selected+(-1 if name=='previous' else 1))%7 if parameter==10 else
                                1 if parameter in (3,7) else ['transpose','quantize','robot'].index(name))
                        self.assertEqual(entry['componentData']['type'],'Button')
                        self.assertEqual(entry['bounds']['acceptsHWFocus'],'No')
                        self.assertEqual(entry['handle remapping']['map'],[])
                        self.assertEqual(data['handleName'],f'Parameter {parameter}')
                        self.assertEqual((data['buttonId'],data['numButtonsInGroup']),(target,1 if parameter in (3,7) else choices))
                        self.assertEqual(entry['bounds'].get('additionalInvalidatingHandles',[]),[gate] if gate else [])
                        image=layout['touch_images'][name]
                        self.assertEqual((data['onImage'],data['offImage']),(image,image))
                        with Image.open(root/image) as coverage:
                            self.assertGreaterEqual(coverage.width,width)
                            self.assertGreaterEqual(coverage.height,height)
                            self.assertTrue(np.all(np.asarray(coverage)[:,:,3]==3))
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
        boxes.extend(layout.get('meter_footprints',{}).values())
        boxes.extend(label['bounds'] for label in layout.get('meter_scale',{}).get('labels',[]))
        boxes.append(layout['fader'])
        for x,y,w,h in boxes:keep[max(0,y-4):y+h+4,max(0,x-4):x+w+4]=False
        np.testing.assert_array_equal(original[keep],background[keep])

    def test_every_preset_arrow_wraps_and_meters_are_not_touch_controls(self):
        root=ROOT/'plugins/VoxShift/skins'
        data=json.loads((root/'TUI.json').read_text())['pageData']
        definitions={d['key']:d['value'] for d in data['componentDefinitions']['localComponentDefinitions']}
        entries=definitions['Concept surface']['componentsData']
        arrows=[e for e in entries if e['componentData']['name'].startswith(('previous from ','next from '))]
        self.assertEqual(len(arrows),14)
        for entry in arrows:
            name=entry['componentData']['name'];direction,_,selected=name.split()
            target=(int(selected)+(-1 if direction=='previous' else 1))%7
            self.assertEqual(entry['componentData']['data']['buttonId'],target)
            self.assertEqual(entry['componentData']['data']['handleName'],'Parameter 10')
            self.assertEqual(entry['handle remapping']['map'],[])
            self.assertEqual(entry['bounds']['additionalInvalidatingHandles'],[f'IndexedEnabling/{selected}/7/Parameter 10'])
        for entry in entries:
            if entry['componentData']['name'].startswith('meter-'):
                self.assertEqual(entry['componentData']['type'],'Image')
                self.assertEqual(entry['bounds']['acceptsHWFocus'],'No')


if __name__=='__main__':unittest.main()
