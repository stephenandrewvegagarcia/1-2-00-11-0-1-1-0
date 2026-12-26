from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator

qc = QuantumCircuit(2, name="uniform_2q")
qc.h(0)
qc.h(1)
qc.measure_all()

sim = AerSimulator()
counts = sim.run(qc, shots=4096).result().get_counts()
print(counts)  # ~1024 each for '00', '01', '10', '11'
