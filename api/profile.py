from api.client import get, post


def get_me() -> dict:
    return get("user/info")


def get_profile(user_id: int) -> dict:
    return get(f"user/profile/basic/{user_id}")


def get_activity(user_id: int) -> dict:
    return get(f"user/profile/activity/{user_id}")


def get_challenge_progress(user_id: int) -> dict:
    return get(f"user/profile/progress/challenges/{user_id}")


def get_machine_progress(user_id: int) -> dict:
    return get(f"user/profile/progress/machines/os/{user_id}")


def get_bloods(user_id: int) -> dict:
    return get(f"user/profile/bloods/{user_id}")


def get_notifications() -> dict:
    return get("notifications")


def mark_notifications_read() -> dict:
    return post("notifications/read")


def get_vpn_servers() -> dict:
    return get("connections")


def get_vpn_status() -> dict:
    return get("connection/status")


def download_ovpn(server_id: int, tcp: bool = False) -> bytes:
    from api.client import get_client
    r = get_client().get(f"access/ovpnfile/{server_id}/{1 if tcp else 0}")
    r.raise_for_status()
    return r.content
