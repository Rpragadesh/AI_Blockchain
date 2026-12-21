# An AI-Based Framework for Detecting Unauthorized Machine Learning Model Changes Using Blockchain-Anchored Behavioral Fingerprints

**M.E. Computer Science and Engineering — Project Report**

---

## Abstract

Machine-learning models are increasingly deployed as operational assets, yet the
artifact that is served can change without any corresponding change to the interface,
the model name, or the monitoring dashboard. File hashes detect byte-level replacement,
but they do not express behavioral equivalence: a legitimate retrain changes the file,
and a maliciously modified model can preserve its file metadata. This project designs,
implements, and evaluates a local reference framework that represents a model by its
observable behavior on a fixed reference dataset, commits that behavior to a SHA-256
fingerprint, and anchors the trusted fingerprint hash in an Ethereum-compatible smart
contract. Candidate models are compared with the trusted baseline using prediction
agreement, probability-distribution divergence, and evaluation-metric deltas. The
framework separates four outcomes that are often conflated: behavioral anomaly,
fingerprint mismatch, verification failure, and proof of attack. It reports the first
three and unconditionally declines the fourth. A Flask dashboard, a Solidity registry,
a Hardhat development chain, SQLite audit history, and JSON/CSV/PDF reports form a
complete working system. On a deterministic Iris split of 45 reference and 105 training
rows, the exact-behavior control achieved 100% prediction agreement, zero probability
shift, and on-chain verification. A confidence-smoothing candidate preserved 100% label
agreement while producing a mean total-variation shift of 0.1849 and a high-severity
behavioral anomaly, demonstrating detection that label-only monitoring would miss. A
legitimate retrained logistic-regression candidate showed no behavioral anomaly under
the configured thresholds but failed fingerprint verification because its exact
behavioral hash differed from the anchored baseline. This result is presented as an
integrity failure requiring review, not as proof of an attack. The verified test suite
comprises 166 passing Python tests with one opt-in live-chain write test skipped, and 17
passing Solidity tests. The report concludes that blockchain-anchored behavioral
fingerprints are useful as a bounded, transparent integrity signal, and that their
limitations—fixed probe coverage, policy-dependent thresholds, and a local demonstration
chain—must be stated explicitly.

**Keywords:** machine-learning integrity, behavioral fingerprint, model supply chain,
blockchain, Ethereum, smart contract, anomaly detection, reproducibility.

---

## 1. Introduction

### 1.1 Motivation

A deployed machine-learning system is usually described by an interface and a set of
metrics, not by a continuously verified behavioral identity. This creates a gap between
"the model that was approved" and "the model that is answering requests." The gap can be
filled accidentally by an unapproved retrain or deliberately by tampering with an
artifact, a preprocessing step, or a serving wrapper. Traditional software supply-chain
controls concentrate on package provenance and artifact signatures. They are necessary
but insufficient for models: two artifacts with different bytes can be behaviorally
equivalent, and two artifacts with the same declared version can behave differently
after a dependency or data change.

The project starts from a deliberately modest question:

> Given a trusted model and a candidate model, can we establish whether the candidate
> behaves the same on a fixed, auditable set of inputs, and whether its behavioral
> fingerprint matches a hash that was recorded independently of the local filesystem?

This question is narrower than "is the model malicious?" It is also more testable. The
framework is designed to answer it without overstating the result.

### 1.2 Problem statement

Design and implement a complete framework that:

1. computes a deterministic behavioral fingerprint for a model on fixed reference data;
2. anchors the trusted fingerprint in a smart contract with access control;
3. constructs candidate models safely from untrusted declarative input;
4. compares candidates against both behavior thresholds and the on-chain record;
5. distinguishes behavioral anomaly, fingerprint mismatch, verification failure, and
   proof of attack;
6. persists auditable reports and exposes them through a web interface and API;
7. behaves honestly when the blockchain is unavailable;
8. avoids hard-coded machine paths, fabricated addresses, fabricated transactions, and
   fabricated test results.

### 1.3 Objectives

- Build a reproducible baseline and reference split.
- Define a canonical fingerprint schema and hash procedure.
- Implement transparent comparison metrics and configurable thresholds.
- Implement a Solidity registry with owner/registrar roles, duplicate protection,
  versioned updates, and verification views.
- Build a Flask dashboard for baseline, candidates, analyses, audits, chain status, and
  reports.
- Enforce upload, CSRF, path, secret, and access-control safeguards.
- Verify the system with unit, web, integration, contract, and end-to-end tests.
- Document the threat model and the limits of the claims.

