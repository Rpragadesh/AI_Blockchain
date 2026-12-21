# Troubleshooting

This guide maps symptoms to likely causes and safe recovery steps. It separates local
application problems from chain problems and from expected integrity refusals.

Run all commands from the project root unless a step says otherwise.

---

## 1. First diagnostic checklist

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pytest -q
Invoke-RestMethod http://127.0.0.1:5000/healthz
cd blockchain
cmd /c "npx hardhat test"
cmd /c "npx hardhat run scripts/deploy.js --network localhost"
```

Then check:

- `data/models/baseline/` contains a model and metadata;
- `data/fingerprints/baseline_fingerprint.json` exists;
- `blockchain/deployments/localhost.json` exists and contains an address;
- the Hardhat node is listening on `127.0.0.1:8545`;
- `.env` has a real `FLASK_SECRET_KEY`;
- the console log has the actual exception, not just the flash message.

Useful application endpoints:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/healthz
Invoke-RestMethod http://127.0.0.1:5000/api/blockchain/status
```

The `/healthz` response includes `bootstrap_error` when startup bootstrap failed. The
blockchain API includes the safe connection/configuration error.

---

## 2. Python and environment problems

### `python` or `pip` is not recognized

Install Python 3.12 and ensure it is on `PATH`, or use the Windows launcher:

```powershell
py -3.12 --version
py -3.12 -m venv .venv
```

Then always invoke the environment directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Linux/macOS: `.venv/bin/python`.

### `ModuleNotFoundError: No module named ...`

The app is usually running under the wrong interpreter. Check:

```powershell
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable)"
.\.venv\Scripts\python.exe -m pip list
```

Install dependencies into the environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### PowerShell blocks `Activate.ps1` or npm scripts

You do not need to activate the environment. Invoke `.\.venv\Scripts\python.exe`
directly.

For `npx`, use:

```powershell
cmd /c "npx hardhat test"
```

or run in Command Prompt. Do not weaken the machine-wide execution policy just for this
project.

### Dependency installation fails

- Confirm Python is 3.12.x; the pins target that environment.
- Confirm Node is 22.x.
- Use `npm ci` from `blockchain/` for the locked dependency set.
- If a corporate proxy blocks the Solidity compiler download, configure npm/HTTP proxy
  settings or pre-populate the Hardhat compiler cache; then rerun `npx hardhat compile`.
- Do not mix global and local Hardhat installs. Use the project's `node_modules`.

---

## 3. Flask startup problems

### Port already in use

Change `.env`:

```dotenv
FLASK_PORT=5001
```

Or identify the listener:

```powershell
Get-NetTCPConnection -LocalPort 5000
```

Stop the other process or use a different port. Do not start multiple app instances that
write the same SQLite/data directory concurrently.

### App starts but dashboard says bootstrap error

Read the flash/error text and the console exception. Common causes:

- reference data was altered (`DatasetIntegrityError`);
- baseline artifact/metadata/fingerprint mismatch (`BaselineIntegrityError`);
- invalid numeric environment variable (`MIN_PREDICTION_AGREEMENT=abc`, etc.);
- a configured data directory is not writable;
- an interrupted previous run left partial files.

Validate configuration:

```powershell
.\.venv\Scripts\python.exe -c "from fingerprint_ai.config import load_settings; s=load_settings(); print(s)"
```

