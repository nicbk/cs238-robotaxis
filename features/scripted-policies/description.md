# Scripted policies

## What it does

The scripted robotaxi policy (nearest free robotaxi or depot, A* with
travel-time weights, return to the nearest depot after a drop-off) and the
scripted human policy (fastest route; accept a robotaxi if its ETA is
within 10 minutes, cancel if it rises above), both acting through the
simulator's batched policy interface.

## Why

They make the first full-day run possible, and they are the S setups
and the starting point of training phase 1.