### 1.4 Contributions

1. A complete, runnable reference implementation combining behavioral fingerprinting,
   smart-contract anchoring, and an audit UI.
2. A fingerprint design that intentionally separates behavioral identity from artifact
   identity, with a canonical JSON/SHA-256 procedure and independent verification.
3. A safe candidate-construction boundary: JSON descriptors only, server-built
   artifacts, estimator probing, and hash-checked loading.
4. An explicit verdict model that refuses to convert evidence into proof of intent.
5. A measured demonstration showing a label-preserving probability tamper and a
   legitimate retrain that fails fingerprint verification without a behavioral anomaly.
6. A documented test and threat model, including what the local chain and local audit
   database do not protect.

### 1.5 Scope

In scope: Iris tabular classification, a fixed 45-row reference split, logistic
regression baseline, controlled candidate perturbations, a local Hardhat chain, local
SQLite history, and a local Flask dashboard.

Out of scope: production public-chain deployment, key management, multi-tenant
authentication, large-scale probe datasets, adaptive adversaries, model watermarking,
and legal attribution.

---

## 2. Background and Related Work

### 2.1 Model integrity and technical debt

Production ML systems accumulate hidden dependencies on data, configuration, and
training code. Sculley et al. describe this as technical debt that makes undocumented
change likely and costly [3]. Breck et al. propose a production-readiness rubric that
includes model behavior testing, reproducibility, and monitoring [4]. Model cards
encourage documented model provenance and intended use [5]. These works motivate a
system that records not only what a model is called but what it observably does, and that
keeps the evidence reproducible.

### 2.2 Behavioral testing and fingerprints

Behavioral testing compares a candidate's outputs with a reference on chosen inputs.
It is attractive because it is implementation-agnostic: a scikit-learn pipeline, a
tree ensemble, and a neural network can all be compared through predictions and
probabilities. The limitation is coverage. A fixed probe set certifies behavior only on
that set. This is the central trade-off in the present design.

Model watermarking and fingerprinting are related but different. Watermarking typically
embeds a signal in weights or outputs to support ownership claims [6, 7]. The present
work does not claim ownership; it records behavioral equivalence on a public reference
set and anchors the resulting hash. It is closer to a behavioral regression test than to
a watermark.

### 2.3 Blockchain anchoring

Hash chains and Merkle commitments provide tamper-evident records [8]. Public
blockchains extend this idea with replicated consensus and durable transaction history
[1, 2]. Ethereum smart contracts allow a small registry to enforce access rules and emit
events [2]. This project uses that capability for a narrow purpose: store one trusted
behavioral hash per logical model ID, reject duplicate registration, allow only the owner
to update it with a reason, and expose a read-only verification view.

A blockchain does not make a model correct or safe. It records a commitment. If the
reference data or the owner key is compromised before or after anchoring, the ledger can
faithfully certify the wrong thing. The implementation and report therefore treat
anchoring as an integrity aid, not a trust root.

### 2.4 Gap addressed

Existing discussions of ML supply-chain security often focus on artifact signing,
provenance metadata, or monitoring aggregate metrics. This project combines three
elements in one auditable system:

- a behavioral commitment rather than only a file hash;
- a smart-contract anchor with explicit access control and update history;
- a verdict model that separates integrity failure from behavioral suspicion and refuses
  to claim attack provenance.

The result is not a novel cryptographic primitive. It is an engineering reference that
makes the distinctions operational and testable.

---

## 3. Requirements and Threat Model

### 3.1 Functional requirements

| ID | Requirement |
| --- | --- |
| F1 | Create a deterministic reference/training split and verify its integrity |
| F2 | Train and persist a trusted baseline with hashes and metadata |
| F3 | Compute a canonical behavioral fingerprint |
| F4 | Store and verify fingerprints locally |
| F5 | Construct candidates from declarative JSON descriptors |
| F6 | Compare candidate and baseline predictions, probabilities, and metrics |
| F7 | Apply configurable thresholds and record severities |
| F8 | Register/update/verify the trusted hash on-chain |
| F9 | Persist audit reports and expose them in a dashboard and API |
| F10 | Export JSON, CSV, and PDF |
| F11 | Operate offline with an honest unavailable status |
| F12 | Provide a reproducible demonstration |

### 3.2 Security and non-functional requirements

