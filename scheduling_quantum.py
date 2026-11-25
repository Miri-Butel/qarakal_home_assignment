from dataclasses import dataclass
from typing import Any

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.circuit.library import IntegerComparator, WeightedAdder
from qiskit.quantum_info import Statevector
from tasks_data import TIME_LIMIT_HOURS, tasks


@dataclass(frozen=True)
class PathCheckPlan:
    """The variable duration increases and remaining budget for one path."""

    weighted_tasks: list[tuple[str, int, bool]]
    budget: int


@dataclass(frozen=True)
class PathComparator:
    """Adder and comparator circuits for one path deadline check."""

    plan: PathCheckPlan
    adder: WeightedAdder
    comparator: IntegerComparator


def find_source_to_sink_paths(
    tasks_data: dict[str, dict[str, Any]],
) -> list[list[str]]:
    """Return all paths from tasks with no prerequisites to tasks with no dependents."""
    task_names = list(tasks_data)

    # Find all tasks with no prerequisites (sources)
    sources = [name for name in task_names if not tasks_data[name]["waits_for"]]
    paths: list[list[str]] = []

    def dfs(node: str, current_path: list[str]) -> None:
        if not tasks_data[node]["next_tasks"]:
            paths.append(current_path.copy())
            return
        for nxt in tasks_data[node]["next_tasks"]:
            dfs(nxt, current_path + [nxt])

    for s in sources:
        dfs(s, [s])
    if len({name for path in paths for name in path}) != len(task_names):
        raise ValueError("Every task must belong to a source-to-sink path.")
    return paths


def _plan_path_checks(
    tasks_data: dict[str, dict[str, Any]],
    paths: list[list[str]],
    deadline: int,
) -> tuple[list[PathCheckPlan], bool]:
    """Plan nontrivial path checks; report if any path always misses deadline."""
    plans: list[PathCheckPlan] = []

    for path in paths:
        minimum_duration = sum(
            min(tasks_data[name]["short"], tasks_data[name]["long"])
            for name in path
        )
        budget = deadline - minimum_duration
        if budget < 0:
            # One path alone always exceeds the deadline, so the whole schedule
            # is infeasible regardless of the ordering of paths in `paths`.
            return [], True

        weighted_tasks = [
            (
                name,
                abs(tasks_data[name]["long"] - tasks_data[name]["short"]),
                tasks_data[name]["long"] < tasks_data[name]["short"],
            )
            for name in path
            if tasks_data[name]["long"] != tasks_data[name]["short"]
        ]
        total_increase = sum(delta for _, delta, _ in weighted_tasks)
        if budget >= total_increase:
            # Even the longest duration assignment on this path is feasible.
            continue
        plans.append(PathCheckPlan(weighted_tasks, budget))

    return plans, False


def _build_path_comparators(
    plans: list[PathCheckPlan],
) -> tuple[list[PathComparator], int, int]:
    """Create path adder/comparator pairs and report reusable workspace sizes."""
    path_comparators: list[PathComparator] = []
    max_sum_qubits = 0
    max_ancilla_qubits = 0

    for plan in plans:
        deltas = [delta for _, delta, _ in plan.weighted_tasks]
        adder = WeightedAdder(len(plan.weighted_tasks), deltas)
        # IntegerComparator(geq=False) marks values < threshold. Durations are
        # integers, so excess < budget + 1 is exactly excess <= budget.
        comparator = IntegerComparator(
            adder.num_sum_qubits, plan.budget + 1, geq=False
        )
        path_comparators.append(PathComparator(plan, adder, comparator))
        max_sum_qubits = max(max_sum_qubits, adder.num_sum_qubits)
        max_ancilla_qubits = max(
            max_ancilla_qubits, adder.num_ancillas, comparator.num_ancillas
        )

    return path_comparators, max_sum_qubits, max_ancilla_qubits


def _allocate_oracle_registers(
    task_count: int,
    path_count: int,
    sum_qubit_count: int,
    ancilla_qubit_count: int,
) -> tuple[QuantumCircuit, dict[str, QuantumRegister]]:
    """Allocate oracle registers and return the empty circuit plus register map."""
    task_register = QuantumRegister(task_count, "task")
    sum_register = QuantumRegister(sum_qubit_count, "sum")
    ancilla_register = QuantumRegister(ancilla_qubit_count, "anc")
    flag_register = QuantumRegister(path_count, "flag")
    target_register = QuantumRegister(1, "target")
    registers = [
        register
        for register in (
            task_register,
            sum_register,
            ancilla_register,
            flag_register,
            target_register,
        )
        if len(register) > 0
    ]
    circuit = QuantumCircuit(*registers, name="DeadlineOracle")
    register_map = {
        "tasks": task_register,
        "sum": sum_register,
        "anc": ancilla_register,
        "flags": flag_register,
        "target": target_register,
    }
    return circuit, register_map


