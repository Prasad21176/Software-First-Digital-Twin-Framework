# BISC — Software-First Digital Twin Framework (working code)

Preclinical, **in-silico** research code for the MCA project *"Software-First Digital Twin Framework for an Ingestible
Sensor System: Improving Medication Adherence and Personalised Pharmacokinetics"*. Not a medical device. All patients are synthetic.

## 0. What is in the box — and what was actually verified

| Part | Folder | Verified how |
|---|---|---|
| Multi-sensor simulator (5 sensors, 1 genuine + 5 sham event types) | `bisc/simulator.py` | pytest |
| **Genuine-Manifold Detector** (label-free, mask-aware, literature-prior bootstrap) | `bisc/gmd.py` | pytest + benchmarks |
| **Self-calibrating detector** (physical drift model, bounded adaptation, service alert + freeze) | `bisc/adaptive.py` | pytest + benchmarks |
| Benchmarks + evidence engine + robustness sweep | `bisc/benchmarks.py`, `scripts/evidence.py`, `scripts/robustness.py` | run, 5 seeds |
| Supervised fusion baseline (kept for comparison) | `bisc/fusion.py` | pytest |
| PK generator (Bateman model), polypill curves, PK-DB CSV loader | `bisc/pk.py` | pytest |
| LSTM + TFLite export + Optuna | `bisc/lstm_model.py` | pytest (trains, exports, compares) |
| 3-level GI digital twin (Level 2 motion → Level 3 BLE/battery) | `bisc/twin.py` | pytest |
| Hash-chained audit log | `bisc/audit.py` | pytest (tamper detection) |
| FastAPI backend (bcrypt + JWT, roles, simulate, PK, twin, audit, DP stats) | `backend/` | pytest (TestClient) + **k6 load test** |
| React + D3 dashboard (7 tabs) | `dashboard/` | build + Vitest + **end-to-end test against the live backend** |
| AWS Lambda (IoT Core → DynamoDB) | `aws_lambda/` | pytest with `moto` (mocked AWS — not real AWS) |
| Portable C LSTM kernel for the nRF52840 | `firmware/pk_lstm/` | compiled with gcc; output matches Keras to 1e-4 |
| Zephyr app, Unity scripts, TimescaleDB compose, SQL | `firmware/nrf52840_app/`, `unity/`, `docker-compose.yml`, `sql/` | **NOT tested here** (no board / Unity / Docker) |
| CI, k6 script | `.github/`, `loadtest/` | k6 ran for real (20 users); CI file untested on GitHub |

Run `python -m pytest -q tests --cov=bisc --cov=backend --cov=aws_lambda` → 22 tests; measured coverage in my run was **90 %** (not 99 %).

## 1. Install the tools (once)

| Tool | Get it | Why |
|---|---|---|
| Python **3.12** | python.org/downloads (tick *Add to PATH*) | backend + ML |
| Node.js **22 LTS** | nodejs.org | dashboard |
| Git | git-scm.com | version control |
| VS Code | code.visualstudio.com — extensions: *Python*, *Pylance*, *ESLint*, *GitHub Copilot* | editor |
| Docker Desktop (optional) | docker.com | TimescaleDB, OWASP ZAP |
| k6 (optional) | k6.io → Get started → installation | load tests |
| Unity 6 LTS (optional) | unity.com/download (Unity Hub → Personal) | 3D twin |
| nRF Connect SDK + Renode (optional) | nordicsemi.com / renode.io | firmware |

## 2. Open the project

Unzip `bisc-digital-twin.zip` (the beginner guide is in `docs/Noob_Execution_Guide.md`, the patent playbook in `docs/Patent_Playbook.md`) → VS Code → **File ▸ Open Folder** → select `bisc-digital-twin`.
Open the built-in terminal (**Terminal ▸ New Terminal**). Every command below is typed there.

## 3. Python environment

