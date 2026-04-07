# Power Budget Method

## Core Model

1. Split each orbit into sunlight and eclipse phases.
2. Define subsystem power modes inside each phase.
3. Sum subsystem loads at every simulation time step.
4. Apply solar generation during sunlight only.
5. Update battery energy using charge and discharge efficiencies.
6. Track state of charge, minimum reserve, and low-margin events.

## Battery Update Logic

- If generation exceeds load, battery gains the surplus scaled by charge efficiency.
- If load exceeds generation, battery supplies the deficit scaled by discharge efficiency.
- Battery energy is clipped between zero and full capacity.

## Review Outputs

- scenario-by-scenario minimum and final state of charge
- full timeline export for traceable analysis
- low-margin events near the minimum reserve threshold
- HTML dashboard for rapid reviewer scanning

