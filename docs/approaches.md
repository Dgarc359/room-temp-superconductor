# Crowdsourcing with agents: the options

Draft for discussion, 2026-11-29. This decides what the repository asks
contributors (and the agents they run) to do. Section 8 lists the decisions
that are still open.

## 1. Where we start

Today the repository is a ledger: 14 claim files, a checker that derives each
claim's status from its cited sources, CI that refuses a file whose status
disagrees with those sources, and `--wanted`, which prints the open tasks. A
program can check every contribution, or a reader can check it against one
cited paper.

That property is the thing to protect. Whatever we add, a stranger's agent must
not be able to put an unverifiable number into the record. Most of this
document comes down to one question about each option: how do we verify what
an agent hands us?

## 2. What a crowd of agents can and cannot do

Agents can read papers and pull data out of them, run calculations on a
contributor's hardware, write and check structured data, draft protocols and
letters, and review each other's work.

Agents cannot make a sample, measure one, or confirm a superconductor. A
material counts as a superconductor once several labs have measured zero
resistance and flux expulsion on their own samples. Agents can only help that
happen sooner.

That leaves three bottlenecks a crowd could work on:

- **Data.** The record of what was measured is scattered and partly wrong.
  SuperCon, the largest Tc database, has known transcription errors. Contested
  claims sit next to settled ones, and null results often go unpublished.
- **Theory and compute.** For conventional (phonon-mediated)
  superconductors, a first-principles Tc calculation is good enough to
  screen candidates, but each electron-phonon calculation is expensive. For
  unconventional ones (cuprates, nickelates) no theory predicts Tc, so
  computing helps much less.
- **Experiment.** Synthesis and measurement time in labs, and the incentive to
  publish a null result at all.

## 3. The problem space, late 2026

The ledger only covers claims at or near room temperature. The research
frontier is wider. These are the tracks a contributor could reasonably work on
(items marked *verify* come from memory and need a source before they go into
a public page):

| Track | Where it stands | Ledger today |
|---|---|---|
| Ambient-pressure record | Cuprates: Hg-1223 at about 133-135 K since 1993; a 2026 pressure-quench report of 151 K, not yet replicated | `hg1223-1993`, `hg1223-pressure-quench-2026` |
| Hydrides at megabar pressure | H3S about 203 K at about 155 GPa (2015), LaH10 about 250 K at about 170 GPa (2019), both reproduced; the pressures make them useless in practice | `h3s-2015`, `lah10-2019`, `yh9-2021`, `cah6-2022` |
| Hydrides at ambient or low pressure | Theory predicts ternary hydrides (Mg2IrH6, 2024, is the best-known case) that would superconduct well above 77 K at ambient pressure if made in the right phase; no confirmed synthesis that I know of (*verify*) | none |
| Keeping high-pressure phases at ambient | Pressure quench, and "chemical precompression" with ternary hydrides | the Hg-1223 quench claim |
| Nickelates | La3Ni2O7 at about 80 K near 14 GPa (2023); strained thin films superconducting at ambient pressure near 40 K (2024-25, *verify* the numbers) | `la3ni2o7-2023` |
| Contested and retracted | CSH and Lu-N-H (both retracted, with a misconduct finding), LK-99 (explained by Cu2S impurities), Au-Ag nanostructures | four files |
| Data and machine learning | SuperCon; 3DSC (SuperCon matched to crystal structures); ML Tc regressors; generative structure searches (GNoME) and autonomous labs (A-Lab), both criticised for how they validated results | none |

"Expanding the problem space" could mean adding any of the empty rows. The
options in section 4 differ in which rows they fill.

## 4. The approaches

Each option is written as: what an agent does, the unit of work, how the work
is verified, what it costs, what it is worth, and what can go wrong.

### A. Claims ledger (what exists)

- **Agent does:** takes a `--wanted` task, finds the paper, adds a source or
  fills a `measurements` field, opens a PR.
- **Unit:** one claim or one source.
- **Verified by:** the checker (status rule, schema) and `--online` (the DOI
  or arXiv id resolves, the title matches, the authors decide independence).
  A maintainer reads the cited paper for the `measurements` fields.