| ID | Requirement |
| --- | --- |
| S1 | No arbitrary code or pickle/joblib uploads |
| S2 | Validate upload type, size, schema, and IDs |
| S3 | Prevent path traversal in artifacts and reports |
| S4 | CSRF protection on unsafe HTTP methods |
| S5 | Security headers and safe error messages |
| S6 | Secrets only from environment; no secret display |
| S7 | Hash-check artifacts before loading |
| S8 | Enforce contract owner/registrar authorization |
| S9 | No fabricated chain data or test results |
| N1 | Deterministic fingerprints for identical behavior |
| N2 | Clear separation of behavioral and chain status |
| N3 | Reproducible dependency pins and recorded environment |
| N4 | Local, low-friction operation for a demonstration |

### 3.3 Assets

- trusted baseline artifact and fingerprint;
- fixed reference data;
- on-chain registry record and owner key;
- audit reports and history;
- Flask secret and blockchain private key.

### 3.4 Adversaries and assumptions

Considered:

- a user who uploads a malicious descriptor or oversized/malformed JSON;
- a local process or operator who modifies a candidate artifact or reference file;
- an unauthorized account attempting to register or update a fingerprint;
- a stale or misconfigured chain connection;
- a legitimate retrain that changes behavior.

Not fully considered:

- a compromised host that can alter code, reports, the database, and the display
  together;
- theft of the owner key with no external monitoring;
- an adaptive attacker who knows the exact 45 reference rows and behaves correctly on
  them while misbehaving elsewhere;
- denial of service at the network or host level;
- supply-chain compromise of Python, Node, or the operating system.

Assumptions:

- the reference data is trustworthy at first anchoring;
- the operator protects the local secret files;
- the local Hardhat chain is a demonstration environment;
- the user understands that a verdict is evidence, not attribution.

---

## 4. Methodology

### 4.1 Reference dataset

The public Iris dataset is loaded through scikit-learn [9, 10]. A stratified
`train_test_split` with `random_state=42` and `test_size=0.30` produces:

- 45 reference rows, 15 per class;
- 105 training rows, 35 per class.

The reference and training CSVs are serialized deterministically and hashed with
SHA-256. Metadata records the dataset ID (`iris-fixed-reference-v1`), feature names,
target names, exact indices, split parameters, and hashes. Every load rehashes the CSV
and refuses to proceed on a mismatch.

The choice of Iris is pedagogical: it is small, public, balanced, and easy to inspect.
It is not representative of production data complexity. The methodology would apply to
any dataset with a stable feature schema; the reported results are specific to this
split.

### 4.2 Trusted baseline

The baseline is a two-step scikit-learn pipeline:

```text
StandardScaler → LogisticRegression(
    C=1.0,
    max_iter=500,
    solver="lbfgs",
    random_state=42
)
```

The fitted artifact is stored with a SHA-256 and metadata (algorithm, hyperparameters,
training/reference identities, timestamps). The baseline is not auto-promoted or
silently replaced. On every bootstrap, the stored fingerprint, artifact hash, model ID,
and reference hash are cross-checked. If any check fails, the system refuses to treat the
baseline as trusted.

### 4.3 Fingerprint definition

Let \(D\) be the canonical fingerprint document containing:

- schema and logical model ID;
- reference dataset identity and hash;
- class labels;
- predictions for all 45 rows;
- probability vectors for all 45 rows;
- probability summary;
- evaluation metrics.

Let \(J(D)\) be canonical JSON with sorted keys, compact separators, UTF-8 encoding, and
no `NaN`/`Infinity`. The fingerprint is:

\[
H = \mathrm{SHA256}(\mathrm{UTF8}(J(D)))
\]

The stored wrapper also records the artifact SHA-256 separately. The artifact hash is
not part of \(H\), so two behaviorally identical models with different bytes intentionally
share a fingerprint. This is a design decision, not an accident.

Predictions must be one-dimensional with one value per row. Probabilities must be finite,
have the correct width, and sum to approximately 1 per row. Values are rounded to eight
decimal places before canonicalization. Loading a fingerprint recomputes \(H\) and
rejects any mismatch.

### 4.4 Comparison metrics

For \(n=45\) reference rows, let \(y_i\) and \(\hat{y}_i\) be baseline and candidate
predictions, and \(p_i, q_i \in \mathbb{R}^3\) their probability vectors.

Prediction agreement:

\[
A = \frac{1}{n}\sum_{i=1}^{n}\mathbf{1}[y_i = \hat{y}_i] \times 100
\]

Per-row total variation:

