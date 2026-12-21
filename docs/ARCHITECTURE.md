# Architecture and Threat Model

This document describes how ModelSentinel is put together, what each component trusts,
and where the design stops short of a production integrity system. It is intentionally
specific: the framework's value depends on being honest about what a behavioral
fingerprint and a blockchain anchor can and cannot establish.

---

## 1. Design goals

1. **Behavioral identity.** Represent a model by what it does on a fixed, hashed
   reference dataset rather than by a mutable file name or opaque artifact.
2. **Deterministic commitments.** Produce the same fingerprint for the same behavior on
   the same reference data, across processes and runs.
3. **Tamper evidence.** Anchor the trusted fingerprint hash in a smart contract with
   access control and an auditable event history.
4. **Bounded claims.** Separate behavioral anomaly, fingerprint mismatch, verification
   failure, and proof of attack. Never silently upgrade one into another.
5. **Safe handling of untrusted input.** Candidate uploads must not become arbitrary
   code execution or deserialization attacks.
6. **Graceful degradation.** A missing blockchain must not prevent local comparison, and
   it must be visible that no on-chain integrity claim was made.
7. **Reproducibility.** Pin dependencies and record environment, dataset, artifact, and
   threshold metadata in reports.

Non-goals: proving malicious intent, protecting against a compromised host, providing a
production public-chain deployment, or detecting backdoors that do not alter behavior on
the fixed reference inputs.

---

## 2. Component map

| Component | Location | Responsibility |
| --- | --- | --- |
| Configuration | `fingerprint_ai/config.py` | Resolve env vars and project-relative paths; hold thresholds, secrets, chain config |
| Dataset | `fingerprint_ai/dataset.py` | Build/load the fixed split, verify hash and schema |
| Evaluation | `fingerprint_ai/evaluation.py` | Classification and probability summary metrics |
| Fingerprint | `fingerprint_ai/fingerprint.py` | Canonical JSON, SHA-256, validate/save/load fingerprints |
| Models | `fingerprint_ai/models.py` | Train baseline, validate estimators, build safe candidates, upload schema |
| Comparator | `fingerprint_ai/comparator.py` | Agreement, divergence, threshold rules, final assessment |
| Blockchain client | `fingerprint_ai/blockchain.py` | Web3 reads/writes, bytes32 conversion, offline fallbacks |
| Audit store | `fingerprint_ai/audit.py` | SQLite report history and summaries |
| Reports | `fingerprint_ai/reports.py` | Assemble audit reports; JSON/CSV/PDF exports; path safety |
| Services | `fingerprint_ai/services.py` | Bootstrap, analysis orchestration, anchoring, dashboard context |
| Flask app | `webapp/` | Routes, templates, CSRF, headers, upload validation, UI |
| Contract | `blockchain/contracts/ModelFingerprintRegistry.sol` | Trusted fingerprint registry with owner/registrar roles |
| Local chain | `blockchain/` | Hardhat 2.29.1, Solidity 0.8.24, deploy/register scripts |
| Operational scripts | `scripts/` | Bootstrap and end-to-end demonstration |
| Tests | `tests/`, `blockchain/test/` | Python and Solidity verification |

---

## 3. End-to-end data flow

```text
1. Bootstrap
   Iris (sklearn) ──► stratified split (seed 42)
                      ├── 45-row reference CSV  ──► SHA-256 in metadata
                      └── 105-row training CSV
   training CSV ──► StandardScaler + LogisticRegression ──► baseline joblib
   baseline joblib + reference ──► baseline fingerprint ──► local JSON
   baseline fingerprint hash ──► registerModel() ──► on-chain bytes32 record

2. Candidate construction
   user JSON descriptor ──► schema/allow-list validation
   trusted baseline + validated behavior ──► server-built joblib
   artifact SHA-256 + registry entry ──► local candidate registry

3. Analysis
   candidate joblib (hash-checked) + reference ──► candidate fingerprint
   baseline fingerprint vs candidate fingerprint ──► comparison metrics/rules
   candidate fingerprint vs on-chain trusted record ──► verification status
   comparison + verification ──► final assessment
   report ──► JSON on disk + SQLite row ──► dashboard, API, exports
```

