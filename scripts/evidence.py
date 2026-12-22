"""Evidence engine — runs every benchmark, saves raw JSON, draws B/W-friendly figures and writes
evidence/EVIDENCE.md with a machine-filled technical-effect table.

    python scripts/evidence.py --seeds 5                 # everything (about 6-10 minutes)
    python scripts/evidence.py --seeds 5 --only unseen   # one stage:  unseen plentiful failure drift poisoning gmdabl
    python scripts/evidence.py --report                  # rebuild figures + EVIDENCE.md from saved JSON

Every number comes from simulator-generated data (mean +- sd over seeds). Quote it as such.
"""
import argparse, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from bisc import benchmarks as B

OUT = "evidence"
STAGES = {"unseen": B.unseen_sham, "plentiful": B.plentiful_labels, "failure": B.sensor_failure,
          "drift": B.drift, "poisoning": B.poisoning, "gmdabl": B.gmd_ablation}
HATCH = ["", "//", "\\\\", "xx", "..", "++", "oo"]
GREY = ["#111111", "#555555", "#888888", "#aaaaaa", "#cccccc", "#dddddd", "#eeeeee"]

ap = argparse.ArgumentParser(); ap.add_argument("--seeds", type=int, default=5); ap.add_argument("--only"); ap.add_argument("--report", action="store_true")
a = ap.parse_args()
os.makedirs(OUT, exist_ok=True)
load = lambda n: json.load(open(f"{OUT}/{n}.json")) if os.path.exists(f"{OUT}/{n}.json") else None


def short(n, k=34):
    return n if len(n) <= k else n[:k - 1] + "…"


# ------------------------------------------------------------------ run
if not a.report:
    for name, fn in STAGES.items():
        if a.only and a.only != name:
            continue
        t = time.time(); print(f"[{name}] running with {a.seeds} seeds …", flush=True)
        json.dump(fn(seeds=range(a.seeds)), open(f"{OUT}/{name}.json", "w"), indent=2)
        print(f"[{name}] done in {time.time() - t:.0f}s", flush=True)

# ---------------------------------------------------------------- figures
D = {n: load(n) for n in STAGES}
if D["unseen"]:
    d = D["unseen"]; names = list(d); x = np.arange(len(names))
    fig, ax = plt.subplots(figsize=(10, 5))
    m = [d[n]["mean_over_kinds"]["mean"] for n in names]; s = [d[n]["mean_over_kinds"]["sd"] for n in names]
    w = [d[n]["worst_kind"]["mean"] for n in names]; ws = [d[n]["worst_kind"]["sd"] for n in names]
    ax.bar(x - 0.2, m, 0.4, yerr=s, color=GREY[2], edgecolor="black", hatch="//", label="mean over held-out sham types", capsize=3)
    ax.bar(x + 0.2, w, 0.4, yerr=ws, color=GREY[4], edgecolor="black", hatch="..", label="worst held-out sham type", capsize=3)
    ax.set_xticks(x); ax.set_xticklabels([short(n, 26) for n in names], rotation=28, ha="right", fontsize=8)
    ax.set_ylabel("rejection of an UNSEEN sham type\n(at 95 % genuine acceptance)"); ax.set_ylim(0.3, 1.02); ax.legend(loc="lower left")
    ax.set_title("FIG. 1 — Rejection of unseen sham types"); fig.tight_layout(); fig.savefig(f"{OUT}/fig1_unseen_sham.png", dpi=200); plt.close(fig)
if D["drift"]:
    d = D["drift"]; fig, ax = plt.subplots(figsize=(8, 5)); marks = ["o", "s", "^"]
    for i, (n, v) in enumerate(d.items()):
        g = [q["mean"] for q in v["genuine_acceptance_per_quarter"]]; sd = [q["sd"] for q in v["genuine_acceptance_per_quarter"]]
        ax.errorbar([1, 2, 3, 4], g, yerr=sd, marker=marks[i % 3], color=GREY[i], linestyle=["-", "--", "-."][i % 3], label=short(n, 44), capsize=3)
    ax.axhline(0.95, color="black", linewidth=0.8, linestyle=":"); ax.set_xlabel("quarter of device life (calibration drift grows)"); ax.set_xticks([1, 2, 3, 4])
    ax.set_ylabel("genuine swallows accepted"); ax.set_ylim(0.75, 1.0); ax.legend(fontsize=8, loc="lower left"); ax.set_title("FIG. 2 — Drift compensation")
    fig.tight_layout(); fig.savefig(f"{OUT}/fig2_drift.png", dpi=200); plt.close(fig)
