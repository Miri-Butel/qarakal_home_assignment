"""Estimate the scheduling deadline probability with iterative amplitude estimation."""

from __future__ import annotations

import argparse
from typing import Any

from qiskit import QuantumCircuit, QuantumRegister
from qiskit.primitives import StatevectorSampler
from qiskit_algorithms import EstimationProblem, IterativeAmplitudeEstimation

from scheduling_quantum import build_deadline_oracle, build_state_prep
from tasks_data import TIME_LIMIT_HOURS, tasks

TaskData = dict[str, dict[str, Any]]
RegisterMap = dict[str, QuantumRegister]


def build_scheduling_estimation_problem(
    tasks_data: TaskData,
    deadline: int,
) -> tuple[EstimationProblem, QuantumCircuit, RegisterMap]:
    """Build A from the existing preparation and deadline-oracle circuits.

    The target qubit is the only objective qubit. The oracle flips it exactly
    when the schedule meets the deadline, so its |1> state is the good state.
    """
    deadline_oracle, registers = build_deadline_oracle(tasks_data, deadline)
    state_preparation = QuantumCircuit(*deadline_oracle.qregs, name="SchedulingA")
    state_preparation.append(build_state_prep(tasks_data), registers["tasks"])
    state_preparation.append(deadline_oracle, state_preparation.qubits)

    target_index = state_preparation.find_bit(registers["target"][0]).index
    problem = EstimationProblem(
        state_preparation=state_preparation,
        objective_qubits=[target_index],
    )
    return problem, state_preparation, registers


def run_iqae(
    tasks_data: TaskData = tasks,
    deadline: int = TIME_LIMIT_HOURS,
    epsilon: float = 0.01,
    alpha: float = 0.05,
    shots: int = 2048,
    seed: int = 42,
):
    """Run IQAE using noiseless statevector evolution and finite shots."""
    problem, _, _ = build_scheduling_estimation_problem(tasks_data, deadline)
    sampler = StatevectorSampler(default_shots=shots, seed=seed)
    estimator = IterativeAmplitudeEstimation(
        epsilon_target=epsilon,
        alpha=alpha,
        confint_method="chernoff",
        sampler=sampler,
    )
    return estimator.estimate(problem)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Estimate P(makespan <= deadline) using Qiskit IQAE."
    )
    parser.add_argument("--deadline", type=int, default=TIME_LIMIT_HOURS)
    parser.add_argument("--epsilon", type=float, default=0.01)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--shots", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    result = run_iqae(
        tasks,
        deadline=args.deadline,
        epsilon=args.epsilon,
        alpha=args.alpha,
        shots=args.shots,
        seed=args.seed,
    )
    lower, upper = (float(bound) for bound in result.confidence_interval)
    estimated_half_width = float(result.epsilon_estimated)
    sample_rounds = len(result.powers) - 1
    initial_a_calls = args.shots * sample_rounds
    grover_q_calls = result.num_oracle_queries
    a_and_a_dagger_calls = initial_a_calls + 2 * grover_q_calls

    print(f"IQAE estimate: {float(result.estimation):.8f}")
    print(
        f"Confidence interval ({1 - args.alpha:.1%}): [{lower:.8f}, {upper:.8f}]"
    )
    print(f"Estimated interval half-width: {estimated_half_width:.8f}")
    print(f"Target precision: {args.epsilon:.8f}")
    print(f"Grover powers sampled: {result.powers[1:]}")
    print(f"Sampler shots per circuit: {args.shots}")
    print(f"Grover Q applications: {grover_q_calls}")
    print(f"Initial A applications: {initial_a_calls}")
    print(f"A and A† applications in Q: {2 * grover_q_calls}")
    print(f"Total A/A† applications: {a_and_a_dagger_calls}")


if __name__ == "__main__":
    main()
