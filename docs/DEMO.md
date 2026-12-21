# Demonstration Guide

This is a presenter's walkthrough for the project:

> **An AI-Based Framework for Detecting Unauthorized Machine Learning Model Changes
> Using Blockchain-Anchored Behavioral Fingerprints**

The demonstration uses a local Hardhat chain, a fixed Iris reference split, a trusted
logistic-regression baseline, five known candidates, and the Flask dashboard. Every
number below was measured locally; the values are not decorative.

---

## 1. The story in one minute

A model's file hash tells you whether a file changed. It does not tell you whether the
model still *behaves* the same, and it cannot separate a legitimate retrain from
manipulation. This project:

1. fixes a small reference dataset;
2. records the trusted model's predictions and probability distributions on it;
3. hashes that behavioral document with SHA-256;
4. anchors the hash in a smart contract;
5. compares candidate models against both the behavior thresholds and the anchored hash;
6. reports evidence with explicit limits and never claims proof of attack.

The demonstration deliberately includes:

- an exact clone (positive control);
- two legitimate retrains (one nearly identical, one behaviorally different);
- a label-rotation tamper;
- a confidence-smoothing tamper that changes **no labels** but changes probabilities.

The last candidate is the key argument: label-only monitoring would report 100%
agreement, while behavioral fingerprinting detects a high-severity shift.

---

## 2. Pre-demo checklist

- [ ] Python environment installed and `requirements.txt` satisfied.
- [ ] `.env` exists with a real `FLASK_SECRET_KEY`.
- [ ] `blockchain/node_modules` installed and contract compiled.
- [ ] Hardhat node running on `127.0.0.1:8545`.
- [ ] Registry deployed; `blockchain/deployments/localhost.json` exists.
- [ ] Baseline bootstrapped; five candidates registered locally.
- [ ] Baseline fingerprint registered on-chain.
- [ ] `python run.py` starts and `/healthz` returns ready.
- [ ] Reports/exports directory writable.
- [ ] Browser at a comfortable zoom; a second terminal visible for commands.

Quick verification:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py
Invoke-RestMethod http://127.0.0.1:5000/healthz
```

Expected: baseline ready, five candidates, chain available, registered hash present, and
anchor match true.

### Verified local values for this run

Use these only if they match what your environment currently shows. A chain restart
changes them.

| Item | Value |
| --- | --- |
| Contract | `0x5FbDB2315678afecb367f032d93F642f64180aa3` |
| Deployment tx | `0x34c520720b7fb7fc5db604ea738563472ee7e5c62b74f2f32910572af0c83e53` |
| Registration tx | `0xaa632d396cbb74a9f54b5e221388818a69a049da59cc967a92225de5a9dc25d8` |
| Registered baseline hash | `0x9028216e5f3cdc5abf2290c4815ad205b0366b9ecd8c9fa30f9deb3c55a933ba` |

---

## 3. Launch sequence

### Terminal A — chain

```powershell
cd blockchain
cmd /c "npx hardhat node"
```

### Terminal B — deploy and bootstrap

```powershell
cd blockchain
cmd /c "npx hardhat run scripts/deploy.js --network localhost"
cd ..
.\.venv\Scripts\python.exe scripts\bootstrap.py
```

Register if this is a fresh chain:

```powershell
cd blockchain
cmd /c "npx hardhat run scripts/register-baseline.js --network localhost"
```

### Terminal C — app

```powershell
.\.venv\Scripts\python.exe run.py
```

Open `http://127.0.0.1:5000/`.