if D["poisoning"]:
    d = D["poisoning"]; names = list(d); x = np.arange(len(names)); fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(x - 0.2, [d[n]["attack_success_probe_accepted"]["mean"] for n in names], 0.4, yerr=[d[n]["attack_success_probe_accepted"]["sd"] for n in names],
           color=GREY[1], edgecolor="black", hatch="xx", label="attack success (low-pressure sham accepted)", capsize=3)
    ax.bar(x + 0.2, [d[n]["genuine_acceptance_after_attack"]["mean"] for n in names], 0.4, yerr=[d[n]["genuine_acceptance_after_attack"]["sd"] for n in names],
           color=GREY[4], edgecolor="black", hatch="..", label="genuine swallows still accepted", capsize=3)
    ax.set_xticks(x); ax.set_xticklabels([short(n, 28) for n in names], rotation=22, ha="right", fontsize=8); ax.set_ylim(0, 1.05); ax.legend(fontsize=8)
    ax.set_title("FIG. 3 — Baseline-poisoning attack"); fig.tight_layout(); fig.savefig(f"{OUT}/fig3_poisoning.png", dpi=200); plt.close(fig)
if D["failure"]:
    d = D["failure"]; fig, ax = plt.subplots(figsize=(10, 5)); mk = ["o", "s", "^", "v"]
    for i, (n, v) in enumerate(d.items()):
        keys = list(v["genuine_acceptance_by_mask"]); ax.plot(range(len(keys)), [v["genuine_acceptance_by_mask"][k] for k in keys], marker=mk[i % 4], color=GREY[i], linestyle=["-", "--", "-.", ":"][i % 4], label=short(n, 56))
    ax.set_xticks(range(len(keys))); ax.set_xticklabels(["none" if k == "()" else "−" + k.strip("(),").replace(" ", "") for k in keys]); ax.axhline(0.95, color="black", linewidth=0.8, linestyle=":")
    ax.set_xlabel("failed sensor(s)  (0 accel, 1 gyro, 2 temp, 3 pressure, 4 humidity)"); ax.set_ylabel("genuine swallows accepted"); ax.set_ylim(0, 1.02); ax.legend(fontsize=7, loc="lower left")
    ax.set_title("FIG. 4 — Operating-point stability under sensor failure"); fig.tight_layout(); fig.savefig(f"{OUT}/fig4_sensor_failure.png", dpi=200); plt.close(fig)
if D["gmdabl"]:
    d = D["gmdabl"]; names = list(d); fig, ax = plt.subplots(figsize=(9, 4.5))
    ax.barh(range(len(names)), [d[n]["sham_rejection_all_kinds"]["mean"] for n in names], xerr=[d[n]["sham_rejection_all_kinds"]["sd"] for n in names], color=GREY[3], edgecolor="black", hatch="//", capsize=3)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=8); ax.set_xlim(0.9, 1.0); ax.set_xlabel("sham rejection at 95 % genuine acceptance"); ax.set_title("FIG. 5 — Detector ingredient ablation")
    fig.tight_layout(); fig.savefig(f"{OUT}/fig5_gmd_ablation.png", dpi=200); plt.close(fig)

# ----------------------------------------------------------------- report
f3 = lambda m: f"{m['mean']:.3f} ± {m['sd']:.3f}"
L = ["# Evidence report (machine-generated)", "",
     f"Generated {time.strftime('%Y-%m-%d %H:%M')} · all data simulator-generated (assumptions in `SimParams`) · mean ± sd over seeds", ""]
