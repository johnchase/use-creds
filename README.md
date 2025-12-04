# Benchling Credentials Helper

CLI and Python library for storing and retrieving Benchling credentials securely using your system keychain.

It supports:

- Saving a Benchling API `client_id` and `client_secret` into the OS keychain  
- Retrieving stored client credentials  
- Fetching short-lived Benchling **data warehouse credentials** via `get_benchling_creds`  

The CLI uses **Typer**, **keyring**, and **Rich**.

---

## Requirements

- Python 3.12+
- A supported system keychain:
  - macOS Keychain
  - Windows Credential Manager (Not currently supported)
  - Linux Secret Service / KWallet (Not currently supported)

---

## Installation

### Install (normal)

```bash
pip install git+https://github.com/johnchase/use-creds.git

### Install (development)

Clone the repo:

```bash
git clone https://github.com/johnchase/use-creds.git
cd use-creds
```

```bash
pip install -e ".[dev]"
```

### Running the CLI

```bash
bench-creds --help
```

## How It Works

Credentials are stored using a fixed service name:

```
SERVICE_NAME = "benchling-warehouse"
```

For each profile `name`, two keychain entries are created:

- `<name>:client_id`
- `<name>:client_secret`

---

# CLI Usage

## Overview

```bash
bench-creds --help
```

Available commands:

- `save-creds` – store a client ID + secret
- `get-creds` – retrieve stored client credentials
- `get-benchling-creds` – fetch short-lived data warehouse credentials

---

## Command: save-creds

Store a `client_id` and `client_secret` under a named profile.

```bash
bench-creds save-creds [OPTIONS] NAME
```

### Arguments

- `NAME` — label for this credential set (e.g. `prod`, `sandbox`, `eu-dev`)

### Options

- `--client-id`, `-c`  
- `--client-secret`, `-t`  

Both will prompt interactively if not provided. Inputs are hidden.

### Example (interactive)

```bash
bench-creds save-creds prod
# Client ID: ****
# Client Secret: ****
```

This stores:

- `benchling-warehouse / prod:client_id`
- `benchling-warehouse / prod:client_secret`

---

## Command: get-creds

Retrieve stored credentials.

```bash
bench-creds get-creds NAME
```

### Behavior

- Prints the saved `client_id` and `client_secret`
- Exits with error if missing

### Example

```bash
bench-creds get-creds prod
```

Outputs:

```
client_id: <value>
client_secret: <value>
```

---

## Command: get-benchling-creds

Retrieve temporary DW username + password.

```bash
bench-creds get-benchling-creds [OPTIONS] NAME
```

### Options

- `--expiry`, `-e` (default: 3600 seconds)

### Behavior

- Prints profile + expiry
- Calls `get_benchling_creds(domain=name, expiry=expiry)`
- Displays username + password in a Rich panel

### Example

```bash
bench-creds get-benchling-creds prod --expiry 7200
```

Example output:

```
🔑  Retrieving Benchling Credentials
Profile: prod
Expiry: 7200 seconds

✔ Credentials retrieved successfully

┌ Benchling Credentials (prod) ┐
│ username: <temp-username>     │
│ password: <temp-password>     │
└───────────────────────────────┘
```

---

# Python API Usage

You can call the underlying functions directly in scripts or notebooks.

### Import

```python
from creds.creds import get_benchling_creds
```

### Example

```python
creds = get_benchling_creds(domain="prod", expiry=3600)
username = creds["username"]
password = creds["password"]

print(username, password)
```

---

## Using with SQLAlchemy

```python
from creds.creds import get_benchling_creds
from sqlalchemy import create_engine

dw = get_benchling_creds(domain="prod", expiry=900)

engine = create_engine(
    f"postgresql+psycopg2://{dw['username']}:{dw['password']}@host:5432/database"
)

with engine.connect() as conn:
    print(conn.execute("SELECT 1").scalar())
```

---

# Accessing Raw Keyring Entries Directly

```python
import keyring

SERVICE_NAME = "benchling-warehouse"
profile = "prod"

cid = keyring.get_password(SERVICE_NAME, f"{profile}:client_id")
secret = keyring.get_password(SERVICE_NAME, f"{profile}:client_secret")
```

---

# Security Notes

- Credentials live in the **system keychain**, not plaintext
- Avoid printing secrets in shared environments
- Rotate Benchling client secrets regularly

---

# Development

```bash
pip install -e ".[dev]"
python -m creds.cli --help
```
