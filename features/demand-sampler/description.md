# Demand sampler

## What it does

The fitted demand: per-period origin mixtures and origin-district-dependent
destination mixtures, fitted to SFCTA ride-hail and district data; the
time-of-day rate (CMP peak shares, NHTS shape elsewhere) scaled to 1.73M
car trips per weekday; interpolation between periods; and sampling on its
own generator from `train/` or `eval/` day seeds.

## Why

Demand drives both policies and every comparison, and common random
numbers across setups depend on it having its own generator.
