# Replication protocol: hg1223-pressure-quench-2026

> **Draft. Not yet reviewed by any lab.** Written by an agent from the claim
> paper alone and not checked by a maintainer or by anyone who has run these
> experiments. Every threshold below is a proposal for a lab to edit, not an
> agreed standard. Where the paper is silent this document says so and does not
> fill the gap.

Claim: HgBa2Ca2Cu3O8+d (Hg-1223), pressure-quenched, Tc 151 K at 0 GPa,
arxiv:2603.12437 (published as PNAS 123, e2536178123 (2026))
Frozen at: not frozen yet, agreed with: no lab yet

## 1. What the claim paper reports

- **Samples.** Five samples (S1 to S5), each about 100 to 130 um across, cut
  from three self-flux-grown Hg-1223 single crystals. Pristine crystals show
  narrow XRD peaks and a magnetic transition at 133 K (Fig. 1B insets).
- **Pressure-quench protocol (PQP).** Pressurize in a diamond anvil cell (DAC),
  confirm the high-pressure Tc, then release the pressure rapidly at a set
  temperature by "releasing the screws". Three parameters: quench pressure
  P_Q, quench temperature T_Q, quench speed.
- **Tc and its definition.** Every Tc quoted is an onset Tc, taken as the
  temperature where dR/dT rises rapidly on cooling (inset of Fig. 2A, Fig. S1).
  It is not a zero-resistance or midpoint value. Results after quench:
  - 151 K and 150 K (warming, cooling) for S4, P_Q = 18.9 GPa, T_Q = 4.2 K (Fig. 2E).
  - 149 K and 148 K for S3, P_Q = 10.9 GPa, T_Q = 4.2 K (Fig. 2D).
  - 147 K for S1 (P_Q = 28.4 GPa) and for S1 again at P_Q = 10.1 GPa, T_Q = 4.2 K (Fig. 2B, 2C).
  - 139 K for S1 at P_Q = 26 GPa, T_Q = 77 K (Fig. 2A).
  - Under load before each quench: 152 to 158 K (Fig. 2).
  - S5, P_Q = 29.7 GPa: a transition from about 110 K to 172 K, not reproduced
    and described by the authors as unresolved (Fig. S2). It is not used as a
    target here.
- **Transition width.** Delta T (onset minus the 50% resistance point) is 7 K
  after quench at 10.1 GPa and 19 K after quench from 28.4 GPa (text, Fig. 2B, 2C).
- **Current dependence.** The resistive transition shifts down with increasing
  current (Fig. S3).
- **Magnetization.** One sample (S2, quenched at 10.1 GPa and 4.2 K) was
  retrieved and measured at 10 Oe from 70 to 160 K in an MPMS 3: Tc about 140 K
  and a superconducting volume fraction of about 78% (Fig. S6, Methods).
- **Structure.** Synchrotron single-crystal XRD (APS 16-ID-B): tetragonal
  P4/mmm kept to about 15 GPa; after a quench from 30.9 GPa at 4.2 K, no
  structural change, the (200) FWHM grows from 0.12 to 0.20 degrees and the
  lattice parameter is slightly larger (Fig. 3).
- **Stability.** Tc falls from 147 K to 143 K after cycling to room
  temperature (Fig. S4). One quenched phase is held in the DAC at 77 K for at
  least three days and is stable up to 170 K (Fig. S5). The conclusion says Tc
  degrades above 200 K.
- **Not reported.** Zero resistance (curves are shown with onset only), heat
  capacity, a second magnetization point on a quenched sample, any independent
  group.

## 2. Ambiguities in the paper

Each item is something the paper does not say or says loosely. Choices made
here are marked "Here". Where nothing sensible can be chosen the lab decides.

1. **Zero resistance.** The paper does not say whether any quenched curve
   reaches zero resistance, and defines Tc by onset only. Here: report onset,
   midpoint and zero-resistance temperatures separately for every curve.
2. **Resistance noise floor and contact resistance.** The paper does not say.
   The measurement is a van der Pauw layout with a Keithley 6221/2182A in
   delta mode, current not stated for the main curves (Fig. S3 spans 0.2 to
   50 mA). Here: state a noise floor in ohms before cooling.
3. **Growth vessel and atmosphere.** The paper cites a self-flux method (its
   ref. 34) and handling in an argon glove box, but does not say what the
   pellets are heated in (sealed tube, crucible material, tube material,
   fill pressure) or what atmosphere is used during the 860 C dwell. The
   paper does not say.
4. **Flux composition.** The paper lists the four oxide precursors but not the
   ratio of Hg:Ba:Ca:Cu, or how much is flux versus crystal. The paper does
   not say.
5. **Oxygen content (delta).** The post-anneal is oxygen flow at 325 C for 5 to
   10 days "to achieve optimal Tc", but the flow rate, the pressure and the
   resulting delta are not given. The paper itself notes that oxygen content
   affects the properties. The paper does not say.