Alternative: run the full analysis and exports before presenting, so the audit history is
populated:

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py --export
```

---

## 4. Guided tour

### Stop 1 — Dashboard (`/`)

Point out:

- baseline ready, model ID, algorithm;
- five candidates;
- audit summary and latest assessment;
- chain availability;
- active thresholds: 95% agreement, 0.15 mean TV, 0.50 max difference, 0.05 accuracy
  drop;
- the agreement-over-time chart.

Talking point: the thresholds are explicit policy, not an opaque model. The dashboard
shows both behavioral and chain state rather than a single "safe/unsafe" light.

### Stop 2 — Trusted Baseline (`/baseline`)

Show:

- reference dataset ID, row count (45), SHA-256, random seed 42;
- baseline artifact SHA-256;
- baseline fingerprint hash;
- full canonical fingerprint document (predictions, probabilities, metrics);
- chain anchor state.

Talking point: the fingerprint is a hash of behavior on fixed inputs, not a hash of the
weight file. The artifact hash is recorded separately. A different model with the same
behavior on these inputs gets the same fingerprint by design.

### Stop 3 — Blockchain (`/blockchain`)

Show:

- RPC URL, chain ID 31337, contract address, owner, model count;
- the registered hash and anchor-match state;
- deployment record: address, deployer, transaction, block;
- recent verification results;
- the independent hash verifier.

Talking point: the contract stores a raw `bytes32` SHA-256 digest. It rejects duplicate
registration, restricts new registrations to the owner/registrars, and restricts updates
to the owner with a reason and an old/new-hash event.

Important caveat to state aloud: a local Hardhat chain is a development environment, not
a decentralized production ledger.

### Stop 4 — Candidates (`/candidates`)

Show the five candidates and their kinds:

| Candidate | Kind | Purpose |
| --- | --- | --- |
| `baseline-clone` | clone | Positive control: identical artifact behavior |
| `retrained-c100` | retrained | Legitimate, nearly identical behavior |
| `retrained-tree` | retrained | Legitimate algorithm change, different behavior |
| `tampered-confidence` | simulated tamper | Labels unchanged, probabilities shifted |
| `tampered-label-shift` | simulated tamper | Labels and probabilities changed |

Open the upload panel briefly. Explain the security boundary: only JSON descriptors are
accepted; the server builds the artifact from an allow-list. No Python, pickle, or joblib
uploads.

### Stop 5 — Analyze the clone

Click **Analyze** on `baseline-clone`.

Expected:

- 100.00% agreement, zero mismatches;
- mean TV shift 0.0000;
- no behavioral anomalies;
- chain `verified`;
- assessment `no_significant_behavioral_difference`.

This is the strongest positive result the system can produce.

### Stop 6 — Analyze the probability tamper

Click **Analyze** on `tampered-confidence`.

Expected:

- 100.00% label agreement, zero mismatches;
- mean TV shift 0.1849;
- one high-severity `mean_probability_shift`;
- chain `mismatch`;
- assessment `verification_failed`.

Talking point: a label-only monitor sees a perfect model. The fingerprint sees the
probability manipulation. The final verdict is `verification_failed` because the
anchored hash no longer matches; the behavioral comparison explains why the change is
suspicious.

### Stop 7 — Analyze the legitimate retrain

Click **Analyze** on `retrained-c100`.

Expected:

- 97.78% agreement, one mismatch;
- mean TV shift 0.1117;
- no behavioral anomaly under the default thresholds;
- chain `mismatch`;
- assessment `verification_failed`.

This is the honesty moment. A legitimate retrain can fail fingerprint verification. The
system does not call it an attack; it says the anchored exact behavior changed and
requires review/authorized update.

### Stop 8 — Analyze the label tamper and tree

`tampered-label-shift`:

- 82.22% agreement, 8 mismatches;
- mean TV 0.1507;
- four anomalies, high severity;
- `verification_failed`.

`retrained-tree`:

- 93.33% agreement, 3 mismatches;
- mean TV 0.1422;
- two medium anomalies;
- `verification_failed`.

Point out that the tree is a legitimate alternative algorithm, yet it exceeds behavioral
thresholds. Context and provenance matter. The framework surfaces evidence; humans
decide whether the change is authorized.

### Stop 9 — Comparison detail

Open one comparison page and walk through:

- final assessment and explanation;
- metric deltas;
- anomaly table with exact value and threshold;
- prediction mismatch rows;
- largest probability shifts;
- baseline/candidate/registered hashes;
- audit trail and limitations.

### Stop 10 — Reports and exports

Open `/reports` and download JSON, CSV, and PDF for one audit. Show that the report
contains:

- environment versions;
- dataset/artifact/fingerprint hashes;
- thresholds;
- chain status and registration transaction;
- both full canonical fingerprints;
- scope and limitations.

Pre-generated files from the demo are under `data/reports/`.

---

## 5. Optional interactions

### Upload a safe descriptor

1. Download the example descriptor from the Candidates page.
2. Optionally change the ID and `blend`.
3. Upload it and analyze it.

Expected: a server-built candidate with its own artifact hash and fingerprint. The result
depends on the blend and thresholds; do not pre-announce a number.

### Offline demonstration

Stop the Hardhat node (or use `--skip-chain`):

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py --skip-chain
```

Show that behavioral analysis still works while the chain status is `unavailable` and the
report explicitly makes no on-chain claim.

### Stale-anchor demonstration (disposable environments only)