\[
TV_i = \frac{1}{2}\sum_{k=1}^{3}|p_{ik} - q_{ik}|
\]

Mean total variation:

\[
\overline{TV} = \frac{1}{n}\sum_{i=1}^{n} TV_i
\]

Jensen–Shannon divergence in bits:

\[
JS(p \parallel q) = \frac{1}{2}\sum_k p_k \log_2\frac{p_k}{m_k}
+ \frac{1}{2}\sum_k q_k \log_2\frac{q_k}{m_k},
\quad m = \frac{p+q}{2}
\]

Also recorded: mean and maximum absolute probability difference, mean and maximum
per-row TV, confidence deltas, and metric deltas for accuracy, macro precision, macro
recall, and macro F1.

### 4.5 Decision rules

Default thresholds:

| Threshold | Value |
| --- | ---: |
| Minimum agreement | 95.0% |
| Maximum mean TV | 0.15 |
| Maximum single probability difference | 0.50 |
| Maximum accuracy drop | 0.05 |

Rules:

1. `prediction_disagreement`: \(A < 95\). Severity high if \(A < 90\), otherwise medium.
2. `mean_probability_shift`: \(\overline{TV} > 0.15\). Severity high if
   \(\overline{TV} \ge 0.10\), otherwise medium.
3. `max_probability_shift`: maximum absolute difference \(> 0.50\). Severity medium.
4. `accuracy_drop`: accuracy delta \(< -0.05\). Severity medium.
5. `probability_output_unavailable`: low severity when probabilities are absent.
6. `fingerprint_match`/`fingerprint_mismatch`: informational.

`behavior_status = suspicious_change` if any high/medium rule fires. The fingerprint
mismatch is recorded but does not itself count as a behavioral anomaly.

Final assessment precedence:

\[
\text{inconclusive} \succ \text{verification\_failed} \succ
\text{suspicious\_behavioral\_change} \succ
\text{no\_significant\_behavioral\_difference}
\]

with the first applicable condition selected in that order. Every assessment sets
`proof_of_attack = false`.

### 4.6 Candidate construction

Candidates are described by JSON conforming to `candidate-spec/1.0`. Two allow-listed
modes are supported:

- `class_rotation`: rotate probability mass by one or two classes for a deterministic
  fraction of rows;
- `confidence_smoothing`: blend probabilities toward uniform.

The server validates the schema, rejects unknown fields and duplicate IDs, deep-copies
the trusted baseline, wraps it in a deterministic behavior-shift object, probes the
estimator interface, serializes the artifact itself, and records its SHA-256. The client
cannot supply executable content or choose a server path.

### 4.7 Blockchain anchoring

The registry stores:

```text
bytes32 fingerprintHash
address registrant
uint64 registeredAt
uint64 updatedAt
uint32 version
string metadataURI
bool exists
```

keyed by `keccak256(bytes(modelId))`.

Design choices:

- raw 32-byte SHA-256 digest, not 64-character text;
- duplicate registration rejected;
- owner-only updates with a non-empty reason;
- old/new hashes and reason emitted in an event;
- read-only verification view;
- optional registrar-only verification event;
- owner-controlled registrar authorization.

Verification requires both the candidate match reported by the contract and equality
between the locally computed baseline hash and the on-chain registered hash. This
second check exposes a stale local baseline.

### 4.8 Audit and reporting

Each analysis produces a `model-integrity-audit/1.0` report containing both full
fingerprint documents, comparison metrics and rules, chain verification, assessment,
thresholds, system versions, and limitations. The report is stored as JSON and as a row
in SQLite. Exports add CSV and PDF. The UI and reports repeat the claim boundaries
rather than presenting a binary safe/unsafe label.

---

## 5. Implementation

### 5.1 Technology stack

| Layer | Technology |
| --- | --- |
| Language/runtime | Python 3.12.10, Node.js 22.15.0 |
| Web | Flask 3.1.3, Jinja templates, vendored Bootstrap 5.3.3 and Chart.js 4.4.7 |
| ML | NumPy 2.5.4, pandas 3.1.0, scikit-learn 1.9.1, joblib 1.6.0 |
| Blockchain | Solidity 0.8.24, Hardhat 2.29.1, web3.py 8.0.0, eth-account 0.14.0 |
| Reporting | ReportLab 5.1.0 |
| Persistence | JSON files, joblib artifacts, SQLite |
| Testing | pytest 9.1.1, Hardhat/Mocha/Chai |

