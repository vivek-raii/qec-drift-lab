"""Reproducible validation/test runner. python run_study.py --output results"""
import argparse, csv, hashlib, importlib.metadata, json, platform, time
from pathlib import Path
import numpy as np
from drift import Bank, Config, CONFIGS, Selector, SCENARIOS, PROFILES, PROFILE_NAMES, circuit, matcher, schedule

ROOT=Path(__file__).resolve().parent
def write_json(path,obj): path.write_text(json.dumps(obj,indent=2),encoding='utf-8')
def wilson(k,n):
    z=1.96; p=k/n; den=1+z*z/n
    mid=(p+z*z/(2*n))/den; half=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,mid-half),min(1,mid+half)]

def stream(bank,scenario,seed,batches,shots,validation,configs,cache,out):
    states=[Selector(c) for c in configs]
    counts=np.zeros((len(configs)+1,batches),dtype=int)
    chosen=np.zeros((len(configs),batches),dtype=np.uint8)
    errors=np.zeros((len(configs)+1,batches,shots),dtype=bool)
    rows=[]; start=time.perf_counter(); update_s=0.; decode_s=0.; oracle_s=0.
    rates=schedule(scenario,batches,validation)
    for b,p in enumerate(rates):
        key=tuple(p.round(9))
        if key not in cache:
            c=circuit(bank.distance,bank.basis,p); cache[key]=(c,matcher(c))
        c,oracle=cache[key]
        # Stable, nonoverlapping seed namespaces across phase/scenario/code/batch.
        sample_seed=seed*1000000+SCENARIOS.index(scenario)*100000+bank.distance*10000+(bank.basis=='z')*1000+b
        x,y=c.compile_detector_sampler(seed=sample_seed).sample(shots,separate_observables=True)
        y=y[:,0]
        t=time.perf_counter(); pred=bank.predictions(x); decode_s+=time.perf_counter()-t
        t=time.perf_counter(); opred=oracle.decode_batch(x)[:,0]; oracle_s+=time.perf_counter()-t
        score=bank.score(x)
        for i,state in enumerate(states):
            # Causal: previous batches only; observe current syndrome AFTER prediction.
            choice=state.choose(); chosen[i,b]=choice
            errors[i,b]=pred[choice]!=y
            t=time.perf_counter(); state.observe(score); update_s+=time.perf_counter()-t
        errors[-1,b]=opred!=y
        counts[:,b]=errors[:,b].sum(axis=1)
    elapsed=time.perf_counter()-start
    names=[c.key for c in configs]+['oracle']
    for i,name in enumerate(names):
        failures=int(counts[i].sum()); n=batches*shots
        rows.append(dict(phase='validation' if validation else 'test',scenario=scenario,
            distance=bank.distance,basis=bank.basis,seed=seed,decoder=name,shots=n,
            failures=failures,ler=failures/n,ci=wilson(failures,n),
            resets=states[i].resets if i<len(states) else 0))
    prefix=f'{"val" if validation else "test"}_d{bank.distance}_{bank.basis}_{scenario}_{seed}'
    np.savez_compressed(out/'streams'/f'{prefix}.npz',errors=errors,chosen=chosen,rates=rates,names=np.asarray(names),counts=counts)
    trace=dict(distance=bank.distance,basis=bank.basis,scenario=scenario,seed=seed,
        decoders=names,failures=counts.tolist(),choices=chosen.tolist(),rates=rates.tolist(),shots_per_batch=shots)
    timing=dict(stream=prefix,wall_s=elapsed,all_four_mwpm_s=decode_s,oracle_mwpm_s=oracle_s,all_selector_updates_s=update_s)
    return rows,trace,timing

def summarize(rows):
    groups={}
    for r in rows:
        key=(r['scenario'],r['distance'],r['basis'],r['decoder'])
        g=groups.setdefault(key,dict(scenario=key[0],distance=key[1],basis=key[2],decoder=key[3],shots=0,failures=0))
        g['shots']+=r['shots'];g['failures']+=r['failures']
    for g in groups.values(): g['ler']=g['failures']/g['shots'];g['ci']=wilson(g['failures'],g['shots'])
    return list(groups.values())

