# Experiment tracking

How runs are configured, recorded, cached, and compared. This is the tooling
behind AGENTS.md, "A result is only as good as its record" and "Never pay
twice for the same result". Status: **proposed by the agent (2026-11-03),
awaiting the author's confirmation.** Adapted from an earlier project's
researched decisions, without its Modal-specific parts.

## Proposal

1. **Configs are frozen dataclasses**, one per stage: network build,
   simulation scenario, training phase, evaluation. Named presets live in
   one module, and a variant is made with `dataclasses.replace(...)`.
   [tyro](https://pypi.org/project/tyro/) (1.0.16) can expose them as a
   command line later. Hydra was rejected in the earlier research because
   its global initialisation conflicts with re-running notebook cells and
   its interpolation complicates hashing.
2. **Every result has a cache key:** a SHA-256 of canonical JSON (sorted
   keys, no whitespace, NaN rejected). It covers:
   - the stage's config;
   - the code-tree hash (`git rev-parse HEAD:src/<package>`, so editing
     documents does not invalidate results);
   - the hash of `uv.lock`;
   - the data manifest: the pinned OSM extract checksum and the dated SFMTA
     dataset snapshots;
   - the seeds;
   - the key of the stage it depends on (network, then snapshots, then
     training, then evaluation).

   Python's `hash()` is never used, because it is salted per process.
3. **Write-once result folders:** `results/<key>/` holds checkpoints,
   metrics (Parquet), figures, and `record.json`, which is written last as
   the completion marker. `record.json` holds the resolved config and key,
   the git commit, seeds, data versions, the installed packages, hardware,
   start and end times, estimated and actual cost, status, and the
   traceback on failure.
4. **One entry point, `run(config)`.** If the record exists, return it
   immediately. If it does not, print the estimated cost and the remaining
   budget, and launch a paid run only after explicit confirmation. A dirty
   working tree cannot launch a paid run.
5. **No tracking service is required.** The project's own records, read
   with pandas and plotted with matplotlib, are the source of truth.
6. **Hard stop on Colab.** A paid Colab run has a wall-clock limit in code.
   On success, failure, or timeout, it writes its record, then releases the
   runtime with `google.colab.runtime.unassign()`. That call is reported to
   mark the runtime for deletion and disconnect the notebook
   ([colabtools issue 2568](https://github.com/googlecolab/colabtools/issues/2568)).
   It is a community-reported function, so it is to be verified on a free
   CPU runtime before any paid run relies on it.
7. **Cost record.** Each paid run records wall time × the compute-unit rate
   shown in Colab's Resources panel at launch. The rates are not published
   (see [../compute-infrastructure/index.md](../compute-infrastructure/index.md)).
8. **Failure alerts (optional).** [ntfy.sh](https://ntfy.sh/) sends a push
   notification with one HTTP POST and needs no account. The job posts to a
   random secret topic when it fails or times out.

## Open questions (nobody has decided)

- **Where results are stored** so that this cloud session, Colab, and the
  author's laptop can all read them. Candidates: a private Hugging Face
  dataset repository (free, pinned by revision, reachable from this
  session; it needs a token as a secret), or Google Drive (native in Colab,
  but not reachable from this session). Large artefacts are never committed
  to git.
- Whether ntfy alerts are wanted.