On a throwaway setup:

1. Note the registered hash.
2. Retrain the local baseline from the UI.
3. Return to the Blockchain page: the anchor is now a mismatch.
4. Explain that the app did not silently overwrite the trusted anchor.

Do not do this on a setup whose evidence you want to keep.

---

## 6. Actual measured results

| Candidate | Agreement | Mismatches | Mean TV | Anomalies | Chain | Assessment |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `baseline-clone` | 100.00% | 0 | 0.0000 | 0 | `verified` | `no_significant_behavioral_difference` |
| `retrained-c100` | 97.78% | 1 | 0.1117 | 0 | `mismatch` | `verification_failed` |
| `retrained-tree` | 93.33% | 3 | 0.1422 | 2 | `mismatch` | `verification_failed` |
| `tampered-confidence` | 100.00% | 0 | 0.1849 | 1 | `mismatch` | `verification_failed` |
| `tampered-label-shift` | 82.22% | 8 | 0.1507 | 4 | `mismatch` | `verification_failed` |

Baseline accuracy: 0.911111; macro precision: 0.915535; macro recall: 0.911111; macro
F1: 0.910714.

If your local run differs, report your actual values. Do not present the table above as a
live result after changing the baseline, reference data, thresholds, or candidate set.

---

## 7. Talking points that matter

### Behavioral versus weight-level identity

- A weight hash answers "is this the same file?"
- A behavioral fingerprint answers "does this model do the same thing on these inputs?"
- The project records both, but only the behavioral document is anchored.
- Identical behavior on the reference set does not prove identical weights or identical
  behavior elsewhere.

### Why probabilities matter

- Label-only monitoring misses confidence manipulation.
- The confidence tamper keeps 100% label agreement and still triggers a high-severity
  probability rule.
- The report shows labels and distributions, not just accuracy.

### Why the chain alone is not enough

- The chain proves a hash was recorded and later matched.
- It does not decide whether the behavior change is acceptable.
- It does not protect a compromised local host, reference set, or owner key.
- The local Hardhat chain is a demonstration, not a production trust root.

### Why `proof_of_attack` is always false

- A behavioral difference can be legitimate retraining, a new algorithm, preprocessing
  drift, or tampering.
- The system reports evidence, severity, and integrity status.
- Attribution requires provenance, access logs, approvals, and human review.

### Fixed-reference limitation

- The 45-row Iris reference set is small and public.
- An adversarial model could behave correctly on it and maliciously elsewhere.
- This is a fundamental limitation of any fixed probe suite, not a bug hidden by the
  demo.

### Security boundary

- Uploads are JSON descriptors, not code.
- The server builds candidates itself and records hashes.
- Artifacts are hash-checked before load.
- CSRF, CSP, upload limits, path containment, and owner/registrar checks are implemented.
- There is no user authentication in the demo; run locally.

---

## 8. If something fails during the demo

| Symptom | Quick response |
| --- | --- |
| Chain badge `unavailable` | Check the node and deployment; continue offline and explain graceful degradation |
| Baseline not ready | Run `scripts/bootstrap.py`; read the error |
| Registration fails | Check owner/registrar and duplicate record; do not overwrite |
| Analysis fails | Read the console traceback and the safe flash message |
| Export missing | Use the Reports page; rerun `e2e_demo.py --export` |
| Values differ from this guide | Say so and use the live values; do not invent numbers |

The full diagnostic guide is [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

---

## 9. Three-minute version

1. Show the dashboard and the active thresholds.
2. Show the baseline fingerprint hash and the on-chain registered hash.
3. Analyze `baseline-clone`: 100%, verified, no significant difference.
4. Analyze `tampered-confidence`: 100% labels, but high probability shift and
   `verification_failed`.
5. State the three distinctions: behavioral anomaly, fingerprint mismatch, proof of
   attack. This system reports the first two and never claims the third.
6. Close with the fixed-reference limitation and the production hardening path.

---

## 10. Evidence checklist

After the demo, you should be able to show:

- [ ] a baseline fingerprint JSON with its canonical document and hash;
- [ ] a contract address and deployment transaction from the running chain;
- [ ] a registration transaction and the registered hash;
- [ ] a verified clone audit;
- [ ] a label-preserving probability tamper with a high-severity anomaly;
- [ ] a legitimate retrain with no behavioral anomaly but `verification_failed`;
- [ ] JSON/CSV/PDF exports;
- [ ] the explicit limitations in the report and UI.

Do not claim more than those artifacts support.
