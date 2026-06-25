# Benchling Credentials Helper

CLI and Python helpers for storing Benchling OAuth client credentials in the
system keychain and using them to fetch short-lived Benchling data warehouse
credentials.

The CLI is designed to keep secrets off stdout by default. Use the Python API or
`creds run` when another program needs credentials.

## Requirements

- Python 3.12+
- A supported `keyring` backend, such as macOS Keychain

## Installation

```bash
pip install git+https://github.com/johnchase/use-creds.git
```

For development:

```bash
git clone https://github.com/johnchase/use-creds.git
cd use-creds
pip install -e ".[dev]"
```

## How It Works

Credentials are stored with the keychain service name `benchling-warehouse`.
For each Benchling tenant/profile name, two entries are created:

- `<name>:client_id`
- `<name>:client_secret`

Profile names must be a single Benchling tenant label using lowercase letters,
numbers, and hyphens, such as `prod`, `sandbox`, or `eu-dev`.

## CLI Usage

```bash
creds --help
```

The package also installs `bench-creds` as an alias.

### Save Credentials

```bash
creds save-creds prod
```

Both values are prompted interactively with hidden input. Prefer the prompt over
passing `--client-secret` on the command line, because shell history and process
lists can expose command-line arguments.

### Check Stored Credentials

```bash
creds get-creds prod
```

This confirms whether credentials exist without printing the `client_id` or
`client_secret`.

To intentionally reveal long-lived client credentials:

```bash
creds get-creds prod --reveal
```

### Check Temporary Warehouse Credentials

```bash
creds get-benchling-creds prod --expiry 900
```

This retrieves temporary warehouse credentials and confirms success without
printing the username or password. Expiry must be between 60 and 3600 seconds.

To intentionally reveal temporary warehouse credentials:

```bash
creds get-benchling-creds prod --expiry 900 --reveal
```

### Run Another Command With Credentials

```bash
creds run prod --expiry 900 -- psql --host host --dbname database
```

`creds run` fetches temporary warehouse credentials, injects them into the child
process environment, and exits with the child command's status code. It sets:

- `BENCHLING_DOMAIN`
- `BENCHLING_DW_USERNAME`
- `BENCHLING_DW_PASSWORD`
- `PGUSER`
- `PGPASSWORD`

Environment variables are still visible to the child process and may be
inspectable by the same OS user, but they avoid terminal scrollback, notebook
output, and shell history.

## Python API Usage

```python
from creds import get_benchling_creds

dw = get_benchling_creds(domain="prod", expiry=900)
```

Pass the values directly to the client that needs them instead of printing them.

### SQLAlchemy Example

```python
from creds import get_benchling_creds
from sqlalchemy import URL, create_engine, text

dw = get_benchling_creds(domain="prod", expiry=900)

url = URL.create(
    "postgresql+psycopg2",
    username=dw["username"],
    password=dw["password"],
    host="host",
    port=5432,
    database="database",
)
engine = create_engine(url)

with engine.connect() as conn:
    print(conn.execute(text("SELECT 1")).scalar())
```

## Security Notes

- Long-lived Benchling client credentials live in the system keychain, not in
  plaintext project files.
- The CLI does not print secret values unless `--reveal` is explicitly used.
- Temporary warehouse credential expiry is capped at one hour.
- Rotate Benchling client secrets regularly.
- For CI, shared servers, or production workloads, prefer a managed secret
  store such as 1Password, AWS Secrets Manager, Vault, GCP Secret Manager, or
  Azure Key Vault.
- Notebooks are ignored because executed notebook output often captures
  credentials, query results, stack traces, or destructive scratch scripts.

## Development

```bash
pip install -e ".[dev]"
python -m creds.cli --help
```