def comparisons(out,selected,seeds,batches,shots):
    result=[];rng=np.random.default_rng(71982)
    a=selected['change_window']; baselines=[selected['window'],selected['ewma'],'fixed','oracle']
    for scenario in SCENARIOS:
        for base in baselines:
            differences=[];wins=losses=n=0; afail=bfail=0
            block_series=[]
            for seed in seeds:
                delta=0; count=0
                for d in (3,5):
                    for basis in ('x','z'):
                        with np.load(out/'streams'/f'test_d{d}_{basis}_{scenario}_{seed}.npz',allow_pickle=False) as z:
                            names=z['names'].tolist(); ea=z['errors'][names.index(a)];eb=z['errors'][names.index(base)]
                        wins+=int((~ea&eb).sum());losses+=int((ea&~eb).sum())
                        afail+=int(ea.sum());bfail+=int(eb.sum());n+=ea.size
                        delta+=int(eb.sum())-int(ea.sum());count+=ea.size
                        block_series.append((eb.sum(axis=1)-ea.sum(axis=1))/shots)
                differences.append(delta/count)
            values=np.asarray(differences)
            boot=values[rng.integers(0,len(values),(5000,len(values)))].mean(axis=1)
            # Paired circular moving-block bootstrap across 8-batch segments per stream.
            series=np.asarray(block_series); batch_boot=np.zeros(5000)
            for s in series:
                starts=rng.integers(0,batches,(5000,int(np.ceil(batches/8))))
                indices=(starts[:,:,None]+np.arange(8))%batches
                batch_boot+=s[indices.reshape(5000,-1)[:,:batches]].mean(axis=1)/len(series)
            result.append(dict(scenario=scenario,proposed=a,baseline=base,shots=n,
                proposed_failures=afail,baseline_failures=bfail,paired_wins=wins,paired_losses=losses,
                absolute_reduction=(bfail-afail)/n,relative_reduction=(bfail-afail)/bfail if bfail else None,
                seed_bootstrap_ci=np.quantile(boot,[.025,.975]).tolist(),
                block_bootstrap_ci=np.quantile(batch_boot,[.025,.975]).tolist(),
                seed_differences=differences))
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',default='results');ap.add_argument('--quick',action='store_true')
    args=ap.parse_args();out=ROOT/args.output
    if (out/'metadata.json').exists(): raise SystemExit('Output already exists; choose a new directory to preserve prior evidence.')
    out.mkdir(parents=True,exist_ok=True);(out/'streams').mkdir(exist_ok=True);(out/'circuits').mkdir(exist_ok=True)
    batches=32 if args.quick else 128;shots=64 if args.quick else 256
    vseeds=[101] if args.quick else [101,202];tseeds=[1001] if args.quick else [1001,2002,3003,4004,5005]
    meta=dict(date='2026-10-08',quick=args.quick,platform=platform.platform(),python=platform.python_version(),
        packages={p:importlib.metadata.version(p) for p in ['numpy','scipy','stim','pymatching','qiskit','qiskit-aer']},
        hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in ROOT.glob('*.py')},
        protocol_sha256=hashlib.sha256((ROOT/'PROTOCOL.md').read_bytes()).hexdigest(),
        batches=batches,shots_per_batch=shots,validation_seeds=vseeds,test_seeds=tseeds,
        profiles=dict(zip(PROFILE_NAMES,PROFILES.tolist())))
    write_json(out/'metadata.json',meta)
    banks={};caches={};calibration=[]
    for d in (3,5):
        for basis in ('x','z'):
            t=time.perf_counter();bank=Bank(d,basis,5000 if args.quick else 50000)
            banks[d,basis]=bank;caches[d,basis]={}
            calibration.append(dict(distance=d,basis=basis,seconds=time.perf_counter()-t,marginals=bank.marginals.tolist()))
            for name,c in zip(PROFILE_NAMES,bank.circuits): (out/'circuits'/f'd{d}_{basis}_{name}.stim').write_text(str(c))
    write_json(out/'calibration.json',calibration)
    val=[];timings=[]
    for (d,basis),bank in banks.items():
        for scenario in SCENARIOS:
            for seed in vseeds:
                r,tr,tm=stream(bank,scenario,seed,batches,shots,True,CONFIGS,caches[d,basis],out)
                val+=r;timings.append(tm)
            print(f'Validation d{d} {basis} {scenario}',flush=True)
    write_json(out/'validation.json',val)
    selected={};selection_scores={}
    for family in ('window','ewma','change_window'):
        scores={c.key:sum(r['failures'] for r in val if r['decoder']==c.key) for c in CONFIGS if c.family==family}
        selected[family]=min(scores,key=scores.get);selection_scores[family]=scores
    write_json(out/'selection.json',dict(selected=selected,validation_failures=selection_scores))
    print('Frozen selection: '+json.dumps(selected),flush=True)
    configs=[c for c in CONFIGS if c.family=='fixed' or c.key in selected.values()]
    test=[];traces=[]
    for (d,basis),bank in banks.items():
        for scenario in SCENARIOS:
            for seed in tseeds:
                r,tr,tm=stream(bank,scenario,seed,batches,shots,False,configs,caches[d,basis],out)
                test+=r;timings.append(tm)
                if seed==tseeds[0]: traces.append(tr)
            print(f'Test d{d} {basis} {scenario}',flush=True)
    write_json(out/'metrics.json',test);write_json(out/'summary.json',summarize(test));write_json(out/'traces.json',traces)
    write_json(out/'timings.json',timings)
    comp=comparisons(out,selected,tseeds,batches,shots);write_json(out/'comparisons.json',comp)
    with (out/'metrics.csv').open('w',newline='',encoding='utf-8') as f:
        keys=[k for k in test[0] if k!='ci'];w=csv.DictWriter(f,fieldnames=keys,extrasaction='ignore');w.writeheader();w.writerows(test)
    write_json(out/'completed.json',dict(test_trials=len(tseeds)*4*5*batches*shots,
        validation_trials=len(vseeds)*4*5*batches*shots,completed=True))
    print(json.dumps(comp[:4],indent=2),flush=True)

if __name__=='__main__': main()
