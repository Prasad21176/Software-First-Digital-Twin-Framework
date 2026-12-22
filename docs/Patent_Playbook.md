# Patent Playbook — turning the BISC project into the strongest patent it can honestly be

*Information, not legal advice. I am not a lawyer or patent agent. Indian law and fees change — every item marked ✔ was checked against a source in September 2026; everything else is practitioner knowledge to **confirm with a registered Indian patent agent** before you rely on it.*

---

## 0. The honest starting point (read this first)

1. **Nobody can promise "the best patent."** What you can build is an application that is **novel (to be proven by YOUR prior-art search), inventive, fully described, backed by measured data, and framed to clear Section 3(k)**.
2. **This final version of the code was re-designed around evidence, not around a story.** I tested every idea against strong baselines (`scripts/evidence.py`, 5 seeds, plus `scripts/robustness.py`: 8 random "worlds" with ±30 % wrong assumptions). Ideas that did nothing were demoted or removed. What survived:

| # | Mechanism (in the code) | Measured technical effect (simulator data) | Honest limit |
|---|---|---|---|
| T1 | **Genuine-Manifold Detector (GMD)** — fitted on genuine swallows only, no sham labels | rejects sham types it never saw at **0.986 ± 0.003** vs supervised gradient boosting 0.950 ± 0.024, random forest 0.977 ± 0.005, logistic regression 0.698 | a one-class SVM scores the same (0.988); with abundant labelled sham data of every type, supervised boosting is slightly better (0.995 vs 0.988) |
| T2 | **Zero-patient-data bootstrap** — GMD fitted from literature means/SDs only | 0.986 ± 0.003, identical to data-fitted | depends on how well the literature values describe real swallows |
| T3 | **Per-sensor-failure label-free thresholds** | genuine-acceptance error under sensor failure **0.004** vs 0.029 (naive) vs 0.211 (supervised, clean threshold) | the same trick applied to gradient boosting gives 0.001 → the *technique* is general |
| T4 | **Self-calibrating detector** (physical model: GAIN drift for accel/gyro/pressure, OFFSET drift for temperature/humidity) | in the last quarter of device life genuine swallows accepted **0.945 vs 0.867** (static), sham rejection stays 0.986, **0 false service alerts** | drift ranges are my assumptions (gain ≤ 18 %, offset ≤ 1 SD) |
| T5 | **Bounded adaptation + service-alert freeze** | an adaptive baseline-poisoning attacker succeeds **0.044** vs **0.179** when adaptation is unbounded; alert after ≈ 564 attacker events | a poisoned device is still degraded (genuine acceptance 0.67) — the defence is detection + supervised re-anchoring, not immunity |
| T6 | **Complementary ingredients** (membership fusion + Isolation Forest + humidity–pressure coupling) | full 0.989 vs no-IF 0.969 vs IF-only 0.972 vs no-coupling 0.982 | coupling's gain is small |
| T7 | **Robustness** | GMD ≥ gradient boosting in 100 % and ≥ random forest in 88 % of random worlds | still simulation, not patients |

   And what did **not** survive: *learned (Fisher) weights* (equal weights are as good), *gating* of updates (no effect on the attack), *re-weighting alone* (needed the per-mask calibration to matter). They are documented, not claimed.
3. **Evidence comes from simulator data.** Examiners and reviewers will ask: "is this just what you built into the simulator?" Your answers: the robustness sweep (T7), the honesty cases (L1–L3), and — the real fix — **independent data** (public wearable/accelerometer traces, published in-vivo ranges, and above all measurements from real hardware later).
4. **Timeline reality:** India publishes at 18 months, the request for examination is due within 31 months, and grant typically takes **3–6 years** ✔.

