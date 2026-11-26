# Qiskit scheduling probability estimation

This project includes a Bell-state starter example and a scheduling example that
uses Qiskit circuits to estimate the probability that all tasks finish before a
deadline. The scheduling IQAE runner reuses the state-preparation and reversible
deadline-oracle circuits in `scheduling_quantum.py`.

## Setup (macOS)

Create the project virtual environment:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

In VS Code, the workspace is configured to use `.venv`. If needed, select `.venv/bin/python` with **Python: Select Interpreter**.

## Run

With the virtual environment activated, the Bell-state example prepares
$(|00\rangle + |11\rangle)/\sqrt{2}$ and prints its measurement probabilities:

```sh
python main.py
```

Run iterative quantum amplitude estimation (IQAE) for the scheduling success
probability:

```sh
python scheduling_iqae.py
```

This runs IQAE only, targeting additive precision $0.01$ at 95% confidence by
default. `StatevectorSampler` evolves ideal circuits but still samples a finite
number of outcomes per circuit. `--shots` controls the batch size, not a
minimum required by IQAE: with fewer shots, the algorithm may repeat a Grover
power more times to accumulate enough data. For these defaults, the paper's
conservative sufficient cumulative batch bound is about 570 shots per round;
this is not a minimum.

Options can be changed, for example:

```sh
python scheduling_iqae.py --deadline 7 --epsilon 0.01 --alpha 0.05 --shots 500 --seed 42
```

Run all scheduling estimators and compare their results with the exact
probability, including errors and query/evaluation counts:

```sh
python compare_scheduling.py --deadline 7 --epsilon 0.01 --alpha 0.05 --shots 1000 --mc-samples 100000 --seed 42
```

This comparison includes classical exhaustive enumeration, classical Monte
Carlo, exact statevector simulation, and IQAE. The IQAE report distinguishes
Grover $Q$ applications, initial $A$ applications, and total $A/A^\dagger$
applications. The classical Monte Carlo count is the number of sampled
schedule/predicate evaluations.

The project uses `qiskit-algorithms` 0.4.0 for IQAE and Qiskit's built-in
`StatevectorSampler`; Aer is not required.

Run the deterministic circuit and boundary-case tests with:

```sh
python -m unittest discover -s tests -v
```
