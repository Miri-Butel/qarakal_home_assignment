from typing import Any

tasks: dict[str, dict[str, Any]] = {
    "A": {
        "description": "Isolate and prepare the system",
        "long": 2,  # duration in hours
        "short": 1,  # duration in hours
        "probability_of_long": 0.25,  # number from 0 to 1
        "next_tasks": ["B", "C"],
        "waits_for": [],
    },
    "B": {
        "description": "Replace a network component",
        "long": 3,
        "short": 1,
        "probability_of_long": 0.5,
        "next_tasks": ["D"],
        "waits_for": ["A"],
    },
    "C": {
        "description": "Validate data backups",
        "long": 5,
        "short": 3,
        "probability_of_long": 0.25,
        "next_tasks": ["E"],
        "waits_for": ["A"],
    },
    "D": {
        "description": "Perform network integrity tests",
        "long": 2,
        "short": 1,
        "probability_of_long": 0.5,
        "waits_for": ["B"],
        "next_tasks": ["E"],
    },
    "E": {
        "description": "Restore the service",
        "long": 2,
        "short": 1,
        "probability_of_long": 0.25,
        "waits_for": ["C", "D"],
        "next_tasks": [],
    },
}

TIME_LIMIT_HOURS = 7