### ⚠ Inventorship — the most important paragraph in this file
The mechanisms above were **designed and implemented with AI assistance**. Under the revised CRI Guidelines 2025 ✔, AI-*assisted* inventions can be patented, AI-*generated* inventions cannot; **the inventive contribution must be human**. Practically:
* You and Prasad must **understand every mechanism well enough to explain why each design choice was made** and what alternatives failed (the evidence report shows several did).
* **Make your own contribution and record it** (`docs/Inventor_Contribution_Log.md`): choose the flagship claim, redesign a mechanism, run new experiments, change parameters with a stated reason, add your own data. A person who only clicked "run" is not an inventor of that element.
* Do not name yourselves as inventors of something you cannot honestly say you conceived. Discuss this openly with a registered patent agent.
* One-class ("genuine-only") detection and sensor self-calibration are **textbook ideas** — your patentable contribution, if any, is the *specific, non-obvious combination and its measured effect for ingestible adherence verification*, to be established by the prior-art search in §4.

---

## 1. Indian law you must design around

| Rule | What it means for BISC |
|---|---|
| **Novelty** (anywhere in the world) | Anything published, presented, posted or sold *before your filing date* can destroy it — including **your own** GitHub repo, LinkedIn post, conference paper, viva poster or pitch deck. |
| **Inventive step** | The mechanism must not be obvious to a skilled person from existing knowledge. "Combine 5 sensors" or "use an LSTM" alone will be called obvious. |
| **Industrial application** | Usable in industry — device R&D/validation tooling and device-side detection qualify. |
| **Section 3(k)** | "Computer programs per se, mathematical methods, algorithms" are not inventions. You must show a **technical effect / technical contribution**. |
| **Section 3(i)** *(my understanding — confirm)* | Processes for medical/diagnostic/therapeutic treatment of humans are excluded. **Avoid claims whose steps are performed on a patient's body**; claim the device-side computing and the validation system instead. |
| **Sufficiency of disclosure** | A person skilled in the art must be able to reproduce it from your description. |

### Revised CRI Guidelines 2025 — the points that matter to you ✔
* AI/ML/deep-learning inventions can be patentable when they produce a **tangible real-world application with a technical effect**; abstract models are not.
* **AI-generated** inventions (made autonomously by AI) are **not patentable** (AI cannot be an inventor); **AI-assisted** inventions can be, if they meet the normal requirements and show a clear technical contribution.
* **Disclose concretely**: for trained models, state the **dataset** (origin, why it fits the problem, defining statistics), the **architecture**, **training method and parameters**, and **validation metrics / real-world test results**. Vague, speculative claims are rejected.
* If the invention improves how a computing system works, describe **how the algorithm interacts with the hardware** to give a **measurable benefit** (memory, latency, energy, robustness…).

**Design principle:** every claim element should point to (a) a mechanism, (b) a number you measured, (c) the hardware or physical quantity it affects.

---

## 2. What could you claim? Scorecard (after the evidence work)

| Family | What it is | Evidence in this repo | Still needed | Risk |
|---|---|---|---|---|
| **1 — Label-free, failure-aware ingestion verification** | physiology-prior one-class fusion; no sham labels; per-failure-mask thresholds; literature bootstrap | T1, T2, T3, T6, T7 | real/public traces; compare with more baselines (autoencoder, deep SVDD); hardware tie (ms/bytes on nRF52840) | Medium–high: one-class detection is conventional → claim the *combination + measured effect*, not "one-class" |
| **2 — Safe self-calibration** | physical gain/offset drift model, bounded adaptation, service-alert + freeze, supervised re-anchoring, audited | T4, T5 | real sensor-drift data (datasheets/bench tests); stronger attackers; threshold choice study | Medium: self-calibration is known; **spoof-resistant** bounded adaptation with alert-freeze for adherence sensors is the candidate distinguishing point — **search it hard** |
| 3 — Pre-hardware validation twin | Level 2 → Level 3 coupling, link budget per GI segment | qualitative | calibrate vs published in-body path loss; show decision value | Medium–high |
| 4 — Sensor-conditioned PK / polypill curves | `pk.py`, LSTM | synthetic only | real PK-DB data; ablation with/without sensor covariates | Medium–high |
| 5 — Edge kernel | C LSTM ≈ 3 KB | matches Keras 1e-4 | measure on nRF52840 | High (conventional) — supporting only |
| ✗ | dashboards, login, cloud plumbing, audit-log UI | — | — | do **not** claim |

