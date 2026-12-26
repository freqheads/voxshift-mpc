"""Existing full compiled adapter and actual rolling host execution only."""
from common import *
check_binding()
for label,argv in (
    ('ctest',[CMAKE.with_name('ctest'),'--test-dir',BUILD,'--output-on-failure','-V']),
    ('actual-host-six-method-wrapper',[PYTHON,'-B',OUT/'host_worker.py']),
):
    rc=run(label,argv)
    if rc:raise SystemExit(rc)
