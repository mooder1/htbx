from api.client import get, post
from pathlib import Path


def list_all(category_id: int = None) -> dict:
    data = get("challenge/list")
    if category_id is not None:
        data["challenges"] = [
            c for c in data.get("challenges", [])
            if c.get("challenge_category_id") == category_id
        ]
    return data


def list_retired() -> dict:
    return get("challenge/list/retired")


def list_categories() -> list:
    data = get("challenge/categories/list")
    return data.get("info", data.get("categories", []))


def get_info(challenge_id: int) -> dict:
    return get(f"challenge/info/{challenge_id}").get("challenge", {})


def start_instance(challenge_id: int) -> dict:
    return post("challenge/start", {"challenge_id": challenge_id})


def stop_instance(challenge_id: int) -> dict:
    return post("challenge/stop", {"challenge_id": challenge_id})


def submit_flag(challenge_id: int, flag: str, difficulty: int) -> dict:
    """difficulty: 1-10 → converti en 10-100"""
    return post("challenge/own", {
        "challenge_id": challenge_id,
        "flag": flag,
        "difficulty": str(difficulty * 10),
    })


def download(challenge_id: int, dest_dir: Path = Path(".")) -> Path:
    from api.client import get_client
    r = get_client().get(f"challenge/download/{challenge_id}")
    r.raise_for_status()
    cd = r.headers.get("content-disposition", "")
    filename = None
    if "filename=" in cd:
        filename = cd.split("filename=")[-1].strip().strip('"')
    if not filename:
        filename = f"challenge_{challenge_id}.zip"
    dest = dest_dir / filename
    dest.write_bytes(r.content)
    return dest