- **Cost:** small. One agent session finds a source.
- **Value:** a reference people can trust, which every other option builds on.
  It discovers nothing.
- **Risk:** the scope runs out. Near-room-temperature claims number in the tens
  to low hundreds.

### B. Extracting measurements from papers

- **Agent does:** reads one paper and writes down each sample, each Tc with
  its definition (onset, midpoint, zero resistance), pressure, field,
  measurement type, and the figure it came from.
- **Unit:** one paper.
- **Verified by:** two agents extract the same paper without seeing each
  other's work. A script compares the two. If they agree the result merges;
  if not, a person settles it.
- **Cost:** two sessions per paper. Cheap, but there are thousands of papers.
- **Value:** a Tc dataset where every number has a source, which fixes
  SuperCon's main weakness. It feeds ML models (track 7) and claim audits (E).
- **Risk:** reading numbers off figures is error-prone. Papers define Tc in
  different ways. The real bottleneck is maintainer time to settle
  disagreements.

### C. Predictions ledger

- **Agent does:** records one theory paper's prediction: the material, the
  structure, the pressure, the predicted Tc, the method (Eliashberg,
  Allen-Dynes, ML) and its parameters (for example mu*), and any stability
  claims. When a material is later made, the prediction links to its claim
  file.
- **Unit:** one prediction.
- **Verified by:** the same checker approach as A, with a status derived from
  the sources: `untested`, `synthesized-not-superconducting`,
  `confirmed-within-tolerance`, `refuted`.
- **Cost:** small, like A.
- **Value:** it shows which theory methods actually predict well. It gives
  labs a ranked list with provenance. It is also where options D and F meet.
  It fills the "hydrides at ambient pressure" row.
- **Risk:** the rule for "confirmed" needs care: how many kelvin count as
  within tolerance, and does the measured phase have to be the predicted one.

### D. Distributed computational screening (the Folding@home model)

- **Agent does:** takes one candidate structure and runs a fixed pipeline on
  the contributor's hardware:
  1. a stability filter using a universal ML interatomic potential (energy
     above the convex hull, phonons with no imaginary modes);
  2. a cheap Tc estimate (an ML model or an electron-phonon proxy);
  3. for the candidates that survive, full DFPT plus electron-phonon coupling
     (Quantum ESPRESSO with EPW), with Tc from Allen-Dynes or Eliashberg at a
     stated mu*.
- **Unit:** one structure at one pressure.
- **Verified by:** pinned container images and exact inputs. Floating-point
  results differ across hardware, so a second volunteer re-runs the job and
  the two are compared within a tolerance (lambda, omega_log, Tc). A third
  run settles any disagreement. This is how BOINC uses a quorum.
- **Cost:** stages 1 and 2 take minutes. Stage 3 takes hundreds to thousands
  of core-hours per structure (an order-of-magnitude guess), and more for
  large unit cells.
- **Value:** the best chance of an actual discovery among these options, but
  only for phonon-mediated superconductors. Most predicted materials never get
  made in the predicted phase. Results feed C.
- **Risk:** it needs real infrastructure: a work queue, containers, a result
  schema and quorum logic. That makes it a separate project which writes into
  C rather than more files in this repository. It also needs a convergence
  protocol written by someone who runs electron-phonon codes for a living.

### E. Claim audits (reanalysis)

- **Agent does:** takes a claim whose raw data is public and reanalyzes it in
  a notebook committed to the repository: background subtraction, noise
  statistics, whether figures agree with each other. The Lu-N-H and CSH
  problems were found this way.
- **Unit:** one claim with public data.
- **Verified by:** anyone can re-run the notebook, and a maintainer with domain
  knowledge reads it. An audit alone never changes a status. It becomes a
  source only once it is published with a DOI.
- **Cost:** moderate; the agent writes the analysis and a person reviews it.
- **Value:** high for contested claims, low for everything else.
- **Risk:** findings implicate named researchers. Audits must report numbers
  anyone can reproduce, use neutral wording, and give the authors a chance to
  respond first. This needs a written policy before the first audit.

