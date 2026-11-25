# Qiskit starter project

A minimal Python project using Qiskit to construct a Bell-state circuit and calculate its statevector probabilities.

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

With the virtual environment activated:

```sh
python main.py
```

The example prepares the Bell state $(|00\rangle + |11\rangle)/\sqrt{2}$ and prints its measurement probabilities. The simulation uses Qiskit's `Statevector`, so a separate Aer simulator package is not required.
