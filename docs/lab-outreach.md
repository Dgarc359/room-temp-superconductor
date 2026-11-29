# Lab outreach: initial proposal

Draft, 2026-11-29. Nothing has been sent. This is option F in
`approaches.md`: getting labs to run independent replications of claims the
ledger marks unreplicated, and giving every result, null results included, a
citable home.

## 1. What we ask for

One replication of one claim, run by the lab's own methods on its own
samples, against a protocol the lab has reviewed and agreed to before it
starts.

First targets, taken from `python3 tools/ledger_check.py --wanted`:

| Target | Why | What it takes |
|---|---|---|
| `hg1223-pressure-quench-2026` (151 K at ambient pressure after a pressure quench) | The highest ambient-pressure Tc in the ledger, unreplicated, and measured at ambient pressure, so the measurement side is ordinary | Synthesis of Hg-1223 (sealed-tube, and mercury makes it a safety question), a pressure cell for the quench, then R(T) and magnetization |
| `cah6-2022` (needs a second independent replication) | One more replication makes it `reproduced` | A diamond anvil cell at megabar pressure with laser heating, which few groups have; a big ask |

Before asking any lab: `la3ni2o7-2023` shows as unreplicated, but several
groups have reported La3Ni2O7 under pressure since 2023 (*verify*). That gap
is a ledger task, not a lab ask. Close it first, so that we never ask a lab to
redo work that has already been published.

## 2. What we offer

- **A protocol drafted from the claim paper** (section 6), with every
  ambiguity in the paper listed. The lab edits it before anything is fixed.
- **A citable record either way.** The result goes into the ledger as a
  `replication` or `null-result` source with the lab's credit. A null result
  that no journal wants can go on arXiv or Zenodo, which gives it a DOI the
  ledger accepts.
- **Equal standing for null results.** In the status rule, one null result
  already changes a claim's status.
- **Coordination without collusion.** If two labs take the same target, each
  hears that the other exists (with permission). Neither sees the other's data
  before both have reported.

What we do not offer yet, and should say plainly: funding. A replication costs
a lab weeks of work and consumables. Funding waits for sponsors, under the
rules in `sponsorship.md` (paid for the work, whatever the result). Until
then, the first email says there is no funding.

## 3. Who to approach

These are categories, not names. The contact list stays out of this public
repository (section 4).

1. **Groups that already work on the material or technique.** Take them from
   the claim's citing papers and from earlier work on the same family. They
   already have the equipment and the know-how, and they are the most likely
   to reply. For the Hg-1223 target: groups doing both cuprate synthesis and
   high-pressure work.
2. **Groups at national user facilities** (high magnetic field labs,
   high-pressure beamlines at synchrotrons). A facility runs proposals that
   researchers submit; it does not do experiments for outside projects. This
   route goes through a collaborating group from category 1.
3. **Shared measurement facilities at universities** that sell
   magnetometry or transport time. Useful only for measuring a sample someone
   else made, and it costs money.
4. **Small synthesis groups and teaching labs.** Only for simple
   ambient-pressure syntheses (LK-99 was one). Not for anything involving
   mercury or megabar pressure.

## 4. How we contact labs

- **A named person writes every email.** No bulk mail, and no agent sends
  anything, ever. Agents may draft emails and find the relevant papers; a
  person reads, edits and sends.
- **Every email is specific:** the claim, why this lab in particular (one of
  its papers), what the protocol asks for, and a rough estimate of the time.
- **One follow-up at most,** about two weeks after the first email. Silence
  means no.
- **No implied affiliation or endorsement.** Say what this project is: an
  open ledger run by volunteers, with no institution behind it.
- **Contact data stays private.** Names, emails and replies are personal data
  and live outside this repository (a private tracker). The repository
  records each campaign's public state only. A lab is named once it agrees,
  or once its result is public.

## 5. A campaign, start to finish

1. **Target.** A claim marked unreplicated, and a search confirming that no
   replication is already published.
2. **Protocol.** An agent drafts `docs/protocols/<claim-id>.md` from the
   template in section 6. A maintainer checks it against the claim paper.
3. **Contact.** Section 4. The lab edits the protocol, and the agreed version
   is frozen as a tagged commit (or an OSF preregistration if the lab prefers
   one).
4. **Work.** At the lab's own pace. Changes from the protocol go into a
   deviations log; they are not hidden.
5. **Report.** The result is posted with a DOI. A ledger PR adds it as a
   source, and the status follows from the rules.

Tracking: one issue per campaign, labelled `replication`. It shows the stage
(protocol drafted, labs contacted, accepted, in progress, reported) and
nothing private.

## 6. Protocol template

```
# Replication protocol: <claim-id>

Claim: <material>, Tc <tc_k> K at <pressure_gpa> GPa, <claim ref>
Frozen at: <commit or registration>, agreed with: <lab, once public>

## 1. What the claim paper reports
Synthesis route, sample form, measurements, Tc and its definition, figures.

## 2. Ambiguities in the paper
Every step the paper leaves underspecified, and the choice made here.

## 3. Synthesis
Steps, precursors and purities, the atmosphere, the pressure-temperature path.
Safety notes (toxic precursors, pressure hazards).

## 4. Characterization before any Tc measurement
Phase purity (XRD at least), composition, impurity phases known to mimic
superconductivity (Cu2S in the LK-99 case).

## 5. Measurements
- Resistance: four-probe, R(T) through the claimed Tc, with the criterion
  for zero resistance stated as a number (the instrument's noise floor).
- Magnetization: ZFC and FC, field stated; a diamagnetic signal with a
  shielding fraction estimate.
- Optional: heat capacity, field dependence of Tc.

## 6. Criteria, set before measuring
- Positive: <what counts as reproducing the claim>
- Null: <what counts as looking and not finding it>
- Inconclusive: <for example, phase not obtained>; reported as well.

## 7. What gets reported
Raw data files, sample photos or images, the deviations log.
```

## 7. Open questions

Settled: the maintainer signs every email; no funding for now (the plan for
it is `sponsorship.md`).

1. **A contact address** the project is willing to make public, for the
   emails and for `LEDGER_MAILTO`.
2. **Target order.** The Hg-1223 quench (easier measurements, a hazardous
   synthesis) or CaH6 (a large number of pressure-cell hours)?
3. **Preregistration venue.** A tagged commit here is simplest. OSF is more
   familiar to some labs.

## 8. Draft first email

```
Subject: Independent replication of the 151 K pressure-quenched Hg-1223 result?

Dear Dr. <name>,

I help run an open ledger of near-room-temperature superconductivity claims
and their replications: <repo URL>. Each claim's status is computed from its
published replications and null results.

The 2026 report of 151 K at ambient pressure in pressure-quenched Hg-1223
(arXiv:2603.12437) has no independent replication yet. Your group's work on
<one specific paper> suggests you have the synthesis and pressure capability
it would take. Would you consider an attempt?

We have drafted a protocol from the paper: <link>. It lists the paper's
ambiguities, and we would welcome your changes before anything is fixed.
Whatever the outcome, the result would go into the ledger under your name, and
a null result can be given a DOI on Zenodo if no journal wants it.

This is a volunteer project, and we have no funding to offer at this stage.
I understand if this does not fit your plans, and I will not follow up more
than once.

Best regards,
<name>
```
