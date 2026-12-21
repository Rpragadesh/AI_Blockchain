# Testing

The project has two test suites and one end-to-end demonstration:

- Python: unit, service, web, report, and live-chain integration tests (`pytest`);
- Solidity: registry behavior and access control (`hardhat test`);
- Demonstration: real analyses with optional JSON/CSV/PDF exports.

Results below are measured, not estimated.

---

## 1. Verified results

Run from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Verified output:

```text
166 passed, 1 skipped in 7.70s
```

Collect-only count: `167 tests collected`.

The skipped test is `test_live_register_update_and_record_verification`, the opt-in
live-chain write test. The four read-only live-chain tests ran against the local Hardhat
node; they skip automatically when the configured RPC endpoint or contract is
unavailable. With the node stopped, the same suite reports `162 passed, 5 skipped`,
which is expected offline behavior rather than a failure.

Run the contract tests:

```powershell
cd blockchain
cmd /c "npx hardhat test"
```

Verified output: `17 passing`.

---

## 2. Python test architecture

### 2.1 Configuration

`pytest.ini` sets:

```ini
[pytest]
testpaths = tests
addopts = -ra
markers =
    integration: requires a running local Hardhat node with the registry deployed
filterwarnings =
    ignore::DeprecationWarning
```

The `integration` marker documents the live-chain tests. They are not excluded by
default; the module skips when the chain is unavailable.

### 2.2 Isolation

`tests/conftest.py` creates a temporary external data directory and overrides every
configurable path for each fixture. It also sets:

- `RPC_URL=http://127.0.0.1:9` (a closed port);
- missing deployment and artifact paths;
- empty contract address and private key;
- a test-only Flask secret;
- the default detection thresholds.

This means offline unit tests never contact the developer's live chain. Read-only tests
share one bootstrapped temporary directory for speed; tests that mutate state get a fresh
directory. The environment is restored after each context.

The Flask fixture calls `create_app(..., initialize=False, testing=True)`. Testing mode
disables CSRF by default for convenience. Separate tests construct a non-testing app to
prove CSRF enforcement on HTML and API POST requests.

### 2.3 What is covered

| Area | Test file | Representative checks |
| --- | --- | --- |
| Dataset | `tests/test_dataset.py` | Deterministic split, stratification, fixed columns, reuse of verified data, tamper detection, regeneration when missing |
| Fingerprint | `tests/test_fingerprint.py` | Canonical JSON order/compactness, non-finite rejection, known SHA-256 vector, schema shape, identical behavior → identical hash, save/load round trip, tampered document rejection, label-only models, invalid probability matrices |
| Comparator | `tests/test_comparator.py` | Agreement and mismatch indices, divergence metrics, threshold breaches, missing probabilities, incompatible references/model IDs/schemas, verdict precedence |
| Models | `tests/test_models.py` | Estimator validation, deterministic behavior shifts, parameter bounds, descriptor normalization/defaults, invalid descriptors, safe candidate creation, duplicate IDs, artifact hash tampering, path traversal, registry corruption |
| Services | `tests/test_services.py` | Idempotent bootstrap, baseline hash cross-checks, artifact/metadata/reference tampering, offline analysis, graceful chain degradation, tamper detection, candidate detail persistence, audit lookup, independent hash verification, offline registration failure, dashboard context |
| Audit | `tests/test_audit.py` | Schema idempotence, round trip, upsert by audit ID, summary counts, newest-first ordering and limits, missing records |
| Reports | `tests/test_reports.py` | Report schema/limitations, JSON validity, CSV content, PDF signature, path round trip, traversal/missing rejection, reports-dir containment |
| Blockchain client | `tests/test_blockchain.py` | bytes32 round trip, invalid hashes, wrong-length bytes, unavailable status, invalid configured address, offline reads, offline writes, reason validation, error redaction/truncation, deployment metadata |
| Web | `tests/test_web.py` | Every page and read API renders, 404s, security headers, health, dashboard API, audit limit validation, analysis route, unknown candidate, CSRF on HTML and API, verifier API, exports, example downloads, text/file uploads, filename path-ignoring, invalid upload matrix, duplicate upload, size limits, 413 handling, graceful baseline/chain actions, invalid ID redirect, bootstrap-error display |
| Live chain | `tests/test_integration_chain.py` | Chain/contract status, deployment consistency, verification of the registered baseline, rejection of an unregistered candidate, optional write flow |

