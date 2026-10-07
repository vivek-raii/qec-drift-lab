"""Offline streaming inference from detector batches. No labels accepted or used."""
import argparse,json,time
from pathlib import Path
import numpy as np
from drift import Bank,Config,Selector

def main():
    ap=argparse.ArgumentParser();ap.add_argument('input',help='NPZ with detectors[batch, shot, detector]')
    ap.add_argument('--distance',type=int,choices=[3,5],required=True);ap.add_argument('--basis',choices=['x','z'],required=True)
    ap.add_argument('--method',choices=['fixed','window','ewma','change_window'],default='window')
    ap.add_argument('--results',default='results');ap.add_argument('--output',default='predictions.npz')
    a=ap.parse_args();path=Path(a.results)
    selected=json.loads((path/'selection.json').read_text())['selected']
    key='fixed' if a.method=='fixed' else selected[a.method]
    parts=key.split(':');config=Config(parts[0],float(parts[1]) if len(parts)>1 else 0)
    with np.load(a.input,allow_pickle=False) as data:x=data['detectors']
    bank=Bank(a.distance,a.basis)
    if x.ndim!=3 or x.shape[2]!=bank.circuits[0].num_detectors or x.shape[0]<1 or x.shape[1]<1 or not np.isin(x,[0,1]).all():
        raise ValueError('Expected nonempty binary [batch, shot, detector] data for the selected circuit')
    x=x.astype(bool);state=Selector(config);pred=[];choices=[];start=time.perf_counter()
    for batch in x:
        choice=state.choose();choices.append(choice)
        pred.append(bank.matchers[choice].decode_batch(batch)[:,0])
        state.observe(bank.score(batch))
    np.savez_compressed(a.output,predictions=np.asarray(pred),choices=np.asarray(choices))
    print(json.dumps(dict(output=a.output,method=key,shots=int(x.shape[0]*x.shape[1]),online_seconds=time.perf_counter()-start)))
if __name__=='__main__':main()
