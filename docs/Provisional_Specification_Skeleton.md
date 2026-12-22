# Provisional Specification — skeleton for YOU to write (Form 2)

*A skeleton, not a draft. The sections marked ✍ are the **conception** — they must be written by the inventors in their own words, with a registered patent agent reviewing. Sections marked 🔧 can be filled mechanically from this repository. Do not file anything until your prior-art search (Patent Playbook §4) is done and the repository has stayed private.*

**Title** (≤ 15 words): ✍ e.g. "System and method for spoof-resistant, self-calibrating verification of ingestion by an ingestible sensor device" — decide after the search.

The following Specification describes the invention.

## 1. Field ✍
One or two sentences: ingestible devices / medication-adherence verification / sensor signal processing.

## 2. Background ✍ (use your own reading; 1 page)
* The adherence problem (cite WHO/Sabaté from your proposal).
* How existing ingestible/adherence sensors verify ingestion (the 3–5 closest documents from your search log), and **their specific limits**: need for labelled fraud data; false rejections as sensors drift; inability to keep a calibrated operating point when a sensor fails; vulnerability of any adaptive scheme to a spoofer.
* State the technical problem in one sentence.

## 3. Objects and summary ✍
Each object = one technical effect you **measured** (take the numbers from `evidence/EVIDENCE.md`, T1–T7, in your own wording):
1. verify ingestion **without sham-event training data**;
2. keep a **constant false-rejection rate** when one or more sensors fail;
3. **compensate sensor drift** while limiting what a malicious user can do to the learned baseline, and **raise a service alert** when compensation nears its bound.
Then a paragraph per independent family (see §8 below).

## 4. Brief description of drawings 🔧
| FIG. | Content | Source |
|---|---|---|
| 1 | System block diagram (sensors → feature extraction → detector → calibration module → verdict/alert → audit) | draw in diagrams.net |
| 2 | Detector flowchart (membership → fusion → coupling → Isolation Forest → per-mask threshold) | draw; match `bisc/gmd.py` |
| 3 | Self-calibration flowchart (compensate → decide → gate? → update with bounds → alert → freeze → supervised reset) | draw; match `bisc/adaptive.py` |
| 4 | Rejection of unseen sham types, methods compared | `evidence/fig1_unseen_sham.png` |
| 5 | Drift compensation over device life | `evidence/fig2_drift.png` |
| 6 | Poisoning attack and containment | `evidence/fig3_poisoning.png` |
| 7 | Operating-point stability under sensor failure | `evidence/fig4_sensor_failure.png` |
| 8 | Ingredient ablation | `evidence/fig5_gmd_ablation.png` |
| 9 | Optional: virtual-device link-budget model; edge inference | `bisc/twin.py`, `firmware/` |

## 5. Detailed description (this is where enablement is won)
For **every** element, give: the equation or rule, symbols, default values **and the range you tested**, and why.

🔧 *Fill from code (keep numbers identical to the code):*
* Features per sensor (`SwallowingSimulator.features`): accelerometer peak (gravity removed), gyroscope peak, temperature step, pressure peak, humidity step.
* Membership: `exp(−½·((x − μ)/(w·σ))²)`, width `w` = 2.5 (tested 1.5, 4.0 — Fig. 8).
* Fusion: mean over available sensors; coupling factor `0.4 + 0.6·min(s_p,1)/max(s_p,s_h)`.
* Isolation Forest: 200 trees, trained on genuine events only; normality = score scaled between the 1st and 99th percentile of genuine training scores.
* Final score: `α·fused + (1 − α)·normality`, α = 0.6.
* Threshold: for each set of available sensors, the (1 − target)-quantile of genuine calibration scores (target = 0.95).
* Self-calibration: gains for accel/gyro/pressure, offsets for temperature/humidity; EMA rate λ = 0.15; per-update slew ≤ 0.02 (gain) / 0.25 σ (offset); bounds [0.75, 1.33] and ±2 σ; alert at 80 % of the bound; freeze on alert; supervised `reset()`.
* Data: how genuine events/priors were obtained, sample sizes, split, seeds (CRI 2025 requires dataset, architecture, training, parameters, metrics).

✍ *Write in your own words:* why each design choice was made, the alternatives you rejected and what the experiments showed (`docs/Inventor_Contribution_Log.md`), the best way you currently know to carry the invention out, and every variant you can foresee:
* other sensors (SpO₂, pH, impedance), other devices (patch, pill-box, wearable);
* other drift models (non-linear, temperature-dependent);
* other bounds/alert rules (rate-based, statistical-test-based);
* other base detectors (autoencoder, deep SVDD);
* hardware realisation (microcontroller, memory, measured latency/energy — **measure it**).

## 6. Experimental results 🔧 + ✍
Paste the tables from `evidence/EVIDENCE.md` (state clearly: simulator-generated, parameters in `SimParams`, mean ± sd over N seeds, baselines used). Add real-data/bench results as soon as you have them. Report limits honestly (L1–L3) — it makes the rest more credible.

## 7. Technical-effect statement ✍ (one page — you will reuse it against a Section 3(k) objection)
Template: *"The [calibration module] improves the [operation of the ingestible verification device] by [measured effect: e.g. maintaining ≥ X % acceptance of genuine ingestion over Y % sensor drift while limiting spoofing success to Z %], compared with [closest prior approach], by interacting with [sensor signals/hardware quantity] as described in FIG. N."*

## 8. Claims (only for the complete specification — draft with the agent)
Independent claims, one per family, each with a hardware/processing tie and the measured effect in dependent claims; see the illustrative skeletons in the Patent Playbook §8. Avoid claims that recite steps performed on a patient's body (Section 3(i)); avoid "computer program" alone (Section 3(k)).

## 9. Abstract ✍ (≤ 150 words)

## Before you file — checklist
- [ ] prior-art search log complete for both families; differences written down
- [ ] inventors and applicant agreed in writing; FAMT policy checked
- [ ] repository private; no public posts/papers/talks; NDA for any third party
- [ ] every number in the text reproducible by a command in this repo (record the commit hash)
- [ ] a registered patent agent has reviewed the text
- [ ] Form 1 + Form 2 (+ Form 28 if the institution applies) ready; fee ₹1,600 e-filing (natural person/student/institution)
