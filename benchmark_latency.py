"""Measure real single-selected-graph online path; exclude sampling/calibration."""
import json,time
from pathlib import Path
import numpy as np
from drift import Bank,Selector,Config

def main():
    root=Path(__file__).resolve().parent;selection=json.loads((root/'results'/'selection.json').read_text())['selected'];rows=[]
    for d in (3,5):
        for basis in ('x','z'):
            bank=Bank(d,basis)
            batches=[c.compile_detector_sampler(seed=824+i).sample(256) for i,c in enumerate(bank.circuits)]*32
            for family in ('fixed','window','ewma','change_window'):
                key='fixed' if family=='fixed' else selection[family];parts=key.split(':');cfg=Config(parts[0],float(parts[1]) if len(parts)>1 else 0)
                timings=[];decode=[];update=[]
                for repeat in range(6):
                    s=Selector(cfg);start=time.perf_counter();dt=ut=0
                    for x in batches:
                        t=time.perf_counter();choice=s.choose();bank.matchers[choice].decode_batch(x);dt+=time.perf_counter()-t
                        t=time.perf_counter()
                        if family!='fixed':s.observe(bank.score(x))
                        ut+=time.perf_counter()-t
                    if repeat:timings.append(time.perf_counter()-start);decode.append(dt);update.append(ut)
                rows.append(dict(distance=d,basis=basis,decoder=key,batch_size=256,batches=128,
                    median_online_us_per_shot=float(np.median(timings)*1e6/(128*256)),
                    median_decode_us_per_shot=float(np.median(decode)*1e6/(128*256)),
                    median_update_us_per_batch=float(np.median(update)*1e6/128)))
    result=dict(scope='CPU batch throughput, not per-shot real-time latency. Calibration and sampling excluded. Five warmed repetitions. One selected graph per batch.',rows=rows)
    (root/'results'/'latency.json').write_text(json.dumps(result,indent=2));print('Saved 16 complete-path latency benchmarks.')
if __name__=='__main__':main()