6. **Crystal size, cleaving and cutting.** The paper says the crystals were
   "cleaved and cut into thin squares", about 80 to 120 um on a diagonal and
   about 20 um thick. The tool and the damage this does are not stated.
7. **Pressure medium.** Cubic boron nitride is the medium. This is a solid,
   non-hydrostatic medium; its grade, loading and grain size are not stated.
8. **Pressure calibration.** Ruby fluorescence or diamond Raman at room
   temperature. The paper does not say whether the pressure was measured at
   4.2 K, or what the pressure was after the quench.
9. **The quench itself.** "Releasing the screws" at T_Q. The paper does not
   give the release time (the quench speed v_Q is named as a parameter and not
   quantified), how the cell was released at 4.2 K, whether the sample is
   still inside the gasket, or what residual pressure remains. It says the XRD
   data show a slightly larger lattice parameter than pristine, and calls this
   a negative pressure.
10. **How "ambient pressure" is verified inside the cell.** The paper does not
    say how it confirms that the cell is at 0 GPa after the quench.
11. **Which samples reached 151 K.** The 151 K result is one sample (S4, one
    experiment). The paper says it was reproducibly reached, but the same
    paper also reports 147 to 149 K on the others, and one failure to
    reproduce the 172 K transition. The number of attempts, and how many did
    not retain a higher Tc, is not given.
12. **Cooling and warming protocol.** Rates are not stated. The curves are
    taken on warming after the quench and on later cooling, to ceilings of 160
    to 193 K that differ between runs.
13. **Magnetization.** The paper says "DC magnetization at 10 Oe" but does not
    say if the data are ZFC, FC or both, or whether the 78% is a shielding or
    an expulsion number. Its formula uses M/H at 70 K and a disk
    demagnetization factor. This is a single sample, retrieved at room
    temperature, with Tc already lowered to about 140 K.
14. **Retrieval.** How the quenched sample was taken out of the cell, kept cold
    and mounted is not described beyond "minimum disturbance".
15. **Raw data.** Supporting figures S1 to S8 are referred to; the raw R(T)
    files are not stated to be public.

## 3. Synthesis

The route the paper reports. Nothing else is added.

1. **Precursors** (all handled in an argon glove box with O2 and H2O below
   0.1 ppm): HgO 99.98%, BaO 99.95%, CaO 99.95% (Alfa Aesar), CuO 99.99%
   (Alfa Aldrich). Ratios: the paper does not say.
2. Press into pellets.
3. Heat at 200 C/h to 725 C, hold 1 h.
4. Heat at 300 C/h to 860 C, hold 3 h.
5. Cool at 1 C/h to 600 C, then furnace-cool at a 200 C/h setting to room
   temperature.
6. Anneal in flowing oxygen at 325 C for 5 to 10 days.
7. Check phase by lab XRD (Cu K-alpha1, room temperature).
8. Cleave and cut: squares of 80 to 120 um diagonal, about 20 um thick.
9. **Pressure quench protocol.** Mao-type symmetric DAC, 300 or 400 um culets,
   T301 stainless steel gasket pre-indented to 20 to 40 um and insulated with
   Stycast 2850FT, chamber 100 to 130 um, cubic BN medium. Contacts in van der
   Pauw layout. Raise pressure to P_Q (10.1 to 28.4 GPa in the reported
   successes), cool to T_Q = 4.2 K, confirm the transition under load (target
   Tc above 150 K), release the screws at T_Q, then measure R(T) on warming
   from 4.2 K with a ceiling of about 160 to 170 K, and on later cooling.
   Keep the sample below about 170 K until measured: the paper reports a
   loss of Tc when warmed to room temperature.

**Safety notes.**

- Mercury. HgO is acutely toxic; mercury vapor evolves at the synthesis
  temperatures. Handle in a fume hood or glove box, with mercury-rated waste
  handling, a spill kit and an exposure monitoring plan agreed with the
  lab's safety officer. A lab that does not already make Hg-cuprates should
  buy or borrow crystals rather than grow them (see section 7).
- Sealed-tube synthesis. The paper does not say whether it used one. If a
  sealed ampoule is used, it holds mercury vapor pressure at 860 C and can
  burst. Use a protective shield or an outer containment, a tube rated and
  filled by the lab's own procedure, and never exceed that procedure's
  fill and temperature limits. This protocol sets none.
- Oxygen anneal at 325 C for days: standard flammables and oxygen-enrichment
  rules; the exhaust must not vent Hg to the room.
- Pressure. A DAC stores energy; a diamond can fail on pressure release or on
  cooling, and gasket and diamond fragments are a hazard. Use shielding and
  eye protection, and follow the lab's DAC procedure. Releasing the cell at
  4.2 K is not routine and is not described in the paper.
- Cryogens (liquid helium, liquid nitrogen): asphyxiation and cold burns,
  as usual.
- Fine powder from cleaving or cutting Hg-bearing crystals: treat as
  mercury-bearing waste.

## 4. Characterization before any Tc measurement

Before any quench, on pristine crystals from the same batch:

