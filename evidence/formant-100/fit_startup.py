"""Fit compact stable sum of exponentials to archived normal zero output only."""
from scipy.io import wavfile
from scipy.optimize import least_squares
import numpy as np,json,hashlib
from pathlib import Path
p=Path('/private/tmp/voxshift-f100-agent005/zero/output.wav');sr,x=wavfile.read(p);y=x[:,0].astype(float)
# A delayed three-mode step response: offset + a exp(-t/t1) + b exp(-t/t2).
# Offset constrained so zero at t=0; onset fixed from first nonzero, not tuned to tasks.
n=np.arange(len(y));t=np.maximum(n-33,0)
idx=np.unique(np.r_[np.arange(0,8192),np.arange(8192,len(y),32)])
def model(v,t):
    a,b=v[:2];c=float(y[-1]);d=-c-a-b;tau=np.exp(v[2:]);return c+a*np.exp(-t/tau[0])+b*np.exp(-t/tau[1])+d*np.exp(-t/tau[2])
def fun(v):
    z=model(v,t[idx]);z[n[idx]<33]=0;return (z-y[idx])
v=least_squares(fun,[-.008,.0075,np.log(7600),np.log(330),np.log(40)],bounds=([-.1,-.1,7,4,0],[.1,.1,11,7,5]),max_nfev=1000).x
z=model(v,t);z[n<33]=0;e=z-y
report={'model':'n<33:0; otherwise c+sum(a_i*p_i^(n-33))','onset':33,'amplitudes':[float(v[0]),float(v[1]),float(-y[-1]-v[0]-v[1])],'offset':float(y[-1]),'taus_samples':np.exp(v[2:]).tolist(),'poles':np.exp(-1/np.exp(v[2:])).tolist(),'source':str(p),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'fit_samples':len(idx),'fit_policy':'normal zero output only, deterministic early dense/later sparse least squares; unconstrained amplitudes, poles exp(-1/exp(log_tau)) strictly stable','rmse':float(np.sqrt(np.mean(e*e))),'max_abs_error':float(abs(e).max()),'early_8192_rmse':float(np.sqrt(np.mean(e[:8192]**2))),'measured_peak':float(y.min()),'predicted_peak':float(z.min()),'measured_peak_sample':int(y.argmin()),'predicted_peak_sample':int(z.argmin()),'measured_tail':float(y[-1]),'predicted_tail':float(z[-1]),'limits':'Empirical three-mode additive startup,48kHz normal reset only; no control,rate,or hardware qualification; cannot reproduce initial high-frequency detail or reference float rounding.'}
Path('/private/tmp/voxshift-f100-wet/startup-fit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
