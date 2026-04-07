# Satellite Power Budget Simulator

`Satellite Power Budget Simulator` is a portfolio-focused systems engineering repository that simulates orbit-by-orbit power generation, load consumption, and battery state of charge for a small satellite mission.

The case study models a **3U disaster-imaging cubesat**. The repo shows how a systems engineer can turn subsystem loads, sunlight/eclipse conditions, and mission modes into reproducible power-budget evidence.

## What This Repo Demonstrates

- orbit-phase power budget simulation
- battery state-of-charge tracking
- scenario-based mission comparison
- low-margin event detection
- static HTML and CSV review artifacts
- testable, CI-friendly engineering automation

## Repository Map

```text
.
|-- data/                       # Platform, subsystem, and scenario source data
|-- docs/                       # Mission context and power-budget method
|-- reports/                    # Generated simulation artifacts
|-- src/power_budget_simulator/ # Loaders, simulator, exporters, CLI
|-- tests/                      # Regression coverage
|-- .github/workflows/          # CI pipeline
|-- Makefile                    # Common commands
`-- README.md
```

## Quick Start

```bash
make test
make simulate
```

Or run the CLI directly:

```bash
PYTHONPATH=src python3 -m power_budget_simulator.cli simulate --data-dir data --export-dir reports
```

## Generated Outputs

The simulation export writes:

- `reports/power-budget-summary.md`
- `reports/scenario-summary.csv`
- `reports/timeline.csv`
- `reports/low-margin-events.csv`
- `reports/power-budget-dashboard.html`

## Data Model

The source of truth is split into:

- `data/platform.json`
- `data/subsystems.json`
- `data/scenarios.json`

The validator checks:

- valid battery and efficiency parameters
- unique subsystem and scenario IDs
- valid subsystem mode references in every timeline segment
- sunlight and eclipse durations summing to the orbit period
- segment durations matching their parent phase
- non-negative solar input and positive time steps

## Documentation Index

- [docs/README.md](docs/README.md)
- [docs/system_context.md](docs/system_context.md)
- [docs/power_method.md](docs/power_method.md)

## Why This Works In A Portfolio

Reviewers can inspect the engineering assumptions, the simulation logic, the exported scenario comparison, and the dashboard in one repo. It demonstrates practical analysis rather than static tables alone.