Validate baseline status:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py
```

### Insecure development secret warning

Generate a strong value and replace the `FLASK_SECRET_KEY` line without printing the
secret a second time:

```powershell
$secret = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
(Get-Content .env) -replace '^FLASK_SECRET_KEY=.*$', "FLASK_SECRET_KEY=$secret" | Set-Content .env
```

Restart the app. Do not expose the default-secret app to a network.

### 400 "Invalid or missing CSRF token"

The session token is missing or stale. In a browser:

1. Reload the page.
2. Confirm cookies are enabled for the site.
3. Submit the form again.

For programmatic POSTs, send the token from the page session in the `X-CSRF-Token`
header. Testing mode disables CSRF only for tests; the real app does not.

### 413 "Upload too large"

The descriptor exceeds `MAX_UPLOAD_BYTES` (default 16,384 bytes) or the request exceeds
the Flask content limit. Reduce the JSON or raise the limit deliberately in `.env`,
restarting the app afterward. Do not raise it without also considering validation and
resource limits.

---

## 4. Blockchain connection problems

### Chain status is `unavailable`

Check, in order:

```powershell
# Is the node listening?
Get-NetTCPConnection -LocalPort 8545

# Does the app's RPC URL match?
Select-String -Path .env -Pattern "RPC_URL|CHAIN_ID|CONTRACT"

# Is there a deployment file with an address?
Get-Content blockchain\deployments\localhost.json -TotalCount 12
```

Then confirm with the API:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/blockchain/status
```

The error field explains the specific cause. Typical messages:

| Message | Cause | Fix |
| --- | --- | --- |
| `Cannot connect to blockchain RPC ...` | Node not running / wrong URL | Start `npx hardhat node`, fix `RPC_URL` |
| `Connected chain id ... does not match ...` | Wrong network | Use chain ID 31337 or update `CHAIN_ID` intentionally |
| `No deployed contract is configured` | No deployment file or `CONTRACT_ADDRESS` | Deploy or set the address |
| `No contract bytecode exists ...` | Stale address after chain restart | Redeploy and re-register |
| `Contract ABI not found` | Artifacts missing | `npx hardhat compile`, redeploy |
| `CONTRACT_ADDRESS is not a valid Ethereum address` | Typo in `.env` | Fix or clear the override |

Do not start a second Hardhat node if one is already listening. If you do, the second
may fail or use a different ephemeral state.

### Deployment file points to an old chain

A local Hardhat chain does not persist. After a restart:

```powershell
cd blockchain
cmd /c "npx hardhat run scripts/deploy.js --network localhost"
cd ..
.\.venv\Scripts\python.exe scripts\bootstrap.py --register
```

The new address and transaction are different. Old reports remain historical records;
they are not evidence about the new chain.

### Registration says the account is not authorized

The contract owner is the deployer. Registrars must be authorized by the owner. Check
the owner shown on `/blockchain` and compare it with your configured account.

Options:

- use the owner/deployer key;
- have the owner call `authorizeRegistrar` for your account;
- use the Hardhat script, which uses the unlocked deployer account.

Do not put a public-network funded key in `.env` for this demonstration.

### Registration says a different fingerprint is already registered

This is intentional. The contract rejects duplicate registration and the Python service
refuses to overwrite. Review the existing record. If the new baseline is authorized:

1. Verify the local baseline is the intended one.
2. Perform the owner-only update with a reason.
3. Confirm the version/hash/event changed.

If the local baseline is wrong, do not update the anchor; fix the local baseline first.

### `verification_failed` but the candidate looks fine

This is usually correct. The on-chain record stores one exact baseline hash. Any
behavioral change, including legitimate retraining, produces a different fingerprint and
therefore a mismatch. Check the comparison page:

- zero behavioral anomalies + chain mismatch = fingerprint integrity failure, not proof
  of an attack;
- behavioral anomalies + chain mismatch = both signals are present;
- no chain (`unavailable`) = no on-chain claim was made.

Review provenance, then decide whether to update the anchor.

### "Anchor may be stale or the local baseline may have been altered"

The local baseline hash and the registered hash differ. Possible causes:

- the baseline was retrained after registration;
- the reference data or baseline artifact was replaced;
- the chain was redeployed/registered from a different baseline;
- someone modified the local metadata.

Confirm the intended baseline, then perform an authorized update if appropriate. The
framework will not silently fix this.

---

## 5. Integrity refusals

These errors are safety features. Do not "fix" them by deleting evidence until you have
recorded what changed.

### Reference dataset integrity check failed

