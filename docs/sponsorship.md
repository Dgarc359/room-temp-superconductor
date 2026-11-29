# Sponsorship: a plan

Draft, 2026-11-29. Nothing is set up yet. Labs are offered no funding until
this plan is in place (`lab-outreach.md`). The aim is money for two things the
crowd cannot supply itself:

1. **Lab replications:** consumables, precursors and measurement time for
   campaigns run through `lab-outreach.md`.
2. **Compute:** stage-3 electron-phonon runs and the queue service in
   `distributed-compute.md`.

## 1. First, prove it works

Sponsors pay for a record, and a plan alone does not count. Before asking
anyone for money, the project should be able to show:

- the ledger with claims, predictions and extractions growing through outside
  contributors (counts on the site);
- at least one replication campaign with a lab that has agreed to it, even
  unfunded;
- the screening pilot re-finding its known candidates
  (`distributed-compute.md`, section 4).

The order is: build, measure, then ask.

## 2. How comparable projects take money

- **University-run volunteer computing** (Folding@home, most BOINC projects):
  donations and grants go to the host university. That needs an academic
  home.
- **Open-source sponsorship platforms** (GitHub Sponsors, Open Collective):
  recurring donations from individuals and companies, with the income and
  spending shown publicly on Open Collective.
- **Fiscal sponsorship:** a nonprofit takes the money on the project's behalf,
  so US donors can deduct it, and it handles the books. Some fiscal sponsors
  focus on open science. They are selective, and they take a percentage.
- **Grants for specific experiments:** science crowdfunding sites fund one
  named experiment at a time, which fits a single replication campaign.
  Philanthropic funders of science and of research integrity give larger
  grants, but they expect an organization.
- **In-kind support:** research credits from cloud providers, HPC
  allocations through a partner group, and donated time on lab instruments.
  For compute this is often worth more than cash.

## 3. Which vehicle

| Vehicle | Donors can deduct | Setup | Fits |
|---|---|---|---|
| A company the maintainer owns | no | none | compute bills, early on |
| Open Collective under a fiscal host | depends on the host | days | individual sponsors, transparent books |
| Fiscal sponsor (a nonprofit) | yes (US) | months, selective | grants, larger donors |
| A partner university | yes | a partner group's paperwork | lab grants, HPC |

Suggested start: in-kind compute credits now, since they need no vehicle.
Then Open Collective under a fiscal host once section 1 holds, and a fiscal
sponsor or university partner when grant-sized money is realistic.

## 4. Integrity rules (fixed before the first dollar)

Money must never be able to change what the ledger says. These rules go into
the repository as `FUNDING.md` before any money is accepted:

1. **Paid for the work, never for the result.** A lab grant is paid when the
   protocol is frozen, in full, whatever the outcome. Payment never depends on
   a positive result.
2. **Sponsors do not choose results.** Sponsors may fund a track (replications,
   compute) or the general pool. They never choose which claims are tested,
   never see results before they are public, and cannot delay or veto a
   publication, null results included.
3. **No stake in what is tested.** A sponsor with a commercial or reputational
   stake in a material (it holds a patent, or it made the claim) cannot fund a
   campaign on that material. Its support can go to the general pool, and is
   disclosed.
4. **Open books.** Every amount in and out is published: who gave, how much,
   which campaign, what it paid for. An anonymous donation is allowed up to a
   stated cap.
5. **No naming rights.** Sponsors are thanked on a sponsors page. Their names
   never appear on claims, predictions or results pages.
6. **Same evidence bar.** A funded result enters the ledger by the same rules
   as any other: a published source with a DOI.

## 5. Lab grants, once there is money

- A small fixed grant per campaign, sized to consumables and measurement time.
  The amount is set per target before outreach, so every lab is offered the
  same terms.
- It is paid to the institution, never to a person.
- Both the campaign issue and the funds record show it.

## 6. Steps

1. Decide the vehicle (section 3) and write `FUNDING.md` (section 4).
2. Apply for cloud research credits for the screening pilot.
3. Add a public metrics section to the site (contributors, tasks closed,
   campaigns, pilot results). That is the evidence section 1 asks for.
4. Add a sponsors page and an Open Collective (or equivalent) once step 1 is
   done.
5. Fund the first lab grant: one replication campaign's consumables.

## 7. Open questions

1. **Corporate sponsors:** accept them from the start, or individuals only at
   first?
2. **Anonymous donations:** what cap?
3. **Overhead:** should a share of each donation go to compute and hosting, or
   should every dollar be earmarked?
