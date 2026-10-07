"""Audit saved outcomes and inference without retuning any test setting."""
import hashlib,json
from pathlib import Path
import numpy as np
from drift import Bank,Config,Selector,SCENARIOS,circuit,schedule

ROOT=Path(__file__).resolve().parent
def main():
    out=ROOT/'results';meta=json.loads((out/'metadata.json').read_text())
    assert not meta['quick'];assert set(meta['test_seeds']).isdisjoint(meta['validation_seeds'])
    assert hashlib.sha256((ROOT/'PROTOCOL.md').read_bytes()).hexdigest()==meta['protocol_sha256']
    for name in ['drift.py','run_study.py','test_drift.py','qiskit_ancilla.py','decode.py']:
        if name in meta['hashes']:assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==meta['hashes'][name],name
    rows=json.loads((out/'metrics.json').read_text());selection=json.loads((out/'selection.json').read_text())
    val=json.loads((out/'validation.json').read_text())
    for family,scores in selection['validation_failures'].items():
        for name,total in scores.items():assert sum(r['failures'] for r in val if r['decoder']==name)==total
        assert min(scores,key=scores.get)==selection['selected'][family]
    checked=0
    for row in rows:
        path=out/'streams'/f"test_d{row['distance']}_{row['basis']}_{row['scenario']}_{row['seed']}.npz"
        with np.load(path,allow_pickle=False) as z:
            i=z['names'].tolist().index(row['decoder']);errors=z['errors'][i]
            assert int(errors.sum())==row['failures'];assert errors.size==row['shots']
            assert np.array_equal(errors.sum(axis=1),z['counts'][i]);assert (z['chosen'][:,0]==0).all()
            assert np.array_equal(z['rates'],schedule(row['scenario'],meta['batches']))
        checked+=1
    comps=json.loads((out/'comparisons.json').read_text())
    for c in comps:
        wins=losses=n=0
        for seed in meta['test_seeds']:
            for d in (3,5):
                for basis in ('x','z'):
                    with np.load(out/'streams'/f"test_d{d}_{basis}_{c['scenario']}_{seed}.npz",allow_pickle=False) as z:
                        names=z['names'].tolist();a=z['errors'][names.index(c['proposed'])];b=z['errors'][names.index(c['baseline'])]
                    wins+=int((~a&b).sum());losses+=int((a&~b).sum());n+=a.size
        assert wins==c['paired_wins'] and losses==c['paired_losses'] and n==c['shots']
        assert np.isclose((wins-losses)/n,c['absolute_reduction'])
    # Regenerate a test prefix to verify the saved choices and failures, independent
    # of labels supplied to selectors. This does not alter hyperparameters.
    bank=Bank(3,'z');configs=[Config('fixed')]+[Config(*[key.split(':')[0],float(key.split(':')[1])]) for key in selection['selected'].values()]
    states=[Selector(c) for c in configs];detectors=[]
    with np.load(out/'streams'/'test_d3_z_abrupt_1001.npz',allow_pickle=False) as z:
        for b,p in enumerate(schedule('abrupt',meta['batches'])[:40]):
            seed=1001*1000000+100000+30000+1000+b
            x,y=circuit(3,'z',p).compile_detector_sampler(seed=seed).sample(meta['shots_per_batch'],separate_observables=True)
            detectors.append(x);pred=bank.predictions(x)
            for state in states:
                i=z['names'].tolist().index(state.config.key);choice=state.choose()
                assert choice==z['chosen'][i,b]
                assert np.array_equal(pred[choice]!=y[:,0],z['errors'][i,b])
                state.observe(bank.score(x))
    ver=ROOT/'verification';ver.mkdir(exist_ok=True)
    np.savez_compressed(ver/'example-stream.npz',detectors=np.asarray(detectors))
    result=dict(passed=True,metric_rows_checked=checked,paired_comparisons_checked=len(comps),
        regenerated_batches=40,protocol_hash_verified=True,source_hashes_verified=True,validation_only_selection=True)
    (ver/'audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