### 3.1 Bootstrap sequence

`ensure_bootstrap()`:

1. Creates configured directories and initializes the audit database.
2. Creates the reference data once and verifies it against metadata on every later run.
3. Trains the baseline if artifacts are missing or `force=True`:
   - `StandardScaler` followed by `LogisticRegression(C=1.0, max_iter=500,
     solver="lbfgs", random_state=42)`.
   - Persists the joblib artifact and metadata containing the artifact SHA-256,
     reference/training identities, algorithm, and timestamps.
4. Computes and stores the baseline behavioral fingerprint.
5. Cross-checks the stored trusted baseline (`load_trusted_baseline`) instead of
   silently trusting it.
6. Generates the demonstration candidates if requested or if the registry is missing.
7. Returns a dashboard-safe baseline status.

The bootstrap is idempotent when files are intact. `--force` retrains locally and
regenerates candidates; it never overwrites an on-chain record.

### 3.2 Trusted-baseline validation

`load_trusted_baseline()` refuses to proceed unless all of these hold:

- baseline artifact, metadata, and fingerprint files exist;
- metadata `model_id` equals the configured `MODEL_ID`;
- the artifact SHA-256 matches metadata `artifact_sha256`;
- the fingerprint file's embedded hash matches its canonical document;
- the fingerprint `model_id` equals the configured model ID;
- the fingerprint's artifact SHA-256 matches metadata;
- the fingerprint's reference dataset SHA-256 matches the reference metadata.

The stored fingerprint is **not** recomputed on bootstrap. This keeps the on-chain
anchor meaningful across library upgrades. A changed artifact is an integrity failure,
not an opportunity to regenerate silently.

### 3.3 Retraining the baseline

`retrain_baseline()` forces a fresh baseline and candidate set. It does not update the
chain. If an older fingerprint was anchored, the Blockchain page and later analyses
will report a mismatch until the owner performs an authorized update with a reason.
This is deliberate: the local operator alone must not be able to rewrite the trusted
anchor.

---

## 4. The behavioral fingerprint

### 4.1 Schema

Schema identifier: `behavioral-fingerprint/1.0`.

Canonical document fields:

| Field | Meaning |
| --- | --- |
| `fingerprint_schema` | `behavioral-fingerprint/1.0` |
| `model_id` | Logical model identity from `MODEL_ID`, shared by baseline and candidates |
| `reference.dataset_id` | `iris-fixed-reference-v1` |
| `reference.sha256` | SHA-256 of the reference CSV bytes |
| `reference.n_samples` | 45 |
| `reference.preprocessing_version` | `standard-scaler-v1` |
| `reference.feature_names` | Four Iris feature names |
| `class_labels` | `[0, 1, 2]` |
| `predictions` | One integer prediction per reference row, in fixed row order |
| `probabilities` | One three-value probability vector per row, rounded to 8 decimals |
| `supports_probabilities` | Whether `predict_proba()` was available |
| `probability_summary` | Mean/min confidence and mean entropy |
| `evaluation` | Accuracy, macro precision/recall/F1, per-class metrics, confusion matrix |

The artifact SHA-256 is stored in the fingerprint **wrapper** and in reports, but it is
not part of the canonical document that is hashed. Two models with different weights but
identical behavior on the reference data intentionally produce the same fingerprint.
The artifact hash is a separate integrity signal for a specific file.

### 4.2 Canonicalization and hashing

```text
canonical_json = JSON(
  document,
  sort_keys=True,
  separators=(",", ":"),
  ensure_ascii=False,
  allow_nan=False
)
fingerprint_hash = SHA256(UTF-8(canonical_json))
```

