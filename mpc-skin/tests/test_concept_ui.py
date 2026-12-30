"""Actual-plugin tests for the concept skin, presets, meters and old projects."""
from contextlib import contextmanager
import base64
import ctypes as C
import json
import os
from pathlib import Path
import struct
import sys
import threading
import time
import unittest

import numpy as np
from PIL import Image
from dsp_lab.signals import time_axis, tone, stereo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'comparison'))
from candidate_host import (Dispatch, EP, DEFAULTS, LATENCY_VENDOR_INDEX, render,
                            select_latency_policy)
from run import CANDIDATE as DEFAULT_CANDIDATE

# The supported SDK qualification can supply a fresh owned native artifact.
# Resolve this before decorators and loaded() capture their default path.
CANDIDATE = Path(os.environ.get('VOXSHIFT_TEST_NATIVE_LIBRARY',str(DEFAULT_CANDIDATE))).expanduser().resolve()

PROGRAMS = [[0,0,0,0,0,0,100,0], [-3,-12,-3,0,0,15,55,0], [-3,12,2,0,0,5,35,0],
            [0,0,-3,0,0,10,100,0], [-3,0,0,0,1,35,100,0], [-3,0,0,0,2,25,100,0], [-3,-5,-5,1,0,10,100,0]]
RANGES = [(-24,12),(-12,12),(-12,12),(0,1),(0,2),(0,100),(0,100),(0,1)]


@contextmanager
def loaded(path=CANDIDATE, rate=48000, block=128, host_trace=None,
           latency_policy='fixed', latency_trace=None):
    events, cache = [], {}

    @Dispatch
    def callback(effect, op, index, value, pointer, opt):
        if host_trace is not None and op in (0,42):
            host_trace.append((op,index,float(opt)))
        if op == 1: return 2400
        if op == 16: return rate
        if op == 17: return max(128, block)
        if op == 0:
            events.append((index, float(opt)))
            cache[index] = float(opt)
        if op == 13:
            if latency_trace is not None:
                latency_trace.append({'samples': int(effect.contents.initialDelay),
                                      'thread': threading.get_ident()})
            return 1
        return 0

    library = C.CDLL(str(path))
    entry = library.VSTPluginMain;entry.argtypes=[Dispatch];entry.restype=EP
    effect = entry(callback);e=effect.contents
    d = lambda op,index=0,value=0,ptr=None,opt=0: e.dispatcher(effect,op,index,value,ptr,opt)
    active = False
    try:
        select_latency_policy(d, latency_policy)
        for _ in range(2):
            d(10,opt=rate);d(11,value=max(block,128));d(0)
        d(2,value=0);d(12,value=1)
        active = True
        yield effect,d,events,cache
    finally:
        if active:
            d(12,value=0)
        d(1)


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


def extra_state(data):
    # Locate VoxShift's payload inside the SDK's versioned parameter envelope.
    # The SDK envelope version is separate from the wrapper payload version.
    version=int.from_bytes(data[4:8],'little')
    offset=12
    for _ in range(int.from_bytes(data[8:12],'little')):
        offset+=1+data[offset]+4+(4 if version>=2 else 0)
    size=int.from_bytes(data[offset:offset+4],'little')
    return data[offset+4:offset+4+size]


class LatencyPolicyAdapterTests(unittest.TestCase):
    def test_legacy_library_stays_as_built_and_cannot_emulate_adaptive(self):
        calls = []
        def legacy_dispatch(op, index=0, value=0, ptr=None, opt=0):
            calls.append((op, index, value, opt))
            return 0
        fixed = select_latency_policy(legacy_dispatch, 'fixed')
        self.assertEqual(fixed['effective'], 'legacy_as_built')
        self.assertEqual(fixed['selection'], 'unsupported')
        self.assertEqual(calls, [(50, LATENCY_VENDOR_INDEX, 0, 0)])
        calls.clear()
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            select_latency_policy(legacy_dispatch, 'adaptive')
        self.assertEqual(calls, [(50, LATENCY_VENDOR_INDEX, 0, 0)])

    def test_fixed_only_engine_rejects_adaptive_before_a_policy_setter(self):
        calls = []
        def fixed_engine(op, index=0, value=0, ptr=None, opt=0):
            calls.append(value)
            return {0: 1, 4: 0}[value]
        with self.assertRaisesRegex(ValueError, 'unavailable'):
            select_latency_policy(fixed_engine, 'adaptive')
        self.assertEqual(calls, [0, 4])


