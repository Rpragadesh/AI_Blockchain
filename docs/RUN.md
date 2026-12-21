# Running ModelSentinel

This guide covers the runtime workflow: starting the chain, deploying and registering,
bootstrapping, running the dashboard, using scripts, and handling offline or stale-anchor
states. Installation is covered in [INSTALL.md](INSTALL.md).

All commands run from the project root unless a step says otherwise.

---

## 1. Startup order

```text
Hardhat node
   └── deploy ModelFingerprintRegistry
          └── bootstrap trusted baseline
                 └── register baseline fingerprint
                        └── run Flask app / scripts / analyses
```

The Flask app boots the local baseline automatically if it is missing, but it never
registers anything on-chain by itself. Registration is an explicit operator action.

### Terminal A — chain

```powershell
cd blockchain
cmd /c "npx hardhat node"
```

Leave the node running. A chain restart discards all deployed contracts and records.

### Terminal B — deploy

```powershell
cd blockchain
cmd /c "npx hardhat run scripts/deploy.js --network localhost"
```

Then, from the project root:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py
```

Register with one of:

```powershell
# Uses an unlocked Hardhat account; no key in .env
cd blockchain
cmd /c "npx hardhat run scripts/register-baseline.js --network localhost"
```

```powershell
# Python/dashboard path; requires an authorized BLOCKCHAIN_PRIVATE_KEY
.\.venv\Scripts\python.exe scripts\bootstrap.py --register
```

### Terminal C — application

```powershell
.\.venv\Scripts\python.exe run.py
```

Open `http://127.0.0.1:5000/` unless `.env` changes the host or port.

---

## 2. Dashboard workflow

### Dashboard (`/`)

Shows baseline readiness, candidate count, audit summary, latest assessment, chain
availability, the active detection thresholds, recent audits, and an agreement-over-time
chart. If bootstrap failed, the error is shown here instead of crashing the page.

### Trusted Baseline (`/baseline`)

Shows the baseline algorithm, artifact hash, fingerprint hash, reference dataset
identity, chain anchor state, and the full canonical fingerprint document.

Controls:

- **Download fingerprint** — the stored canonical document and wrapper.
- **Retrain baseline** — explicit local replacement. It regenerates the baseline and
  demonstration candidates. It does not update the chain. Confirm before using it on a
  registered deployment.
- **Register baseline** — registers the current fingerprint if no record exists.
  Refuses to overwrite a different existing record.
- **Authorized update** — owner-only chain update with a required reason; emits an event
  and increments the on-chain version.

### Candidates (`/candidates`)

Lists registered candidates with their kind, artifact hash, stored fingerprint, and
chain state. The upload panel accepts either:

- a `.json` descriptor file, or
- pasted descriptor JSON.

Not both. The limit is `MAX_UPLOAD_BYTES` (16,384 bytes by default). Example descriptor:

```json
{
  "schema_version": "candidate-spec/1.0",
  "candidate_id": "lab-example-shift",
  "display_name": "Lab example probability shift",
  "description": "Example descriptor using the allow-listed confidence_smoothing mode.",
  "mode": "confidence_smoothing",
  "params": {"blend": 0.25}
}
```

A **Download example** link generates a valid descriptor. Uploads are validated and
built server-side; executable files are rejected. Duplicate IDs are rejected.

Click **Analyze** on a candidate to run the full comparison. The app redirects to the
comparison page for the new audit.

### Comparison (`/comparison/<audit_id>`)

Shows the final assessment and why it was reached: behavioral rules and severities,
metric deltas, prediction mismatches, largest probability shifts, fingerprint
commitments, on-chain verification, audit metadata, and the recorded limitations.

### Audit history (`/audits`)

Searchable/filterable list of analyses with assessment, agreement, chain status, and
candidate. The detail page shows the report summary and export links.

### Reports (`/reports`)

Central export view:

- full JSON report;
- compact CSV summary;
- printable PDF report.

Exports are generated on demand. `scripts/e2e_demo.py --export` also writes CSV/PDF
files next to the JSON reports on disk.

### Blockchain (`/blockchain`)

Shows RPC connectivity, chain ID, contract address, owner, model count, the registered
anchor, whether the local baseline matches it, deployment metadata, recent verification
results, authorized actions, and an independent hash verifier. The refresh button
invalidates the 15-second status cache.

### About (`/about`)

In-product architecture, fingerprint construction, verdict model, security decisions,
limitations, technology stack, and active thresholds.

---

