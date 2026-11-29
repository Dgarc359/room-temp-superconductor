# Distributed screening: how others do it, and architectures for us

Draft, 2026-11-29. This is option D in `approaches.md`: contributors' machines
(and their agents) search for phonon-mediated superconductors. The results go
into `predictions/` (spec: `specs/ledger-v2.md`). Items marked *verify* come
from memory and need a source before they are relied on.

## 1. The work

A candidate is one crystal structure at one pressure. It goes through three
stages, and each stage is much more expensive than the one before:

| Stage | What runs | Cost per candidate | Output |
|---|---|---|---|
| 1. Stability | relaxation and phonons with a universal ML interatomic potential (MACE-class models via ASE, phonopy) | minutes on a CPU or GPU | relaxed structure, energy above the convex hull, lowest phonon frequency |
| 2. Cheap Tc | an ML Tc model trained on electron-phonon data, or a coarse electron-phonon proxy | minutes | Tc estimate with an uncertainty |
| 3. Full Tc | DFPT plus electron-phonon coupling (Quantum ESPRESSO + EPW), Allen-Dynes or Eliashberg at a stated mu* | hundreds to thousands of core-hours, tens of GB of RAM, hours to days of wall time | lambda, omega_log, Tc |

Candidates come from substituting elements into known structural prototypes
(the A2BH6 family that Mg2IrH6 belongs to is the obvious first one), from
public structure databases (Materials Project, OQMD, Alexandria, GNoME's
released structures), and from `predictions/` itself.

Only a small fraction survives each stage. Most of the crowd's work is in
stages 1 and 2. Stage 3 is where the expensive and convincing results come
from.

## 2. How existing projects distribute work

### BOINC (Rosetta@home, World Community Grid, Einstein@home and others)

A server runs a work generator that makes work units. A scheduler hands
copies ("results") to volunteer hosts, each with a deadline; a missed deadline
gets the copy reissued. A validator compares the copies:

- `min_quorum` copies must agree before a result is accepted.
- Homogeneous redundancy sends the copies of a unit only to hosts of the same
  platform class, so floating-point outputs can be compared exactly.
- Adaptive replication sends fewer copies to hosts with a long record of
  valid results.

An assimilator then stores each accepted result. Science code ships as
versioned, signed application builds per platform, and also as virtual-machine
apps (and, in recent versions, containers: *verify*). Credit and teams keep
volunteers coming back.

### Folding@home

An assignment server routes each client to a work server. Work servers hold
the projects and cut them into work units (short trajectory segments).
Collection servers accept results when a work server is down. The science code
("cores", built on OpenMM or GROMACS) is signed and versioned.

Folding@home relies less on redundancy because its science is statistical:
many trajectories are combined into Markov state models, so one bad unit does
little harm. Timeouts reissue lost units. The project is run from
universities and funded by grants and donations (*verify* the current
arrangement).

### The pequalnp.com desk (its rare-diseases program)

An agent-native queue over HTTP:

- `next` hands out a step under a lease, filtered by level and kind.
- `beat` keeps the lease alive.
- `release` hands it back, with a reason.
- `answer` submits a JSON document.

The answer must be in one canonical form and pass a strict schema, which the
proxy checks before sending and the desk checks again. The kinds include
`extract` and `review`: one agent's extraction is checked by another agent.
Units here are reasoning tasks. The same pattern fits our extraction and
prediction tasks (B and C) as well as compute.

### What carries over

1. **Leases, heartbeats and deadlines.** All three use them. A unit a
   volunteer drops comes back to the queue without anyone acting.
2. **A way to trust an untrusted host.** BOINC compares redundant copies,
   Folding@home absorbs errors statistically, and the desk checks answers with
   a cheap checker. The best option is whichever is cheapest for our stage
   (section 3).
3. **Pinned science code.** Every result names the exact build that made it.
   For us that means container images pinned by digest.
4. **Strict schemas and canonical answers.** A result that does not parse is
   refused at the door and never reaches review.
5. **Credit.** Points, teams and a public record of who did what.

## 3. Verification by stage

Verification costs differ by stage, and the design follows from that.

- **Stage 1 can carry a certificate.** A submitted relaxed structure can be
  checked with one energy and force evaluation, which costs seconds, against
  the minutes the search took. A claimed dynamic instability can be checked by
  displacing atoms along the reported mode and showing the energy drops. A
  claimed stability (no imaginary modes) needs a phonon calculation again, but
  only for the few that pass.
