# Beginner's Execution Guide — from "I downloaded the zip" to "everything is running"

Written for a B.Pharm graduate who is now in S.Y. MCA. No step assumes you already know the tool. Allow **2–3 hours** the first time (most of it is downloading). Do the steps **in order**. After each step there is a **"You should see…"** line — if you do not see it, go to Part 14.

---

## Part 0 — What you will have at the end

* A **backend** (a program that does the thinking: simulates swallows, detects sham events, predicts drug curves, stores everything) running on your laptop.
* A **dashboard** (a website that talks to the backend) open in your browser, with a pharmacist login and a patient login.
* Trained models and a file of **measured numbers** (`models/metrics.json`) that you will quote in your report.
* Automatic tests (about 30) that prove nothing is broken.
* An **evidence engine** that re-runs every experiment against strong baselines and writes the tables and black-and-white figures your report and patent drawings need.

Everything stays on your laptop. Nothing is uploaded anywhere.

## Part 1 — Words you will meet

| Word | Plain meaning |
|---|---|
| **Terminal / PowerShell** | A window where you type commands instead of clicking. |
| **Folder / "project root"** | The folder `bisc-digital-twin` that contains `README.md`. Almost every command is typed *with this folder open*. |
| **Python virtual environment (`.venv`)** | A private box of Python libraries for this project only, so nothing clashes with other software. |
| **Backend / API** | The server program. "API endpoint" = one URL it answers, e.g. `/api/patients`. |
| **Frontend / dashboard** | The website you look at. It asks the backend for data. |
| **Port** | A numbered door on your laptop. Backend = 8000, dashboard = 5173. |
| **JWT token** | A temporary "pass" the backend gives you after you log in. |
| **Seed / seeded** | Fake demo data created automatically the first time. |
| **Synthetic** | Made by the computer, not measured on real people. All patients here are synthetic. |

## Part 2 — Install the four tools (once)

**Windows 10/11 (macOS notes in brackets).**

1. **Python 3.12** — open python.org → *Downloads* → choose a **3.12.x** Windows installer (64-bit). In the first installer screen **tick "Add python.exe to PATH"**, then *Install Now*. [Mac: use the python.org macOS installer for 3.12.]
   Check: open **PowerShell** (Start → type *PowerShell*) and type `python --version`.
   **You should see:** `Python 3.12.x`. (If it says 3.13/3.14, install 3.12 as well and use `py -3.12` wherever this guide says `python` when creating the environment.)
2. **Node.js 22 LTS** — nodejs.org → the **LTS** button → run installer with defaults. Check: `node --version` → `v22.x.x`, and `npm --version`.
3. **Git** — git-scm.com → download → defaults. Check: `git --version`.
4. **VS Code** — code.visualstudio.com → install. Open it → left bar **Extensions** (four squares) → install **Python**. (Optional: **GitHub Copilot** — free for verified students.)

*(Mac with Homebrew: `brew install python@3.12 node git`.)*

## Part 3 — Unzip and open the project

