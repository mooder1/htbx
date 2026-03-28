from api.client import get, post


def list_active(page: int = 1) -> dict:
    return get("machine/paginated", params={"page": page})


def list_retired(page: int = 1) -> dict:
    return get("machine/list/retired/paginated", params={"page": page})


def search(query: str) -> dict:
    import json
    return get("search/fetch", params={"query": query, "tags": json.dumps(["machines"])})


def get_info(machine_id: int) -> dict:
    return get(f"machine/profile/{machine_id}")


def spawn(machine_id: int) -> dict:
    return post("vm/spawn", {"machine_id": machine_id})


def terminate(machine_id: int) -> dict:
    return post("vm/terminate", {"machine_id": machine_id})


def reset(machine_id: int) -> dict:
    return post("vm/reset", {"machine_id": machine_id})


def submit_flag(machine_id: int, flag: str, difficulty: int) -> dict:
    """difficulty: 1-10 → converti en 10-100"""
    return post("machine/own", {
        "id": machine_id,
        "flag": flag,
        "difficulty": str(difficulty * 10),
    })


def get_active_machine() -> dict:
    return get("machine/active")


def get_writeups(machine_id: int) -> dict:
    return get(f"machine/{machine_id}/writeups")


def extend(machine_id: int) -> dict:
    return post("vm/extend", {"machine_id": machine_id})


def get_recommended() -> dict:
    return get("machine/recommended")


def list_sp_tier(tier: int) -> dict:
    """tier: 1, 2 ou 3"""
    return get(f"sp/tier/{tier}")
