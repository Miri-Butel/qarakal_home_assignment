"""Run exact, Monte Carlo, statevector, and IQAE scheduling estimates side by side."""

from __future__ import annotations

import argparse
import math
from typing import Any

import numpy as np
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.primitives import StatevectorSampler
from qiskit.quantum_info import Statevector
from qiskit_algorithms import EstimationProblem, IterativeAmplitudeEstimation

from scheduling_classical import (
    exact_probability_within_deadline,
    monte_carlo_prob_within_deadline,
)
from scheduling_iqae import build_scheduling_estimation_problem, run_iqae
from tasks_data import TIME_LIMIT_HOURS, tasks

TaskData = dict[str, dict[str, Any]]
RegisterMap = dict[str, QuantumRegister]


def _workspace_indices(circuit: QuantumCircuit, registers: RegisterMap) -> list[int]:
    """Return indices for sum, ancilla, and path-flag helper qubits."""
    return [
        circuit.find_bit(qubit).index
        for name in ("sum", "anc", "flags")
        for qubit in registers[name]
    ]


def _workspace_leakage(state: Statevector, work_indices: list[int]) -> float:
    """Sum probability mass on basis states with any helper qubit set."""
    return float(
        sum(
            abs(amplitude) ** 2
            for basis_index, amplitude in enumerate(state.data)
            if any((basis_index >> qubit_index) & 1 for qubit_index in work_indices)
        )
    )


def exact_statevector_probability(
    state_preparation: QuantumCircuit,
    registers: RegisterMap,
) -> tuple[float, float]:
    """Return exact statevector success probability and workspace leakage."""
    state = Statevector.from_instruction(state_preparation.decompose(reps=3))
    target_index = state_preparation.find_bit(registers["target"][0]).index
    success_probability = float(state.probabilities(qargs=[target_index])[1])
    leakage = _workspace_leakage(state, _workspace_indices(state_preparation, registers))
    return success_probability, leakage


def exact_iqae_workspace_leakage(
    problem: EstimationProblem,
    registers: RegisterMap,
    powers: list[int],
    epsilon: float = 0.01,
    alpha: float = 0.05,
) -> dict[int, float]:
    """Evaluate helper leakage after each IQAE query circuit Q^k A."""
    estimator = IterativeAmplitudeEstimation(
        epsilon_target=epsilon,
        alpha=alpha,
        confint_method="chernoff",
        sampler=StatevectorSampler(default_shots=1, seed=0),
    )
    work_indices = _workspace_indices(problem.state_preparation, registers)
    leakage_by_power: dict[int, float] = {}
    for power in sorted(set(powers)):
        circuit = estimator.construct_circuit(problem, k=power, measurement=False)
        if circuit.num_qubits != problem.state_preparation.num_qubits:
            raise ValueError("IQAE query circuit changed the state-preparation qubit count")
        state = Statevector.from_instruction(circuit.decompose(reps=5))
        leakage_by_power[power] = _workspace_leakage(state, work_indices)
    return leakage_by_power