1. Right-click the zip → **Extract All…** → choose a short path such as `C:\projects\` (avoid OneDrive-synced folders and very long paths).
2. Open VS Code → **File ▸ Open Folder…** → select the folder **`bisc-digital-twin`** (the one that directly contains `README.md`, `backend`, `dashboard`…).
3. Open the terminal inside VS Code: **Terminal ▸ New Terminal**. The prompt should end with `…\bisc-digital-twin>`.

**You should see:** the left panel listing `bisc`, `backend`, `dashboard`, `tests`, `docs`…

**Folder map**

| Folder | What it is |
|---|---|
| `bisc/` | The science code: simulator, **`gmd.py` (label-free detector)**, **`adaptive.py` (self-calibration)**, `benchmarks.py`, PK model, LSTM, digital twin, audit log. **Read `gmd.py` and `adaptive.py` first.** |
| `backend/` | The server (FastAPI): login, simulate, PK, twin, audit, privacy. |
| `dashboard/` | The website (React + D3). |
| `scripts/` | One-command helpers: `train_all.py`, **`evidence.py`**, **`robustness.py`**, `ablation.py`, `export_twin_json.py`. |
| `evidence/` | Created by `evidence.py`: `EVIDENCE.md`, figures `fig1…fig5`, raw JSON. |
| `tests/` | The automatic tests. |
| `firmware/`, `unity/` | Hardware-side code (chip kernel in C; Unity scripts) — later. |
| `aws_lambda/`, `sql/`, `docker-compose.yml` | Cloud pieces — later (Month 7+). |
| `loadtest/` | Load-testing script (k6). |
| `docs/` | This guide, the Patent Playbook, the Provisional Specification Skeleton and the Inventor Contribution Log. |
| `models/`, `data/` | Created files (trained models) and your own datasets go here. |

## Part 4 — Create the Python environment

Type these **one at a time** in the VS Code terminal, pressing Enter after each.

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process Bypass
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
[Mac/Linux: `python3.12 -m venv .venv` · `source .venv/bin/activate` · then the last two lines.]

* After activation the prompt starts with **`(.venv)`**. That means the private box is active. **Every new terminal needs `.venv\Scripts\Activate.ps1` again.**
* `pip install` downloads ~1–2 GB (TensorFlow is big) — **5–15 minutes** is normal.
* In VS Code press **Ctrl+Shift+P** → *Python: Select Interpreter* → choose the one inside `.venv`.

Check everything imported:
```powershell
python -c "import numpy, sklearn, fastapi, tensorflow; print('imports ok')"
```
**You should see:** `imports ok` (TensorFlow may print a few grey info lines first — fine).

## Part 5 — Run the tests (your first success)

```powershell
python -m pytest -q tests
```
**You should see** (after 2–4 minutes): `… passed` with **no failures** and a few yellow *warnings* (ignore them).
If you see *skipped* tests, TensorFlow did not install — see Part 14.

## Part 6 — Configure your private settings

```powershell
copy .env.example .env
```
Open `.env` in VS Code and change:

| Line | What to put |
|---|---|
| `SECRET_KEY=` | run `python -c "import secrets; print(secrets.token_hex(32))"` and paste the long result |
| `DEMO_PASSWORD=` | a password you will remember (8+ characters). It becomes the password of the demo users `pharmacist` and `patient01`. |
| `PHARMACIST_INVITE_CODE=` | any secret phrase (needed to register another pharmacist) |

Leave the rest. **Never upload `.env` anywhere** (it is already in `.gitignore`).
⚠ The demo password is applied **only the first time the database is created**. If you change it later, delete the file `bisc.db` (the app recreates it).

## Part 7 — Train the models and get *your own* numbers

```powershell
python scripts/train_all.py --quick
```
~1–2 minutes. Then, when you are ready for the plan-sized run (50,000 genuine + 5,000 sham events, 10,000 PK curves; ~5–10 minutes):
```powershell
python scripts/train_all.py
python scripts/ablation.py --seeds 5
```
**You should see:** a block of numbers printed, and new files in `models/`: `gmd.joblib` (the detector), `pk_lstm.tflite`, `pk_lstm_mcu.tflite`, `metrics.json`, `ablation.md`, `ablation.csv`; plus `firmware/pk_lstm/pk_lstm_weights.h` updated.

**How to read `models/metrics.json`**

| Field | Meaning |
|---|---|
| `detector.test.sensitivity` | of genuine swallows, the share accepted — set by the label-free operating point (≈ 0.95) |
| `detector.test.specificity` | of sham events, the share correctly rejected (H2 target ≥ 0.93) |
| `detector.test.auc_roc` | overall separation quality (target ≥ 0.97) |
| `detector.single_sensor_auc` | each sensor alone — fusion must beat these |
| `lstm.test_mae` | average error of the predicted drug curve on a 0–1 scale (target < 0.05) |
| `lstm.tflite_exports_kb` | model file sizes (target < 20 KB) |
| `lstm.tflite_vs_keras.max_abs_diff` | how closely the compressed model copies the original |

⚠ These are **measured on simulator data**. In your report write "simulation-validated", never "clinically validated".

### Part 7b — The evidence engine (the numbers behind your patent argument)
```powershell
python scripts/evidence.py --seeds 5         # ~8–12 minutes; run it, go and have tea
python scripts/robustness.py --worlds 8     # ~1–2 minutes: tests whether the result survives wrong assumptions
python scripts/evidence.py --report         # rebuild the report after robustness
```
**You should see:** a new folder `evidence/` with `EVIDENCE.md` and five figures. Open `EVIDENCE.md` in VS Code (right-click → *Open Preview*). The top section lists **technical-effect statements T1–T7** (what works) and **limits L1–L3** (where a baseline wins or an idea did nothing). Read the limits first — they are as important as the wins.

## Part 8 — Start the backend

In the same terminal (venv active):
```powershell
python -m uvicorn backend.app:app --reload --port 8000
```
**You should see:** lines ending with `Application startup complete.` and `Uvicorn running on http://127.0.0.1:8000`. (First start takes ~10–20 s: it creates `bisc.db`, 6 synthetic patients, and trains a quick detector if you have not trained one.)
**Leave this terminal running.** Stop it any time with **Ctrl+C**.