**Recommendation:** make Family 2 the lead (it has the clearest *technical* effect and a security story), Family 1 the second independent family, 3–5 as dependent embodiments. Decide **after** your prior-art search (§4) — if either family is anticipated, switch or narrow.

---

## 3. Evidence you can regenerate (and must extend)

| Command | Produces |
|---|---|
| `python scripts/evidence.py --seeds 5` | `evidence/*.json`, `fig1…fig5` (black-and-white friendly — usable as patent drawings), `EVIDENCE.md` with auto-filled technical-effect statements |
| `python scripts/robustness.py --worlds 8 --spread 0.3` | robustness across wrong assumptions → section 7 of the report |
| `python scripts/ablation.py --seeds 5` | older supervised-fusion ablation (kept as a baseline) |
| `python scripts/train_all.py` | detector, LSTM, C kernel, `metrics.json` |

**Extend it before filing (this is YOUR inventive work):** (a) add stronger baselines (autoencoder, deep SVDD, kNN-novelty); (b) add attackers (replay of recorded genuine features, mimicry); (c) sweep the self-calibration parameters (λ, bounds, alert fraction) and justify the chosen values; (d) bring in **independent data**; (e) measure on hardware. Every extra experiment strengthens inventive-step arguments, and the log of what failed is evidence of non-obviousness.

---

## 4. Prior-art search playbook (do before drafting, repeat before filing)

**Tools (free):** Google Patents (patents.google.com) ✔, Espacenet ✔, IP India InPASS (iprsearch.ipindia.gov.in/PublicSearch/) ✔, WIPO Patentscope ✔, Lens.org; literature: PubMed, IEEE Xplore, Google Scholar.

**Verified classification codes ✔:** `A61B 5/07` Endoradiosondes · `A61B 5/073` Intestinal transmitters · `A61B 5/0002` remote monitoring via telemetry.
**Codes to look up and verify yourself in the CPC scheme (cooperativepatentclassification.org):** medication-management ICT (`G16H 20/…`), recurrent neural networks (`G06N 3/…`), computer-aided design/simulation (`G06F 30/…`), simulation of medical conditions (`G16H 50/…`), capsules (`A61J 3/…`).

**Search strings (combine with the classes above):**
* "ingestible" AND ("digital twin" OR "simulation") AND ("sensor fusion" OR "anomaly")
* "swallowable capsule" AND "path loss" AND ("gastrointestinal transit" OR "tissue depth")
* "ingestion event" AND ("pharmacokinetic" OR "concentration") AND "sensor"
* "multi-drug" OR "polypill" AND "ingestible" AND "absorption"
* "isolation forest" AND ("wearable" OR "ingestible") AND ("spoofing" OR "fraud" OR "tampering")
* "battery life" AND "ingestible" AND ("simulation" OR "model")

**Chase citations** (forward and backward) from patents worth reading first: US8836513B2 *Communication system incorporated in an ingestible product* · US8852172B2 *Ingestible electronic capsule and in vivo drug delivery or diagnostic system* · US8036731B2 *Ingestible pill for diagnosing a gastrointestinal tract* · US11094407 *Electronics miniaturization platform for medication verification and tracking*.

**Keep a search log** (table: date · database · query · hits reviewed · closest documents · why yours differs). Record the 5–10 closest documents with their claim 1 in your own words.

**Two different searches:** *patentability* (is mine new?) and *freedom to operate* (will my future hardware infringe someone?). The galvanic ingestible-event-marker activation used by earlier commercial pills is heavily patented — irrelevant for your software now, relevant if you ever design the chip. Note also that Abilify MyCite's brand has been discontinued in the US, but patents can outlive products.

---

## 5. Ownership, inventorship and disclosure hygiene (do this in week 1)