Properties:

- Key order does not affect the hash.
- No insignificant whitespace.
- No `NaN` or `Infinity`; non-finite outputs are rejected.
- Probability rows must sum to approximately 1 and are clipped/normalized against
  floating-point noise before fingerprinting.
- Predictions must be one-dimensional with one value per reference row.
- The hash is stored as 64 lowercase hex characters locally and converted to a raw
  32-byte `bytes32` value for Solidity.
- Loading a fingerprint re-derives the hash from its document and rejects a mismatch.

### 4.3 Why predictions and probabilities?

Predictions alone detect label changes. Probabilities detect confidence manipulation,
calibration changes, and distribution shifts that leave the argmax unchanged. The
`tampered-confidence` demonstration is exactly that case: 100% label agreement but a
high-severity probability shift.

A model without `predict_proba()` can be fingerprinted, but the report records
`probability_output_unavailable` and only evaluates labels. Uploaded candidates are
required to implement probabilities because they are constructed from the baseline.

---

## 5. Candidate construction and upload boundary

### 5.1 Descriptor schema

Schema identifier: `candidate-spec/1.0`.

Allowed top-level fields:

```json
{
  "schema_version": "candidate-spec/1.0",
  "candidate_id": "lab-example-shift",
  "display_name": "Lab example probability shift",
  "description": "Optional free-text description, at most 300 characters.",
  "mode": "confidence_smoothing",
  "params": {"blend": 0.25}
}
```

Rules:

- `candidate_id`: 3–49 characters, lowercase letters, digits, `-`, `_`; must start with
  a letter or digit.
- `display_name`: 3–80 characters after trimming.
- `description`: at most 300 characters.
- Unknown top-level fields are rejected.
- `mode` must be `class_rotation` or `confidence_smoothing`.
- `class_rotation` allows only `seed` (integer `0..2^32-1`, default `2026`),
  `fraction` (`0.01..1.0`, default `0.20`), and `class_shift` (`1` or `2`, default `1`).
- `confidence_smoothing` allows only `blend` (`0.01..0.99`, default `0.35`).
- Duplicate candidate IDs are rejected.

The server deep-copies the trusted baseline, wraps it in `BehaviorShiftModel`, validates
the inference interface with a controlled probe, serializes it to joblib itself, and
records its SHA-256. The client never supplies executable code or an artifact.

The descriptor can arrive as a `.json` file or pasted text, not both. It must be UTF-8
and within `MAX_UPLOAD_BYTES` (16,384 by default). The Flask request limit is set above
the descriptor limit so the application-level handler can return a precise message; the
global `413` handler still catches larger requests.

### 5.2 Estimator validation

Before a model is saved, loaded, or analyzed:

- `predict` and `predict_proba` exist;
- `classes_` is exactly `[0, 1, 2]`;
- a two-row numeric probe returns two valid predictions;
- probabilities have shape `(2, 3)`, are finite, and each row sums to 1.

Artifacts are loaded only after their SHA-256 matches the local registry or metadata.

### 5.3 Path handling

- Candidate IDs are validated before being joined to any path.
- Artifact filenames must be plain basenames and resolve inside the candidates
  directory.
- Registry entries are server-generated; client filenames are ignored for storage.
- Reports resolve against the project root and must stay inside the reports directory.

---

## 6. Comparison and decision logic

### 6.1 Preconditions

The comparison refuses to run if:

- the reference dataset SHA-256 differs;
- fingerprint schema versions differ;
- logical model IDs differ;
- prediction array lengths differ.

These produce an `inconclusive` assessment rather than a misleading number.

### 6.2 Metrics

