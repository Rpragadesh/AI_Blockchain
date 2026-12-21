# Installation

This guide installs the verified local development environment for ModelSentinel. All
commands run from the project root unless a step says otherwise. Every path is relative:
the application resolves project files from its own root and from environment variables.

---

## 1. Prerequisites

| Requirement | Verified version | Notes |
| --- | --- | --- |
| Python | 3.12.10 | 3.12.x is the supported target |
| Node.js | 22.15.0 | 22.x LTS recommended |
| npm | bundled with Node | Used for Hardhat |
| Free port | `8545` | Hardhat JSON-RPC |
| Free port | `5000` | Flask (configurable) |

The Python and Node versions are the ones used for the measured test results in this
repository. Newer patch versions will usually work, but dependency pins in
`requirements.txt` and `blockchain/package-lock.json` define the tested combination.

Optional but useful:

- a terminal that can run both PowerShell and a POSIX shell, if you follow both command
  variants;
- a second terminal for the long-running Hardhat node.

---

## 2. Create the Python environment

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

Confirm the interpreter:

```powershell
.\.venv\Scripts\python.exe --version
```

Expected: `Python 3.12.x`.

If PowerShell blocks activation scripts, you do not need to activate the environment;
invoking `.\.venv\Scripts\python.exe` directly, as above, avoids execution-policy
issues.

---

## 3. Create the configuration file

Copy the placeholder template:

```powershell
Copy-Item .env.example .env
```

Linux/macOS:

```bash
cp .env.example .env
```

Generate a strong Flask secret:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Set the generated value in `.env` without printing it again:

```powershell
$secret = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
(Get-Content .env) -replace '^FLASK_SECRET_KEY=.*$', "FLASK_SECRET_KEY=$secret" | Set-Content .env
```

Linux/macOS:

```bash
secret="$(.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))')"
sed -i "s/^FLASK_SECRET_KEY=.*/FLASK_SECRET_KEY=$secret/" .env
```

`.env` is gitignored and must never be committed. `.env.example` contains placeholders
only.

### Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `FLASK_SECRET_KEY` | insecure dev value | Session/CSRF signing; replace before any shared use |
| `FLASK_HOST` | `127.0.0.1` | Bind address |
| `FLASK_PORT` | `5000` | HTTP port |
| `FLASK_DEBUG` | `0` | Keep `0` except for local debugging |
| `FINGERPRINT_DATA_DIR` | `data` | Root for generated state |
| `REFERENCE_DIR` | `data/reference` | Fixed reference/training CSVs |
| `MODELS_DIR` | `data/models` | Model artifacts |
| `BASELINE_DIR` | `data/models/baseline` | Trusted baseline |
| `CANDIDATES_DIR` | `data/models/candidates` | Candidate artifacts and registry |
| `UPLOADS_DIR` | `data/uploads` | Reserved for upload staging |
| `FINGERPRINTS_DIR` | `data/fingerprints` | Fingerprint JSON |
| `REPORTS_DIR` | `data/reports` | Audit report JSON/CSV/PDF |
| `AUDIT_DB_PATH` | `data/audit.db` | SQLite audit history |
| `MODEL_ID` | `iris-behavioral-classifier` | Logical model identity shared by all fingerprints |
| `MODEL_DISPLAY_NAME` | `Iris trusted baseline` | Human-readable label |
| `RANDOM_STATE` | `42` | Baseline training seed |
| `MIN_PREDICTION_AGREEMENT` | `95.0` | Minimum label agreement percentage |
| `MAX_MEAN_PROBABILITY_SHIFT` | `0.15` | Maximum mean total-variation shift |
| `MAX_MAX_PROBABILITY_SHIFT` | `0.50` | Maximum single probability difference |
| `MAX_ACCURACY_DROP` | `0.05` | Maximum reference accuracy drop |
| `RPC_URL` | `http://127.0.0.1:8545` | Hardhat JSON-RPC endpoint |
| `CHAIN_ID` | `31337` | Expected chain ID; mismatch degrades to unavailable |
| `CONTRACT_ADDRESS` | empty | Optional override; empty uses the deployment file |
| `CONTRACT_DEPLOYMENT_FILE` | `blockchain/deployments/localhost.json` | Address + ABI record |
| `CONTRACT_ARTIFACT_FILE` | Hardhat artifact path | ABI fallback |
| `BLOCKCHAIN_PRIVATE_KEY` | empty | Optional write key; local development accounts only |
| `BLOCKCHAIN_TIMEOUT_SECONDS` | `60` | Write receipt timeout |
| `MAX_UPLOAD_BYTES` | `16384` | Descriptor size limit |

Relative paths are resolved from the project root. Absolute paths are accepted for
external data directories; reports then record an absolute runtime path so exports
remain usable.

### Blockchain write key

Python-side registration and updates need `BLOCKCHAIN_PRIVATE_KEY` for the contract
owner or an authorized registrar. For the local Hardhat chain, the deployer account is
the owner.

Do **not** use a funded public-network key. The local development key is well known and
is only suitable for the disposable local chain. If you do not want to put any key in
`.env`, use the Hardhat registration script, which signs with an unlocked development
account.