1. **Who are the inventors?** Only people who contributed to the **conception of the claimed mechanism**. You and Prasad may both qualify; Prof. Salvi is an inventor only if she contributed to the claimed idea (not for supervising). Wrongly naming or omitting inventors can invalidate a patent.
2. **Who is the applicant (owner)?** Check **FAMT's IPR / research policy** (ask the HoD or IPR cell) and any University of Mumbai rule. If the institution is an applicant, the reduced fee needs **Form 28** ✔. Write down, signed by all, how ownership and decisions are shared (a one-page co-ownership agreement).
3. **Keep everything private until the provisional is filed:** private GitHub repo, no public posts, no conference/journal submission, no public talk. For any third-party presentation (e.g. the Pleximus deck) share **synopsis level only**, under a written **NDA**.
4. **The "open-source" promise in your proposal conflicts with patenting.** Public release of the code before filing can destroy novelty, and permissive licences (Apache-2.0 includes an explicit patent grant) give users rights to your patented method. Resolve with your guide: **file first, then publish**, and choose licences deliberately (e.g. open-source the non-patented parts; license the core under terms you control).
5. **India's grace period is narrow** ✔: only for display at a *notified exhibition* or a paper read before a *learned society*, within 12 months, claimed on Form 31 — **do not rely on it.**

---

## 6. When to file: do not wait until Month 12