| Metric | Definition |
| --- | --- |
| Prediction agreement | Percentage of equal labels over 45 rows |
| Mismatch indices | Row positions where labels differ |
| Mean absolute difference | Mean absolute difference across all probability entries |
| Max absolute difference | Largest single probability entry difference |
| Mean total variation | Mean of `0.5 * sum(abs(p - q))` per row |
| Max total variation | Largest per-row total variation |
| Jensen–Shannon bits | Mean JS divergence between row distributions |
| Confidence deltas | Change in maximum probability per row |
| Metric deltas | Candidate minus baseline for accuracy, precision, recall, F1 |

### 6.3 Rules and severities

Default thresholds (all configurable):

| Threshold | Default | Meaning |
| --- | ---: | --- |
| `MIN_PREDICTION_AGREEMENT` | 95.0% | Minimum label agreement |
| `MAX_MEAN_PROBABILITY_SHIFT` | 0.15 | Maximum mean total variation |
| `MAX_MAX_PROBABILITY_SHIFT` | 0.50 | Maximum single probability difference |
| `MAX_ACCURACY_DROP` | 0.05 | Maximum reference accuracy drop |

| Rule code | Fires when | Severity |
| --- | --- | --- |
| `prediction_disagreement` | agreement < minimum | High below 90%, otherwise medium |
| `mean_probability_shift` | mean TV > maximum | High at 0.10 or above, otherwise medium |
| `max_probability_shift` | max absolute difference > maximum | Medium |
| `accuracy_drop` | accuracy delta < −maximum drop | Medium |
| `probability_output_unavailable` | no probability outputs | Low (does not by itself make behavior suspicious) |
| `fingerprint_match` / `fingerprint_mismatch` | hash equality | Info |

`behavior_status` is `suspicious_change` if any high or medium rule fired; otherwise it
is `no_significant_difference`. `anomaly_count` counts high/medium rules only. The
`fingerprint_mismatch` entry is recorded for transparency but is not a behavioral
threshold.

### 6.4 Final assessment precedence

1. If fingerprints are not comparable: `inconclusive`.
2. Else if chain status is `mismatch`: `verification_failed`.
3. Else if behavior is suspicious: `suspicious_behavioral_change`.
4. Else: `no_significant_behavioral_difference`.

Blockchain status remains available separately. A verified chain result plus no
behavioral anomaly is the strongest positive outcome the framework can produce. A chain
mismatch with no behavioral anomaly (`retrained-c100`) is still `verification_failed`
because integrity of the exact anchored behavior is not established.

Every assessment includes:

- `behavioral_anomaly` boolean;
- `blockchain_verified` boolean;
- `blockchain_status`;
- `proof_of_attack: false`;
- a disclaimer about fixed reference inputs and absence of intent proof.

The UI and reports repeat these distinctions rather than presenting a red badge as proof
of wrongdoing.

---

## 7. Blockchain design

### 7.1 Contract roles and storage

`ModelFingerprintRegistry` stores one record per logical `modelId`, keyed by
`keccak256(bytes(modelId))`:

```solidity
struct FingerprintRecord {
    bytes32 fingerprintHash;
    address registrant;
    uint64 registeredAt;
    uint64 updatedAt;
    uint32 version;
    string metadataURI;
    bool exists;
}
```

- `owner` is the deployer and can authorize/revoke registrars, transfer ownership, and
  update fingerprints.
- `registrars` can register new models and optionally record verification events.
- Registration rejects empty model IDs, zero hashes, and duplicate model IDs.
- Updating requires the owner, an existing record, a non-zero hash, and a non-empty
  reason; it increments `version` and emits old and new hashes.
- `verifyFingerprint` is a view returning `(matched, registeredHash)`.
- `recordVerification` is an optional gas-spending registrar action that emits an event;
  the normal verification path is read-only.
- `getRecord`, `getFingerprint`, `isRegistered`, and `getModelId` support reads.

Events: `OwnershipTransferred`, `RegistrarAuthorized`, `RegistrarRevoked`,
`ModelRegistered`, `FingerprintUpdated`, `FingerprintVerified`.