macOS / Linux:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
Windows PowerShell:
```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
If `tensorflow-cpu` will not install on your machine, use WSL2 (Windows) — or skip it: the backend falls back to the analytic PK model and only the LSTM/firmware tests/scripts need TensorFlow.

## 4. Configure

```bash
cp .env.example .env        # Windows: copy .env.example .env
```
Edit `.env`: set `SECRET_KEY` (`python -c "import secrets;print(secrets.token_hex(32))"`), `DEMO_PASSWORD`, `PHARMACIST_INVITE_CODE`.

## 5. Run the tests (do this first — 1 minute)

```bash
python -m pytest -q tests
```

## 6. Train the models and record YOUR measured numbers

```bash
python scripts/train_all.py --quick     # ~1 min smoke run
python scripts/train_all.py             # plan-sized run (50,000 genuine + 5,000 sham; 10,000 PK profiles)
python scripts/train_all.py --tune      # + Optuna search
python scripts/evidence.py --seeds 5    # ALL benchmarks -> evidence/EVIDENCE.md + fig1..fig5 (patent/H2 evidence)
python scripts/robustness.py --worlds 8 # do the conclusions survive wrong simulator assumptions?
python scripts/ablation.py --seeds 5    # older supervised-fusion ablation (baseline)
```
Writes `models/gmd.joblib`, `models/pk_lstm.tflite`, `models/pk_lstm_mcu.tflite`, `firmware/pk_lstm/pk_lstm_weights.h`
and **`models/metrics.json`** — the file your Results chapter must quote. Every number there is measured on simulator data.

## 7. Run the backend

```bash
python -m uvicorn backend.app:app --reload --port 8000
```
Open http://localhost:8000/docs (interactive API). On first start it creates the SQLite DB, 6 synthetic patients and two accounts:
`pharmacist` and `patient01` (password = `DEMO_PASSWORD`).

## 8. Run the dashboard (second terminal)

```bash
cd dashboard
npm install
npm run dev
```
Open http://localhost:5173 and sign in as `pharmacist`. Tabs: **Command Center** (patients, adherence, missed-dose alerts) →
**Ingestion Simulator** (normal / sham events, live sensor cards, verdict, explainable-AI bars) → **Pharmacokinetics**
(per-drug curves, warning threshold, meal effect) → **GI Digital Twin** (capsule transit + Level-3 link budget) →
**Audit Log** (verify the hash chain) → **Privacy & Model** (ε-DP counts, fusion-vs-single-sensor AUC) → **Scope & Method**.
Sign in as `patient01` to see the role-based view (own record only).

Production build: `npm run build` (output in `dashboard/dist`).
Dashboard end-to-end test (backend must be running; use your `DEMO_PASSWORD`):
* PowerShell: `$env:E2E_PASSWORD="YourDemoPassword"; $env:VITE_API_URL="http://localhost:8000"; npm run test:e2e`
* macOS/Linux: `E2E_PASSWORD='YourDemoPassword' VITE_API_URL=http://localhost:8000 npm run test:e2e`

## 9. Datasets — where each one plugs in

| Dataset | Use | How to connect |
|---|---|---|
| **Literature values** (refs 1, 3, 4, 6) | calibrate the simulator and twin | edit `SimParams` in `bisc/simulator.py` and `TwinParams` in `bisc/twin.py`; write every value + citation in your methodology |
| **PK-DB** (pk-db.com) | real concentration–time curves for the LSTM | export to a CSV with columns `subject_id,drug,time_h,concentration,age,weight_kg,fed` → `python scripts/train_all.py --pk-csv data/pkdb.csv` (adds real-data MAE to `metrics.json`) |
| **DrugBank** (academic licence) | drug identity/ATC/metadata for the polypill component table | map drug names to `ARCHETYPES` keys in `bisc/pk.py` (extend with real ka/half-life values you cite) |
| **Kaggle / MIMIC-IV** | fallback or extra PK/clinical context | same CSV loader; state which one you actually used |
| **Your D-RAM output** (OpenFDA/RxNorm/SIDER) | the "drug-repurposing" tab (stretch) | expose a read-only endpoint in `backend/app.py` that serves your ranked candidates, add a tab in `dashboard/src` |

The default PK data are **synthetic Bateman curves for illustrative drug classes** — fine for building and testing, not for claims about real drugs.

## 10. Connect the apps and tools

**Dashboard ↔ backend:** automatic in development (`vite.config.js` proxies `/api` to port 8000). For a deployed site set `VITE_API_URL` in `dashboard/.env` and `CORS_ORIGINS` in `.env`.

**Backend ↔ TimescaleDB:** `docker compose up -d`, then in `.env` set `DATABASE_URL=postgresql+psycopg2://bisc:bisc@localhost:5432/bisc` and restart the backend — it creates the tables and tries `create_hypertable` on `sensor_readings`. (`sql/schema.sql` shows the same schema.)

**AWS (do this in Month 7+, mind the free-plan expiry):**
1. DynamoDB → create table `bisc_sensor_readings`, partition key `chip_uid` (String), sort key `ts_ms` (Number).
2. Lambda → create function (Python 3.12) → paste/upload `aws_lambda/handler.py` (handler `handler.lambda_handler`) → env var `TABLE_NAME=bisc_sensor_readings` → give its role `dynamodb:PutItem` on that table.
3. IoT Core → Message routing → rule with SQL `SELECT *, timestamp() AS ts_ms FROM 'bisc/+/telemetry'` → action *Lambda* → your function.
4. Test: IoT Core ▸ MQTT test client ▸ publish to `bisc/0x7F3901/telemetry` the JSON `{"chip_uid":"0x7F3901","accel_g":5.04,"gyro_dps":181.2,"temp_delta_c":0.69,"pressure_pa":512,"humidity_delta":24.8}` → a row appears in DynamoDB.
5. Set a billing alert at ~$1 first. The FastAPI backend is not wired to AWS by default — it is the local/prototype path; deciding how the two meet (e.g. Lambda → API) is an architecture choice to document.

**Unity ↔ twin ↔ dashboard:** see `unity/README.md` (export `twin.json`, play in Unity, optional WebGL iframe via `VITE_UNITY_URL`).