A provisional lets you fix a date and then keep developing for **12 months — no extension** ✔. Best timing for you: **after** you have (a) the flagship mechanism implemented, (b) ablation evidence that it works, (c) a clean prior-art search — realistically **Month 3–5**. Then the 12-month clock ends around Month 15–17, which fits your project. After filing you may present and publish (the later complete specification keeps the provisional's date for claims fairly based on it) ✔.

**The provisional must be rich:** claims are not required, but **only matter that the provisional describes gets its date** ✔. A thin "concept note" fixes a date only for the concept. Describe the mechanism, equations, flowcharts, parameter tables, experiments and results, and every variant you foresee.

---

## 7. The forms, fees and deadlines ✔ (e-filing, as of Sept 2026)

| Step | Form | Notes |
|---|---|---|
| File provisional | **Form 1** (application) + **Form 2** (provisional spec) | **₹1,600** for natural person / startup / small entity / educational institution; ₹8,000 for others; up to 30 pages; extra sheet ₹160 |
| Reduced fee as institution/startup/small entity | **Form 28** | a natural person (you/Prasad as individuals) does not need it |
| If an agent files | **Form 26** | due within 3 months |
| Complete specification | (same application) | **within 12 months, no extension**; no extra application fee; claims beyond 10 cost ₹320 each (reduced category) |
| Inventorship declaration | **Form 5** | with the complete spec |
| Foreign filings statement | **Form 3** | only if you file abroad |
| Early publication (optional) | **Form 9** | ₹2,500 (reduced) |
| Request for examination | **Form 18** / **18A** (expedited, e.g. recognised startups) | due within **31 months** of the priority/filing date |
| Grace-period claim | **Form 31** | narrow; see §5 |
| Publication | automatic | 18 months from priority |

Renewal fees start in year 3 (use IP India / Intepat fee calculators). **Agent drafting fees are separate** — get 2–3 quotes. The SIPP facilitator scheme last announced an extension to 31 March 2026 ✔ — check whether it is currently open. Abroad: a PCT application can claim the Indian provisional's priority within 12 months ✔; decide that around Month 9 based on funding.

---

## 8. How to write it (structure of the specification)

**Provisional (Form 2):** title (≤15 words suggested ✔) → "The following Specification describes the invention" → field → background (the problem, prior art, its limits) → objects → summary → drawings list → **detailed description** → no claims needed.

**Figures to draw (diagrams.net, free):**
1. System block diagram (simulator → twin → fusion → PK → edge/cloud)
2. Fusion flowchart (membership → weights → consistency → IF → threshold)
3. Level 2 → Level 3 coupling flowchart (position → depth → path loss → RSSI → packet loss → retries → energy)
4. GI-segment timeline for fasted vs fed (gastric delay)
5. Edge inference block diagram (weights in flash, state in RAM)
6. Result plots: ablation bars, ROC curves, battery-life-by-segment, PK curves, measured MCU latency/memory.

**Detailed description must include:** every equation and parameter with values and sources; the dataset(s) — origin, size, why suitable, defining statistics; model architecture and training settings; validation metrics **with** your ablation tables; the hardware tie (microcontroller type, memory, measured latency/energy); alternative embodiments (other sensors, other devices such as patches and pill boxes, other drugs); the best way you currently know to carry it out.

**Claims (complete specification, drafted with your agent).** Typical Indian CRI practice: an independent **method** claim and an independent **system** claim *with concrete hardware/processing elements*, then many dependent claims; avoid claims that are only "a program"/"an algorithm". *Illustrative skeletons only — NOT filing-ready (draft with your agent, after the prior-art search):*

> **Family 2.** 1. A system for verifying ingestion of a dosage form by an ingestible device, comprising: a processor and a memory; a detector configured to compute, from signals of a plurality of sensors of the device, a genuine-ingestion score and to compare it with an acceptance threshold; a calibration module configured to maintain, for each sensor, a gain estimate or an offset estimate and to apply it to the signals before the score is computed, the estimate being updated from signals of events accepted by the detector; wherein each estimate is limited to a bound and the calibration module is configured, when an estimate reaches a predetermined fraction of its bound, to cease updating the estimates and to output a service alert; … [your measured effect, e.g. genuine acceptance maintained at ≥ X % over a drift of Y % while attack success is limited to Z %].
>
> **Family 1.** 1. A computer-implemented method of verifying ingestion, comprising: obtaining a distribution of sensor features of genuine ingestion events without obtaining features of sham events; determining, for each combination of available sensors, an acceptance threshold as a quantile of genuine-event scores computed over that combination, such that a predetermined fraction of genuine events is accepted for every combination; and, upon a sensor becoming unavailable, selecting the threshold associated with the remaining sensors; … [measured effect].

---

## 9. After filing: what the examiner will say and how you prepare

| Likely objection | Prepare |
|---|---|
| Section 3(k) — "just an algorithm" | A one-page **technical effect statement**: which hardware quantity improves, by how much, measured how (e.g. predicts battery life within X %, uses Y bytes, Z ms on nRF52840). |
| Lack of inventive step | A table: closest prior art → difference → measured advantage (your ablation). |
| Insufficient disclosure | Dataset, architecture, parameters, metrics all in the specification (CRI 2025). |
| Section 3(i) | Claims directed to the system/simulation, not to treating or diagnosing a patient. |
| Lack of clarity | Consistent terms; every term defined once. |

---

## 10. Your 90-day action list

**Days 1–7:** read FAMT IPR policy; talk to Prof. Salvi and Prasad; one-page co-ownership/inventorship note; private repo only; start lab notebook; stop any public posting.
**Days 8–30:** prior-art search with the log (§4) for **both** families; read claim 1 of the four patents above; run `scripts/evidence.py` and `scripts/robustness.py`; start `docs/Inventor_Contribution_Log.md`; decide the lead family (§2).
**Days 31–60:** extend the evidence (§3: stronger baselines, attackers, parameter study, independent data); build the independent H1 reference table; first PK-DB run.
**Days 61–90:** measure on nRF52840/Renode; use `evidence/fig*.png` + diagrams.net flowcharts as drawings; write the provisional from `docs/Provisional_Specification_Skeleton.md`; book a registered patent agent for a review session; file the provisional (₹1,600) **before** any publication or external demo; then submit your paper/deck.

---

## 11. Templates

**Invention disclosure (one page):** title · inventors and their specific contribution · problem · closest prior art (3) · your mechanism in 10 lines · measured advantage (numbers + file names) · hardware tie · first date of conception (with evidence) · any disclosures so far (who/when/what) · funding/IP obligations.

**Search log row:** `date | database | exact query | # reviewed | closest doc (no.) | claim 1 gist | how mine differs`

**Evidence row:** `claim element | experiment | script | seed(s) | result mean±sd | where stored`

---

## 12. Who can help (free or low-cost first)

FAMT's HoD / IPR cell → University of Mumbai's IPR cell (if any) → a **registered patent agent** (verify registration on the IP India list; ask for a written fee quote and a sample provisional) → IP India's public guidance pages and the Intepat/other agent blogs for forms and fees. If you later form a startup and obtain DPIIT recognition, reduced fees and expedited examination routes open ✔.
