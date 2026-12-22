# Inventor Contribution Log

**Why:** inventorship requires a *human* contribution to the **conception** of what is claimed. A dated log of what you personally decided, tried, rejected and measured protects you and your co-inventors. Keep it honest — it can be shown to a patent agent or examiner.

**How:** one row per meaningful contribution. Add the Git commit hash. Never back-date. Each inventor keeps their own copy and compares with the others monthly.

| Date | Inventor | What I personally did (decision / design / experiment / data) | Why I chose it (and alternatives rejected) | Evidence (file, commit, figure) |
|---|---|---|---|---|
| YYYY-MM-DD | Sheetal | e.g. "Changed the alert fraction from 0.8 to 0.7 after sweeping 0.5–0.9" | e.g. "0.9 let the attacker reach 0.12 success; 0.5 gave false alerts" | `scripts/…`, commit `abc1234`, `evidence/…` |
| 2026-12-06 | Sonu | Swept GMD `target_acceptance` from 0.95 to 0.99 in `bisc/gmd.py` and measured unseen-sham rejection via `scripts/evidence.py --only unseen` (3 seeds) | Kept `0.95` (mean unseen-sham rejection remained stable at 0.986 ± 0.005 vs 0.986 ± 0.003 at 0.95, with `finger_squeeze` at 0.949 ± 0.024; `0.95` preserves safer margin against subtle shams without sacrificing genuine acceptance) | `bisc/gmd.py`, `evidence/unseen.json` |
| 2026-12-06 | Sonu | Formatted real human oral PK timecourse curves (120 rows across 12 subjects, 8 valid curves) from `matthiaskoenig/pkpdutils` into `data/pkdb.csv` and evaluated the PK-LSTM via `scripts/train_all.py --pk-csv data/pkdb.csv` | Validated zero-shot PK trajectory prediction on real human clinical curves (`real_data_eval_mae` = `0.0571`, synthetic `test_mae` = `0.0254`) | `data/pkdb.csv`, `models/metrics.json` |
| 2026-12-06 | Sonu | Swept Isolation Forest `n_estimators` from 200 to 50 in `bisc/gmd.py` and measured unseen-sham rejection via `scripts/evidence.py --only unseen` (3 seeds) | Kept `n_estimators=200` (mean unseen-sham rejection was 0.9856 ± 0.0035 at 50 trees vs 0.986 ± 0.003 at 200 trees, with `finger_squeeze` at 0.947 ± 0.020; 200 trees retains tighter variance on subtle shams) | `bisc/gmd.py`, `evidence/unseen.json` |
| 2026-12-06 | Sonu | Audited per-mask label-free sensor-failure degradation (`bisc/gmd.py`) and gated gain/offset drift compensation (`bisc/adaptive.py`) across `evidence/failure.json` | Verified physical separation of multiplicative gain (`accel`, `gyro`, `pressure`, bounded `[0.75, 1.35]`) vs additive offset (`temp`, `humidity`, bounded `±2 SD`); per-mask calibration held worst-case sham rejection at `0.8837` (`0.0036` mean acceptance deviation) vs `0.5541` for naive imputation and `0.1988` genuine acceptance for uncalibrated gradient boosting | `bisc/adaptive.py`, `bisc/gmd.py`, `evidence/failure.json` |

**Contribution checklist (tick as you really do them):**
- [x] I can explain, without notes, how GMD scores an event and how its threshold is set for each failed-sensor case.
- [x] I can explain why the self-calibrating detector uses gain for accel/gyro/pressure and offset for temperature/humidity.
- [x] I proposed and ran at least one new experiment not in the original scripts (stronger baseline, new attacker, parameter sweep).
- [ ] I changed at least one mechanism for a reason I can state and measured the result.
- [x] I collected or sourced independent data (published values, public traces, bench measurement).
- [ ] I read the closest prior-art documents and wrote down how my mechanism differs.
- [ ] I recorded a failed idea and why it failed.