**Firmware (nRF52840):** `train_all.py` writes `firmware/pk_lstm/pk_lstm_weights.h`; build `firmware/nrf52840_app` with nRF Connect SDK (`west build -b nrf52840dk/nrf52840 firmware/nrf52840_app`), read the printed cycle count over serial. To check on the PC first: `gcc -O2 -Ifirmware/pk_lstm firmware/pk_lstm/pk_lstm.c firmware/pk_lstm/host_test.c -o host_test -lm`.

## 11. Testing and security (run continuously)

| What | Command |
|---|---|
| Python unit/integration | `python -m pytest -q tests --cov=bisc --cov=backend --cov=aws_lambda` |
| Dashboard unit | `cd dashboard && npm test` |
| Load test (start the backend first) | `k6 run -e PASS='YourDemoPassword' -e VUS=20 loadtest/k6.js` |
| Security scan (OWASP ZAP, needs Docker) | `docker run --rm -t ghcr.io/zaproxy/zaproxy:stable zap-api-scan.py -t http://host.docker.internal:8000/openapi.json -f openapi` |
| CI | push to GitHub — `.github/workflows/test.yml` runs everything |

## 12. Objectives → code → what to measure

| Objective / hypothesis | Code | Evidence to collect |
|---|---|---|
| 1 Simulation engine | `bisc/simulator.py` | parameter table + citations |
| 2 / **H2** fusion detector | `bisc/fusion.py`, `/api/model/info`, `scripts/ablation.py` | sensitivity, specificity, AUC; fused vs each single sensor vs IF-only (`metrics.json`); ablation table (`ablation.md`) |
| 3 / **H1** digital twin | `bisc/twin.py`, Unity | deviation vs **independent** published values (see caveats) |
| 4 / **H3** LSTM | `bisc/lstm_model.py`, `firmware/` | MAE, model size, **on-board** latency |
| 5 cloud + dashboards | `backend/`, `dashboard/`, `aws_lambda/` | working demo, screenshots |
| 6 / **H4** reuse | `bisc/*` are device-independent | measure the new-code % when adapting to a pillbox/patch |
| 7 testing | `tests/`, `loadtest/` | coverage %, k6 report, ZAP report |

## 13. Read this before you quote any result

1. **Simulation-validated only.** All accuracy comes from data generated by assumptions in `SimParams` (the sham-event profiles are *my* assumptions). `scripts/robustness.py` perturbs them (±30 %) to show the conclusions are not an accident of one setting — but only real data or hardware can settle it.
2. **The final detector is label-free by design** (`bisc/gmd.py`): it is fitted and calibrated on *genuine* swallows only. Labels are used only to *evaluate*. Measured (5 seeds): rejection of sham types never seen in training 0.986 ± 0.003 vs supervised gradient boosting 0.950, random forest 0.977, logistic regression 0.698; a one-class SVM ties (0.988); with abundant labels of every sham type a supervised model is slightly better (0.995 vs 0.988).
3. **Self-calibration** (`bisc/adaptive.py`): last-quarter genuine acceptance 0.945 vs 0.867 for a static detector under in-spec drift; an adaptive attacker succeeds 0.044 with bounds + alert-freeze vs 0.179 without. A poisoned device is still degraded — the defence is the service alert and supervised re-anchoring. Gating updates did **not** help and is off by default.
4. **Regenerate your own numbers** with `python scripts/evidence.py --seeds 5`; do not cite mine.
5. **H1 check is circular by default.** `h1_fidelity` compares the simulator to the numbers that parameterise it. Pass an *independent* reference table from other in-vivo studies.
6. **TFLite ≠ MCU-ready.** The Keras→TFLite LSTM export uses a `WHILE` op that TensorFlow Lite Micro may not support; the dynamic-range model is not a TFLM format. `firmware/pk_lstm` (plain C, ≈3 KB weights, matches Keras to 1e-4) avoids this. Define a tolerance instead of "matches exactly".
7. **PC latency is not nRF52840 latency** (the kernel needs ≈33,000 multiply-accumulates; measure the time on the board or Renode).
8. **Audit log = tamper-evident hash chain**, not a blockchain network. **HIPAA/GDPR "ready"** is an architecture goal, not a compliance claim.
9. **Per-device calibration state is held in memory** (lost on backend restart) — persisting it in the database is a documented next step.
10. **100,000 concurrent users** is not testable on a laptop. My k6 run: 20 users, SQLite, one process → p95 ≈ 740 ms, 0 % errors (after fixing a thread-safety bug the test exposed).
11. **Inventorship.** This code was designed and written with AI assistance. A patent needs *human* conception: study it, extend it, run your own experiments and keep `docs/Inventor_Contribution_Log.md`. Take claims drafting to a registered patent agent.

## 14. Troubleshooting

* `ModuleNotFoundError: bisc` → run commands from the project root with the venv active.
* Dashboard shows "Not authenticated" → backend not running, wrong password, or token expired (tokens live in memory; reload = sign in again).
* Port busy → `python -m uvicorn backend.app:app --port 8001` and set `VITE_API_URL` / the proxy target.
* Reset all demo data → stop the backend, delete `bisc.db`, start again.