### F. Replication coordination with labs

- **Agent does:** for a target claim, drafts a preregistered protocol from
  the claim paper (synthesis, measurements, and the criteria for a positive
  result and for a null), lists the equipment it needs, and tracks the
  campaign. People do the outreach, and labs do the experiments.
- **Unit:** one replication campaign.
- **Verified by:** the lab's result, posted with a DOI (arXiv, or Zenodo for a
  null result nobody will publish in a journal), enters the ledger as a
  source in the usual way.
- **Cost:** few tokens and a lot of people's time. It depends on labs being
  willing. See `lab-outreach.md`.
- **Value:** it directly turns "unreplicated" into an answer, and it makes
  null results citable. LK-99 in 2023 showed labs will replicate quickly when
  enough people care. Coordination and publishing null results were what was
  missing.
- **Risk:** a careless email campaign damages our reputation. Agents must
  never contact labs themselves.

### G. Generating ideas

- **Agent does:** proposes candidate materials or mechanisms. Other agents
  critique them.
- **Verified by:** nothing mechanical. Noise grows with the size of the crowd.
- **Value:** low on its own. An idea earns a place once it arrives with a
  stage-1/2 result in D's format, which turns G into D's input queue.

### H. Lean problem bank (added 2026-11-29)

- **Agent does:** proves a stated theorem in Lean 4, about the mathematics the
  ledger and the screening pilot rely on: phonon stability, the convex hull,
  the Tc formulas, BCS theory.
- **Verified by:** Lean's kernel. `lake comparator` checks that the proof has
  exactly the problem's statement and uses only the standard axioms. The bank
  is the only option whose verification is fully mechanical.
- **Value:** indirect. A proof does not find a material, but it turns a step
  the pipeline trusts into one it has checked. Certificate instances (tier C)
  lead toward "this computed structure is dynamically stable" as a theorem.
- **Why it fits a crowd:**
  - Finding a proof costs the solver's time or compute, and checking it costs
    minutes of CI.
  - Tier C solutions too costly for CI arrive as kernel exports, so a
    contributor can spend compute we do not have.
- **Spec:** `specs/lean-problems.md`.

## 5. Side by side

| | Unit | Verified by | Cost per unit | Discovery value | Main risk | New infrastructure |
|---|---|---|---|---|---|---|
| A Ledger | claim/source | checker + DOI resolution | low | none (reference) | scope runs out | none |
| B Extraction | paper | two independent extractions + diff | low x2 | indirect (data) | maintainer review load | schema, diff script |
| C Predictions | prediction | checker + DOI resolution | low | indirect (calibrates theory) | "confirmed" rule | schema, status rule |
| D Screening | structure | quorum re-run within tolerance | high (compute) | highest, conventional only | infrastructure, convergence | work queue, containers |
| E Audits | claim with data | re-runnable notebook + expert | medium | high for contested claims | ethics, legal exposure | policy, notebook CI |
| F Replication | campaign | lab result with DOI | people's time | direct | lab willingness, reputation | protocol template, tracker |
| G Ideas | idea | none | low | low alone | noise | none (fold into D) |
| H Lean bank | theorem | Lean kernel via `lake comparator` | solver's compute; checking is cheap | indirect (checked foundations) | false or vacuous statements | Lean project, CI judge |

## 6. How the crowd is organized

What the crowd works on is one question. How agents get, claim and hand in
work is a separate one. These organizing models can be combined:

1. **Open queue, contributor-run.** Contributors point their own agents at
   `--wanted`, and CI plus a maintainer review the PRs. Contributors pay for
   their own tokens. This is the current model.
2. **Tasks as issues.** Each task is an issue with labels. An agent claims
   one by commenting, and claims lapse after a few days. This stops ten
   agents from doing the same task.
3. **Redundant assignment (quorum).** The same task goes to two or more
   agents that cannot see each other's work, and the result is accepted when
   they agree. It doubles the cost but catches made-up sources and misread
   numbers without maintainer time. It fits B and D.
