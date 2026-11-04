# Full-day CPU run

## What it does

One simulated weekday (3 a.m. to 3 a.m.) on this session's CPU, with
scripted policies, recorded as a run with its full record: setup H first
(humans only), then S0. It measures wall-clock time, memory and cost, and
checks H's AM and PM peak speeds on the CMP segments against the 2015
(and 2025) CMP measurements.

## Why

The measured speed and cost replace the estimates in
compute-infrastructure before any training plan is committed to, and the
speed check shows whether the baseline congestion is realistic.
