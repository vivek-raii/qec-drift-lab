"""Executable data + ancilla + feedforward demonstration; no hardware account."""
import json
from pathlib import Path
import numpy as np
from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister, transpile
from qiskit_aer import AerSimulator
from qiskit.quantum_info import state_fidelity, Statevector

def repetition(state='plus',error=None):
    data=QuantumRegister(3,'data');anc=QuantumRegister(2,'ancilla');s=ClassicalRegister(2,'syndrome')
    qc=QuantumCircuit(data,anc,s)
    if state=='one':qc.x(data[0])
    elif state=='plus':qc.h(data[0])
    elif state!='zero':raise ValueError('state must be zero, one, or plus')
    qc.cx(data[0],data[1]);qc.cx(data[0],data[2]);qc.barrier()
    if error is not None:
        pauli,q=error
        if pauli=='X':qc.x(data[q])
        elif pauli=='Z':qc.z(data[q])
        else:raise ValueError('X or Z error required')
    qc.cx(data[0],anc[0]);qc.cx(data[1],anc[0])
    qc.cx(data[1],anc[1]);qc.cx(data[2],anc[1])
    qc.measure(anc,s)
    for value,q in [(1,0),(3,1),(2,2)]:
        with qc.if_test((s,value)):qc.x(data[q])
    qc.reset(anc);qc.barrier();qc.cx(data[0],data[2]);qc.cx(data[0],data[1])
    qc.save_density_matrix([data[0]],label='decoded')
    return qc

def main():
    sim=AerSimulator(method='density_matrix');rows=[]
    for state in ('zero','one','plus'):
        target=Statevector([1,0] if state=='zero' else [0,1] if state=='one' else np.array([1,1])/np.sqrt(2))
        for error in (None,('X',0),('X',1),('X',2)):
            qc=repetition(state,error);result=sim.run(transpile(qc,sim),shots=128,seed_simulator=94).result()
            f=float(state_fidelity(result.data(0)['decoded'],target))
            assert f>1-1e-8
            rows.append(dict(state=state,error=error,fidelity=f,syndromes=result.get_counts()))
    result=sim.run(transpile(repetition('plus',('Z',0)),sim),shots=128,seed_simulator=94).result()
    unprotected=float(state_fidelity(result.data(0)['decoded'],Statevector(np.array([1,1])/np.sqrt(2))))
    assert unprotected<1e-8
    out=Path(__file__).parent/'verification';out.mkdir(exist_ok=True)
    (out/'qiskit.json').write_text(json.dumps(dict(passed=True,cases=rows,phase_error_fidelity=unprotected,
        scope='Three-qubit repetition code corrects one X error; it does not correct Z errors.'),indent=2))
    (out/'ancilla-circuit.txt').write_text(str(repetition('plus',('X',1)).draw(output='text')),encoding='utf-8')
    print('Passed: 12 ancilla/feedforward/state-fidelity checks and unprotected phase-error control.')
if __name__=='__main__':main()