Try it in the browser: open **http://localhost:8000/docs**.
1. Open `POST /api/auth/login` → **Try it out** → body:
   `{"username": "pharmacist", "password": "YOUR_DEMO_PASSWORD"}` → **Execute**.
2. Copy the long `access_token` from the response.
3. Click the green **Authorize** button (top right) → paste the token → *Authorize*.
4. Open `GET /api/patients` → *Try it out* → *Execute*. **You should see** 6 patients.

## Part 9 — Start the dashboard (the website)

Open a **second terminal**: in the terminal panel click the **+** icon. Then:
```powershell
cd dashboard
npm install
npm run dev
```
`npm install` takes 1–2 minutes the first time. **You should see:** `Local: http://localhost:5173/`.
Open **http://localhost:5173** → sign in as **`pharmacist`** + your `DEMO_PASSWORD`.

**Guided tour (do each click once):**

| Tab | Do this | You should see |
|---|---|---|
| **Command Center** | look at the cards | 6 patients. Statuses are seeded relative to the time you first started: Patient 01 *Awaiting dose*, Patient 02 and 06 *Missed dose* (red banner at top), others awaiting. (Schedules use **UTC**; India is UTC+5:30.) |
| **Ingestion Simulator** | choose *Demo Patient 01* → **Trigger normal ingestion** | big green **Verified adherence**, confidence ring, a **Self-calibrating detector** card (static vs production verdict), 5 sensor cards with tiny charts, a bar chart "Why this decision?" |
| (same) | drag **Sensor calibration drift** to 80–100 % and trigger ~10 normal ingestions | the *static* detector starts rejecting genuine swallows; the *self-calibrating* one adapts (gain/offset estimates change). With a very strong drift or an attack a red **Service alert** appears and adaptation freezes; pharmacists can click **Re-anchor device**. |
| (same) | choose a sham type → **Trigger sham event** | usually red **Fraud suspected**. Sometimes the detector is wrong — that is real (see `finger_squeeze`). |
| **Command Center** again | look at Patient 01 | status now **Dose taken** (only if the verdict was *verified*) |
| **Pharmacokinetics** | click *Fasted / Light meal / High-fat meal* | curves shift later with food; dotted red threshold line; one curve per drug in the polypill |
| **GI Digital Twin** | press *Resample*, change meal | a capsule moves through oesophagus → stomach → small intestine → colon; table shows deeper segments lose more packets and drain the battery faster |
| **Audit Log** | **Verify chain integrity** | green "Chain intact" |
| **Privacy & Model** | read | ε-differentially-private counts, a comparison of the detector with each single sensor, and (after you ran `evidence.py`) **benchmark evidence tables** |
| **Scope & Method** | read | the honest scope statement |

