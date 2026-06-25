"""Helpers for storing and retrieving Benchling credentials."""

import re
from collections.abc import Mapping

import keyring
from benchling_sdk.auth.client_credentials_oauth2 import ClientCredentialsOAuth2
from benchling_sdk.benchling import Benchling

# the "service" label you'll see in Keychain
SERVICE_NAME = "benchling-warehouse"
MIN_EXPIRY_SECONDS = 60
MAX_EXPIRY_SECONDS = 3600

_PROFILE_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$")


def validate_profile_name(profile: str) -> str:
    """Validate and normalize a Benchling tenant/profile name."""
    normalized = profile.strip().lower()
    if not _PROFILE_RE.fullmatch(normalized):
        raise ValueError(
            "Benchling profile must be a single tenant label using lowercase letters, numbers, and hyphens."
        )
    return normalized


def validate_expiry(expiry: int) -> int:
    """Validate the requested temporary warehouse credential lifetime."""
    if not MIN_EXPIRY_SECONDS <= expiry <= MAX_EXPIRY_SECONDS:
        raise ValueError(f"Expiry must be between {MIN_EXPIRY_SECONDS} and {MAX_EXPIRY_SECONDS} seconds.")
    return expiry


def set_benchling_creds(service_name: str, client_id: str, client_secret: str) -> None:
    """Store a client_id + client_secret in the system keychain under the given name."""
    profile = validate_profile_name(service_name)
    keyring.set_password(SERVICE_NAME, f"{profile}:client_id", client_id)
    keyring.set_password(SERVICE_NAME, f"{profile}:client_secret", client_secret)


def get_creds(service_name: str) -> tuple[str, str]:
    """Retrieve a stored client_id + client_secret from the system keychain."""
    profile = validate_profile_name(service_name)
    client_id = keyring.get_password(SERVICE_NAME, f"{profile}:client_id")
    client_secret = keyring.get_password(SERVICE_NAME, f"{profile}:client_secret")
    if not client_id or not client_secret:
        raise ValueError(f"Missing Benchling client credentials for profile: {profile}")
    return client_id, client_secret


def get_benchling_creds(domain: str, expiry: int = 3600) -> dict[str, str]:
    """Get Benchling data warehouse credentials for the given domain."""
    profile = validate_profile_name(domain)
    requested_expiry = validate_expiry(expiry)
    client_id, client_secret = get_creds(profile)

    url = f"https://{profile}.benchling.com"
    auth_method = ClientCredentialsOAuth2(
        client_id=client_id, client_secret=client_secret, token_url=url + "/api/v2/token"
    )
    benchling = Benchling(url=url, auth_method=auth_method)

    warehouse_endpoint = "v2/warehouse-credentials"
    warehouse_data = {"expiresIn": requested_expiry}
    warehouse_creds = benchling.api.post_response(warehouse_endpoint, warehouse_data)
    parsed = warehouse_creds.parsed
    if not isinstance(parsed, Mapping):
        raise ValueError("Failed to retrieve warehouse credentials")

    username = parsed.get("username")
    password = parsed.get("password")
    if not isinstance(username, str) or not isinstance(password, str):
        raise ValueError("Warehouse credential response did not contain a username and password")
    return {"username": username, "password": password}
