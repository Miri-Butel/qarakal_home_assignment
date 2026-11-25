from typing import Any

tasks: dict[str, dict[str, Any]] = {
    "A": {
        "description": "Isolate and prepare the system",
        "long": 1,  # duration in hours
        "short": 1,  # duration in hours
        "probability_of_long": 0.25,  # number from 0 to 1
        "next_tasks": ["B", "C"],
        "waits_for": [],
    },
    "B": {
        "description": "Replace a network component",
        "long": 1,
        "short": 3,
        "probability_of_long": 0.5,
        "next_tasks": ["D"],
        "waits_for": ["A"],
    },
    "C": {
        "description": "Validate data backups",
        "long": 3,
        "short": 5,
        "probability_of_long": 0.25,
        "next_tasks": ["E"],
        "waits_for": ["A"],
    },
    "D": {
        "description": "Perform network integrity tests",
        "long": 1,
        "short": 2,
        "probability_of_long": 0.5,
        "waits_for": ["B"],
        "next_tasks": ["E"],
    },
    "E": {
        "description": "Restore the service",
        "long": 1,
        "short": 2,
        "probability_of_long": 0.25,
        "waits_for": ["C", "D"],
        "next_tasks": [],
    },
}

TIME_LIMIT_HOURS = 7