## 3. Assessment behavior to expect

| Situation | Final assessment | What it means |
| --- | --- | --- |
| Exact clone, chain verified | `no_significant_behavioral_difference` | Strongest positive result available |
| Exact behavioral match, chain offline | `no_significant_behavioral_difference` with `blockchain_status: unavailable` | Local comparison only; no on-chain integrity claim |
| Legitimate retraining, no threshold breach, hash changed | `verification_failed` | The anchored hash does not match the new behavior; not proof of an attack |
| Threshold breach, hash mismatch | `verification_failed` (and behavior shows `suspicious_change` in the comparison) | Fingerprint failure takes precedence in the verdict field |
| Threshold breach, hash match | `suspicious_behavioral_change` | Rare: behavior rules fired while the fingerprint stayed identical only if thresholds/config are inconsistent |
| Not registered | Behavioral verdict with `blockchain_status: not_registered` | Register the baseline to enable verification |
| Incomparable fingerprints | `inconclusive` | Schema, model ID, or reference mismatch |

`proof_of_attack` is always `false`. The report explains that a behavioral anomaly is
evidence for review, not attribution.

A legitimate retraining can produce `verification_failed`. That is expected: the chain
anchors one exact fingerprint, not a family of acceptable models. An owner must review
and perform an authorized update to move the anchor.

---

## 4. Command-line tools

### `scripts/bootstrap.py`

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py
```

Creates or validates the reference data, baseline, fingerprint, candidates, and audit DB.
Prints baseline and chain status.

Options:

| Option | Effect |
| --- | --- |
| `--force` | Retrain the baseline and regenerate demonstration candidates |
| `--register` | Register the current baseline fingerprint on-chain |
| `--analyze` | Analyze every registered candidate after bootstrap |
| `--skip-chain` | Do not read or write the chain |
| `--json` | Emit a machine-readable summary |

Examples:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py --skip-chain --json
.\.venv\Scripts\python.exe scripts\bootstrap.py --register --analyze
```

### `scripts/e2e_demo.py`

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py
```

Runs every candidate analysis against the configured environment and prints actual
agreement, probability shift, anomaly count, fingerprint, chain status, assessment, and
report path. It never invents values.

Options:

| Option | Effect |
| --- | --- |
| `--export` | Also write CSV and PDF next to each JSON report |
| `--skip-chain` | Offline local comparison only |
| `--candidate ID` | Restrict to one candidate; repeatable |
| `--json` | Emit a machine-readable summary |

Examples:

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py --export
.\.venv\Scripts\python.exe scripts\e2e_demo.py --skip-chain --candidate baseline-clone
```

### Hardhat scripts

From `blockchain/`:

```powershell
cmd /c "npx hardhat node"
cmd /c "npx hardhat compile"
cmd /c "npx hardhat test"
cmd /c "npx hardhat run scripts/deploy.js --network localhost"
cmd /c "npx hardhat run scripts/register-baseline.js --network localhost"
```

`register-baseline.js` reads the local baseline fingerprint, metadata, and deployment
record. It refuses to overwrite a different existing registration.

---

## 5. HTTP API

GET endpoints are available without a token. State-changing requests require a CSRF
token (session form token or `X-CSRF-Token` header) because the app enforces CSRF on all
`POST`, `PUT`, `PATCH`, and `DELETE` requests.

| Method | Endpoint | Returns |
| --- | --- | --- |
| GET | `/healthz` | Readiness, model ID, bootstrap error, timestamp |
| GET | `/api/dashboard` | Baseline, candidate count, audit summary, latest audit, chain status, thresholds |
| GET | `/api/audits?limit=20` | Audit summaries; limit is clamped to 1–100 |
| GET | `/api/audits/<audit_id>` | Full report or 404 |
| GET | `/api/blockchain/status` | Chain status, record, deployment, anchor match, write-key presence |
| POST | `/api/fingerprint/verify` | Recompute SHA-256 from a supplied canonical document |

### GET examples

```powershell
Invoke-RestMethod http://127.0.0.1:5000/healthz
Invoke-RestMethod http://127.0.0.1:5000/api/dashboard
Invoke-RestMethod "http://127.0.0.1:5000/api/audits?limit=5"
Invoke-RestMethod http://127.0.0.1:5000/api/blockchain/status
```

### Fingerprint verifier payload

```json
{
  "document": {
    "fingerprint_schema": "behavioral-fingerprint/1.0",
    "model_id": "iris-behavioral-classifier"
  },
  "hash": "expected-lowercase-hex-sha256"
}
```