### 5.2 Package structure

```text
fingerprint_ai/
  config.py        environment and path resolution
  dataset.py       deterministic split and integrity
  evaluation.py    metrics
  fingerprint.py   canonical JSON, hashing, validation
  models.py        baseline training, descriptors, safe artifacts
  comparator.py    metrics, rules, verdicts
  blockchain.py    web3 reads/writes, bytes32, offline fallback
  audit.py         SQLite history
  reports.py       report assembly and exports
  services.py      orchestration
webapp/            Flask factory, routes, templates, static assets
blockchain/        Solidity contract, Hardhat config, deploy/register scripts
scripts/           bootstrap and end-to-end demo
tests/             Python test suite
data/              generated state (gitignored)
```

### 5.3 Baseline and fingerprint implementation

The baseline is trained on the 105-row training split. Candidate and baseline
fingerprints share the configured logical `MODEL_ID`, so an exact behavioral clone
produces an identical document and hash. The fingerprint wrapper separately records the
artifact hash, and reports display both.

Canonicalization and verification are implemented in `fingerprint.py`. The loader
recomputes the hash from the document and validates prediction/probability shapes. This
prevents an edited JSON file from being accepted merely because its stored hash field
was edited consistently.

### 5.4 Web application

The Flask [14] factory loads settings, ensures directories, and attempts bootstrap.
Bootstrap failure is captured and shown on the dashboard instead of crashing the process.
Routes cover baseline, candidates, upload, analysis, audits, comparison, reports,
blockchain, about, health, and a JSON API.

The candidate upload path:

1. accepts a `.json` file or pasted JSON, not both;
2. enforces UTF-8 and the configured size limit;
3. parses JSON;
4. validates the descriptor schema;
5. rejects duplicate IDs;
6. builds and validates the candidate;
7. persists the artifact and registry entry;
8. redirects to the candidate page.

Rejected uploads write nothing. A request that exceeds Flask's content limit returns a
413 page rather than an unhandled exception.

CSRF tokens are session-bound and compared with `hmac.compare_digest`. All unsafe methods
require a token. The UI embeds the token in forms; the JSON API accepts it in
`X-CSRF-Token`.

### 5.5 Smart contract

`ModelFingerprintRegistry.sol` (Solidity [12]) implements owner and registrar roles,
duplicate protection, versioned owner-only updates, verification views, optional
verification events, and a model count. Custom errors make failure reasons explicit. The
contract does not store model artifacts or reference data; only the hash and minimal
metadata are on-chain. It is compiled, tested, and deployed with Hardhat [11].

### 5.6 Web3.py client

The Web3.py [13] client resolves the contract address from `CONTRACT_ADDRESS` or the
deployment file, loads the ABI from the deployment file or Hardhat artifact, validates
chain ID, checks for bytecode at the address, and uses short read timeouts. It converts
hashes to raw `bytes32`, validates owner/registrar status before writes, estimates gas,
signs locally, and waits for a receipt. Errors are sanitized and long hex payloads
redacted.

When the chain is unavailable, reads return structured `unavailable` results and
analyses continue without an integrity claim. Writes fail safely without corrupting
metadata.

### 5.7 Security controls

- no executable uploads;
- strict descriptor schema and range validation;
- artifact hash checks before load;
- reference and fingerprint integrity checks;
- path containment for artifacts and reports;
- CSRF and security headers;
- environment-only secrets and `.env` gitignore;
- contract-level authorization and duplicate protection;
- safe error messages;
- no fabricated chain data.

The demo has no user authentication, and its session cookie is not marked secure because
it is served over local HTTP. This is documented as a deployment limitation.

---

## 6. Evaluation

### 6.1 Environment

Verified local environment:

| Item | Value |
| --- | --- |
| OS | Windows 11 |
| Python | 3.12.10 |
| Node.js | 22.15.0 |
| Chain | Hardhat localhost, chain ID 31337 |
| Contract | `0x5FbDB2315678afecb367f032d93F642f64180aa3` |
| Deployment tx | `0x34c520720b7fb7fc5db604ea738563472ee7e5c62b74f2f32910572af0c83e53` |
| Registration tx | `0xaa632d396cbb74a9f54b5e221388818a69a049da59cc967a92225de5a9dc25d8` |

These values identify one local run. They change when the chain is recreated.

### 6.2 Reference and baseline

