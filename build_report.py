"""Generate a truthful report, static explorer payload, charts and source bundle."""
import csv, hashlib, json, shutil, zipfile
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parent
def read(name):return json.loads((ROOT/'results'/name).read_text())
def main():
    summary=read('summary.json');comp=read('comparisons.json');selection=read('selection.json');done=read('completed.json')
    selected=selection['selected'];primary=next(c for c in comp if c['scenario']=='abrupt' and c['baseline']==selected['window'])
    positive=primary['seed_bootstrap_ci'][0]>0 and primary['block_bootstrap_ci'][0]>0
    verdict=('The primary experiment supports a benefit over the selected sliding-window baseline under abrupt drift. Novelty and superiority over published adaptive decoders remain unestablished.' if positive else
        'The proposed change-sensitive heuristic did not establish a robust improvement over the selected sliding-window baseline in the primary abrupt-drift experiment. This is a reproducible engineering benchmark, not an established novel QEC method.')
    site=ROOT/'web';data=site/'data';downloads=site/'downloads';figures=ROOT/'figures'
    for p in (data,downloads,figures):p.mkdir(parents=True,exist_ok=True)
    assessment=dict(primary_positive=positive,novelty_established=False,verdict=verdict,
        engineering_value='Reproducible causal decoding benchmark, noisy-ancilla circuits, independent validation/test streams, uncertainty analysis, CLI, and results explorer.',
        deployment_recommendation='Hold public portfolio update pending user decision: the requested novel research significance has not been established.')
    (ROOT/'ASSESSMENT.json').write_text(json.dumps(assessment,indent=2))
    payload=dict(summary=summary,comparisons=comp,selection=selection,completed=done,metadata=read('metadata.json'),
        traces=read('traces.json'),assessment=assessment)
    (data/'study.json').write_text(json.dumps(payload,separators=(',',':')))
    names=['fixed',selected['window'],selected['ewma'],selected['change_window'],'oracle']
    labels=['Fixed MWPM','Sliding window','EWMA','Change-sensitive','Oracle MWPM']
    scenarios=['stationary','abrupt','gradual','rapid','off_bank']
    pooled={}
    for scenario in scenarios:
        for name in names:
            rows=[r for r in summary if r['scenario']==scenario and r['decoder']==name]
            pooled[scenario,name]=(sum(r['failures'] for r in rows),sum(r['shots'] for r in rows))
    lines=['# QEC Drift Lab — final experiment report','',verdict,'',
        '## Scope','',f"{done['test_trials']:,} independent test memory experiments and {done['validation_trials']:,} validation experiments. Five test seeds; distances 3 and 5; logical X and Z memory; five scenarios. Each experiment has rounds equal to distance. The same test samples are shared by all decoders.",'',
        'Circuit noise includes gates, round-start data faults, measurement flips and reset flips. Drift occurs between batches of 256 fresh memory experiments. This is not a continuous logical qubit exposed to within-circuit drift. Logical X and Z memories are separate experiments, not simultaneous joint-logical decoding.','',
        '## Primary comparison','',f"Change-sensitive versus selected window under abrupt drift: {100*primary['absolute_reduction']:.5f} percentage-point reduction (positive favors change-sensitive). Seed-cluster bootstrap 95% interval: [{100*primary['seed_bootstrap_ci'][0]:.5f}, {100*primary['seed_bootstrap_ci'][1]:.5f}] percentage points. Eight-batch moving-block bootstrap interval: [{100*primary['block_bootstrap_ci'][0]:.5f}, {100*primary['block_bootstrap_ci'][1]:.5f}].",'',
        '## Held-out logical failure probability','', '| Scenario | Fixed | Window | EWMA | Change-sensitive | Oracle |','|---|---:|---:|---:|---:|---:|']
    for scenario in scenarios:
        lines.append('| '+scenario+' | '+' | '.join(f'{100*pooled[scenario,n][0]/pooled[scenario,n][1]:.4f}%' for n in names)+' |')
    lines+=['','## Validation-selected settings','', '```json',json.dumps(selection,indent=2),'```','',
        '## What this contributes','',assessment['engineering_value'],'',
        'The study provides an auditable implementation and comparison. It does not establish a new algorithm, beat DGR, reproduce the analytical window estimator, demonstrate a threshold, or validate deployment on quantum hardware. A pre-characterized four-model bank is deliberately restrictive. Calibration uses 50,000 shots per profile per code/basis (800,000 shots total). Unknown noise is tested by interpolated and off-bank scenarios, not by unrestricted real-device drift.','',
        '## Limitations and uncertainty','',
        '- Composite Bernoulli scoring ignores correlations between detection events. Scores are not calibrated posterior probabilities.',
        '- MWPM graphs decompose graphlike components and are conventional matching references; the oracle knows the true noise model but is not an optimal decoder.',
        '- Five seed clusters limit bootstrap precision. Block bootstrap assumes local dependence is captured sufficiently by eight batches; neither interval proves broad generalization.',
        '- Pooled Wilson intervals in the explorer are descriptive for heterogeneous, adaptive streams. Use paired bootstrap contrasts for the primary comparison.',
        '- All scenarios use synthetic independent Pauli faults. No leakage, coherent noise, crosstalk, or hardware data.',
        '- Research-run timing includes evaluating all candidates for paired comparison; use latency.json for single-selected-decoder timing.',
        '- Settings are selected once on validation streams; test results were not used to retune the method.',
        '- Repetition-code Qiskit validation is an educational ancilla/feedforward check; the research benchmark uses Stim surface-code circuits.', '',
        '## Deployment decision','',assessment['deployment_recommendation'],'',
        '## Reproduction','', 'See README.md and PROTOCOL.md. Source hashes, versions, circuits, per-seed metrics, paired failures, and traces are retained. The downloadable bundle includes source and compact results; full paired per-shot arrays remain locally in results/streams and can be regenerated.','',
        '## Related work','',
        '- Wang et al., DGR: https://arxiv.org/abs/2311.16214',
        '- Bhardwaj et al., Adaptive Estimation of Drifting Noise: https://arxiv.org/abs/2511.09491',
        '- Stim: https://github.com/quantumlib/stim',
        '- PyMatching: https://pymatching.readthedocs.io/en/stable/']
    report='\n'.join(lines)+'\n';(ROOT/'REPORT.md').write_text(report,encoding='utf-8')
    fig,ax=plt.subplots(figsize=(10,5));xs=np.arange(5);width=.16
    for i,(name,label) in enumerate(zip(names,labels)):
        ax.bar(xs+(i-2)*width,[100*pooled[s,name][0]/pooled[s,name][1] for s in scenarios],width,label=label)
    ax.set_xticks(xs,scenarios);ax.set_ylabel('Logical failures per memory experiment (%)');ax.set_title('Circuit-level drift · distances 3/5 · logical X/Z · five seeds')
    ax.legend(ncol=3,fontsize=8);ax.spines[['top','right']].set_visible(False);fig.tight_layout()
    fig.savefig(figures/'logical-failures.png',dpi=180);fig.savefig(figures/'logical-failures.svg');plt.close(fig)
    for src in [ROOT/'REPORT.md',ROOT/'PROTOCOL.md',ROOT/'results'/'metrics.csv',ROOT/'results'/'comparisons.json',figures/'logical-failures.png']:
        shutil.copy2(src,downloads/src.name)
    sources=[*ROOT.glob('*.py'),*ROOT.glob('*.ps1'),ROOT/'README.md',ROOT/'PROTOCOL.md',ROOT/'REPORT.md',ROOT/'requirements.txt',ROOT/'ASSESSMENT.json',ROOT/'DEPLOYMENT.md']
    sources += list((ROOT/'results').glob('*.json'))+list((ROOT/'results').glob('*.csv'))+list((ROOT/'results'/'circuits').glob('*.stim'))+list((ROOT/'verification').glob('*'))
    sources += list(figures.glob('*'))+list(site.glob('*.html'))+list(site.glob('*.css'))+list(site.glob('*.mjs'))
    with zipfile.ZipFile(downloads/'qec-drift-source.zip','w',zipfile.ZIP_DEFLATED) as z:
        for p in sources:
            if p.exists() and p.is_file():z.write(p,p.relative_to(ROOT))
        z.write(data/'study.json','web/data/study.json')
    print(json.dumps(assessment,indent=2));print('Report, chart, explorer data and source archive generated.')
if __name__=='__main__':main()