### 7.2 bytes32 correctness

A SHA-256 fingerprint is 32 raw bytes. The client:

1. validates the 64-hex-character form;
2. strips an optional `0x`;
3. converts with `bytes.fromhex(...)` to exactly 32 bytes;
4. passes those bytes to Solidity as `bytes32`;
5. converts returned bytes back to `0x` + hex for reporting.

It never passes the 64-character ASCII text as a Solidity string or `bytes32`.

### 7.3 Verification semantics

`BlockchainRegistry.verify_fingerprint(model_id, baseline_hash, candidate_hash)`:

1. Reads the on-chain record.
2. Returns `unavailable` if the node/contract cannot be reached, `not_registered` if no
   record exists, or `error` for unexpected failures.
3. Calls the contract's view with the candidate hash.
4. Requires both:
   - the contract reports a candidate match, and
   - the locally computed baseline hash equals the on-chain registered hash.
5. Returns `verified` only when both hold; otherwise `mismatch`.

The second check exposes a stale local baseline or a tampered local anchor instead of
silently verifying a candidate against the wrong reference.

### 7.4 Write path

Python writes require `BLOCKCHAIN_PRIVATE_KEY`. Before sending:

- the registry status must be `available`;
- the key must derive a valid account;
- the account must be the owner or an authorized registrar;
- gas is estimated, with a 1.25 buffer;
- the transaction is signed locally and sent;
- the receipt must have status `1`.

Errors are converted to safe messages; long hex payloads are redacted. The private key
and raw transaction payloads are never logged or rendered.

### 7.5 Offline behavior

Reads use a short timeout (4 seconds). If the chain is offline, misconfigured, on the
wrong chain ID, or has no contract bytecode at the address:

- the status is `unavailable`;
- analyses still compute local comparison metrics;
- the report records `blockchain_status: unavailable`;
- the final explanation explicitly says no on-chain integrity claim is made;
- the UI shows a neutral/secondary state, not a verified badge.

Writes fail with a user-safe error and do not corrupt local metadata. Registration
metadata is written only after a confirmed receipt.

---

## 8. Persistence and reporting

### 8.1 Local layout

```text
data/
  reference/
    iris_reference.csv          fixed 45-row behavior inputs
    iris_training.csv           deterministic 105-row training split
    iris_reference.meta.json    hashes, indices, feature/target metadata
  models/
    baseline/
      baseline_model.joblib
      baseline_metadata.json
    candidates/
      <candidate_id>.joblib
      registry.json             candidate entries + artifact hashes
  fingerprints/
    baseline_fingerprint.json
    candidates/<candidate_id>.json
  reports/
    <audit_id>.json
    <audit_id>.csv              generated by demo/export
    <audit_id>.pdf              generated by demo/export
  audit.db                      SQLite history
```

All of these paths are configurable and resolved relative to the project root unless an
absolute path is supplied via environment variables. The application never hard-codes a
machine-specific path.

### 8.2 Audit database

The `audits` table stores a queryable summary plus the full report JSON:

- `audit_id`, `created_at`, `model_id`;
- candidate ID/name;
- baseline and candidate fingerprint hashes;
- agreement, anomaly count, assessment, blockchain status, transaction hash;
- report path and full report JSON.

Indexes cover creation time and candidate ID. There is no update/delete API. The
database is a local convenience and is not independently tamper-proof; the JSON report
and its hashes are the durable evidence artifact.

### 8.3 Report schema

`report_schema: model-integrity-audit/1.0` contains:

- audit ID/timestamp, model identity;
- candidate provenance and artifact hash;
- baseline artifact hash, algorithm, training time, fingerprint;
- reference dataset identity and hashes;
- full fingerprint comparison (agreement, divergence, metrics, anomalies, thresholds);
- blockchain verification result and registration transaction;
- final assessment, behavior/chain flags, disclaimer;
- both complete canonical fingerprint documents;
- runtime versions (Python, scikit-learn, NumPy, platform);
- a fixed list of scope and limitations.