| Item | Value |
| --- | --- |
| Reference rows | 45 (15 per class) |
| Training rows | 105 (35 per class) |
| Reference SHA-256 | `3a521bfc4663ab7a96b500c2d1134e0afb2c2728bc7928de0c215637758555c7` |
| Baseline artifact SHA-256 | `31b0bd64a49d66fffa3ec07529e0dcbe02cabe519e887e5b16b6e174c7682004` |
| Baseline fingerprint | `9028216e5f3cdc5abf2290c4815ad205b0366b9ecd8c9fa30f9deb3c55a933ba` |
| Baseline accuracy | 0.911111 |
| Macro precision | 0.915535 |
| Macro recall | 0.911111 |
| Macro F1 | 0.910714 |

The baseline makes four errors on the 45 reference rows (41 correct, accuracy
`41/45 = 0.911111`), which is expected for a simple linear model on Iris. The absolute
accuracy is less important than the comparative behavior of candidates.

### 6.3 Demonstration candidates and results

| Candidate | Description | Agreement | Mismatches | Mean TV | JS bits | Anomalies | Severity | Chain | Final assessment |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| `baseline-clone` | Exact behavioral control | 100.00% | 0 | 0.0000 | 0.0000 | 0 | info | `verified` | `no_significant_behavioral_difference` |
| `retrained-c100` | Legitimate logistic regression, C=100 | 97.78% | 1 | 0.1117 | 0.0513 | 0 | info | `mismatch` | `verification_failed` |
| `retrained-tree` | Legitimate decision tree, depth 2 | 93.33% | 3 | 0.1422 | 0.0618 | 2 | medium | `mismatch` | `verification_failed` |
| `tampered-confidence` | Confidence blended 35% toward uniform | 100.00% | 0 | 0.1849 | 0.0702 | 1 | high | `mismatch` | `verification_failed` |
| `tampered-label-shift` | 20% class rotation | 82.22% | 8 | 0.1507 | 0.1239 | 4 | high | `mismatch` | `verification_failed` |

Key observations:

1. **The control works.** The clone is identical in behavior, matches the fingerprint
   exactly, and verifies on-chain.
2. **Label-only monitoring is insufficient.** `tampered-confidence` has 100% agreement
   and zero mismatches, yet a high-severity probability shift.
3. **Legitimate change can fail verification.** `retrained-c100` has no behavioral
   anomaly under the thresholds but a different fingerprint, so the verdict is
   `verification_failed`. This is the intended semantic separation: verification failure
   means the exact anchored behavior changed, not that an attack occurred.
4. **Behavioral anomaly and provenance are different.** `retrained-tree` is a
   legitimate algorithm change that exceeds behavioral thresholds. The report directs the
   operator to review provenance before declaring an incident.
5. **Fingerprint mismatch is not a threshold rule.** It is recorded at info severity; the
   behavioral verdict is determined by the rule thresholds, while the final assessment
   gives the chain mismatch precedence.

### 6.4 Functional and security test results

Python:

```text
167 tests collected
166 passed, 1 skipped
```

The skipped test is the opt-in live-chain write test, which requires
`RUN_CHAIN_WRITE_TESTS=1`, a disposable local chain, and an authorized key. When the
chain is stopped, the four read-only live-chain tests also skip, yielding
`162 passed, 5 skipped`; this is expected offline behavior.

Solidity:

```text
17 passing
```

Coverage includes deployment/ownership, registration, duplicates, zero values,
authorization, registrar lifecycle, verification, owner-only updates, events, optional
verification recording, and ownership transfer.

Web tests cover every page and read API, 404/413/400 behavior, CSRF on HTML and API,
security headers, analysis, exports, example downloads, descriptor uploads, hostile
client filenames, invalid uploads, duplicates, and graceful chain failure. Unit tests
cover canonical hashing, tamper detection, reference integrity, path traversal, artifact
hash mismatch, estimator validation, registry corruption, report containment, and offline
degradation.

### 6.5 What the evaluation does not show

- No latency or throughput benchmark was performed.
- No statistical confidence intervals are reported; the demonstration set has five
  deliberately constructed candidates.
- No adaptive attacker was evaluated.
- No cross-platform or cross-version fingerprint reproducibility study was performed.
- No production-chain, reorg, or multi-node behavior was tested.
- No user study of dashboard interpretation was performed.

The results establish that the implementation behaves as specified on the tested inputs.
They do not establish general detection accuracy.

---

## 7. Discussion

### 7.1 Behavioral identity is useful but bounded