def paper_sufficient_shots_per_round(epsilon: float, alpha: float) -> int:
    """Return the paper's conservative sufficient cumulative shots per round.

    This is not a minimum for Qiskit IQAE: smaller batches are permitted and the
    algorithm can repeat a Grover power, accumulating observations at that power.
    """
    rounds = math.ceil(math.log2(math.pi / (8 * epsilon)))
    bound = (
        32
        / (1 - 2 * math.sin(math.pi / 14)) ** 2
        * math.log(2 * rounds / alpha)
    )
    return math.ceil(bound)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare classical and quantum scheduling probability estimates."
    )
    parser.add_argument("--deadline", type=int, default=TIME_LIMIT_HOURS)
    parser.add_argument("--epsilon", type=float, default=0.01)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--shots", type=int, default=1000)
    parser.add_argument("--mc-samples", type=int, default=100_000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.shots < 1 or args.mc_samples < 1:
        parser.error("--shots and --mc-samples must both be positive")

    problem, state_preparation, registers = build_scheduling_estimation_problem(
        tasks, args.deadline
    )
    exact_classical = exact_probability_within_deadline(tasks, args.deadline)

    print(f"Deadline: {args.deadline} hours")
    print("\nExact reference")
    print(f"  Classical exhaustive probability: {exact_classical:.8f}")
    print(f"  Enumerated duration assignments:  {2 ** len(tasks)}")

    exact_quantum, base_leakage = exact_statevector_probability(
        state_preparation, registers
    )
    if not np.isclose(exact_quantum, exact_classical, atol=1e-10):
        raise AssertionError(
            "Exact statevector and classical calculations disagree: "
            f"{exact_quantum:.12f} vs. {exact_classical:.12f}"
        )

    print(f"  Statevector probability:           {exact_quantum:.8f}")
    print(f"  Statevector qubits:                {state_preparation.num_qubits}")
    print(f"  Statevector basis amplitudes:      {2 ** state_preparation.num_qubits}")
    print(f"  Base A workspace leakage:          {base_leakage:.3e}")

    mc_estimate, mc_standard_error = monte_carlo_prob_within_deadline(
        tasks,
        deadline=args.deadline,
        n_samples=args.mc_samples,
        seed=args.seed,
    )    
    mc_absolute_error = abs(mc_estimate - exact_classical)

    print("\nClassical Monte Carlo")
    print(f"  Estimate:                          {mc_estimate:.8f}")
    print(f"  Absolute error:                    {mc_absolute_error:.8f}")
    print(f"  Standard error:                    {mc_standard_error:.8f}")
    print(f"  Predicate evaluations:             {args.mc_samples}")

    iqae = run_iqae(
        tasks,
        deadline=args.deadline,
        epsilon=args.epsilon,
        alpha=args.alpha,
        shots=args.shots,
        seed=args.seed,
    )
    iqae_leakage = exact_iqae_workspace_leakage(
        problem,
        registers,
        iqae.powers,
        epsilon=args.epsilon,
        alpha=args.alpha,
    )
    max_iqae_leakage = max(iqae_leakage.values(), default=0.0)

    sample_rounds = len(iqae.powers) - 1
    initial_a_calls = args.shots * sample_rounds
    grover_q_calls = iqae.num_oracle_queries
    a_and_a_dagger_calls = initial_a_calls + 2 * grover_q_calls
    deadline_oracle_calls = a_and_a_dagger_calls
    iqae_absolute_error = abs(iqae.estimation - exact_classical)

    print("\nIterative quantum amplitude estimation")
    print(f"  Estimate:                          {iqae.estimation:.8f}")
    print(f"  Absolute error:                    {iqae_absolute_error:.8f}")
    print(
        f"  Confidence interval ({1 - args.alpha:.1%}):       "
        f"[{iqae.confidence_interval[0]:.8f}, {iqae.confidence_interval[1]:.8f}]"
    )
    print(f"  Estimated half-width / target:     {iqae.epsilon_estimated:.8f} / {args.epsilon:.8f}")
    print(f"  Shots per IQAE circuit:            {args.shots}")
    print(f"  Sampled Grover powers:             {iqae.powers[1:]}")
    print(f"  Grover Q applications:             {grover_q_calls}")
    print(f"  Initial A applications:            {initial_a_calls}")
    print(f"  A and A† applications inside Q:     {2 * grover_q_calls}")
    print(f"  Total A/A† applications:           {a_and_a_dagger_calls}")
    print(f"  Deadline-oracle circuit calls:      {deadline_oracle_calls}")
    print(f"  Maximum IQAE-query workspace leak: {max_iqae_leakage:.3e}")
    print(f"  Exact value in confidence interval: {iqae.confidence_interval[0] <= exact_classical <= iqae.confidence_interval[1]}")

    sufficient_batch = paper_sufficient_shots_per_round(args.epsilon, args.alpha)
    print("\nShot-count context")
    print(f"  Paper's conservative cumulative per-round bound: {sufficient_batch}")
    print("  This is a sufficient batch-size bound, not a minimum; smaller batches may require repeated rounds at the same Grover power.")


if __name__ == "__main__":
    main()