tech = []
if D["unseen"]:
    d = D["unseen"]; sup = [n for n in d if "supervised" in n]; best_sup = max(sup, key=lambda n: d[n]["mean_over_kinds"]["mean"])
    g, p = d["GMD (genuine-only, no sham labels)"], d["GMD (literature prior only, no patient data)"]
    L += ["## 1. Rejection of sham types never seen in training (leave-one-sham-type-out, 95 % genuine acceptance)", "", "| Method | mean over held-out types | worst held-out type |", "|---|---|---|"]
    L += [f"| {n} | {f3(v['mean_over_kinds'])} | {f3(v['worst_kind'])} |" for n, v in d.items()]
    L += ["", "![fig1](fig1_unseen_sham.png)", ""]
    tech += [f"**T1 Label-free generalisation:** GMD rejects held-out sham types at {f3(g['mean_over_kinds'])} without any sham label; best supervised baseline ({best_sup}) {f3(d[best_sup]['mean_over_kinds'])}. One-class SVM: {f3(d['One-class SVM']['mean_over_kinds'])}.",
             f"**T2 Zero-patient-data bootstrap:** GMD fitted only from literature means/SDs reaches {f3(p['mean_over_kinds'])} (data-fitted: {f3(g['mean_over_kinds'])})."]
if D["plentiful"]:
    d = D["plentiful"]; L += ["## 2. Honesty case — plentiful labels, every sham type seen", "", "| Method | sham rejection |", "|---|---|"] + [f"| {n} | {f3(v)} |" for n, v in d.items()] + [""]
    tech += ["**Limit L1:** " + "; ".join(f"{n}: {f3(v)}" for n, v in d.items()) + " — with abundant labels a supervised model is at least as good; the claim is for label-scarce / novel-fraud settings."]
if D["failure"]:
    d = D["failure"]; L += ["## 3. Operating-point stability under sensor failure (nominal genuine acceptance 95 %)", "", "| Method | mean abs deviation | worst deviation | worst sham rejection |", "|---|---|---|---|"]
    L += [f"| {n} | {v['mean_abs_acceptance_deviation_from_95pct']:.3f} | {v['worst_abs_acceptance_deviation']:.3f} | {v['worst_sham_rejection']:.3f} |" for n, v in d.items()] + ["", "![fig4](fig4_sensor_failure.png)", ""]
    k = {n: v for n, v in d.items()}
    tech += [f"**T3 Failure-stable operating point:** mean |acceptance − 95 %| = {k['GMD, per-mask label-free thresholds']['mean_abs_acceptance_deviation_from_95pct']:.3f} (per-mask thresholds) vs {k['GMD, naive (impute + single global threshold)']['mean_abs_acceptance_deviation_from_95pct']:.3f} (naive) vs {k['Gradient boosting + masking-augmentation, clean threshold']['mean_abs_acceptance_deviation_from_95pct']:.3f} (supervised, clean threshold).",
             f"**Limit L2:** per-mask calibration applied to gradient boosting gives {k['Gradient boosting + masking-augmentation, per-mask calibrated']['mean_abs_acceptance_deviation_from_95pct']:.3f} — the technique is general, not unique to GMD."]
if D["drift"]:
    d = D["drift"]; L += ["## 4. Calibration drift (genuine acceptance per quarter of device life)", "", "| Variant | Q1 | Q2 | Q3 | Q4 | sham rejected (Q4) | false service alerts |", "|---|---|---|---|---|---|---|"]
    for n, v in d.items():
        gq = v["genuine_acceptance_per_quarter"]; L.append(f"| {n} | " + " | ".join(f"{q['mean']:.3f}" for q in gq) + f" | {v['sham_rejection_per_quarter'][3]['mean']:.3f} | {v['false_service_alert_rate_under_in_spec_drift']:.2f} |")
    L += ["", "![fig2](fig2_drift.png)", ""]
    st = d["static (no self-calibration)"]; pr = d["self-calibrating, bounded + alert-freeze (proposed)"]
    tech += [f"**T4 Drift compensation:** genuine acceptance in the last quarter {pr['genuine_acceptance_per_quarter'][3]['mean']:.3f} (self-calibrating) vs {st['genuine_acceptance_per_quarter'][3]['mean']:.3f} (static); sham rejection {pr['sham_rejection_per_quarter'][3]['mean']:.3f}; false service alerts {pr['false_service_alert_rate_under_in_spec_drift']:.2f}."]