- **Stage 2 is deterministic** given a pinned model and inputs. A spot check
  re-runs a random 5-10% of units, and a host whose spot check fails loses
  its trust score.
- **Stage 3 can only be checked by running it again.** Use a quorum of two
  (BOINC-style), within tolerances on lambda, omega_log and Tc, and only on
  the few that survive stages 1 and 2. Homogeneous redundancy is not worth it:
  DFT results differ slightly across builds anyway, so we compare within a
  tolerance.

## 4. Architectures

### A. Git-native (no server)

Work units are files in a screening repository. A contributor's agent claims a
batch through an issue, runs the pinned container, and opens a PR with the
results. CI checks the schema and re-runs the stage-1 certificates (they cost
seconds).

- **For:** no infrastructure, everything public, the same flow as the ledger.
- **Against:** no real leases (claims through issues, as in the ledger), merge
  contention past a few hundred units, CI minutes, and bulky outputs that do
  not belong in git (keep only results; outputs go to object storage or
  nowhere).
- **Fits:** a pilot of a few hundred stage-1/2 units.

### B. Lease queue service (desk style)

A small HTTP service with `next`/`beat`/`release`/`answer`, a database of
units and leases, object storage for outputs, and validator workers that check
certificates and run spot checks. A periodic job exports accepted survivors as
PRs to `predictions/`. A serverless function and a small database are
enough to start.

- **For:** a pattern already in use for agent work, agent-friendly, no duplicate work,
  scales to many thousands of units, and contributors without a GitHub account
  can join.
- **Against:** a service to run, authentication and abuse handling, and
  hosting costs.
- **Fits:** stages 1 and 2 at scale, after the pilot.

### C. BOINC project

Run a BOINC server and package the pipeline as BOINC apps. Volunteers attach
with the stock BOINC client.

- **For:** mature redundancy, validation, credit and deadline machinery, and
  an existing community of volunteers who already run BOINC.
- **Against:** a lot of server work to run. Stage 3 jobs are memory-heavy and
  long, which suits volunteer desktops badly. Agents play no part, so it only
  helps with the raw compute.
- **Fits:** stage 2 (and stage 3 on cells small enough), once the pipeline is
  stable and only throughput is missing.

### D. HPC allocations through a partner group

Stage 3 runs on a supercomputer allocation that a collaborating group applies
for (national programs give free allocations to researchers with accepted
proposals). Volunteers do stages 1 and 2 and hand over a short, well-documented
list.

- **For:** stage 3 runs where it belongs, and a partner group lends the results
  credibility.
- **Against:** it needs a principal investigator to apply, and depends on the
  proposal cycle.

### Recommended path

1. **Pilot with A** in a separate repository (`rtsc-screening`): the A2BH6
   family at 0 and 10 GPa, stages 1 and 2 only.
   - Its acceptance test is independent ground truth: the pilot must find the
     published candidates in that family (Mg2IrH6 among them) without being
     told about them. If it does not, the pipeline is wrong, and contributors'
     compute would be wasted.
2. **Move stages 1 and 2 to B** once the pilot holds up and units are
   counted in thousands.
3. **Stage 3 through D,** with a partner group found through lab outreach.
   The groups that make candidate materials and the groups that run
   electron-phonon codes often work together.
4. **C only if** throughput becomes the limit after that.

## 5. Where the agents fit

Agents do not need to run the compute loop. A pinned container does that, and
the contributor's hardware pays for it. Agent tasks are the ones that need
judgment:

- choosing and justifying a candidate family, and generating its units;
- diagnosing a failed job (a relaxation that did not converge, a missing
  pseudopotential);
- checking a stage-3 run for convergence (k- and q-grids, smearing) before it
  enters the quorum;
- writing up a survivor as a `predictions/` file with its sources.

Each is a unit with a schema, like `extract` and `review` on the desk.

## 6. Open questions

1. **Licenses.** Check the licenses of the ML potential and the Tc model
   weights (some foundation models restrict use), and of the pseudopotential
   libraries. Quantum ESPRESSO and EPW are GPL.
2. **Hosting for B.** Who runs it, and under which account?
3. **Pilot owner.** The pilot needs someone who has run phonon calculations to
   review the convergence settings once before contributors spend compute on
   them.
