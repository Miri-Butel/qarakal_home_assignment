"""Deterministic checks for the IQAE circuit composition."""

import unittest

from compare_scheduling import exact_iqae_workspace_leakage, exact_statevector_probability
from scheduling_classical import exact_probability_within_deadline
from scheduling_iqae import build_scheduling_estimation_problem, run_iqae
from tasks_data import TIME_LIMIT_HOURS, tasks


class SchedulingIQAECircuitTests(unittest.TestCase):
    def test_workspace_is_clean_after_iqae_grover_powers(self) -> None:
        problem, _, registers = build_scheduling_estimation_problem(
            tasks, TIME_LIMIT_HOURS
        )
        leakage_by_power = exact_iqae_workspace_leakage(
            problem, registers, powers=[0, 1, 2]
        )

        self.assertEqual(set(leakage_by_power), {0, 1, 2})
        self.assertTrue(all(leakage < 1e-10 for leakage in leakage_by_power.values()))

    def test_composed_circuit_matches_classical_probability(self) -> None:
        _, state_preparation, registers = build_scheduling_estimation_problem(
            tasks, TIME_LIMIT_HOURS
        )
        quantum_probability, leakage = exact_statevector_probability(
            state_preparation, registers
        )
        classical_probability = exact_probability_within_deadline(
            tasks, TIME_LIMIT_HOURS
        )

        self.assertAlmostEqual(quantum_probability, classical_probability, places=10)
        self.assertLess(leakage, 1e-10)
        self.assertAlmostEqual(quantum_probability, 25 / 64, places=10)

    def test_impossible_deadline_has_zero_success_probability(self) -> None:
        problem, state_preparation, registers = build_scheduling_estimation_problem(
            tasks, deadline=-1
        )
        quantum_probability, leakage = exact_statevector_probability(
            state_preparation, registers
        )

        self.assertEqual(quantum_probability, 0.0)
        self.assertEqual(leakage, 0.0)

        result = run_iqae(
            tasks, deadline=-1, epsilon=0.01, alpha=0.05, shots=128, seed=3
        )
        lower, upper = result.confidence_interval
        self.assertLessEqual(lower, 0.0)
        self.assertGreaterEqual(upper, 0.0)
        self.assertLessEqual(result.epsilon_estimated, 0.01)
        iqae_leakage = exact_iqae_workspace_leakage(
            problem, registers, powers=result.powers
        )
        self.assertTrue(all(leakage < 1e-10 for leakage in iqae_leakage.values()))

    def test_unrestrictive_deadline_has_unit_success_probability(self) -> None:
        problem, state_preparation, registers = build_scheduling_estimation_problem(
            tasks, deadline=10_000
        )
        quantum_probability, leakage = exact_statevector_probability(
            state_preparation, registers
        )

        self.assertAlmostEqual(quantum_probability, 1.0, places=12)
        self.assertEqual(leakage, 0.0)

        result = run_iqae(
            tasks, deadline=10_000, epsilon=0.01, alpha=0.05, shots=128, seed=3
        )
        lower, upper = result.confidence_interval
        self.assertLessEqual(lower, 1.0)
        self.assertGreaterEqual(upper, 1.0)
        self.assertLessEqual(result.epsilon_estimated, 0.01)
        iqae_leakage = exact_iqae_workspace_leakage(
            problem, registers, powers=result.powers
        )
        self.assertTrue(all(leakage < 1e-10 for leakage in iqae_leakage.values()))


if __name__ == "__main__":
    unittest.main()