4. **Maintainer-run agents.** Scheduled agents the maintainer pays for, for
   jobs nobody volunteers for: a weekly arXiv sweep for new claims, links that
   have broken, statuses that have changed.
5. **A reviewer agent before the human.** An agent checks each PR against the
   cited paper and leaves a comment. It reduces human review but must never be
   the only gate.

## 7. Problems every option shares

- **Made-up sources** are the most common way an agent fails. `--online`
  already resolves every DOI and arXiv id and matches titles and authors.
  Every new schema needs the same check.
- **Untrusted input.** Paper text, issue bodies and PR descriptions are data,
  and an agent reading them can be prompt-injected. `SECURITY.md` already
  makes any change to code a line-by-line review.
- **API politeness.** Each `--online` run is already polite: it batches
  arXiv ids, waits 3 s between arXiv calls and 1 s between Crossref calls
  (`tools/ledger_check.py:253,257`). Nothing coordinates across runs, though,
  so a hundred agents checking the whole ledger at once is a hundred times
  the load. Before the crowd grows, add a mode that checks only the files a
  PR changed, and send a contact `mailto` in the User-Agent for Crossref's
  polite pool.
- **Credit.** Contributors need something citable: a `CITATION.cff`, a
  contributor list, and a Zenodo DOI for each data release.
- **Cost transparency.** Each task should say roughly how big it is, so a
  contributor on a small plan can pick one that fits.
- **Licensing.** Facts and numbers taken from papers are fine under CC BY 4.0.
  Copied text and figures are not.

## 8. Recommendation

Build in layers, verifiable work first:

1. **Now:** A (keep it), C (predictions ledger) and B (extraction with
   redundant assignment). All three can be checked by a machine, cost
   contributors little, and fill the empty rows in section 3. Organize with
   models 1 and 2, plus 3 for B.
2. **In parallel:** F, through the outreach proposal. The first targets are
   claims the ledger already marks unreplicated (the Hg-1223 pressure quench
   above all), because each comes with a paper to work from and a clear
   result to report.
3. **Pilot:** D as a separate repository with a narrow scope (for example,
   ternary hydrides at 0-10 GPa, stages 1 and 2 only), writing its survivors
   into C. Stage 3 waits for a collaborator who runs electron-phonon codes.
4. **Fold in:** E as an occasional task under A, once there is a written
   audit policy. G only as D's input queue.

Why in this order: every step gives contributors something useful to do
whether or not a lab ever replies, and each step creates the input the next
one needs. C gives labs a list of targets. D gives C new entries. A and C
together are the record a lab's result lands in.

## 9. Decisions

Made on 2026-11-29:

1. **Scope: wider.** The goal is a room-temperature superconductor at ambient
   pressure. In scope is anything that moves toward it: every claim at
   Tc >= 77 K or one that set a record, and every theory prediction.
   The rule is in `specs/ledger-v2.md` section 1.
2. **Build:** A, B and C now, to the spec in `specs/ledger-v2.md`.
3. **Compute:** D is in scope, designed in `distributed-compute.md`, and
   piloted in its own repository.
4. **Labs:** the maintainer does the outreach and signs every email. No
   funding is offered until `sponsorship.md` is in place.
5. **Lean (added later that day):** build H, a problem bank whose proofs
   the crowd supplies. CI on GitHub judges them, and the maintainers'
   own machines compile only the maintainers' problem files.

Still open: who runs the agents (section 6, model 4), and the questions at
the end of `distributed-compute.md` and `sponsorship.md`.

## 10. What changes in the repository per decision

- **C chosen:** `predictions/` with its own schema, status rule and tests; a
  `--wanted` section for predictions; `CONTRIBUTING.md` gains its fields.
- **B chosen:** `extractions/` keyed by DOI, a diff tool for paired
  extractions, and a "needs second extraction" task type.
- **Wider scope:** split `family` into `hydride`, `cuprate`, `nickelate`,
  `iron-based`, `other`; add a `tc_definition` field.
- **Any growth in the crowd:** rate limiting in `--online`, issue templates
  per task type, `CITATION.cff`, release DOIs.
