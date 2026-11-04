# Queue simulator

## What it does

The batched road-segment queue model in PyTorch: one queue per exit
movement on each segment, travel at the speed limit, outflow capped at
1,800 vehicles per hour per lane during effective green, storage capacity,
1 s steps, and the decided fixed signal plans (60 s cycle, two phases,
lane-weighted splits within 22–36 s, 4 s lost time, seeded random
offsets, +10 s priority at portal junctions). Vehicles that reach a
junction are gathered into one batch and handed to a policy interface.

## Why

This is the engine every experiment runs on, so its behaviour is pinned
down by checks with known answers before any policy is trained on it.