The endpoint canonicalizes the supplied object exactly as the fingerprint module does
and returns `recomputed_hash`, `claimed_hash`, `match`, and the canonical JSON string.
It is an independent recomputation tool, not a signature verification service.

A complete document can be copied from a fingerprint export. A partial document still
hashes deterministically, but will not match a full fingerprint.

---

## 6. Offline operation

The application is designed to run without a chain:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py --skip-chain
.\.venv\Scripts\python.exe scripts\e2e_demo.py --skip-chain
```

In the dashboard, chain status shows `unavailable` and analyses still produce local
behavioral comparisons. Reports record the unavailability and explicitly avoid claiming
on-chain integrity.

To skip verification for a single programmatic analysis:

```python
from fingerprint_ai.config import load_settings
from fingerprint_ai.services import analyze_candidate

settings = load_settings()
report = analyze_candidate(settings, "baseline-clone", verify_on_chain=False)
print(report["final_assessment"]["assessment"])
```

This is the same behavior used by offline tests.

---

## 7. Chain restart and stale anchors

A local Hardhat chain is not persistent. After stopping and restarting it:

1. The old contract address no longer has code.
2. The deployment file may still contain the old address.
3. The application reports `unavailable` (no bytecode at address).

Recovery:

```powershell
cd blockchain
cmd /c "npx hardhat run scripts/deploy.js --network localhost"
cd ..
.\.venv\Scripts\python.exe scripts\bootstrap.py --register
```

A new deployment writes a new address and transaction. The baseline fingerprint can be
the same, but the on-chain record is new. Do not copy old addresses or transaction hashes
into reports from before the restart.

Retraining the baseline without updating the chain intentionally produces a mismatch:
the local trusted hash no longer equals the anchored hash. Use the owner-only update flow
with a reason after review.

---

## 8. Rehearsing in an isolated data directory

To run a second, disposable environment without touching the default `data/` state:

```powershell
$env:FINGERPRINT_DATA_DIR = "data-rehearsal"
.\.venv\Scripts\python.exe scripts\bootstrap.py --skip-chain
.\.venv\Scripts\python.exe scripts\e2e_demo.py --skip-chain --export
.\.venv\Scripts\python.exe run.py
```

Remove the environment variable or open a new terminal to return to the default data
directory. `data-rehearsal/` is generated state and should not be committed.

To point reports elsewhere without changing the rest of the data layout:

```powershell
$env:REPORTS_DIR = "data-rehearsal/reports"
.\.venv\Scripts\python.exe scripts\e2e_demo.py --skip-chain --export
```

---

## 9. Logs and state

The development entry point logs to the console at `INFO` (or `DEBUG` when
`FLASK_DEBUG=1`). Important state:

| Path | Contents |
| --- | --- |
| `data/reference/` | Fixed reference and training CSVs + metadata |
| `data/models/baseline/` | Baseline joblib + metadata |
| `data/models/candidates/` | Candidate joblibs + registry |
| `data/fingerprints/` | Baseline and candidate fingerprint JSON |
| `data/reports/` | Audit JSON and generated CSV/PDF |
| `data/audit.db` | SQLite audit history |
| `blockchain/deployments/localhost.json` | Local address/ABI/deployment tx |

Back up the data directory and `.env` according to your organization's secret-handling
policy. The local chain cannot be backed up by copying a file; it is recreated from
scratch.

The Flask development server is not a production deployment. It has no user
authentication, runs with a local-HTTP cookie policy, and is not designed for concurrent
multi-worker writes. Use a production WSGI server, TLS, authentication, and a shared
database/queue design before exposing it.

---

## 10. Quick reference

```powershell
# chain
cd blockchain
cmd /c "npx hardhat node"

# deploy (second terminal)
cd blockchain
cmd /c "npx hardhat run scripts/deploy.js --network localhost"

# bootstrap + register (project root)
.\.venv\Scripts\python.exe scripts\bootstrap.py
.\.venv\Scripts\python.exe scripts\bootstrap.py --register

# or register with Hardhat
cd blockchain
cmd /c "npx hardhat run scripts/register-baseline.js --network localhost"

# run
cd ..
.\.venv\Scripts\python.exe run.py

# demo + exports
.\.venv\Scripts\python.exe scripts\e2e_demo.py --export

# tests
.\.venv\Scripts\python.exe -m pytest -q
cd blockchain
cmd /c "npx hardhat test"
```
