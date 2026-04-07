"""Load power-budget source data from JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


Dataset = Dict[str, Any]


DATA_FILES = {
    "platform": "platform.json",
    "subsystems": "subsystems.json",
    "scenarios": "scenarios.json",
}


def load_dataset(data_dir: Path | str) -> Dataset:
    """Load all JSON source files for the power budget simulator."""
    base_path = Path(data_dir)
    dataset: Dataset = {}
    for key, filename in DATA_FILES.items():
        dataset[key] = json.loads((base_path / filename).read_text(encoding="utf-8"))
    return dataset