- **Phase purity**: powder or single-crystal XRD. The paper shows narrow, sharp
  Bragg peaks and P4/mmm. Record the (200) FWHM for later comparison. The paper
  reports 0.12 degrees pristine (APS synchrotron, so a different instrument
  from a lab one).
- **Composition**: EDS or ICP on the Hg:Ba:Ca:Cu ratio, and the oxygen
  content by a method the lab chooses (the paper gives none).
- **Impurity phases known to mimic or contaminate**: other Hg-12(n-1)n members.
  The paper does not discuss neighbouring phases. Check for Hg-1201, Hg-1212 and Hg-1234 intergrowths by XRD, and
  ideally by TEM.
- **Pristine Tc**: magnetization at 10 Oe and resistance at ambient pressure,
  to find a transition near 133 K before loading. A crystal that does not
  show it is not a valid starting sample.
- **Pre-quench Tc under pressure**: at P_Q on the way in, the onset must reach
  the paper's range (152 to 158 K at 10 to 30 GPa, Fig. 1B), else the target
  phase was not obtained and the quench is not a test.

## 5. Measurements

- **Resistance.** Four-probe or van der Pauw R(T), through the claimed Tc.
  Record the onset by the paper's own dR/dT criterion, plus midpoint (50%
  of the normal-state resistance just above onset) and the zero-resistance
  temperature. Zero resistance means R at or below the instrument's stated
  noise floor, set in ohms before cooling and written in the report.
  Repeat at two or more currents, since the paper reports a downward shift
  with current.
- **Magnetization.** ZFC and FC at 10 Oe (the paper's field, with the
  ZFC or FC mode unstated), 70 to 160 K. State the demagnetization factor
  and the shielding fraction by the paper's formula. If the quenched sample
  cannot be extracted without warming above 200 K, say so, since the
  paper's own retrieved sample had Tc lowered to about 140 K.
- **Structure.** XRD of a quenched sample, with the (200) FWHM and the
  lattice parameter against pristine, if a beamline or a cold stage allows.
- **Stability log.** Time at 77 K and the highest temperature reached,
  for every sample. The paper's stability limits are 170 K for warm-up, a
  decline from 147 to 143 K at room temperature and loss above 200 K.
- **Optional**: heat capacity (not reported by the paper, and very hard on
  a 20 um sample); field dependence of Tc.

## 6. Criteria, set before measuring

These are proposed numbers. A lab may change them before the protocol is
frozen, and not afterwards. The paper's numbers: pristine onset 133 K;
quenched onset 147 to 151 K at T_Q = 4.2 K; 139 K at T_Q = 77 K; a 4 to 8 K
decay after warming.

- **Positive.** On at least two different crystals, each verified in section 4
  and shown to reach an onset of at least 150 K under load, a sample quenched
  at 10 to 30 GPa and 4.2 K, measured without warming above 170 K, shows a
  resistive onset (paper's dR/dT criterion) of at least 145 K at ambient
  pressure, with the transition moving down with current. A stronger positive
  adds zero resistance to the stated noise floor, or a diamagnetic signal
  with a shielding fraction of at least 50% below the onset (the paper reports 78%
  after a warm retrieval). One sample at 151 K is not required: the paper
  itself reports 147 to 151 K.
- **Null.** At least three quenches, on at least two verified crystals, each
  reaching the under-load target (onset at least 150 K at P_Q), each
  quenched at 4.2 K, measured by the protocol's rules, and each showing a
  resistive onset at ambient pressure no higher than the pristine 133 K plus
  3 K (136 K). The pressure, quench temperature, release method and
  measurement path are reported in full, so a reader can judge whether the
  quench was the paper's.
- **Inconclusive**, and reported as such: pristine crystals that do not show
  a 133 K transition; a pre-quench Tc under load below 150 K; a DAC or
  contact failure; a quench that cannot be released at 4.2 K as described;
  a sample warmed above 170 K before measurement; onset between 136 K and
  145 K; a result on one crystal only.
- A transition seen only above 160 K (like the paper's unreproduced 172 K
  feature) is recorded and reported, and is not counted toward positive.

## 7. What gets reported

Raw R(T) and magnetization files (all cooling and warming segments, with
currents and fields), sample photos and the cell images before and after
quench, the XRD patterns, the crystals' source and batch, pressure at every
step, the stability log, and a deviations log. Results are posted with a DOI
and added to `claims/hg1223-pressure-quench-2026.json` as a source whose role
(`replication` or `null-result`) follows from the criteria above.

## 7. Open questions

1. Which lab has Hg-1223 crystals, or can grow them under Hg-rated
   conditions, and can run a DAC quench at 4.2 K? The synthesis is the
   hardest part; a lab might prefer to receive crystals from the claim
   authors, which makes the test less independent and should be stated in
   the report.
2. Whether the lab can do ZFC and FC magnetization on a 100 um sample, or
   needs a bulk-scale detector.
3. Whether to ask the claim authors for the raw R(T) files and the supporting
   figures first.