def _build_path_flag_computation(
    registers: dict[str, QuantumRegister],
    path_comparators: list[PathComparator],
    name_to_idx: dict[str, int],
) -> QuantumCircuit:
    """Compute each path's within-budget result into its flag qubit."""
    task_register = registers["tasks"]
    sum_register = registers["sum"]
    ancilla_register = registers["anc"]
    flag_register = registers["flags"]
    circuit = QuantumCircuit(*[reg for reg in registers.values() if len(reg) > 0], name="ComputePathFlags")

    for flag_index, path_comparator in enumerate(path_comparators):
        plan = path_comparator.plan
        adder = path_comparator.adder
        comparator = path_comparator.comparator
        task_qubits = [
            task_register[name_to_idx[name]]
            for name, _, _ in plan.weighted_tasks
        ]
        sum_qubits = list(sum_register[: adder.num_sum_qubits])
        adder_ancillas = list(ancilla_register[: adder.num_ancillas])
        comparator_ancillas = list(ancilla_register[: comparator.num_ancillas])

        # Select the duration increase using |0> when long is numerically shorter.
        for qubit, (_, _, invert_control) in zip(task_qubits, plan.weighted_tasks):
            if invert_control:
                circuit.x(qubit)

        adder_qubits = task_qubits + sum_qubits + adder_ancillas
        circuit.append(adder, adder_qubits)
        circuit.append(
            comparator,
            sum_qubits + [flag_register[flag_index]] + comparator_ancillas,
        )
        circuit.append(adder.inverse(), adder_qubits)

        for qubit, (_, _, invert_control) in zip(task_qubits, plan.weighted_tasks):
            if invert_control:
                circuit.x(qubit)

    return circuit


def _append_oracle_compute_use_uncompute(
    circuit: QuantumCircuit,
    registers: dict[str, QuantumRegister],
    path_computation: QuantumCircuit,
) -> None:
    """Compute path flags, XOR their conjunction into target, then uncompute."""
    circuit.append(path_computation, circuit.qubits)
    circuit.mcx(list(registers["flags"]), registers["target"][0])
    circuit.append(path_computation.inverse(), circuit.qubits)


def build_state_prep(tasks_data: dict[str, dict[str, Any]]) -> QuantumCircuit:
    """Prepare |psi> = tensor_i (sqrt(1 - p_i)|0> + sqrt(p_i)|1>)."""
    task_register = QuantumRegister(len(tasks_data), "task")
    qc = QuantumCircuit(task_register, name="StatePrep")
    for i, task in enumerate(tasks_data.values()):
        p = task["probability_of_long"]
        theta = 2 * np.arcsin(np.sqrt(p))
        qc.ry(theta, task_register[i])
    return qc


def build_deadline_oracle(
    tasks_data: dict[str, dict[str, Any]],
    deadline: int = 7,
) -> tuple[QuantumCircuit, dict[str, QuantumRegister]]:
    """
    Build a coherent, reversible oracle U_f |x>|0>_work|y> = |x>|0>_work|y XOR f(x)>
    where f(x) = 1 iff makespan(x) <= deadline.
    """
    task_names = list(tasks_data)
    name_to_idx = {name: i for i, name in enumerate(task_names)}
    paths = find_source_to_sink_paths(tasks_data)
    plans, impossible = _plan_path_checks(tasks_data, paths, deadline)
    path_comparators, max_sum_qubits, max_ancilla_qubits = _build_path_comparators(
        plans
    )
    qc, registers = _allocate_oracle_registers(
        len(task_names),
        len(path_comparators),
        max_sum_qubits,
        max_ancilla_qubits,
    )

    if impossible:
        # No assignment can satisfy the deadline -> f(x) = 0 everywhere (identity)
        return qc, registers

    if not path_comparators:
        # Every assignment satisfies the deadline -> f(x) = 1 everywhere
        qc.x(registers["target"][0])
        return qc, registers

    path_computation = _build_path_flag_computation(
        registers, path_comparators, name_to_idx
    )
    _append_oracle_compute_use_uncompute(qc, registers, path_computation)
    return qc, registers


# --- Example & Exact Verification ---
if __name__ == "__main__":
    deadline_oracle, regs = build_deadline_oracle(tasks, deadline=TIME_LIMIT_HOURS)
    state_prep = build_state_prep(tasks)

    # Combine StatePrep + Oracle into the full circuit A
    full_qc = QuantumCircuit(*deadline_oracle.qregs)
    full_qc.append(state_prep, regs["tasks"])
    full_qc.append(deadline_oracle, full_qc.qubits)

    # Exact statevector simulation (decompose high-level library gates first)
    sv = Statevector.from_instruction(full_qc.decompose(reps=3))
    probs = sv.probabilities_dict()

    # Little-endian bitstring: target | flags | anc | sum | tasks
    n_work = len(regs["flags"]) + len(regs["anc"]) + len(regs["sum"])
    p_quantum = 0.0
    leaked_workspace_probability = 0.0
    for bitstring, prob in probs.items():
        target_bit = bitstring[0]
        work_bits = bitstring[1 : 1 + n_work]
        if work_bits != "0" * n_work:
            leaked_workspace_probability += prob
        elif target_bit == "1":
            p_quantum += prob

    assert leaked_workspace_probability < 1e-10, (
        f"Workspace leakage probability: {leaked_workspace_probability}"
    )
    print(f"Total qubits used: {full_qc.num_qubits}")
    print(f"Workspace leakage probability: {leaked_workspace_probability:.3e}")
    print(f"Quantum exact P(T <= {TIME_LIMIT_HOURS}): {p_quantum:.6f}")