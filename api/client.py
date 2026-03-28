import httpx
from config import load, get_api_key

_client: httpx.Client | None = None


def get_client() -> httpx.Client:
    global _client
    if _client is None:
        cfg = load()
        api_key = get_api_key()
        _client = httpx.Client(
            base_url=cfg["base_url"],
            headers={
                "Authorization": f"Bearer {api_key}",
                "Accept": "application/json",
                "Content-Type": "application/json",
            },
            timeout=15,
            follow_redirects=True,
        )
    return _client


def reset_client() -> None:
    global _client
    if _client:
        _client.close()
    _client = None


def get(endpoint: str, params: dict = None) -> dict:
    r = get_client().get(endpoint, params=params)
    r.raise_for_status()
    return r.json()


def post(endpoint: str, data: dict = None) -> dict:
    r = get_client().post(endpoint, json=data or {})
    r.raise_for_status()
    return r.json()