---

## 4. Install the blockchain toolchain

```powershell
cd blockchain
cmd /c "npm ci"
cmd /c "npx hardhat compile"
```

Linux/macOS:

```bash
cd blockchain
npm ci
npx hardhat compile
```

`npm ci` uses `package-lock.json` for a reproducible install. If you intentionally
update dependencies, use `npm install` and review the lockfile change.

Compilation creates `blockchain/artifacts/` and `blockchain/cache/`. Both are generated
and gitignored.

If PowerShell reports that `npx.ps1` cannot be loaded because script execution is
disabled, prefix commands with `cmd /c` as shown, or run them from a Command Prompt.

---

## 5. Start the local chain

Keep this terminal open:

```powershell
cd blockchain
cmd /c "npx hardhat node"
```

The node prints its RPC URL (`http://127.0.0.1:8545`), chain ID (`31337`), and
development accounts with test keys. Treat those keys as public test material.

If port `8545` is already in use, a node is probably already running. Do not start a
second one; verify it with the deployment/status steps below.

---

## 6. Deploy the registry

In a second terminal:

```powershell
cd blockchain
cmd /c "npx hardhat run scripts/deploy.js --network localhost"
```

Expected output includes the deployed address and transaction hash. The script writes:

```text
blockchain/deployments/localhost.json
```

That file contains the network, chain ID, address, deployer, transaction hash, block
number, deployment time, and ABI. It is gitignored because it is specific to one chain
instance.

The application also supports an explicit `CONTRACT_ADDRESS` override. If set, it takes
precedence over the deployment file and must be a valid address.

---

## 7. Bootstrap the trusted baseline

Return to the project root:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py
```

The first run creates:

- the deterministic 45-row reference and 105-row training splits;
- the trusted baseline model and metadata;
- the baseline behavioral fingerprint;
- the five demonstration candidate artifacts and their registry;
- the SQLite audit database.

Expected console output includes the model ID, readiness, algorithm, artifact hash, and
fingerprint hash. It does not invent a chain address or transaction.

Later runs verify the existing files. Use `--force` only when you intend to replace the
local trusted baseline and regenerate candidates:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py --force
```

`--force` does not update the on-chain anchor. A previously registered fingerprint
becomes stale until an owner update.

---

## 8. Register the baseline fingerprint

Choose one path.

### Option A: Hardhat script (no Python key)

```powershell
cd blockchain
cmd /c "npx hardhat run scripts/register-baseline.js --network localhost"
```

The script reads the local baseline fingerprint and deployment record, refuses to
overwrite a different existing record, and prints the transaction hash, block, registry
address, and registrant.

### Option B: Python / dashboard

Add the local Hardhat development key printed by `npx hardhat node` to the
`BLOCKCHAIN_PRIVATE_KEY` entry in `.env`. Use only a disposable local account.

Then:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py --register
```

or use the **Blockchain** page in the dashboard. Only the owner or an authorized
registrar can write. If the account is not authorized, the application refuses before
sending.

Confirm registration:

```powershell
.\.venv\Scripts\python.exe scripts\bootstrap.py
```

The blockchain section should show the contract address, the registered hash, and
`anchor matches: True`.

---

## 9. Start the application

```powershell
.\.venv\Scripts\python.exe run.py
```

Open the URL printed in the log, normally:

```text
http://127.0.0.1:5000/
```

The development server is intended for local demonstration. Use a production WSGI
server with TLS and authentication for anything shared.

---

## 10. Verify the installation

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

Expected verified result: `166 passed, 1 skipped`. With the Hardhat node stopped, the
four read-only chain tests skip as well (`162 passed, 5 skipped`); that is expected
offline behavior, not a test failure.

```powershell
cd blockchain
cmd /c "npx hardhat test"
```

Expected verified result: `17 passing`.

Run the end-to-end demonstration:

```powershell
cd ..
.\.venv\Scripts\python.exe scripts\e2e_demo.py --export
```

This analyzes every candidate and writes JSON reports plus CSV/PDF exports under
`data/reports/`.

Check application health:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/healthz
```

A ready installation returns `"ok": true` and `"baseline_ready": true`.

---

## 11. If the chain is unavailable

You can still install and use the behavioral comparison locally:

```powershell
.\.venv\Scripts\python.exe scripts\e2e_demo.py --skip-chain
.\.venv\Scripts\python.exe -m pytest -q
```

Analyses will record `blockchain_status: unavailable` and make no on-chain integrity
claim. This is a designed degradation, not a hidden failure. See
[TROUBLESHOOTING.md](TROUBLESHOOTING.md) for diagnosis.

---

## 12. What not to commit

The following are generated or secret and are gitignored:

- `.env` and any `.env.*` except `.env.example`;
- `data/audit.db`, generated reference data, joblib artifacts, fingerprints, reports;
- `blockchain/node_modules/`, `blockchain/cache/`, `blockchain/artifacts/`;
- `blockchain/deployments/*.json` (chain-specific).

A fresh clone therefore needs the installation, compile, deploy, bootstrap, and
registration steps above. It must never rely on another machine's recorded address or
transaction hash.
