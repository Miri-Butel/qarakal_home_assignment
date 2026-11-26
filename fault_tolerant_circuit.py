from qiskit.transpiler import generate_preset_clifford_t_pass_manager
from scheduling_quantum import build_deadline_oracle
from tasks_data import TIME_LIMIT_HOURS, tasks



CLIFFORD_GATES = {"x", "y", "z", "h", "s", "sdg", "cx", "cz", "sx", "sxdg"}
NON_CLIFFORD_GATES = {"t", "tdg"}

deadline_oracle, _ = build_deadline_oracle(tasks, deadline=TIME_LIMIT_HOURS)

pm = generate_preset_clifford_t_pass_manager(optimization_level=3)
oracle_ft = pm.run(deadline_oracle)

ops = oracle_ft.count_ops()
total_count = sum(ops.values())
clifford_count = sum(ops.get(g, 0) for g in CLIFFORD_GATES)
non_clifford_count = sum(ops.get(g, 0) for g in NON_CLIFFORD_GATES)
t_depth = oracle_ft.depth(lambda instr: instr.operation.name in NON_CLIFFORD_GATES)
clifford_depth = oracle_ft.depth(lambda instr: instr.operation.name in CLIFFORD_GATES)

print(f"Logical qubits:        {oracle_ft.num_qubits}")
print(f"Total circuit depth:   {oracle_ft.depth()}")
print(f"T-depth:               {t_depth}")
print(f"Clifford depth:        {clifford_depth}")
print(f"Total gate count:      {total_count}")
print(f"Clifford gate count:   {clifford_count}")
print(f"Non-Clifford (T/Tdg):  {non_clifford_count}")
print(f"Full gate breakdown:   {dict(ops)}")