@unittest.skipUnless(CANDIDATE.exists(),'Build the native plugin first')
class ConceptPluginTests(unittest.TestCase):
    @staticmethod
    def meter_audio(rate,seconds):
        # This selected asymmetric fixture exposes independent L/R telemetry.
        time=time_axis(rate,round(rate*seconds))
        return stereo(tone(time,997,.5),tone(time,1777,.125)).astype('float32')

    @unittest.skipUnless((ROOT/'plugins/VoxShift/skins/TUI.json').exists(),'Generate the skin first')
    def test_declared_button_values_apply_to_native_modes_presets_and_toggles(self):
        # Apply the serialized target values through the native plugin API.
        # This does not simulate firmware touch dispatch or hit-testing.
        page=json.loads((ROOT/'plugins/VoxShift/skins/TUI.json').read_text())['pageData']
        definitions={d['key']:d['value'] for d in page['componentDefinitions']['localComponentDefinitions']}
        targets=[entry for entry in definitions['Concept surface']['componentsData']
                 if ' hit ' in entry['componentData']['name'] or
                 entry['componentData']['name'].startswith(('link from ','bypass from '))]
        self.assertEqual(len(targets),20)
        with loaded() as (effect,dispatch,events,cache):
            for entry in targets:
                name=entry['componentData']['name'];data=entry['componentData']['data']
                self.assertEqual(entry['handle remapping']['map'],[])
                expected_parameter=(3 if name=='link hit target' else
                                    7 if name=='bypass hit target' else
                                    13 if name=='Live hit target' else
                                    10 if ' preset hit ' in name else 4)
                self.assertEqual(data['handleName'],f'Parameter {expected_parameter}')
                parameter=int(data['handleName'].split()[-1])
                if parameter==10:
                    selected=int(name.split()[-1]);effect.contents.setParameter(effect,10,selected/6)
                elif parameter in (3,7,13):
                    self.assertEqual((data['buttonId'],data['numButtonsInGroup']),(1,1))
                    self.assertEqual(entry['bounds'].get('additionalInvalidatingHandles',[]),[])
                    effect.contents.setParameter(effect,parameter,0)
                # Native group-size1 is a boolean toggle, not a radio choice.
                # This applies its first press through the plugin API only;
                # actual firmware touch dispatch still requires a device.
                value=1 if parameter in (3,7,13) else data['buttonId']/(data['numButtonsInGroup']-1)
                effect.contents.setParameter(effect,parameter,value)
                with self.subTest(target=name):
                    self.assertAlmostEqual(effect.contents.getParameter(effect,parameter),value,places=6)
                    if parameter in (3,7,13):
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
            self.assertEqual(e.numParams,14)
            for i in range(8): self.assertEqual(d(26,index=i),1)
            for i in (8,9,10,11,12): self.assertEqual(d(26,index=i),0)
            for index,name in ((11,'Output Clip L'),(12,'Output Clip R')):
                text=C.create_string_buffer(64);d(8,index=index,ptr=C.cast(text,C.c_void_p))
                self.assertEqual(text.value.decode(),name)
                self.assertEqual(e.getParameter(effect,index),0)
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
            expected=[e.getParameter(effect,i) for i in range(e.numParams)]
            before=chunk(d)
            e.setParameter(effect,10,5/6)
            restore(d,before)
            process(effect,np.zeros((256,2),dtype='float32'))
            self.assertEqual([e.getParameter(effect,i) for i in range(e.numParams)],expected)
            self.assertEqual(d(3),1)
            self.assertEqual(chunk(d),before)
            # Recreate the released eleven-entry MPCP envelope while retaining
            # its version3 extra state. Missing appended telemetry must not
            # prevent old edited projects from restoring their exact controls.
            self.assertEqual(int.from_bytes(before[8:12],'little'),14)
            records=[];offset=12
            for _ in range(14):
                end=offset+1+before[offset]+8
                records.append(before[offset:end]);offset=end
            legacy=before[:8]+(11).to_bytes(4,'little')+b''.join(records[:11])+before[offset:]
            e.setParameter(effect,11,1);e.setParameter(effect,12,1)
            restore(d,legacy);process(effect,np.zeros((256,2),dtype='float32'))
            self.assertEqual([e.getParameter(effect,i) for i in range(e.numParams)],expected)
            self.assertEqual(chunk(d),before)

    def test_programs_and_restored_controls_publish_without_page_rebuilds(self):
        # A host can refresh its controls from Automate callbacks alone. Program
        # and chunk recall must publish the final snapshot without requesting a
        # page rebuild or exposing intermediate factory values during restore.
        control_ids=[0,1,2,3,4,5,6,7,10,13]
        host_trace=[]
        with loaded(host_trace=host_trace) as (effect,d,events,cache):
            e=effect.contents
            def snapshot():
                return {index:e.getParameter(effect,index) for index in control_ids}
            def expect_batch(stage,action,expected=None):
                events.clear();cache.clear()
                action()
                completed=snapshot()
                with self.subTest(stage=stage):
                    self.assertEqual([index for index,value in events],control_ids)
                    self.assertEqual(cache,completed)
                    self.assertEqual(events,list(completed.items()))
                    if expected is not None:
                        self.assertEqual(completed,expected)

            expect_batch('effSetProgram',lambda:d(2,value=1))
            expect_batch('Preset parameter',lambda:e.setParameter(effect,10,1))

            e.setParameter(effect,3,0)
            e.setParameter(effect,1,.723191);e.setParameter(effect,2,.318927)
            pitch=e.getParameter(effect,1);events.clear()
            e.setParameter(effect,3,1)
            with self.subTest(stage='enable Link'):
                self.assertEqual(e.getParameter(effect,1),pitch)
                self.assertEqual(e.getParameter(effect,2),pitch)
                self.assertEqual(events,[(2,pitch)])
            for index,value in ((1,.61357),(2,.27861)):
                events.clear()
                e.setParameter(effect,index,value)
                with self.subTest(stage=f'linked gesture {index}'):
                    self.assertEqual(e.getParameter(effect,1),e.getParameter(effect,2))
                    self.assertEqual(events,[(i,e.getParameter(effect,i)) for i in (1,2)])

            # The initiating host already knows direct Bypass writes; a setter
            # need not echo Automate back to that host to update its own state.
            for value in (1,0,1,0):
                e.setParameter(effect,7,value)
                with self.subTest(stage=f'Bypass {value}'):
                    self.assertEqual(e.getParameter(effect,7),value)
            for index,value in ((0,.123456),(4,.5),(5,.376321),(6,.687129)):
                e.setParameter(effect,index,value)
            edited=snapshot();saved=chunk(d)
            expect_batch('switch away before restore',lambda:d(2,value=3))
            expect_batch('restore edited state',lambda:restore(d,saved),edited)
            with self.subTest(stage='saved edited state'):
                self.assertEqual(chunk(d),saved)
            output=process(effect,self.meter_audio(48000,.125),block=37)
            with self.subTest(stage='actual audio callback'):
                self.assertTrue(np.isfinite(output).all())
                self.assertGreater(float(np.max(np.abs(output))),0)
            updates=[entry for entry in host_trace if entry[0]==42]
            self.assertEqual(updates,[],
                             'Control refresh requested audioMasterUpdateDisplay page rebuilds')

    def test_actual_legacy_project_controls_restore(self):
        fixture=json.loads((ROOT/'tests/fixtures/voxshift-0.1.0-state.json').read_text())
        with loaded() as (effect,d,events,cache):
            restore(d,base64.b64decode(fixture['chunk_base64']))
            process(effect,np.zeros((256,2),dtype='float32'))
            np.testing.assert_array_equal([effect.contents.getParameter(effect,i) for i in range(8)],fixture['normalized'])

    def test_link_snaps_and_sets_both_visible_controls_and_notifies_the_host(self):
        # Exercise the real VST2 entry points. Atomic parameter writes alone do
        # not prove that the MPC receives the sibling knob's new ring value.
        with loaded() as (effect,d,events,cache):
            e=effect.contents
            def write(index,semitones):
                e.setParameter(effect,index,(semitones+12)/24)
            def pair():
                return tuple(e.getParameter(effect,index) for index in (1,2))
            def expect(pitch,formant):
                self.assertEqual(pair()[0],pair()[1],'Linked knobs have different normalized values')
                for actual,wanted in zip(pair(),(pitch,formant)):
                    self.assertAlmostEqual(-12+24*actual,wanted,places=5)
            def expect_notifications():
                self.assertEqual([index for index,value in events],[1,2])
                for index,value in events:
                    self.assertEqual(value,e.getParameter(effect,index))
                    self.assertEqual(cache[index],value)

            write(1,4);write(2,-2)
            pitch=pair()[0];events.clear();e.setParameter(effect,3,1)
            self.assertEqual(pair(),(pitch,pitch),'Enabling Link did not snap Formant to Pitch')
            self.assertIn((2,pitch),events,'The snapped Formant was not published to the host')
            events.clear();write(1,7)
            expect(7,7);expect_notifications()
            events.clear();write(2,-3)
            expect(-3,-3);expect_notifications()

            # Recall is a bulk operation, not two new linked gestures.
            saved_pair=pair();saved=chunk(d)
            self.assertEqual(extra_state(saved)[0],4,'Current coupled controls need the version4 payload')
            write(1,8);expect(8,8)
            restore(d,saved)
            process(effect,np.zeros((256,2),dtype='float32'))
            self.assertEqual(pair(),saved_pair)
            self.assertEqual(chunk(d),saved)

            before=pair();e.setParameter(effect,3,0)
            self.assertEqual(pair(),before,'Disabling Link moved the visible controls')
            formant=pair()[1];write(1,-6)
            self.assertEqual(pair()[1],formant,'Unlinked Pitch moved Formant')
            self.assertAlmostEqual(-12+24*pair()[0],-6,places=5)
            self.assertAlmostEqual(-12+24*pair()[1],-3,places=5)
            pitch=pair()[0];e.setParameter(effect,3,1)
            self.assertEqual(pair(),(pitch,pitch),'Re-enabling Link retained a relative offset')

    def test_link_reaches_both_full_range_endpoints_without_creep_or_offset(self):
        with loaded() as (effect,d,events,cache):
            e=effect.contents
            def write(index,semitones):
                e.setParameter(effect,index,(semitones+12)/24)
            def pair():
                return tuple(e.getParameter(effect,index) for index in (1,2))
            def expect(pitch,formant):
                self.assertEqual(pair()[0],pair()[1],'Linked controls lost exact equality')
                for actual,wanted in zip(pair(),(pitch,formant)):
                    self.assertAlmostEqual(-12+24*actual,wanted,places=5)
            def start(pitch,formant):
                e.setParameter(effect,3,0);write(1,pitch);write(2,formant)
                pitch_value=pair()[0];e.setParameter(effect,3,1)
                self.assertEqual(pair(),(pitch_value,pitch_value))

            start(8,10);write(1,12);expect(12,12)
            stopped=pair()
            for _ in range(3):
                write(1,12)
                self.assertEqual(pair(),stopped,'Repeated endpoint delivery changed the equal pair')
            write(1,9);expect(9,9)
            start(-10,-8);write(2,-12);expect(-12,-12)
            stopped=pair()
            for _ in range(3):
                write(2,-12)
                self.assertEqual(pair(),stopped,'Repeated negative endpoint delivery changed the pair')
            write(2,-9);expect(-9,-9)
            # Either control may cross the whole range after Link was enabled
            # from unequal values; no earlier visible offset may shorten it.
            for index,semitones in ((1,12),(2,-12),(1,0),(2,11.875),(1,-11.875)):
                write(index,semitones);expect(semitones,semitones)

    def test_link_stays_equal_during_rapid_uneven_serialized_parameter_delivery(self):
        # Model different input rates without assuming one drag event per
        # audio block. These completed setters are serialized, not a claim
        # about arbitrary overlapping writers on several host threads.
        rng=np.random.default_rng(20261222)
        with loaded(block=511) as (effect,d,events,cache):
            e=effect.contents
            e.setParameter(effect,1,.173819)
            e.setParameter(effect,2,.827391)
            e.setParameter(effect,3,1)
            self.assertEqual(e.getParameter(effect,1),e.getParameter(effect,2))

            def write(index,requested):
                before=tuple(e.getParameter(effect,axis) for axis in (1,2))
                accepted=max(0.0,min(1.0,float(C.c_float(requested).value)))
                events.clear()
                e.setParameter(effect,index,requested)
                pair=tuple(e.getParameter(effect,axis) for axis in (1,2))
                self.assertEqual(pair,(accepted,accepted),
                                 'A completed fast setter left different or stale linked values')
                if before!=pair:
                    self.assertEqual({axis for axis,value in events},{1,2},
                                     'A fast linked update omitted a host parameter notification')
                    self.assertEqual(len(events),2)
                elif events:
                    self.assertEqual({axis for axis,value in events},{1,2})
                for axis,value in events:
                    self.assertIn(axis,(1,2))
                    self.assertEqual(value,accepted)
                    self.assertEqual(cache[axis],accepted)
                return pair

            cursor=0;callback=0
            for primary,peer in ((1,2),(2,1)):
                for index in range(512):
                    requested=(1.03719 if index%37==0 else
                               -.07183 if index%53==0 else float(rng.uniform(-.125,1.125)))
                    expected=write(primary,requested)
                    if index%17==0:
                        expected=write(peer,float(rng.uniform(-.125,1.125)))
                    if index%11==0:
                        frames=(1,37,128,511)[callback%4];callback+=1
                        time=(np.arange(frames)+cursor)/48000
                        source=np.column_stack([.13*np.sin(2*np.pi*177*time),
                                                .09*np.cos(2*np.pi*251*time)]).astype('float32')
                        output=process(effect,source,frames);cursor+=frames
                        self.assertTrue(np.isfinite(output).all())
                        self.assertEqual(tuple(e.getParameter(effect,axis) for axis in (1,2)),expected,
                                         'An audio callback overwrote a completed linked update')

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
                    self.assertEqual(set(i for i,v in events),{8,9,11,12})
                    self.assertTrue(all(value==0 for index,value in events if index in (11,12)))
                    self.assertTrue(100<=sum(i==8 for i,v in events)<=105)

    def test_meters_keep_publishing_through_long_silence_and_resumed_audio(self):
        # Virtual audio time covers sustained zero input without a wall-clock
        # sleep. This checks the producer, not the MPC's UI subscriptions.
        for rate,idle_seconds in ((44100,12),(48000,60),(96000,12)):
            with self.subTest(rate=rate,idle_seconds=idle_seconds), loaded(rate=rate,block=511) as (effect,d,events,cache):
                process(effect,self.meter_audio(rate,.4),511)
                self.assertGreater(cache[8],.8);self.assertGreater(cache[9],.6)
                events.clear()
                process(effect,np.zeros((idle_seconds*rate,2),dtype='float32'),511)
                self.assertEqual(cache[8],0);self.assertEqual(cache[9],0)
                self.assertEqual({index for index,value in events},{8,9,11,12})
                self.assertEqual((cache[11],cache[12]),(0,0))
                for index in (8,9,11,12):
                    self.assertEqual(sum(observed==index for observed,value in events),idle_seconds*30)
                self.assertTrue(all(value==0 for index,value in events if index in (11,12)))
                self.assertEqual(effect.contents.getParameter(effect,7),0,'Silence changed the internal Bypass state')
                for seconds in (1,2):
                    events.clear()
                    process(effect,self.meter_audio(rate,seconds),511)
                    self.assertGreater(cache[8],.8);self.assertGreater(cache[9],.6)
                    self.assertGreater(cache[8]-cache[9],.15)
                    for index in (8,9,11,12):
                        self.assertEqual(sum(observed==index for observed,value in events),seconds*30)
                    self.assertTrue(all(value==0 for index,value in events if index in (11,12)))
                    self.assertEqual(effect.contents.getParameter(effect,7),0)

    def test_meters_resume_after_idle_lifecycle_program_and_state_changes(self):
        with loaded(rate=48000,block=511) as (effect,d,events,cache):
            process(effect,np.zeros((3*48000,2),dtype='float32'),511)
            saved=chunk(d)
            # Restore a different program while idle, then recall the saved
            # neutral state. A pending reset must not strand published meters.
            for action in ('mains','program','state'):
                with self.subTest(action=action):
                    if action=='mains':
                        d(72);d(12,value=0);d(12,value=1);d(71)
                    else:
                        d(2,value=6)
                        process(effect,np.zeros((4800,2),dtype='float32'),511)
                        if action=='program':d(2,value=0)
                        else:restore(d,saved)
                    process(effect,np.zeros((4800,2),dtype='float32'),511)
                    self.assertEqual(cache[8],0);self.assertEqual(cache[9],0)
                    self.assertEqual((cache[11],cache[12]),(0,0))
                    events.clear();process(effect,self.meter_audio(48000,1),511)
                    self.assertGreater(cache[8],.8);self.assertGreater(cache[9],.6)
                    for index in (8,9,11,12):
                        self.assertEqual(sum(observed==index for observed,value in events),30)
                    process(effect,np.zeros((3*48000,2),dtype='float32'),511)
            # Re-prepare the same instance with host rate/block notifications.
            for rate,block in ((44100,1),(48000,37),(96000,128),(48000,511)):
                with self.subTest(rate=rate,block=block):
                    d(12,value=0);d(10,opt=rate);d(11,value=block);d(12,value=1)
                    process(effect,np.zeros((round(rate*.1),2),dtype='float32'),block)
                    self.assertEqual(cache[8],0);self.assertEqual(cache[9],0)
                    self.assertEqual((cache[11],cache[12]),(0,0))
                    events.clear();process(effect,self.meter_audio(rate,.4),block)
                    self.assertGreater(cache[8],.8);self.assertGreater(cache[9],.6)
                    for index in (8,9,11,12):
                        self.assertEqual(sum(observed==index for observed,value in events),12)

    def test_internal_bypass_keeps_dry_meters_active_and_host_bypass_is_distinct(self):
        rate=48000
        with loaded(rate=rate,block=511) as (effect,d,events,cache):
            e=effect.contents
            e.setParameter(effect,7,1)
            d(12,value=0);d(12,value=1)
            process(effect,np.zeros((4800,2),dtype='float32'),511)
            events.clear();source=self.meter_audio(rate,1)
            audio=process(effect,source,511)
            self.assertEqual(e.getParameter(effect,7),1)
            self.assertGreater(cache[8],.8);self.assertGreater(cache[9],.6)
            np.testing.assert_array_equal(audio[:2048],0)
            # Preserve the established Float32 crossfade roundoff allowance.
            np.testing.assert_allclose(audio[2048:],source[:-2048],
                                       rtol=0,atol=np.finfo(np.float32).eps)
            for index in (8,9,11,12):
                self.assertEqual(sum(observed==index for observed,value in events),30)
            e.setParameter(effect,7,0)
            capability=C.create_string_buffer(b'bypass')
            self.assertEqual(d(51,ptr=C.cast(capability,C.c_void_p)),-1)
            self.assertEqual(d(44,value=1),0)
            self.assertEqual(e.getParameter(effect,7),0,
                             'Unsupported host bypass silently changed the plugin control')
            process(effect,np.zeros((3*rate,2),dtype='float32'),511)
            self.assertEqual(cache[8],0);self.assertEqual(cache[9],0)
            self.assertEqual((cache[11],cache[12]),(0,0))
            events.clear();process(effect,source,511)
            self.assertGreater(cache[8],.8);self.assertGreater(cache[9],.6)
            for index in (8,9,11,12):
                self.assertEqual(sum(observed==index for observed,value in events),30)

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
                    clip_left=[value for parameter,value in events if parameter==11]
                    clip_right=[value for parameter,value in events if parameter==12]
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
                    self.assertEqual(clip_left,[float(value==1) for value in left])
                    self.assertEqual(clip_right,[0.]*len(right))
                    self.assertEqual(set(parameter for parameter,value in events),{8,9,11,12})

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
                    clips=[[value for parameter,value in events if parameter==index] for index in (11,12)]
                    for channel in (0,1):
                        self.assertEqual(clips[channel],[float(value==1) for value in channels[channel]])
                        self.assertEqual(len(clips[channel]),len(source)//interval)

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
                    clip_parameter=11+channel
                    self.assertEqual(any(value==1 for index,value in events if index==clip_parameter),expected)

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
            self.assertEqual((cache[8],cache[9],cache[11],cache[12]),(0,0,0,0))
            events.clear()
            process(effect,np.zeros((1600,2),dtype='float32'))
            self.assertEqual(events,[(8,0.),(9,0.),(11,0.),(12,0.)])

    @unittest.skipUnless((ROOT/'.sdk-tools/voxshift-before-concept.dylib').exists(),'Previous Mac build not available')
    def test_audio_matches_previous_actual_plugin_exactly(self):
        old=ROOT/'.sdk-tools/voxshift-before-concept.dylib'
        # This optional Mac fixture is the pre-P100 eight-parameter v100
        # engine. Its Robot algorithm predates the current v201 processor;
        # do not relabel that different DSP as immediate pre-Live preservation.
        with loaded(path=old) as (prior,_,_,_), loaded() as (current,_,_,_):
            if prior.contents.version==100 and current.contents.version>=201:
                self.skipTest('Historical v100/pre-P100 DSP fixture is outside current v201 preservation; current Live-off whole-wrapper equality uses frozen d1dd37b in evidence/live-switch/studio-wrapper-preservation01')
        source=np.random.default_rng(42).normal(0,.1,(24000,2)).astype('float32')
        for settings in ({},{'Pitch':-12,'Formant':-3,'Drive':50,'Mix':55}, {'Mode':2,'Drive':25}, {'Bypass':1}):
            controls={**DEFAULTS,**settings}
            a,_=render(old,source,48000,128,controls)
            b,_=render(CANDIDATE,source,48000,128,controls)
            np.testing.assert_array_equal(a,b)


@unittest.skipUnless(CANDIDATE.exists(), 'Build the native plugin first')
class NativeAdaptiveLatencyTests(unittest.TestCase):
    """Current API2 routing; the exact API1 class is retained in fixtures/."""

    @staticmethod
    def query(dispatch, operation):
        return dispatch(50, index=LATENCY_VENDOR_INDEX, value=operation)

    def require_adaptive_native(self, effect, dispatch):
        self.assertEqual(self.query(dispatch, 0), 2, 'Rebuild the runtime engine-switch API2')
        self.assertEqual(self.query(dispatch, 4), 1)
        self.assertEqual(self.query(dispatch, 1), 1, 'Explicit adaptive selection must be accepted')
        self.assertEqual(self.query(dispatch, 5), 1, 'Live must select the actual rolling engine')
        self.assertEqual(self.query(dispatch, 3), 0)

    def accepted_plain_control(self, dispatch, wanted):
        state=chunk(dispatch);version=int.from_bytes(state[4:8],'little');offset=12
        for _ in range(int.from_bytes(state[8:12],'little')):
            length=state[offset];offset+=1
            name=state[offset:offset+length].decode();offset+=length
            plain=struct.unpack_from('<f',state,offset)[0]
            offset+=4+(4 if version>=2 else 0)
            if name==wanted:return np.float32(plain)
        self.fail('Accepted state lacks '+wanted)

    def accepted_output_gain(self, dispatch):
        # Read the accepted physical Output from the SDK state record, not
        # display text or fitted audio. Its normalized Float can decode to a
        # tiny nonzero dB value on a platform using fused arithmetic.
        plain = self.accepted_plain_control(dispatch, 'output')
        return np.float32(np.power(np.float32(10), np.float32(plain)/np.float32(20)))

    def wait_reported(self, effect, samples, notifications=None):
        # Audio advances the route; this bounded wait services only the
        # non-audio metadata publisher after the processing callback returned.
        deadline = time.monotonic()+1
        def ready():
            return effect.contents.initialDelay == samples and (notifications is None or
                any(item['samples'] == samples for item in notifications))
        while not ready() and time.monotonic() < deadline:
            time.sleep(.002)
        self.assertEqual(effect.contents.initialDelay, samples)
        if notifications is not None:
            self.assertTrue(any(item['samples'] == samples for item in notifications))

    @staticmethod
    def signal(rate, seconds):
        t = time_axis(rate, round(rate*seconds))
        # Common rolling is a one-voice stereo processor. Keep both channels
        # coherent here; the meter-only tests above retain independent tones.
        return stereo(tone(t, 173, .17), tone(t, 173, .11)).astype('float32')

    def test_live_switch_defaults_off_and_changes_route_while_processing(self):
        with loaded(latency_policy='native') as (effect, d, _, _):
            self.assertEqual(self.query(d, 0), 2)
            self.assertEqual(effect.contents.getParameter(effect, 13), 0)
            self.assertEqual(self.query(d, 1), 0)
            self.assertEqual(self.query(d, 5), 0)
            source = np.zeros((8192, 2), dtype='float32')
            source[37] = [.25, -.125]
            self.assertEqual(int(np.argmax(np.abs(process(effect, source)[:, 0]))), 2085)
            effect.contents.setParameter(effect, 13, 1)
            self.assertEqual(int(np.argmax(np.abs(process(effect, source)[:, 0]))), 37)
            self.require_adaptive_native(effect, d)
            live_state = chunk(d)
            effect.contents.setParameter(effect, 13, 0)
            self.assertEqual(int(np.argmax(np.abs(process(effect, source)[:, 0]))), 2085)
            self.assertEqual(self.query(d, 3), 2048)
            self.assertEqual(self.query(d, 5), 0)
            self.wait_reported(effect, 2048)
            restore(d, live_state)
            process(effect, np.zeros((128, 2), dtype='float32'))
            self.assertEqual(effect.contents.getParameter(effect, 13), 1)
            self.require_adaptive_native(effect, d)

    def test_old_project_restores_live_off(self):
        with loaded(latency_policy='adaptive') as (effect, d, _, _):
            state=chunk(d)
            old=state[:-11]+(6).to_bytes(4,'little')+bytes((3,0))+struct.pack('<f',0)
            restore(d,old)
            process(effect,np.zeros((128,2),dtype='float32'))
            self.assertEqual(effect.contents.getParameter(effect,13),0)
            self.assertEqual(self.query(d,3),2048)

    def test_explicit_live_is_immediate_and_default_keeps_original_delay(self):
        for rate, block in ((44100, 37), (48000, 1), (48000, 128), (96000, 511)):
            source = np.zeros((8192, 2), dtype='float32')
            source[37] = [.25, -.125]
            with self.subTest(rate=rate, block=block):
                with loaded(rate=rate, block=block, latency_policy='adaptive') as (effect, d, events, cache):
                    self.require_adaptive_native(effect, d)
                    self.assertEqual(self.query(d, 3), 0)
                    self.assertEqual(effect.contents.initialDelay, 0)
                    expected = source*self.accepted_output_gain(d)
                    np.testing.assert_array_equal(process(effect, source, block), expected)
                fixed, manifest = render(CANDIDATE, source, rate, block, DEFAULTS,
                                         latency_policy='fixed')
                self.assertEqual(manifest['latency_policy']['effective'], 'fixed')
                self.assertEqual(manifest['reported_latency_samples'], 2048)
                self.assertEqual(int(np.argmax(np.abs(fixed[:, 0]))), 37+2048)
                np.testing.assert_allclose(fixed[2048:], source[:-2048], atol=1e-7, rtol=0)

    def test_native_policy_selector_is_quiescent_and_does_not_change_controls(self):
        with loaded(latency_policy='adaptive') as (effect, d, events, cache):
            self.require_adaptive_native(effect, d)
            self.assertEqual(d(50, index=LATENCY_VENDOR_INDEX, value=2, opt=0), 0)
            self.assertEqual(self.query(d, 1), 1)
            d(12, value=0)
            before = [effect.contents.getParameter(effect, i) for i in range(8)]
            for invalid in (-1, .5, 2):
                self.assertEqual(d(50, index=LATENCY_VENDOR_INDEX, value=2, opt=invalid), 0)
            self.assertEqual(d(50, index=LATENCY_VENDOR_INDEX, value=2, opt=0), 1)
            self.assertEqual(self.query(d, 1), 0)
            self.assertEqual(self.query(d, 3), 2048)
            self.assertEqual(effect.contents.initialDelay, 2048)
            self.assertEqual([effect.contents.getParameter(effect, i) for i in range(8)], before)
            d(12, value=1)
            self.assertEqual(self.query(d, 3), 2048)


    def test_shifted_live_stays_rolling_until_live_is_explicitly_disabled(self):
        rate=48000
        for block in (37,128,511):
            with self.subTest(block=block), loaded(rate=rate,block=block,latency_policy='adaptive') as adaptive, loaded(rate=rate,block=block) as fixed:
                effect,d,_,_=adaptive;reference,fixed_d,_,_=fixed
                self.require_adaptive_native(effect,d)
                for instance,dispatch in ((effect,d),(reference,fixed_d)):
                    dispatch(12,value=0)
                    instance.contents.setParameter(instance,1,19/24)
                    instance.contents.setParameter(instance,2,9/24)
                    dispatch(12,value=1)
                source=self.signal(rate,.35)
                actual=process(effect,source,block);expected=process(reference,source,block)
                self.assertTrue(np.isfinite(actual).all())
                self.require_adaptive_native(effect,d)
                self.assertEqual(self.query(fixed_d,5),0)
                self.assertEqual(self.query(fixed_d,3),2048)
                self.assertFalse(np.array_equal(actual,expected),'Different engines/timelines unexpectedly produced identical complete output')
                # Busy audio and neutral controls do not select Studio for Live.
                for instance in (effect,reference):
                    instance.contents.setParameter(instance,1,.5)
                    instance.contents.setParameter(instance,2,.5)
                process(effect,source,block)
                self.require_adaptive_native(effect,d)
                process(effect,np.zeros((128,2),dtype='float32'),block)
                self.require_adaptive_native(effect,d)
                # Only the explicit Live gesture returns to fixed Studio. Its
                # incoming history resets, so a separately reset Studio is exact.
                effect.contents.setParameter(effect,13,0)
                fixed_d(12,value=0);fixed_d(12,value=1)
                actual=process(effect,source,block);expected=process(reference,source,block)
                self.assertEqual(self.query(d,5),0);self.assertEqual(self.query(d,3),2048)
                np.testing.assert_array_equal(actual,expected)
                self.wait_reported(effect,2048)

    def test_modes_use_rolling_and_legacy_states_still_default_to_studio(self):
        rate=48000
        for mode in (1,2):
            with self.subTest(mode=mode), loaded(latency_policy='adaptive') as (effect,d,_,_):
                self.require_adaptive_native(effect,d)
                d(12,value=0)
                effect.contents.setParameter(effect,4,mode/2)
                effect.contents.setParameter(effect,1,1)
                effect.contents.setParameter(effect,2,0)
                d(12,value=1)
                actual=process(effect,self.signal(rate,.35))
                self.assertTrue(np.isfinite(actual).all())
                self.require_adaptive_native(effect,d);self.wait_reported(effect,0)
        with loaded(latency_policy='adaptive') as (effect,d,_,_), loaded() as (fixed,fixed_d,_,_):
            d(12,value=0);effect.contents.setParameter(effect,3,1)
            state=chunk(d);self.assertEqual(extra_state(state),state[-7:])
            legacy=state[:-11]+(6).to_bytes(4,'little')+bytes((3,0))+struct.pack('<f',6)
            restore(d,legacy);restore(fixed_d,legacy);d(12,value=1)
            source=self.signal(rate,.35)
            actual=process(effect,source);expected=process(fixed,source)
            self.assertEqual(effect.contents.getParameter(effect,13),0)
            self.assertEqual(effect.contents.getParameter(effect,1),.5)
            self.assertEqual(effect.contents.getParameter(effect,2),.5)
            self.assertEqual(self.query(d,5),0);self.assertEqual(self.query(d,3),2048)
            np.testing.assert_array_equal(actual,expected)
            # The preserved hidden legacy offset must not prevent explicit Live.
            effect.contents.setParameter(effect,13,1)
            self.assertTrue(np.isfinite(process(effect,source)).all())
            self.require_adaptive_native(effect,d)

    def test_fixed_sample_control_and_engine_events_are_exact_across_callback_sizes(self):
        rate=48000;event=rate//4
        source=np.zeros((2*event+8192,2),dtype='float32')
        source[:2*event]=self.signal(rate,2*event/rate)
        source[2*event+37]=[.25,-.125]
        reference=None
        for block in (1,37,128,511):
            with self.subTest(block=block), loaded(latency_policy='adaptive',block=block) as (effect,d,_,_):
                self.require_adaptive_native(effect,d)
                before=process(effect,source[:event],block)
                effect.contents.setParameter(effect,1,19/24)
                middle=process(effect,source[event:2*event],block)
                self.require_adaptive_native(effect,d)
                # Every run writes both controls at the same actual sample.
                # No discovered quiet boundary or fitted audio alignment exists.
                effect.contents.setParameter(effect,1,.5)
                effect.contents.setParameter(effect,13,0)
                after=process(effect,source[2*event:],block)
                self.assertEqual(self.query(d,5),0);self.assertEqual(self.query(d,3),2048)
                self.assertEqual(int(np.argmax(np.abs(after[:,0]))),37+2048)
                actual=np.concatenate((before,middle,after))
                if reference is None:reference=actual
                else:np.testing.assert_array_equal(actual,reference)

    def test_rolling_conditions_input_and_retains_drive_mix_gain_and_bypass(self):
        invalid=np.array([[np.nan,np.inf],[-np.inf,.25],[9,-9],[0,0]],dtype='float32')
        with loaded(latency_policy='adaptive') as (effect,d,_,_):
            self.require_adaptive_native(effect,d);gain=self.accepted_output_gain(d)
            np.testing.assert_array_equal(process(effect,invalid),
                np.array([[0,0],[0,.25],[8,-8],[0,0]],dtype='float32')*gain)
        source=np.concatenate((np.zeros((4096,2),dtype='float32'),self.signal(48000,.35),np.zeros((8192,2),dtype='float32')))
        def captured(edits):
            settings={**DEFAULTS,**edits}
            with loaded(latency_policy='adaptive') as (effect,d,_,_):
                d(12,value=0);effect.contents.setParameter(effect,3,0)
                for index,name in enumerate(DEFAULTS):
                    low,high=RANGES[index]
                    effect.contents.setParameter(effect,index,(settings[name]-low)/(high-low))
                d(12,value=1);self.require_adaptive_native(effect,d)
                gain=self.accepted_output_gain(d)
                mix=np.float32(self.accepted_plain_control(d,'mix')*np.float32(.01))
                output=process(effect,source)
                self.assertTrue(np.isfinite(output).all());self.require_adaptive_native(effect,d)
                return output,gain,mix
        baseline,gain,_=captured({})
        np.testing.assert_array_equal(baseline,source*gain)
        attenuated,gain,_=captured({'Output':-6})
        np.testing.assert_allclose(attenuated,source*gain,atol=1e-7,rtol=0)
        driven,_,_=captured({'Drive':100})
        moderate,_,_=captured({'Drive':25})
        self.assertGreater(float(np.max(np.abs(driven-baseline))),1e-4)
        self.assertGreater(float(np.max(np.abs(moderate-baseline))),1e-4)
        dry,gain,_=captured({'Drive':100,'Mix':0})
        np.testing.assert_array_equal(dry,source*gain)
        bypassed,_,_=captured({'Drive':100,'Output':6,'Bypass':1})
        np.testing.assert_array_equal(bypassed,source)
        blend,_,mix=captured({'Drive':100,'Mix':55})
        # Convex mixing is checked against independently captured wet/dry at
        # identical controls. Only their already-narrowed Float outputs differ
        # from the engine's double mix; retain an explicit arithmetic error bound.
        expected=dry.astype('float64')+(driven.astype('float64')-dry.astype('float64'))*float(mix)
        bound=4*np.finfo('float32').eps*(1+np.abs(dry.astype('float64'))+np.abs(driven.astype('float64')))
        self.assertTrue(np.all(np.abs(blend.astype('float64')-expected)<=bound))

    def test_latency_notifications_are_off_audio_thread_and_stop_at_close(self):
        trace=[];processing_thread=threading.get_ident()
        with loaded(latency_policy='adaptive',latency_trace=trace) as (effect,d,_,_):
            self.require_adaptive_native(effect,d)
            process(effect,self.signal(48000,.1),37)
            self.wait_reported(effect,0);trace.clear()
            # Pitch/Formant changes stay on rolling and must not publish2048.
            effect.contents.setParameter(effect,2,.75)
            process(effect,self.signal(48000,.1),37)
            self.require_adaptive_native(effect,d)
            self.assertFalse(any(item['samples']==2048 for item in trace))
            effect.contents.setParameter(effect,13,0)
            process(effect,self.signal(48000,.1),37)
            self.assertEqual(self.query(d,5),0);self.assertEqual(self.query(d,3),2048)
            self.wait_reported(effect,2048,trace)
            effect.contents.setParameter(effect,13,1)
            process(effect,self.signal(48000,.1),37)
            self.require_adaptive_native(effect,d);self.wait_reported(effect,0,trace)
            self.assertTrue(any(item['samples']==2048 for item in trace))
            self.assertTrue(any(item['samples']==0 for item in trace))
            self.assertTrue(all(item['thread']!=processing_thread for item in trace))
            updates=[item['samples'] for item in trace]
            self.assertEqual(updates[updates.index(2048):],[2048,0],
                'Double-open must not duplicate engine-change notifications')
        count=len(trace);time.sleep(.08)
        self.assertEqual(len(trace),count,'Latency callbacks escaped native close/join')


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
                                1 if parameter in (3,7,13) else ['transpose','quantize','robot'].index(name))
                        self.assertEqual(entry['componentData']['type'],'Button')
                        self.assertEqual(entry['bounds']['acceptsHWFocus'],'No')
                        self.assertEqual(entry['handle remapping']['map'],[])
                        self.assertEqual(data['handleName'],f'Parameter {parameter}')
                        self.assertEqual((data['buttonId'],data['numButtonsInGroup']),(target,1 if parameter in (3,7,13) else choices))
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
        sys.path.insert(0,str(ROOT/'mpc-skin/scripts'))
        from concept_art import BRAND_PLATE_BOX, bounds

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
        boxes.append(bounds(BRAND_PLATE_BOX))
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
        root_entries=data['tabs'][0]['componentDefinition']['componentsData']
        self.assertEqual([entry['componentData']['name'] for entry in root_entries],
                         ['Concept surface','meter-left track','meter-right track'])
        for entry in root_entries[1:]:
            if entry['componentData']['name'].startswith('meter-'):
                self.assertTrue(entry['componentData']['name'].endswith(' track'))
                self.assertIn(entry['componentData']['type'],definitions)
                definition=definitions[entry['componentData']['type']]
                self.assertTrue(definition['ignoreMousePresses'])
                self.assertEqual(definition['actions'],[])
                self.assertEqual(entry['bounds']['acceptsHWFocus'],'No')


if __name__=='__main__':unittest.main()