The reference CSV SHA-256 does not match its metadata. Causes: manual edit, line-ending
conversion, partial write, or replaced file.

For a disposable local environment, preserve the current files for investigation, then
regenerate the fixed split. `bootstrap.py --force` alone does **not** regenerate a
tampered reference CSV: bootstrap deliberately re-validates the existing reference data
and refuses to overwrite it. Remove (or rename) the reference CSV and its metadata first,
then run the bootstrap:

```powershell
New-Item -ItemType Directory -Force -Path data\reference-backup | Out-Null
Copy-Item data\reference\iris_reference.csv data\reference-backup\
Copy-Item data\reference\iris_reference.meta.json data\reference-backup\
Remove-Item data\reference\iris_reference.csv, data\reference\iris_reference.meta.json
.\.venv\Scripts\python.exe scripts\bootstrap.py --force
```

This recreates the reference and training splits with seed 42 and rebuilds the baseline,
its fingerprint, and the demonstration candidates. Because the split is deterministic for
the pinned scikit-learn and Iris version, a recreated file normally has the same hash; a
different hash means the underlying data or library version changed. Either way, an
existing on-chain anchor now refers to the previous fingerprint. Re-register only through
an authorized owner update with a documented reason. For an environment you care about,
preserve the current files and audit reports before regenerating, and investigate how
they changed.

### Trusted baseline artifact changed on disk

The baseline joblib no longer matches metadata. Restore the intended artifact or
retrain:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py --force
```

The same anchor-staleness warning applies.

### Candidate artifact hash does not match its registry entry

The candidate file was modified or replaced. Regenerate the demonstration candidates:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py --force
```

Or remove only the affected candidate and its registry entry through a controlled
process. Do not copy an arbitrary joblib into the candidates directory; the app will
refuse it, and doing so would bypass the upload security boundary.

### Candidate registry is unreadable or invalid

`data/models/candidates/registry.json` is corrupt. Restore it from a backup, or
regenerate candidates with `--force` in a disposable environment. Preserve reports first
if you need them.

### Fingerprint file hash mismatch

The stored JSON was edited. Restore it or recompute through a controlled bootstrap. The
loader rejects a document whose canonical hash does not match `fingerprint_hash`.

---

## 6. Upload problems

| Message | Fix |
| --- | --- |
| `Only .json candidate descriptor files are supported` | Upload JSON, not Python/pickle/joblib |
| `Descriptor must be UTF-8 encoded JSON` | Re-encode the file as UTF-8 |
| `Descriptor is not valid JSON` | Fix the JSON syntax |
| `Descriptor contains unsupported fields` | Remove unknown top-level fields |
| `schema_version must be 'candidate-spec/1.0'` | Use the exact schema string |
| `candidate_id must be ...` | Use 3–49 lowercase letters/digits/`-`/`_`, starting alphanumeric |
| `display_name must be 3-80 characters` | Fix the display name |
| `mode must be one of ...` | Use `class_rotation` or `confidence_smoothing` |
| `Unsupported params` | Remove unused parameters; smoothing accepts only `blend` |
| `Parameter '...' must be ...` | Fix type/range (see ARCHITECTURE) |
| `Candidate '...' already exists` | Choose a new ID; do not overwrite an analyzed candidate |
| `Provide either a descriptor file or JSON text, not both` | Use one input source |
| `Choose a descriptor file or paste descriptor JSON` | Provide one input source |
| `Descriptor exceeds the ... limit` | Reduce size or deliberately raise the limit |

Uploads are validated before the server builds an artifact. Rejected uploads write
nothing. Client filenames are not used as server paths.

---

## 7. Reports and exports

### Report JSON exists but CSV/PDF are missing on disk