The web upload matrix covers wrong extensions, malformed JSON, missing/extra fields,
invalid IDs, invalid modes, invalid parameter types/ranges, and duplicate IDs. The
descriptor path is also tested with a hostile client filename to show that it cannot
select a server path.

### 2.4 Live-chain tests

`tests/test_integration_chain.py` uses the real settings from `.env`:

- it skips if `BlockchainRegistry.status()` is not `available`;
- the read tests assert only values returned by the running chain or deployment record;
- if the local baseline no longer matches the on-chain hash, the test asserts the honest
  `mismatch` state instead of failing or pretending it is verified;
- it never fabricates an address or transaction hash.

Run just the integration module:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\test_integration_chain.py -q
```

Run with the integration marker:

```powershell
.\.venv\Scripts\python.exe -m pytest -m integration -q
```

### 2.5 Optional write test

The write test adds a uniquely named probe model (`pytest-probe-<random>`) to the local
chain, updates it, and records a verification event. It is skipped unless explicitly
enabled:

```powershell
$env:RUN_CHAIN_WRITE_TESTS = "1"
.\.venv\Scripts\python.exe -m pytest tests\test_integration_chain.py -q
```

Requirements:

- a disposable local Hardhat chain;
- the registry deployed;
- `BLOCKCHAIN_PRIVATE_KEY` configured for the owner or an authorized registrar.

Do not run this against a chain whose records you want to keep. The test intentionally
writes state. It is excluded from the verified `166 passed, 1 skipped` result because
the environment variable was not set.

---

## 3. Solidity tests

From `blockchain/`:

```powershell
cmd /c "npx hardhat test"
```

Verified: `17 passing`.

Coverage:

| Group | Checks |
| --- | --- |
| Deployment/ownership | Deployer becomes owner; empty state |
| Registration | Trusted hash stored; event emitted; complete record returned; duplicate rejected; zero hash/empty ID rejected; unauthorized account rejected |
| Registrar management | Owner authorizes a registrar; registrar can register; revoked registrar cannot |
| Verification | Matching candidate returns true; mismatch returns false; unknown model reverts |
| Updates | Owner updates with old/new events; non-owner rejected; missing reason/unknown model rejected |
| Verification recording | Registrar records an event; outsider rejected |
| Ownership transfer | Ownership moves; old owner loses authority |

The Hardhat tests use the in-process Hardhat network and do not require the separate
`npx hardhat node` process. They are independent of the live-chain integration tests.

---

## 4. End-to-end demonstration

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py --export
```

This is not a pytest test, but it exercises the real configured environment end to end:
bootstrap validation, candidate loading, fingerprinting, comparison, chain verification,
report persistence, and exports.

Measured results from the verified run:

| Candidate | Agreement | Mean TV | Anomalies | Chain | Assessment |
| --- | ---: | ---: | ---: | --- | --- |
| `baseline-clone` | 100.00% | 0.0000 | 0 | `verified` | `no_significant_behavioral_difference` |
| `retrained-c100` | 97.78% | 0.1117 | 0 | `mismatch` | `verification_failed` |
| `retrained-tree` | 93.33% | 0.1422 | 2 | `mismatch` | `verification_failed` |
| `tampered-confidence` | 100.00% | 0.1849 | 1 | `mismatch` | `verification_failed` |
| `tampered-label-shift` | 82.22% | 0.1507 | 4 | `mismatch` | `verification_failed` |

