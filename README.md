# Quantum scheduling home assignment

This project models a task-dependency scheduling problem and estimates the
probability that all tasks finish by a deadline using classical and quantum
methods. The quantum implementation uses Qiskit circuits and iterative quantum
amplitude estimation (IQAE), with additional fault-tolerant resource and error
correction estimates.

## Setup

From the project directory, create and activate the virtual environment and
install the listed dependencies:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Files and how to run

Run commands below with the virtual environment activated.

| File | Activation / contents |
| --- | --- |
| [tasks_data.py](tasks_data.py) | Shared task graph, duration probabilities, and default deadline; imported by the scripts. |
| [scheduling_classical.py](scheduling_classical.py) | Run `python scheduling_classical.py` for exhaustive and Monte Carlo deadline-probability estimates. |
| [scheduling_quantum.py](scheduling_quantum.py) | Run `python scheduling_quantum.py` for the quantum state-preparation circuit and reversible deadline oracle, with an exact verification example. |
| [scheduling_iqae.py](scheduling_iqae.py) | Run `python scheduling_iqae.py` to estimate the deadline probability with IQAE; accepts deadline, precision, confidence, shots, and seed options. |
| [compare_scheduling.py](compare_scheduling.py) | Run `python compare_scheduling.py` to compare classical exact/Monte Carlo and quantum statevector/IQAE results. |
| [fault_tolerant_circuit.py](fault_tolerant_circuit.py) | Run `python fault_tolerant_circuit.py` to compile the oracle and print logical gate and circuit-depth resource estimates. |
| [find_code_min_distance.py](find_code_min_distance.py) | Run `python find_code_min_distance.py` to estimate a QEC code distance and physical-qubit count using its configured error model and circuit estimates. |
| [inspect_scheduling_oracle.ipynb](inspect_scheduling_oracle.ipynb) | Open in VS Code/Jupyter and run the cells to inspect and visualize the scheduling oracle and its statevector behavior. |

## Tests

The `tests/` folder contains deterministic tests for probability agreement, clean oracle workspace, and deadline boundary cases. Run with `python -m unittest discover -s tests -v`.

## Outputs

The `outputs/` folder contains output files from scripts that report results, using the default arguments. Each output file has the same name as its script. The scripts defaultly print results to the terminal.
