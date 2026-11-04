# Full-day CPU run: acceptance criteria

Checked by running the feature the way it will be used (AGENTS.md,
"Verify against intent, by running it").

- The day completes; unfinished trips are counted, not dropped.
- Wall-clock, peak memory and cost per simulated day are measured and
  written into compute-infrastructure.
- Simulated peak speeds are compared with CMP per segment and on network
  average, and the comparison is reported to the author.
- The run's record is complete (config, code version, seeds, data
  versions, packages, hardware) and stored in the results repository.