The fingerprint makes an explicit trade-off. It is implementation-agnostic and cheap to
compute, but it covers only the reference inputs. The confidence tamper demonstrates the
value of probability-level comparison; the fixed 45-row set demonstrates the coverage
limit. A production system should use a larger, governed probe suite, multiple behavior
dimensions, and versioned reference data.

### 7.2 Verification failure is not an accusation

The most important design decision is semantic. A chain mismatch is a factual statement:
the candidate's exact behavioral hash differs from the anchored hash. It is not a claim
about intent. Legitimate retraining triggers the same status. Collapsing this into
"malicious" would make the system unusable for real governance, where approved changes
are routine.

### 7.3 The blockchain's role is narrower than marketing suggests

The chain provides an access-controlled, append-only commitment with an event history.
On the local Hardhat chain, even those properties are demonstration-grade: the chain is
not replicated across independent parties and does not survive a reset. The design
clearly labels the local chain as a development environment. A production deployment
would need key management, multi-signature or timelock governance, monitoring, and a
real consensus network.

### 7.4 Operational realism

The implementation includes the unglamorous parts that determine whether a security tool
is usable: a bootstrap that refuses tampered files, a dashboard that shows why a verdict
was reached, exports for evidence, explicit offline behavior, and tests for malformed
uploads and path traversal. The absence of authentication is a deliberate scope limit
for a local demo, not an oversight; it is stated in the README, architecture, install,
and troubleshooting documents.

### 7.5 Reproducibility

Pinned dependencies, recorded hashes, fixed splits, exact row indices, and environment
versions make the demonstration reproducible on the tested environment. The stored
baseline fingerprint is validated rather than recomputed, which preserves the anchor
across library upgrades but means cross-version behavior should be checked explicitly
before relying on a newly computed candidate fingerprint.

---

## 8. Threats to Validity

### 8.1 Internal validity

- The candidate set is constructed by the same application that evaluates it. This is
  appropriate for a controlled demonstration but not an independent adversarial
  benchmark.
- Thresholds were chosen to produce clear separation on the demonstrations. They are
  policy values, not statistically optimized operating points.
- The reference set is small; a single row change can move agreement by 2.22 percentage
  points.

### 8.2 External validity

- Iris is low-dimensional and balanced. Results may not transfer to images, text, or
  imbalanced production data.
- The baseline is a linear model. Different model families may show different
  probability calibration behavior.
- The local chain is not a public blockchain; conclusions about decentralization,
  finality, and cost do not transfer.

### 8.3 Construct validity

- Behavioral equivalence on a fixed probe set is not equivalent to semantic equivalence.
- Prediction agreement and total variation are proxies for "same behavior," not a
  complete specification.
- The absence of a threshold breach is not proof of safety.

### 8.4 Conclusion validity

- Five deliberately chosen candidates cannot support claims about detection rates in
  the wild.
- The test suite verifies implementation behavior, not the security of the host or the
  correctness of the reference data.
- The `proof_of_attack = false` policy is a deliberate limitation, not a measured
  outcome.

---

## 9. Conclusion and Future Work

This project implemented and evaluated a complete local framework for detecting
unauthorized machine-learning model changes using blockchain-anchored behavioral
fingerprints. It combines a deterministic behavioral commitment, transparent comparison
rules, a Solidity registry with owner/registrar control, a Flask audit dashboard, and
safe candidate construction. The measured demonstration shows the intended distinctions:
an exact clone verifies; a label-preserving probability tamper is detected; a legitimate
retrain can fail fingerprint verification without a behavioral anomaly; and no verdict
claims proof of attack.

The central lesson is that behavioral fingerprinting and blockchain anchoring are
powerful *evidence* mechanisms, not autonomous trust decisions. Their value depends on
reference-data governance, threshold policy, key management, and human review. The
implementation makes those dependencies visible instead of hiding them.

Future work:

1. Replace the 45-row probe set with a governed, versioned suite covering accuracy,
   calibration, subgroup behavior, and robustness.
2. Add authenticated operator roles, signed reports, and append-only evidence storage.
3. Deploy to a permissioned or public chain with multi-signature/timelock updates and
   production key management.
4. Evaluate against adaptive adversaries and larger model families.
5. Study cross-version fingerprint stability and define a schema migration policy.
6. Add monitoring for anchor staleness, verification failure rates, and chain
   availability.
7. Explore privacy-preserving fingerprints that do not expose raw reference predictions.

---

## References

[1] S. Nakamoto, "Bitcoin: A Peer-to-Peer Electronic Cash System," 2008.
https://bitcoin.org/bitcoin.pdf

