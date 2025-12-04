"""CLI to save and get Benchling credentials securely."""

import keyring
import typer
from rich.console import Console
from rich.panel import Panel

from .creds import get_benchling_creds, set_benchling_creds

app = typer.Typer(help="Save and get credentials securely.")
console = Console()

# This is the "service" label you'll see in Keychain
SERVICE_NAME = "benchling-warehouse"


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
    set_benchling_creds(service_name=name, client_id=client_id, client_secret=client_secret)
    console.print(f"[green]Credentials saved for profile[/green] [bold]{name}[/bold].")


@app.command("get-creds")
def get_creds(
    name: str = typer.Argument(
        ...,
        help="Name/label used when saving credentials.",
    ),
) -> None:
    """Retrieve client_id +  from the keychain.

    For now this just prompts for a password (placeholder); we can wire up
    real verification later.
    """
    client_id = keyring.get_password(SERVICE_NAME, f"{name}:client_id")
    client_secret = keyring.get_password(SERVICE_NAME, f"{name}:client_secret")
    if client_id is None or client_secret is None:
        console.print(f"[red]No credentials found for profile[/red] [bold]{name}[/bold].")
        raise typer.Exit(code=1)

    console.print(f"[bold]client_id:[/bold] {client_id}")
    console.print(f"[bold]client_secret:    [/bold] {client_secret}")


@app.command("get-benchling-creds")
def get_benchling_creds_cmd(
    name: str = typer.Argument(
        ...,
        help="Name/label used when saving credentials.",
    ),
    expiry: int = typer.Option(3600, "--expiry", "-e", help="Expiry (in seconds) for generated credentials."),
) -> None:
    """Retrieve user name and password for Benchling data warehouse.

    For now this just prompts for a password (placeholder); we can wire up
    real verification later.
    """
    # _password = getpass.getpass("Enter unlock password (placeholder, not yet validated): ")
    console.print("\n[bold cyan]🔑  Retrieving Benchling Credentials[/bold cyan]")
    console.print(f"[dim]Profile:[/dim] [bold]{name}[/bold]")
    console.print(f"[dim]Expiry:[/dim] {expiry} seconds\n")
    creds = get_benchling_creds(domain=name, expiry=expiry)

    console.print("[green]✔ Credentials retrieved successfully[/green]\n")

    console.print(
        Panel.fit(
            f"[yellow]username:[/yellow] {creds['username']}\n[yellow]password:[/yellow] {creds['password']}",
            title=f"[bold cyan]Benchling Credentials ({name})[/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
    )


if __name__ == "__main__":
    app()
