"""Causal profile-bank adaptation for circuit-level surface-code decoding."""
from collections import deque
from dataclasses import dataclass
import numpy as np
import stim
import pymatching

PROFILE_NAMES = ['balanced', 'readout', 'data', 'gates']
PROFILES = np.array([[.003,.003,.003,.003], [.003,.003,.04,.003],
                     [.003,.03,.003,.003], [.015,.003,.003,.003]])
SCENARIOS = ['stationary', 'abrupt', 'gradual', 'rapid', 'off_bank']

def circuit(distance, basis, rates):
    if distance not in (3,5) or basis not in ('x','z'):
        raise ValueError('Supported distances 3/5 and bases x/z')
    rates=np.asarray(rates,dtype=float)
    if rates.shape != (4,) or not np.isfinite(rates).all() or (rates<0).any() or (rates>.1).any():
        raise ValueError('Four finite probabilities in [0, 0.1] required')
    return stim.Circuit.generated(f'surface_code:rotated_memory_{basis}',
        distance=distance, rounds=distance, after_clifford_depolarization=rates[0],
        before_round_data_depolarization=rates[1], before_measure_flip_probability=rates[2],
        after_reset_flip_probability=rates[3])

def matcher(c):
    return pymatching.Matching.from_detector_error_model(c.detector_error_model(decompose_errors=True))

def schedule(name, batches, validation=False):
    if name not in SCENARIOS or batches < 16:
        raise ValueError('Unknown scenario or fewer than 16 batches')
    result=[]
    for b in range(batches):
        t=b/max(batches-1,1)
        if name=='stationary': p=PROFILES[0]
        elif name=='abrupt':
            order=[0,2,1,3] if validation else [0,1,3,2]
            p=PROFILES[order[min(3,4*b//batches)]]
        elif name=='rapid':
            order=[0,2,3,1] if validation else [0,3,1,2]
            p=PROFILES[order[(b//(6 if validation else 8))%4]]
        elif name=='gradual':
            amount=(1-np.cos(2*np.pi*t))/2 if validation else 1-abs(2*t-1)
            p=(1-amount)*PROFILES[0]+amount*PROFILES[1]
        else:
            amount=.5+.5*np.sin(2*np.pi*t+(0.5 if validation else 0))
            p=np.array([.006+.004*amount,.012+.008*(1-amount),.012+.014*amount,.005])
        result.append(p)
    return np.asarray(result)

@dataclass(frozen=True)
class Config:
    family: str
    value: float=0
    @property
    def key(self): return self.family if self.family in ('fixed','oracle') else f'{self.family}:{self.value:g}'

CONFIGS = [Config('fixed')]+[Config('window',w) for w in (2,8,16)]+[
    Config('ewma',a) for a in (.1,.3,.7)]+[Config('change_window',d) for d in (.005,.02,.05)]

class Selector:
    """choose() precedes observe(); no truth labels enter this API."""
    def __init__(self,config):
        self.config=config; self.history=deque(maxlen=16 if config.family=='change_window' else max(1,int(config.value)) if config.family=='window' else 1)
        self.ema=None; self.resets=0
    def choose(self):
        if self.config.family=='fixed' or not self.history: return 0
        score=self.ema if self.config.family=='ewma' else np.mean(self.history,axis=0)
        return int(np.argmax(score))
    def observe(self,score):
        score=np.asarray(score,dtype=float)
        if score.shape!=(4,) or not np.isfinite(score).all(): raise ValueError('Four finite profile scores required')
        self.history.append(score.copy())
        if self.config.family=='ewma':
            a=self.config.value
            self.ema=score.copy() if self.ema is None else (1-a)*self.ema+a*score
        if self.config.family=='change_window' and len(self.history)>=4:
            long=np.mean(self.history,axis=0); short=np.mean(list(self.history)[-2:],axis=0)
            winner=int(np.argmax(short)); runner=np.partition(short,-2)[-2]
            if winner!=int(np.argmax(long)) and short[winner]-runner>self.config.value:
                last=list(self.history)[-2:]; self.history.clear(); self.history.extend(last); self.resets+=1

class Bank:
    def __init__(self,distance,basis,calibration_shots=50000):
        self.distance=distance; self.basis=basis
        self.circuits=[circuit(distance,basis,p) for p in PROFILES]
        self.matchers=[matcher(c) for c in self.circuits]
        marginals=[]
        for i,c in enumerate(self.circuits):
            x=c.compile_detector_sampler(seed=900000+distance*100+i*10+(basis=='z')).sample(calibration_shots)
            marginals.append((x.sum(axis=0)+.5)/(calibration_shots+1))
        self.marginals=np.asarray(marginals)
        self.logp=np.log(self.marginals); self.log1p=np.log1p(-self.marginals)
    def score(self,x):
        mean=x.mean(axis=0)
        return self.logp@mean+self.log1p@(1-mean)
    def predictions(self,x):
        return np.stack([m.decode_batch(x)[:,0] for m in self.matchers])