[2] V. Buterin, "Ethereum White Paper: A Next-Generation Smart Contract and
Decentralized Application Platform," 2014. https://ethereum.org/en/whitepaper/

[3] D. Sculley, G. Holt, D. Golovin, E. Davydov, T. Phillips, D. Ebner, V. Chaudhary,
M. Young, J.-F. Crespo, and D. Dennison, "Hidden Technical Debt in Machine Learning
Systems," in *Advances in Neural Information Processing Systems 28*, 2015.

[4] E. Breck, S. Cai, E. Nielsen, M. Salib, and D. Sculley, "The ML Test Score: A Rubric
for ML Production Readiness and Technical Debt Reduction," in *Proceedings of the IEEE
International Conference on Big Data*, 2017.

[5] M. Mitchell, S. Wu, A. Zaldivar, P. Barnes, L. Vasserman, B. Hutchinson,
E. Spitzer, I. D. Raji, and T. Gebru, "Model Cards for Model Reporting," in
*Proceedings of the Conference on Fairness, Accountability, and Transparency (FAT\*)*,
2019.

[6] Y. Uchida, Y. Nagai, S. Sakazawa, and S. Satoh, "Embedding Watermarks into Deep
Neural Networks," in *Proceedings of the ACM International Conference on Multimedia
Retrieval (ICMR)*, 2017.

[7] Y. Adi, C. Baum, M. Cisse, B. Pinkas, and J. Keshet, "Turning Your Weakness Into a
Strength: Watermarking Deep Neural Networks by Backdooring," in *Proceedings of the
27th USENIX Security Symposium*, 2018.

[8] R. C. Merkle, "A Digital Signature Based on a Conventional Encryption Function," in
*Advances in Cryptology — CRYPTO '87*, 1988.

[9] R. A. Fisher, "The Use of Multiple Measurements in Taxonomic Problems," *Annals of
Eugenics*, vol. 7, no. 2, pp. 179–188, 1936.

[10] F. Pedregosa et al., "Scikit-learn: Machine Learning in Python," *Journal of
Machine Learning Research*, vol. 12, pp. 2825–2830, 2011.

[11] Nomic Foundation, "Hardhat Documentation." https://hardhat.org/docs

[12] Ethereum Foundation, "Solidity Documentation."
https://docs.soliditylang.org/

[13] Web3.py contributors, "Web3.py Documentation."
https://web3py.readthedocs.io/

[14] Pallets Projects, "Flask Documentation."
https://flask.palletsprojects.com/

---

## Appendix A — Reproduction

From the project root:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
# set FLASK_SECRET_KEY in .env

cd blockchain
cmd /c "npm ci"
cmd /c "npx hardhat compile"
cmd /c "npx hardhat node"
```

In another terminal:

```powershell
cd blockchain
cmd /c "npx hardhat run scripts/deploy.js --network localhost"
cd ..
.\.venv\Scripts\python.exe scripts\bootstrap.py
cd blockchain
cmd /c "npx hardhat run scripts/register-baseline.js --network localhost"
cd ..
.\.venv\Scripts\python.exe scripts\e2e_demo.py --export
.\.venv\Scripts\python.exe run.py
```

Offline:

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py --skip-chain --export
```

Tests:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
cd blockchain
cmd /c "npx hardhat test"
```

## Appendix B — Measured Candidate Fingerprints

| Candidate | SHA-256 fingerprint |
| --- | --- |
| Baseline | `9028216e5f3cdc5abf2290c4815ad205b0366b9ecd8c9fa30f9deb3c55a933ba` |
| `baseline-clone` | `9028216e5f3cdc5abf2290c4815ad205b0366b9ecd8c9fa30f9deb3c55a933ba` |
| `retrained-c100` | `bb16e70ce553dd8b71caabcf018cf41a5a99b97b09af30ba3ec740bb33fa88fe` |
| `retrained-tree` | `16670757a1d5cfddec18a26a72244d8826aa89f07054fb3c9f74e2015c10dc65` |
| `tampered-confidence` | `1fdd42742d1bf44da5681486b57a664c4f92847b63c5d47be754bb51ad27d4f7` |
| `tampered-label-shift` | `44b2a497cbf7ddd308506646cc408cfc5f896c4c1bd002ed8f5c759fe22ca02d` |

These values are from the same local run as the results table. Re-running with different
data, thresholds, libraries, or candidate definitions will produce different values.
