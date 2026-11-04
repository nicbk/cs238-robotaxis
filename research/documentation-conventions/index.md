# Documentation conventions

How research, feature, and experiment documents are written. Status:
**accepted by the author (2026-11-04: "conventions make sense so far").**
Adapted from conventions researched for an earlier project, restated here so
that this project does not depend on that folder.

## Conventions

1. **Research decision documents** keep the format already used in this
   tree, because it follows AGENTS.md, "Record a decision where the next
   agent will look":
   - a title and a one-line status (who decided, when, what is still open);
   - **Stated by the author (date)** or **Decided by the author (date)**:
     numbered entries, each with its date;
   - **Agent's interpretations (proposals, awaiting the author's
     confirmation)**;
   - **Open questions (nobody has decided)**, including thresholds and
     other values the code will choose;
   - sources as inline links next to the claim they support. A claim taken
     from a search summary, rather than the original document, says so.
2. **Revisions stay visible.** A superseded entry is struck through
   (`~~...~~`) and says which entry replaces it and why. It is never
   silently rewritten.
3. **Measured where cheap.** A claim about a library, dataset, or
   simulator is measured when that costs nothing. The script and inputs are
   kept under an `evidence/` folder next to the document, as in
   [../simulation/evidence/](../simulation/evidence/README.md). If it cannot
   be measured yet, the document says so, and names when it will be.
4. **Experiment reports**, one per experiment (one falsifiable question). A
   rerun adds an entry to the same report. Sections:
   1. *Header*: title, dates, status (`planned`, `running`, `concluded`),
      links to run records.
   2. *Question and hypothesis*: written before any run, including what
      result would count against it.
   3. *Setup*: code version, scenario and demand, baseline, the one thing
      changed, metrics, seeds, training and evaluation days, how a
      difference is judged, estimated cost.
   4. *Log*: dated entries.
   5. *Results*: tables with spread across seeds, captioned figures, and an
      animation or map where behaviour matters.
   6. *Conclusion*: supported or not, what it does and does not show,
      actual cost, next question. Negative results are kept.

   Reports supply the final report's figures, tables, and facts. They are
   not its prose (AGENTS.md, "Graded writing is the author's own").
5. **How-to documentation** (README, how to run, how to reproduce) is
   written as task-oriented steps, following the Diátaxis split between
   tutorials, how-to guides, reference, and explanation
   ([diataxis.fr](https://diataxis.fr/)).
6. **Formatting:** relative links, prose wrapped at about 80 columns.
7. **One sources register** (author, 2026-11-04: "make sure we note down
   all sources since i will eventually have to report this all"):
   [../sources.md](../sources.md) lists every external source with what it
   is used for, how it was read, its licence where known, the citing
   document, and the date first recorded. A change that cites a new
   source adds it to the register in the same commit. Sources checked and
   found unusable are listed too.

## Sources

- Nygard's architecture decision records
  ([Cognitect](https://www.cognitect.com/blog/2011/11/15/documenting-architecture-decisions))
  and MADR ([adr.github.io/madr](https://adr.github.io/madr/)) are the
  lineage of item 1. The project's own format replaces their "Context" and
  "Consequences" with the author/agent/open split that AGENTS.md requires.
- [Diátaxis](https://diataxis.fr/) for item 5.
