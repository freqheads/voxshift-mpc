"""Minimal target-only applied-gain derivative of the reviewed60 observer.

The original169 fields remain. The five-double read-only predictor sidecar
must show original==used in BOTH roles; only reconstructed periodic changes.
No native ABI or capture transport is defined here.
"""
from pathlib import Path
import importlib.util

HERE=Path(__file__).resolve().parent
FIELDS=['frame','original_predicted_l','used_predicted_l','original_predicted_r','used_predicted_r']


def once(text,old,new):
    if text.count(old)!=1:raise ValueError('One exact reviewed60 site required: '+old[:100])
    return text.replace(old,new,1)


def build(original):
    path=HERE.parent/'prediction60/observer60.py'
    spec=importlib.util.spec_from_file_location('target62_reviewed_observer60',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    text=module.build(original)
    old='''#if VOXSHIFT_TEST_INNOVATION_PREDICTOR == 1
            const double predicted=e.voicedWeight_*e.channels_[c].modelGain*dry;
#elif VOXSHIFT_TEST_INNOVATION_PREDICTOR == 2
            const double predicted=e.voicedWeight_*dry;
#else
            const double predicted=e.voicedWeight_*e.channels_[c].modelGain*r.im[c];
#endif'''
    text=once(text,old,'            const double predicted=e.voicedWeight_*e.channels_[c].modelGain*r.im[c];')
    text=once(text,'            double periodic=e.voicedWeight_*e.channels_[c].modelGain*r.om[c],innovation=dry-predicted;',
'''#if VOXSHIFT_TEST_TARGET_GAIN == 1
            double periodic=e.voicedWeight_*r.om[c],innovation=dry-predicted;
#else
            double periodic=e.voicedWeight_*e.channels_[c].modelGain*r.om[c],innovation=dry-predicted;
#endif''')
    text=text.replace('VOXSHIFT_TEST_INNOVATION_PREDICTOR','VOXSHIFT_TEST_TARGET_GAIN')
    text=once(text,'VOXSHIFT_TEST_TARGET_GAIN > 2','VOXSHIFT_TEST_TARGET_GAIN > 1')
    text=text.replace('Prediction_diagnostic_requires_explicit_policy0_1_or2','Target_gain_diagnostic_requires_explicit_policy0_or1')
    text=text.replace('prediction60','targetgain62').replace('prediction_selector','target_gain_selector')
    text=text.replace('prediction_sidecar_columns','predictor_sidecar_columns')
    if 'VOXSHIFT_TEST_INNOVATION_PREDICTOR' in text or len(FIELDS)!=5:
        raise ValueError('Target-only metadata/predictor schema substitution incomplete')
    return text
