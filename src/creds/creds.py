import keyring
from benchling_sdk.auth.client_credentials_oauth2 import ClientCredentialsOAuth2
from benchling_sdk.benchling import Benchling

# the "service" label you'll see in Keychain
# TODO: move into config
SERVICE_NAME = "benchling-warehouse"


def set_benchling_creds(service_name: str, client_id: str, client_secret: str) -> None:
    """Store a client_id + client_secret in the system keychain under the given name."""
    keyring.set_password(SERVICE_NAME, f"{service_name}:client_id", client_id)
    keyring.set_password(SERVICE_NAME, f"{service_name}:client_secret", client_secret)


def get_benchling_creds(domain: str, expiry: int = 3600) -> dict[str, str]:
    """Get Benchling data warehouse credentials for the given domain."""
    client_id = keyring.get_password(SERVICE_NAME, f"{domain}:client_id")
    client_secret = keyring.get_password(SERVICE_NAME, f"{domain}:client_secret")
    if not client_id or not client_secret:
        raise ValueError(f"Missing Benchling client credentials for domain: {domain}")

    url = f"https://{domain}.benchling.com"
    auth_method = ClientCredentialsOAuth2(
        client_id=client_id, client_secret=client_secret, token_url=url + "/api/v2/token"
    )
    benchling = Benchling(url=url, auth_method=auth_method)

    warehouse_endpoint = "v2/warehouse-credentials"
    warehouse_data = {"expiresIn": expiry}
    warehouse_creds = benchling.api.post_response(warehouse_endpoint, warehouse_data)
    if not warehouse_creds.parsed:
        raise ValueError("Failed to retrieve warehouse credentials")
    return warehouse_creds.parsed