if D["poisoning"]:
    d = D["poisoning"]; L += ["## 5. Baseline-poisoning attack (adaptive attacker)", "", "| Variant | attack success | genuine still accepted | baseline pressure gain | events until service alert |", "|---|---|---|---|---|"]
    for n, v in d.items():
        al = v.get("events_until_service_alert"); L.append(f"| {n} | {f3(v['attack_success_probe_accepted'])} | {f3(v['genuine_acceptance_after_attack'])} | {v['final_pressure_gain_estimate']['mean']:.2f} | {('%.0f' % al['mean']) if al else '—'} |")
    L += ["", "![fig3](fig3_poisoning.png)", ""]
    un = d["self-calibrating, ungated + unbounded"]; pr = d["self-calibrating, bounded + alert-freeze (proposed)"]; gt = d["self-calibrating, gated only"]
    tech += [f"**T5 Poisoning containment:** attack success {pr['attack_success_probe_accepted']['mean']:.3f} (bounded + alert-freeze) vs {un['attack_success_probe_accepted']['mean']:.3f} (ungated, unbounded); service alert after ≈{pr['events_until_service_alert']['mean']:.0f} attacker events." if pr.get('events_until_service_alert') else "**T5:** see table.",
             f"**Limit L3:** gating alone changed nothing (attack success {gt['attack_success_probe_accepted']['mean']:.3f}); a poisoned device is still degraded (genuine acceptance {pr['genuine_acceptance_after_attack']['mean']:.2f}) — the alert + supervised re-anchoring is the defence, not prevention."]
if D["gmdabl"]:
    d = D["gmdabl"]; L += ["## 6. Which GMD ingredients matter (sham rejection at 95 % genuine acceptance)", "", "| Variant | all sham types | shake_dry | drop | warm_water_shake | hand_hold | finger_squeeze |", "|---|---|---|---|---|---|---|"]
    L += [f"| {n} | {f3(v['sham_rejection_all_kinds'])} | " + " | ".join(f"{v['per_kind'][k]['mean']:.3f}" for k in ["shake_dry", "drop", "warm_water_shake", "hand_hold", "finger_squeeze"]) + " |" for n, v in d.items()] + ["", "![fig5](fig5_gmd_ablation.png)", ""]
    tech += ["**T6 Complementary ingredients:** " + "; ".join(f"{n}: {v['sham_rejection_all_kinds']['mean']:.3f}" for n, v in d.items() if n in ("GMD full", "no Isolation Forest (alpha=1)", "Isolation Forest only (alpha=0)", "no humidity-pressure coupling"))]
rob = load("robustness")
if rob:
    L += [f"## 7. Robustness to wrong assumptions ({rob['worlds']} random worlds, sham profiles perturbed ±{int(rob['spread'] * 100)} %)", "", "| Method | mean rejection | worst world | GMD at least as good in … of worlds |", "|---|---|---|---|"]
    for n, v in rob["mean_rejection"].items():
        fr = rob["gmd_at_least_as_good_as_in_fraction_of_worlds"].get(n)
        L.append(f"| {n} | {v:.3f} | {rob['worst_world_rejection'][n]:.3f} | {('%.0f %%' % (100 * fr)) if fr is not None else '—'} |")
    L.append("")
    sup = {n: f for n, f in rob["gmd_at_least_as_good_as_in_fraction_of_worlds"].items() if "supervised" in n}
    tech += ["**T7 Robustness:** across " + str(rob["worlds"]) + " random worlds GMD is at least as good as " + "; ".join(f"{n.split(' (')[0]} in {100 * f:.0f} %" for n, f in sup.items()) + " of worlds; one-class SVM is a tie (" + f"{100 * rob['gmd_at_least_as_good_as_in_fraction_of_worlds']['One-class SVM']:.0f} %)."]
L = L[:4] + ["## Technical-effect statements (auto-filled from the tables below — edit in your own words)", ""] + [f"* {t}" for t in tech] + [""] + L[4:]
open(f"{OUT}/EVIDENCE.md", "w").write("\n".join(L) + "\n")
print("wrote evidence/EVIDENCE.md and figures")