Offline variant:

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py --skip-chain --export
```

Expect `blockchain_status: unavailable` and no verified claim. The behavioral numbers
should be the same when the same reference data, artifacts, libraries, and thresholds are
used.

---

## 5. Manual test plan

Automated tests do not cover visual rendering or a real browser session. Use this plan
for a release/demo check.

### 5.1 Startup

1. Start the Hardhat node, deploy, bootstrap, and register.
2. Start the app with `python run.py`.
3. Confirm the console shows the host/port and data directory.
4. Confirm `/healthz` returns `"ok": true` and `"baseline_ready": true`.

### 5.2 Pages

Visit each page and confirm no error page, broken layout, or missing static asset:

- `/` dashboard;
- `/baseline`;
- `/candidates`;
- `/audits`;
- `/blockchain`;
- `/reports`;
- `/about`;
- a known `/comparison/<audit_id>`;
- a known `/audits/<audit_id>`.

Check the sidebar on desktop and the mobile toggle at a narrow viewport. Confirm the
chain badge shows Available/Unavailable correctly.

### 5.3 Analysis flow

1. Open `/candidates`.
2. Run analysis on `baseline-clone`; expect 100% agreement, verified chain, no significant
   difference.
3. Run `tampered-confidence`; expect 100% label agreement, a high `mean_probability_shift`,
   and `verification_failed`.
4. Run `tampered-label-shift`; expect 82.22% agreement, prediction disagreement, and
   `verification_failed`.
5. Open each comparison page and confirm charts, mismatch rows, probability shifts,
   hashes, and limitations render.

### 5.4 Upload flow

1. Download the example descriptor.
2. Upload it unchanged; expect a new candidate and redirect to its detail page.
3. Upload the same ID again; expect rejection.
4. Paste the JSON instead of a file; expect success with a new ID.
5. Supply both file and text; expect rejection.
6. Try a `.py`, `.pkl`, or `.joblib` file; expect rejection.
7. Try malformed JSON and an unknown mode; expect a safe error.
8. Try a request larger than the limit; expect a `413` page, not a crash or silent success.

### 5.5 CSRF and errors

1. Submit an analysis form after stripping `csrf_token`; expect `400`.
2. Use the API POST without `X-CSRF-Token`; expect `400`.
3. Request an unknown audit/export; expect `404`.
4. Navigate to an invalid candidate ID; expect a safe redirect with an error message.

### 5.6 Blockchain states

1. With the node running and baseline registered, confirm `verified` for the clone.
2. Stop the node and refresh the Blockchain page; confirm `unavailable` and no crash.
3. Run an analysis offline; confirm local comparison still works and the report says no
   on-chain claim.
4. Restart the node, redeploy, and register; confirm the address changes and the page
   reflects the new deployment.
5. Use **Retrain baseline** on a disposable setup; confirm the anchor becomes a mismatch
   and no automatic chain overwrite occurs.
6. Perform an owner-only update with a reason; confirm the version/hash change and event
   visibility.

### 5.7 Exports

For one audit, download JSON, CSV, and PDF. Confirm:

- JSON parses and contains `report_schema`, fingerprints, comparison, and assessment;
- CSV opens in a spreadsheet and contains the summary and metric rows;
- PDF opens, shows the assessment and hashes, and includes limitations.

---

## 6. Reproducing the verified counts

The verified counts were produced with:

- Python 3.12.10;
- the pinned `requirements.txt` versions;
- the local Hardhat chain available for the read-only integration tests;
- `RUN_CHAIN_WRITE_TESTS` unset;
- the default thresholds (`95.0`, `0.15`, `0.50`, `0.05`).

If the chain is not running, more integration tests skip and the pass/skip counts change.
If `RUN_CHAIN_WRITE_TESTS=1`, the write test runs and the skip count changes. Report the
actual observed output for your environment rather than assuming these numbers.

---

## 7. Known coverage gaps

- No browser automation (Playwright/Selenium); visual behavior is manually tested.
- No load, concurrency, or multi-worker test; the app is a single-process demonstration.
- No authentication/authorization test because the demo has no user accounts.
- No production-chain, reorg, or finality testing.
- No cross-version or cross-platform fingerprint reproducibility test.
- No signed-report or append-only-storage verification.
- No fuzzing of the descriptor schema or canonical JSON beyond targeted invalid cases.
- No test that a compromised host cannot alter local reports and the SQLite DB together;
  the threat model explicitly does not claim protection against that.
- The live integration tests depend on local operator state and may skip; they are not a
  substitute for a deterministic CI chain fixture.

These gaps are intentional scope boundaries, not hidden guarantees.
