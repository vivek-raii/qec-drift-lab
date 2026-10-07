const $=id=>document.getElementById(id);
const pct=x=>(100*x).toFixed(3)+'%';
const colors=['#a6b8c2','#99f4ce','#8cabef','#f0c687','#d1a5df'];
const labels={fixed:'Fixed MWPM',window:'Sliding window',ewma:'EWMA',change_window:'Change-sensitive',oracle:'Oracle MWPM'};
const profileColors=['#a6b8c2','#8cabef','#f0c687','#d1a5df'];
const profiles=['Balanced','Readout','Data','Gates'];
let study;
const label=n=>labels[n.split(':')[0]];
const notes={stationary:'Control: balanced noise stays constant. Adaptation should not create unnecessary changes.',abrupt:'Four sustained noise regimes: balanced → readout → gates → data.',gradual:'Measurement errors rise and fall smoothly; intermediate noise models are outside the candidate bank.',rapid:'The dominant noise source switches every eight batches. Causal selectors cannot see the upcoming change.',off_bank:'Mixed gate, data, readout and reset noise. None of the four calibrated candidates exactly matches this stream.'};
function render(){
 const scenario=$('scenario').value,distance=Number($('distance').value),basis=$('basis').value;
 const rows=study.summary.filter(r=>r.scenario===scenario&&r.distance===distance&&r.basis===basis);
 const order=['fixed',study.selection.selected.window,study.selection.selected.ewma,study.selection.selected.change_window,'oracle'];
 rows.sort((a,b)=>order.indexOf(a.decoder)-order.indexOf(b.decoder));
 $('scenario-note').textContent=notes[scenario];
 const fixed=rows[0],proposed=rows[3];
 $('stats').innerHTML=`<div class="stat"><span>Fixed decoder</span><strong>${pct(fixed.ler)}</strong></div><div class="stat"><span>Change-sensitive</span><strong>${pct(proposed.ler)}</strong></div><div class="stat"><span>Reduction vs fixed</span><strong>${fixed.failures?((fixed.failures-proposed.failures)/fixed.failures*100).toFixed(1)+'%':'—'}</strong></div>`;
 const max=Math.max(...rows.map(r=>r.ci[1]))*1.12;
 $('bars').innerHTML=rows.map((r,i)=>`<div class="bar-row"><span>${label(r.decoder)}</span><div class="track" aria-hidden="true"><div class="fill" style="width:${r.ler/max*100}%;background:${colors[i]}"></div><span class="whisker" style="left:${r.ci[0]/max*100}%;width:${(r.ci[1]-r.ci[0])/max*100}%"></span></div><strong>${pct(r.ler)}</strong></div>`).join('');
 $('metrics').innerHTML=rows.map(r=>`<tr><td>${label(r.decoder)}</td><td>${r.failures.toLocaleString()} / ${r.shots.toLocaleString()}</td><td>${pct(r.ler)}</td><td>${pct(r.ci[0])}–${pct(r.ci[1])}</td></tr>`).join('');
 renderTrace();
}
function renderTrace(){
 const t=study.traces.find(t=>t.scenario===$('scenario').value&&t.distance===Number($('distance').value)&&t.basis===$('basis').value);
 const batch=Math.min(Number($('batch').value),t.rates.length-1);$('batch').max=t.rates.length-1;$('batch-value').textContent=`${batch+1} / ${t.rates.length}`;
 $('trace').innerHTML=t.choices.map((choices,i)=>`<div class="trace-row"><span>${label(t.decoders[i])}</span><div class="trace-strip" aria-label="${label(t.decoders[i])} selected profiles over time">${choices.map((p,b)=>`<i class="${b===batch?'active':''}" title="Batch ${b+1}: ${profiles[p]}" style="background:${profileColors[p]}"></i>`).join('')}</div></div>`).join('');
 const rates=t.rates[batch];
 $('batch-detail').innerHTML=`<p>Profile colors: ${profiles.map((p,i)=>`<span style="color:${profileColors[i]}">${p}</span>`).join(' · ')}</p><p>True fault probabilities: gates ${pct(rates[0])} · data ${pct(rates[1])} · measurement ${pct(rates[2])} · reset ${pct(rates[3])}</p><p>${t.decoders.map((n,i)=>`${label(n)}: <strong>${t.failures[i][batch]}/${t.shots_per_batch}</strong>${i<t.choices.length?' ('+profiles[t.choices[i][batch]]+')':''}`).join(' · ')}</p>`;
}
const bits=[0,0,0];
function ancilla(){
 const a0=bits[0]^bits[1],a1=bits[1]^bits[2],syndrome=a0+2*a1;
 const target={1:0,3:1,2:2}[syndrome];const recovered=[...bits];if(target!==undefined)recovered[target]^=1;
 document.querySelectorAll('[data-qubit]').forEach((b,i)=>{b.setAttribute('aria-pressed',String(Boolean(bits[i])));b.querySelector('strong').textContent=bits[i];});
 $('ancilla-out').textContent=`Ancillas (a₀, a₁) = (${a0}, ${a1}). ${target===undefined?'No correction.':'Apply X to d'+target+'.'} Recovered data: ${recovered.join('')}. ${recovered.some(Boolean)?'Logical failure: two or more flips defeat this code.':'Logical bit recovered.'}`;
}
document.querySelectorAll('[data-qubit]').forEach(b=>b.addEventListener('click',()=>{const i=Number(b.dataset.qubit);bits[i]^=1;ancilla();}));ancilla();
for(const id of ['scenario','distance','basis'])$(id).addEventListener('change',()=>{if(study)render();});
$('batch').addEventListener('input',()=>{if(study)renderTrace();});
try{
 const response=await fetch('data/study.json');if(!response.ok)throw Error('Results file unavailable');study=await response.json();
 $('verdict').textContent=study.assessment.verdict;
 $('trial-count').textContent=study.completed.test_trials.toLocaleString()+' held-out memory experiments';
 const p=study.comparisons.find(c=>c.scenario==='abrupt'&&c.baseline===study.selection.selected.window);
 $('primary').textContent=`${(100*p.absolute_reduction).toFixed(4)} percentage-point reduction versus the sliding window (positive favors the heuristic). Seed-bootstrap 95% interval: [${(100*p.seed_bootstrap_ci[0]).toFixed(4)}, ${(100*p.seed_bootstrap_ci[1]).toFixed(4)}] percentage points. Block-bootstrap interval: [${(100*p.block_bootstrap_ci[0]).toFixed(4)}, ${(100*p.block_bootstrap_ci[1]).toFixed(4)}].`;
 render();
}catch(e){$('error').hidden=false;$('error').textContent='Could not load the study. Serve this folder over HTTP and check that data/study.json is present.';$('verdict').textContent='Results unavailable; no performance claim can be displayed.';}