Now **Sign out** and sign in as **`patient01`**: you see only your own record and no Audit tab — that is role-based access control.

**Daily routine afterwards:** open the folder in VS Code → terminal 1: activate venv + start backend → terminal 2: `cd dashboard` + `npm run dev`.

## Part 10 — Five small experiments (this is how you actually learn the code)

1. **Change a physiology number.** Open `bisc/simulator.py`, find `"swallow": EventProfile((5.0, 0.8), …` and change the pressure `(500, 75)` to `(300, 75)`. Run `python scripts/ablation.py --seeds 3`. *What changed in the table? Why?*
2. **Add a new sham event.** In `SimParams.profiles` add `"tap": EventProfile(...)`, add it to `fraud_mix`, add the name to `FRAUD_KINDS`. Re-run the tests.
3. **Add a drug archetype.** In `bisc/pk.py` add an entry to `ARCHETYPES` (ka, half-life). The one-hot size changes automatically — retrain with `train_all.py --quick`.
4. **Move the operating point.** In `bisc/gmd.py` the `target_acceptance` default is 0.95 (the share of genuine swallows accepted). Try 0.99 and run the evidence script — sham rejection falls: that is the "false fraud accusation" trade-off in your risk table.
5. **Attack the self-calibration.** In `bisc/benchmarks.py::poisoning` change the attacker's step (`f - 0.01`) or its target (`0.25`) and re-run `python scripts/evidence.py --only poisoning --seeds 3`. Does the alert still fire in time?
6. **Read one API response.** In `/docs` call `POST /api/simulate` with `{"patient_id": "<an id>", "kind": "warm_water_shake"}` and read the `explanation` — it is the data the dashboard bar chart draws.

After each change run `python -m pytest -q tests`. Green = nothing broke. **Write what you did and why in `docs/Inventor_Contribution_Log.md`** — that is your proof that the ideas are yours.

## Part 10b — The three documents to read next
1. `docs/Patent_Playbook.md` — what the evidence says is worth claiming, the law, forms, fees, search plan.
2. `docs/Provisional_Specification_Skeleton.md` — the outline of the patent text you (not the AI) must write.
3. `docs/Inventor_Contribution_Log.md` — keep it from day one.

## Part 11 — Save your work on GitHub (private!)

1. github.com → sign up/in → **New repository** → name `bisc-digital-twin` → choose **Private** → *Create*.
2. In the VS Code terminal (project root):
```powershell
git init
git config user.name "Your Name"
git config user.email "you@example.com"
git add .
git status
```
**Check:** `.env`, `.venv`, `node_modules` and `*.db` must **not** appear in the list. Then:
```powershell
git commit -m "Initial import of BISC project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/bisc-digital-twin.git
git push -u origin main
```
A browser window asks you to sign in once. Commit often (`git add . ; git commit -m "what I changed"`): the dated history is also your **invention record** for the patent. Keep the repo **private** until the provisional patent is filed.

## Part 12 — The optional modules (do later, in this order)

