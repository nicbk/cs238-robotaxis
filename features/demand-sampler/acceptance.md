# Demand sampler: acceptance criteria

Checked by running the feature the way it will be used (AGENTS.md,
"Verify against intent, by running it").

- A sampled day has 1.73M trips within sampling noise.
- The district-to-district matrix of a sampled day matches the SF model's
  within a tolerance stated in advance; the same-district share is near
  25.8%, not the 9.2% of independent draws.
- The hourly profile matches the decided shares (12.1% at 7–9 a.m., 13.4%
  at 4:30–6:30 p.m.), with no jump at period boundaries.
- The same day seed gives identical requests regardless of what the
  policies do (test with two different policies).
- A `train/` seed and an `eval/` seed can never be equal (asserted).