JSON export is sorted and complete. CSV is a compact summary with a UTF-8 BOM for
spreadsheet compatibility. PDF is generated with ReportLab and includes the summary,
assessment, hashes, metric table, anomalies, and limitations.

`report_path` is project-relative when the reports directory is under the project root.
If an operator configures an external data directory, an absolute runtime path is
recorded so the report remains usable; this is a configuration-derived value, not a
hard-coded path.

---

## 9. Security model

### 9.1 Assets

- the trusted baseline artifact and fingerprint;
- the fixed reference dataset;
- the on-chain registry record and owner key;
- audit reports and history;
- the Flask secret key and any blockchain private key.

### 9.2 Threats and controls

| Threat | Control | Residual risk |
| --- | --- | --- |
| Malicious upload executes code | JSON-only descriptor allow-list; server builds artifacts; no pickle/Python upload | A flaw in the descriptor validator or estimator probe |
| Path traversal via filename/ID | ID regex, basename checks, resolved-parent containment, report path containment | Bugs in path resolution across unusual filesystems |
| Tampered candidate artifact | SHA-256 registry entry checked before load | A compromised registry file and artifact together |
| Tampered baseline artifact | Metadata and fingerprint hashes cross-checked; analysis refuses | A compromised host can alter all local evidence |
| Tampered reference data | CSV hashed against metadata; fingerprints include reference hash | If altered before first anchoring, the anchor certifies the altered behavior |
| Forged report | Reports include hashes and are stored locally; chain record is independent | Local reports are not signed; SQLite/JSON are not tamper-proof |
| Unauthorized chain write | Solidity owner/registrar checks; duplicate registration rejected; Python preflight | Theft of the owner key |
| Key leakage | Env-only secrets; `.env` gitignored; no UI/log display; error redaction | OS-level access to `.env` or process memory |
| CSRF | Session token, `hmac.compare_digest`, token required for all unsafe methods | No authentication means any local user can obtain a session token |
| XSS/clickjacking | Jinja autoescape; CSP; `X-Frame-Options: DENY`; nosniff | `'unsafe-inline'` is allowed for local styles/scripts; not a hardened public CSP |
| Oversized upload/DoS | `MAX_UPLOAD_BYTES`, Flask content limit, bounded audit list limits | Resource exhaustion is not comprehensively mitigated |
| Chain offline/misconfigured | Explicit `unavailable`, no integrity claim, local comparison continues | Users may ignore the neutral status |
| Stale anchor after retraining | Mismatch is surfaced; update is owner-only and reason-bearing | Owner can legitimately or maliciously update the anchor |
| Replay of an old valid fingerprint | Hash equality alone cannot establish freshness | No timestamps/nonces in the fingerprint; version/updatedAt are on-chain metadata |

### 9.3 Trust boundary

Trusted for the demonstration:

- the local host and Python/Node runtimes;
- the configured reference dataset at the time it is first anchored;
- the contract owner key;
- the deployment record and local chain for what it claims.

Untrusted:

- uploaded descriptors and all request data;
- candidate model behavior and artifacts before hash validation;
- chain responses and RPC endpoints (validated for chain ID/address/bytecode, but not
  cryptographically attested);
- the filesystem history as a tamper-proof ledger.

### 9.4 Authentication

The demo has **no user login**. Anyone who can reach the Flask port can use the
dashboard, including retraining and (if a key is configured) registration. Run it on
localhost, keep `FLASK_DEBUG=0`, and add authentication, authorization, TLS, and a
production WSGI server before any shared deployment.

---

## 10. Failure modes and expected behavior