| When | Module | Where to look | Minimum idea |
|---|---|---|---|
| Month 2–3 | Evidence + prior-art search | `scripts/evidence.py`, Patent Playbook §4 | Part 7b; run the search for both claim families |
| Month 3–4 | **Unity 3D twin** | `unity/README.md` | `python scripts/export_twin_json.py`, import scripts into a Unity 6 project |
| Month 5–6 | **Real PK data** | README §9 | export PK-DB data to CSV → `python scripts/train_all.py --pk-csv data/pkdb.csv` |
| Month 5–6 | **Chip kernel** | `firmware/` | build `nrf52840_app` with nRF Connect SDK, or run in Renode; read the printed cycle count |
| Month 7+ | **TimescaleDB** | `docker-compose.yml` | install Docker Desktop → `docker compose up -d` → set `DATABASE_URL` in `.env` |
| Month 7+ | **AWS** | README §10 | DynamoDB table → Lambda (`aws_lambda/handler.py`) → IoT Core rule. Set a $1 billing alert first |
| Month 8+ | **Load test** | `loadtest/k6.js` | install k6 → `k6 run -e PASS="YourDemoPassword" -e VUS=20 loadtest/k6.js` |
| Month 11 | **Security scan** | README §11 | OWASP ZAP baseline against `http://localhost:8000/openapi.json` |

## Part 13 — How this maps to your 12 months

| Months | You do | Evidence you collect |
|---|---|---|
| 0–1 | Parts 2–9; read `bisc/simulator.py`; ownership + private repo (Patent Playbook §5) | tests green; screenshots |
| 1–2 | Calibrate simulator with your cited papers; run ablation | parameter table with citations; `ablation.md` |
| 3–4 | Digital twin (Python + Unity); independent H1 reference table | deviation table vs published values |
| 5–6 | Real PK-DB training; chip kernel on board/Renode | MAE; bytes; ms |
| 7–10 | AWS + TimescaleDB + dashboard polish | working demo, architecture diagram |
| 11–12 | Load, security, coverage; write-up | k6 report, ZAP report, coverage % |

File the **provisional patent around Month 3–5** (Patent Playbook §6), not at the end.

## Part 14 — When something goes wrong

| What you see | Why | Fix |
|---|---|---|
| `python is not recognized` | PATH box not ticked | re-run the Python installer → *Modify* → tick PATH; or use `py -3.12` |
| `running scripts is disabled on this system` | PowerShell policy | `Set-ExecutionPolicy -Scope Process Bypass`, then activate again |
| `pip install` fails / "no matching distribution tensorflow-cpu" | wrong Python version or Intel Mac | use **Python 3.12 on Windows/Apple-silicon Mac**; on Intel Mac use Windows/WSL2 or skip TensorFlow (backend still runs; LSTM/firmware tests skip) |
| `DLL load failed` when importing tensorflow (Windows) | missing runtime | install "Microsoft Visual C++ Redistributable 2015–2022 (x64)" and retry |
| `ModuleNotFoundError: No module named 'bisc'` | wrong folder or venv not active | `cd` to the project root, activate `.venv`, retry |
| `Address already in use` | port 8000 busy | `python -m uvicorn backend.app:app --port 8001` and set `VITE_API_URL=http://localhost:8001` in `dashboard/.env` |
| Dashboard login says *Incorrect username or password* | you changed `DEMO_PASSWORD` after the first start | stop backend, delete `bisc.db`, start again |
| Dashboard says *Not authenticated* after refresh | token lives in memory only | sign in again (by design) |
| Dashboard shows network error | backend not running | start terminal 1 (Part 8) |
| `npm ERR!` during install | old Node | `node --version` must be 22.x; reinstall LTS |
| Tests fail on a slow laptop with timeouts | first TensorFlow import is slow | run again; close other programs |
| Everything is red after editing code | a typo | read the **last** lines of the error; undo your edit (`git restore <file>`) |

## Part 15 — How to describe your results honestly (viva-safe)

* "All results were obtained on **simulator-generated** data; the sham-event profiles are **assumptions** documented in `SimParams`."
* "The detector is trained **without sham labels**; it was compared with supervised gradient boosting/random forest/logistic regression, a one-class SVM, an Isolation Forest and ablated variants over N random seeds (mean ± sd), and the conclusions were stress-tested across random perturbations of the simulator's assumptions."
* "Model size and latency were measured on **[PC / nRF52840]**." (never mix them)
* "The system is a **preclinical software prototype**, not a medical device; clinical use would require hardware, ethics approval and regulatory clearance."
