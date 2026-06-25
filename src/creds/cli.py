"""CLI to save and get Benchling credentials securely."""

import os
import subprocess  # nosec B404

import typer
from rich.console import Console

from .creds import (
    MAX_EXPIRY_SECONDS,
    MIN_EXPIRY_SECONDS,
    get_benchling_creds,
    get_creds,
    set_benchling_creds,
    validate_profile_name,
)

app = typer.Typer(help="Save and get credentials securely.")
console = Console()
REVEAL_HELP = "Print secret values to the terminal. Prefer `creds run` when another command needs them."


def _print_error(message: str) -> None:
    console.print(message, style="red", markup=False)


def _confirm_reveal(secret_kind: str, assume_yes: bool) -> None:
    if assume_yes:
        return
    if not typer.confirm(f"Print {secret_kind} to this terminal?", default=False):
        raise typer.Exit(code=1)


@app.command("save-creds")
def save_creds(
    name: str = typer.Argument(
        ...,
        help="Name/label for this credential set.",
    ),
    client_id: str = typer.Option(
        ...,
        "--client-id",
        "-c",
        prompt="Client ID",
        hide_input=True,
        help="Benchling client ID.",
    ),
    client_secret: str = typer.Option(
        ...,
        "--client-secret",
        "-t",
        prompt="Client Secret",
        hide_input=True,
        help="Benchling Secret.",
    ),
) -> None:
    """Store a client_id + client_secret in the system keychain under the given name."""
    try:
        profile = validate_profile_name(name)
        set_benchling_creds(service_name=profile, client_id=client_id, client_secret=client_secret)
    except ValueError as err:
        _print_error(str(err))
        raise typer.Exit(code=1) from err
    console.print(f"Credentials saved for profile {profile}.", style="green", markup=False)


@app.command("get-creds")
def get_creds_cmd(
    name: str = typer.Argument(
        ...,
        help="Name/label used when saving credentials.",
    ),
    reveal: bool = typer.Option(False, "--reveal", help=REVEAL_HELP),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation when used with --reveal."),
) -> None:
    """Check whether client_id + client_secret exist in the keychain."""
    try:
        profile = validate_profile_name(name)
        client_id, client_secret = get_creds(profile)
    except ValueError as err:
        _print_error(str(err))
        raise typer.Exit(code=1) from err

    if not reveal:
        console.print(f"Credentials are stored for profile {profile}.", style="green", markup=False)
        console.print("Secret values were not printed. Use `creds run` to pass temporary credentials to a command.")
        return

    _confirm_reveal("long-lived client credentials", yes)
    console.print(f"client_id: {client_id}", markup=False)
    console.print(f"client_secret: {client_secret}", markup=False)


@app.command("get-benchling-creds")
def get_benchling_creds_cmd(
    name: str = typer.Argument(
        ...,
        help="Name/label used when saving credentials.",
    ),
    expiry: int = typer.Option(
        3600,
        "--expiry",
        "-e",
        help=f"Expiry in seconds for generated credentials ({MIN_EXPIRY_SECONDS}-{MAX_EXPIRY_SECONDS}).",
    ),
    reveal: bool = typer.Option(False, "--reveal", help=REVEAL_HELP),
    yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation when used with --reveal."),
) -> None:
    """Retrieve temporary Benchling warehouse credentials without printing them by default."""
    try:
        profile = validate_profile_name(name)
        creds = get_benchling_creds(domain=profile, expiry=expiry)
    except ValueError as err:
        _print_error(str(err))
        raise typer.Exit(code=1) from err

    if not reveal:
        console.print(f"Temporary warehouse credentials retrieved for profile {profile}.", style="green", markup=False)
        console.print("Secret values were not printed. Use `creds run` to pass them to a command.")
        return

    _confirm_reveal("temporary warehouse credentials", yes)
    console.print(f"username: {creds['username']}", markup=False)
    console.print(f"password: {creds['password']}", markup=False)


@app.command("run", context_settings={"allow_extra_args": True, "ignore_unknown_options": True})
def run_with_benchling_creds(
    ctx: typer.Context,
    name: str = typer.Argument(
        ...,
        help="Name/label used when saving credentials.",
    ),
    expiry: int = typer.Option(
        900,
        "--expiry",
        "-e",
        help=f"Expiry in seconds for generated credentials ({MIN_EXPIRY_SECONDS}-{MAX_EXPIRY_SECONDS}).",
    ),
) -> None:
    """Run a command with temporary Benchling warehouse credentials in its environment."""
    command = ctx.args
    if not command:
        _print_error("Missing command. Example: creds run prod -- psql")
        raise typer.Exit(code=2)

    try:
        profile = validate_profile_name(name)
        creds = get_benchling_creds(domain=profile, expiry=expiry)
    except ValueError as err:
        _print_error(str(err))
        raise typer.Exit(code=1) from err

    env = os.environ.copy()
    env.update(
        {
            "BENCHLING_DOMAIN": profile,
            "BENCHLING_DW_USERNAME": creds["username"],
            "BENCHLING_DW_PASSWORD": creds["password"],
            "PGUSER": creds["username"],
            "PGPASSWORD": creds["password"],
        }
    )
    # The user intentionally supplies the command; shell=False avoids shell parsing.
    completed = subprocess.run(command, env=env, check=False)  # nosec B603
    raise typer.Exit(code=completed.returncode)


if __name__ == "__main__":
    app()
