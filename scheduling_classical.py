"""Classical probability calculation for a five-task scheduling problem.
Task durations are assumed independent. Tasks with no dependency relationship
can run in parallel, with no limit on the number of available workers.
"""

from itertools import product
from typing import Any
import numpy as np
from tasks_data import tasks, TIME_LIMIT_HOURS




def exact_probability_within_deadline(
    task_data: dict[str, dict[str, Any]], time_limit_hours: float
) -> float:
    """Sum probabilities of duration choices with a time limit. 
    Assume task is ordered in topological order, with no cycles.
    Assume all tasks have valid data."""
    task_names = list(task_data.keys())
    task_values = list(task_data.values())
    total_probability = 0.0

    # Each tuple selects either the long (True) or short (False) duration per task.
    for choices in product((False, True), repeat=len(task_values)):
        durations: dict[str, float] = {}
        option_probability = 1.0

        for name, task, is_long in zip(task_names, task_values, choices):
            probability_long = task["probability_of_long"]
            if is_long:
                durations[name] = task["long"]
                option_probability *= probability_long
            else:
                durations[name] = task["short"]
                option_probability *= 1 - probability_long

        # Earliest-finish scheduling: each task starts when all prerequisites
        # finish. Independent branches therefore contribute via max(), not sum().
        finish_times: dict[str, float] = {}
        for name in task_names:
            prerequisites = task_data[name]["waits_for"]
            start_time = max(
                (finish_times[prerequisite] for prerequisite in prerequisites),
                default=0,
            )
            finish_times[name] = start_time + durations[name]

        makespan = max(finish_times.values(), default=0)
        if makespan <= time_limit_hours:
            total_probability += option_probability

    return total_probability

def monte_carlo_prob_within_deadline(
    task_data: dict[str, dict[str, Any]],
    deadline: float = 7.0,
    n_samples: int = 100_000,
    seed: int = 42,
) -> tuple[float, float]:
    """
    Estimate P(makespan <= deadline) via Monte Carlo.

    Args:
        task_data: dictionary of task specifications, in topological order.
        deadline: target maximum total time
        n_samples: number of Monte Carlo trials
        seed: RNG seed for reproducibility

    Returns:
        (estimated_probability, standard_error)
    """
    rng = np.random.default_rng(seed)
    finish_times: dict[str, np.ndarray] = {}

    for task, task_specs in task_data.items():
        # Sample N binary durations for this task
        is_long = rng.random(n_samples) < task_specs["probability_of_long"]
        durations = np.where(is_long, task_specs["long"], task_specs["short"])

        if not task_specs["waits_for"]:
            finish_times[task] = durations
        else:
            # Element-wise max across all predecessor finish times
            earliest_start = np.maximum.reduce([finish_times[p] for p in task_specs["waits_for"]])
            finish_times[task] = earliest_start + durations

    # Makespan for each of the N trials
    makespans = np.maximum.reduce(list(finish_times.values()))

    hits = makespans <= deadline
    p_hat = float(np.mean(hits))
    std_err = float(np.sqrt(p_hat * (1.0 - p_hat) / n_samples))
    return p_hat, std_err


def main() -> None:
    probability = exact_probability_within_deadline(tasks, TIME_LIMIT_HOURS)
    print(
        f"Probability total task time is at most {TIME_LIMIT_HOURS} hours: "
        f"{probability:.6f} ({probability:.2%})"
    )

    mc_probability, mc_std_err = monte_carlo_prob_within_deadline(
        tasks, deadline=TIME_LIMIT_HOURS, n_samples=100_000, seed=42
    )
    print(
        f"Monte Carlo estimate of probability total task time is at most "
        f"{TIME_LIMIT_HOURS} hours: {mc_probability:.6f} ({mc_probability:.2%}) "
        f"± {mc_std_err:.6f} (standard error)"
    )


if __name__ == "__main__":
    main()