The UI generates exports on demand; it does not pre-write them. `scripts/e2e_demo.py
--export` writes CSV/PDF next to each JSON report. Use the Reports page or rerun:

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py --export
```

### Report or export returns 404

The audit row exists, but the JSON file is missing, outside the reports directory, or
corrupt. Check the audit row's `report_path` and the configured `REPORTS_DIR`. Restore
the file or rerun the analysis. The loader intentionally refuses to serve arbitrary
paths.

### PDF export fails

Confirm ReportLab is installed in the same environment:

```powershell
.\.venv\Scripts\python.exe -m pip show reportlab
```

Check write permissions for the reports directory. The UI shows a flash error and
returns to the audit page; the console log contains the exception.

### CSV looks garbled in a spreadsheet

CSV exports use a UTF-8 BOM for spreadsheet compatibility. If a tool still misreads it,
import explicitly as UTF-8. The JSON export is the lossless source.

### Timestamps look different

Reports store UTC ISO-8601 timestamps. The UI renders them in UTC with a readable
format. Local chain timestamps are derived from block timestamps, also rendered in UTC.

---

## 8. Test problems

### Integration tests are skipped

Expected when no chain is available:

- the read tests skip if `BlockchainRegistry.status()` is not `available`;
- the write test skips unless `RUN_CHAIN_WRITE_TESTS=1`;
- the write test also skips if no private key is configured.

To exercise the read tests, start the node, deploy, bootstrap, and register first.

### The live-chain test reports `mismatch`

If the local baseline changed after registration, the test asserts an honest mismatch
rather than a false success. Redeploy/re-register the current baseline if that is the
intended anchor, or restore the intended local baseline.

### Tests modify my data

Unit tests use temporary directories and an offline RPC URL; they do not use `data/`.
The live integration module uses the real environment and the optional write test adds a
probe record to the local chain. Never enable write tests against a chain you want to
preserve.

### Hardhat test hangs or times out

- Confirm Node 22.x.
- Confirm `npm ci` completed.
- Run `npx hardhat compile` first.
- Check whether another process is consuming the in-process test port resources.
- The Mocha timeout is 60 seconds; a very slow machine may need a longer timeout, but
  investigate first.

---

## 9. Front-end problems

### Sidebar does not collapse / charts do not render

Vendor assets are local under `webapp/static/vendor/`. Verify they exist, then hard-refresh
the browser (Ctrl+F5) to bypass a stale cache. The CSP permits only same-origin scripts
and styles plus inline styles/scripts for the local UI.

### Buttons appear to do nothing

Check the browser console and the Flask console. A `400` usually means a missing/stale
CSRF token; a `413` means the request exceeded the size limit. Confirm JavaScript is
enabled for local scripts.

### Confirm dialogs

Destructive actions (retrain, register, update) use browser confirmation dialogs. If
your browser blocks dialogs, the action may not submit.

---

## 10. Collecting a useful diagnostic report

If you need help, collect:

```powershell
.\.venv\Scripts\python.exe --version
node --version
.\.venv\Scripts\python.exe -m pip freeze
.\.venv\Scripts\python.exe scripts\bootstrap.py --skip-chain --json
.\.venv\Scripts\python.exe -m pytest -q
cd blockchain
cmd /c "npx hardhat test"
```

Also include:

- the exact failing command and its output;
- the relevant Flask/console traceback;
- the safe error text from `/api/blockchain/status`;
- whether the chain was running and whether the baseline was registered;
- the active thresholds, without secrets.

Do **not** include:

- `.env` contents or private keys;
- seed phrases;
- full signed transactions;
- personal data from an external environment.

---

## 11. Safe recovery principles

1. Preserve audit reports and logs before regenerating state.
2. Regenerate local data with `--force` only in a disposable or properly authorized
   environment.
3. Never overwrite an on-chain record to "make the badge green"; use the owner-only
   update flow with a documented reason.
4. Never copy a deployment file from another machine and claim its address or
   transaction for this run.
5. Treat integrity refusals as findings to investigate, not as bugs to bypass.
6. Rehearse recovery in an isolated `FINGERPRINT_DATA_DIR` before touching a baseline
   you need.