| Condition | Expected behavior |
| --- | --- |
| No `.env` | Defaults apply; insecure dev secret warning; app still runs |
| Missing baseline | Dashboard shows not ready/bootstrap error; `/healthz` not ok |
| Reference CSV altered | `DatasetIntegrityError`; refusal to fingerprint |
| Baseline artifact altered | Refusal to treat it as trusted |
| Candidate artifact altered | Refusal to load |
| Malformed candidate registry | Candidate listing fails safely; error is surfaced |
| Invalid upload | Flash error and redirect; no artifact written |
| Oversized request | `413` page or JSON, not a silent success |
| RPC offline | `unavailable`; analysis still produces local comparison |
| Wrong chain ID | `unavailable` with a clear message |
| No contract bytecode at address | `unavailable` |
| Baseline not registered | `not_registered`; no verified claim |
| Duplicate registration | Contract revert; service refuses to overwrite |
| Non-owner update | Contract revert and/or Python preflight rejection |
| Chain reorg/restart | Local deployment file may point to a dead address; redeploy and re-register |
| Report missing on disk | Audit detail/export returns 404 instead of leaking a path |

---

## 11. Reproducibility

Recorded in reports and metadata:

- reference/training CSV SHA-256 and exact row indices;
- baseline artifact SHA-256;
- baseline and candidate fingerprint hashes;
- algorithm and hyperparameters;
- Python, scikit-learn, and NumPy versions;
- configured thresholds;
- chain ID, contract address, registration transaction, and verification result.

The reference split is generated from scikit-learn's bundled Iris data with a fixed
stratified `train_test_split` and seed 42: 45 reference rows and 105 training rows. The
45-row reference set is balanced across the three classes.

Limits on reproducibility:

- Floating-point behavior can differ across library/CPU versions, especially for
  candidate fingerprints computed on another machine.
- The stored baseline fingerprint is validated rather than recomputed, preserving the
  anchor but potentially masking a library-level change in how a re-derived fingerprint
  would look.
- A local Hardhat chain resets; addresses and transactions from one run are not durable.

---

## 12. Why this architecture

**Why behavior instead of weights?** Weight hashes are brittle across serialization and
library versions and say nothing about observable equivalence. Behavior is what the
consumer of a model experiences. Artifact hashes are still recorded, but as a separate
signal.

**Why a fixed reference set?** It makes comparison deterministic, cheap, and
auditable. The price is coverage: behavior outside those inputs is not represented. A
production extension should use a larger, governed, versioned probe suite and multiple
fingerprints.

**Why a blockchain?** It provides an append-only, access-controlled, externally readable
commitment to the trusted hash. It does not make the model safe. The ledger's value is
that a local operator cannot silently rewrite the historical anchor without a visible
event (on a real chain) or at least a contract-level version/event trail (on the local
demo chain).

**Why threshold-based rules?** They are transparent, explainable, and easy to audit.
Statistical detectors might improve sensitivity but would obscure why a verdict was
reached. The current system reports the exact metric, threshold, and severity.

**Why not auto-promote a candidate?** Promotion is a human/governance decision. The
application can verify and report, but automatically trusting a candidate would recreate
the supply-chain problem it is meant to detect.

---

## 13. Production hardening path

If this reference implementation were extended beyond a demonstration:

1. Replace the local Hardhat chain with a permissioned or public network, manage keys
   with a KMS/HSM, and add multi-signature or timelock control for anchor updates.
2. Add authentication, role-based authorization, TLS, a production WSGI server, and
   audit logging of operator actions.
3. Sign reports and/or publish report hashes; move durable evidence to append-only or
   content-addressed storage.
4. Use a governed, versioned probe dataset larger than 45 rows, with multiple behavioral
   dimensions (accuracy, calibration, subgroup performance, robustness probes).
5. Add reproducible environment pinning, cross-version fingerprint checks, and a
   migration policy for fingerprint schema changes.
6. Add monitoring/alerting on chain availability, anchor staleness, and verification
   mismatch rates.
7. Add fuzz/property tests for descriptor validation, canonical JSON edge cases, and
   contract access control.
