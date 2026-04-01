#!/usr/bin/env python3
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from rich.console import Console
from rich.panel import Panel
import httpx

import config as cfg
from ui.menus import (
    main_menu, machines_menu, challenges_menu,
    pick_machine, pick_challenge, pick_from_list,
    ask_flag, ask_difficulty, ask_search_query,
    REFRESH,
)
from ui.tables import machines_table, profile_panel
from rich.prompt import Prompt

console = Console()


# ─── Helpers ─────────────────────────────────────────────────────────────────

def _show_challenge(c: dict, cats: dict, c_api) -> None:
    """Display full challenge info and available actions."""
    from pathlib import Path
    from InquirerPy import inquirer as _q

    try:
        info = c_api.get_info(c["id"])
    except Exception:
        info = c

    cat_name = info.get("category_name") or cats.get(
        info.get("challenge_category_id") or c.get("challenge_category_id"), "?"
    )
    solved = "[green]✓ Solved[/]" if info.get("authUserSolve") else "[dim]· Not solved[/]"
    has_download = bool(info.get("download"))
    has_instance = bool(info.get("docker"))
    play = info.get("play_info") or {}
    instance_up = play.get("status") == "ready"

    desc = info.get("description", "")
    desc_short = (desc[:120] + "…") if len(desc) > 120 else desc

    instance_line = ""
    if has_instance and instance_up:
        ip = play.get("ip", "?")
        ports = play.get("ports", [])
        instance_line = f"\nInstance   : [green]{ip}:{ports[0] if ports else '?'}[/]  expires {play.get('expires_at', '?')}"
    elif has_instance:
        instance_line = "\nInstance   : [dim]not started[/]"

    console.print(Panel(
        f"[bold white]{info.get('name', c['name'])}[/]  [dim]#{c['id']}[/]\n"
        f"Category   : [cyan]{cat_name}[/]   Author: {info.get('creator_name', '?')}\n"
        f"Difficulty : {info.get('difficulty', '?')}   Points: {info.get('points', '?')}   Solves: {info.get('solves', '?')}\n"
        f"Status     : {solved}"
        f"{instance_line}\n"
        f"[dim]{desc_short}[/]",
        border_style="cyan"
    ))

    choices = []
    if has_download:
        choices.append({"name": "  Download files", "value": "dl"})
    if has_instance:
        if instance_up:
            choices.append({"name": "  Stop instance", "value": "stop"})
        else:
            choices.append({"name": "  Start instance", "value": "start"})
    choices.append({"name": "  Submit flag", "value": "flag"})
    choices.append({"name": "  ← Back", "value": None})

    try:
        action = _q.select("Action", choices=choices, mandatory=False).execute()
    except KeyboardInterrupt:
        return

    if action == "dl":
        try:
            dest = Path(Prompt.ask("[cyan]Destination folder[/]", default="."))
        except KeyboardInterrupt:
            dest = Path(".")
        dest.mkdir(parents=True, exist_ok=True)
        try:
            fpath = c_api.download(c["id"], dest)
            console.print(f"[green]Downloaded:[/] {fpath}")
        except Exception as e:
            console.print(f"[red]Download error: {e}[/]")
        _pause()

    elif action == "start":
        try:
            res = c_api.start_instance(c["id"])
            console.print(f"[green]{res.get('message', 'Instance started')}[/]")
            import time
            from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn
            with Progress(SpinnerColumn("dots", style="green"),
                          TextColumn("[bold white]{task.description}"),
                          TimeElapsedColumn(), console=console, transient=True) as p:
                p.add_task("Starting instance…", total=None)
                for _ in range(20):
                    time.sleep(3)
                    try:
                        fresh = c_api.get_info(c["id"])
                        pi = fresh.get("play_info") or {}
                        if pi.get("status") == "ready":
                            p.stop()
                            ip = pi.get("ip", "?")
                            ports = pi.get("ports", [])
                            console.print(f"[bold green]  Instance ready[/]  [cyan]{ip}:{ports[0] if ports else '?'}[/]")
                            break
                    except Exception:
                        pass
        except Exception as e:
            console.print(f"[red]Error: {e}[/]")
        _pause()

    elif action == "stop":
        try:
            res = c_api.stop_instance(c["id"])
            console.print(f"[yellow]{res.get('message', 'Instance stopped')}[/]")
        except Exception as e:
            console.print(f"[red]Error: {e}[/]")
        _pause()

    elif action == "flag":
        flag = ask_flag()
        if flag:
            diff = ask_difficulty()
            res = c_api.submit_flag(c["id"], flag, diff)
            msg = res.get("message", "")
            if res.get("success", 0) or "Congratulations" in msg:
                console.print(f"[bold green]Correct flag![/] {msg}")
            else:
                console.print(f"[red]Wrong flag.[/] {msg}")
            _pause()


def _pause() -> None:
    """Wait for Enter or Ctrl+C before continuing."""
    try:
        console.print("\n[dim]Press Enter to continue…[/]", end="")
        input()
    except (KeyboardInterrupt, EOFError):
        pass


def _wait_for_ip(name: str, timeout: int = 120, poll: float = 3.0) -> None:
    """Spinner until the machine has an IP or timeout."""
    import time
    from api import machines as m_api
    from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

    with Progress(
        SpinnerColumn("dots", style="green"),
        TextColumn("[bold white]{task.description}"),
        TimeElapsedColumn(),
        console=console,
        transient=True,
    ) as progress:
        progress.add_task(f"Starting {name}…", total=None)
        deadline = time.time() + timeout
        while time.time() < deadline:
            try:
                info = m_api.get_active_machine().get("info") or {}
                ip = info.get("ip")
                if ip:
                    progress.stop()
                    console.print(f"[bold green]  Machine ready[/]  [cyan]{name}[/]  →  [bold]{ip}[/]")
                    return
            except Exception:
                pass
            time.sleep(poll)

    console.print("[yellow]Timeout — check 'Active machine' in the menu.[/]")


# ─── Profile handler ──────────────────────────────────────────────────────────

def handle_profile() -> None:
    from api.profile import get_me, get_profile
    try:
        me = get_me()
        user_id = me.get("info", {}).get("id") or me.get("id")
        stats = get_profile(user_id) if user_id else {}
        profile_panel(me, stats)
    except httpx.HTTPStatusError as e:
        console.print(f"[red]API error: {e.response.status_code}[/]")


# ─── Machines handler ─────────────────────────────────────────────────────────

def handle_machines() -> None:
    from api import machines as m_api

    while True:
        action = machines_menu()
        if action == "back" or action is None:
            break

        try:
            if action == "list_active":
                while True:
                    data = m_api.list_active()
                    chosen = pick_machine(data.get("data", []), "Active machines")
                    if chosen is not REFRESH:
                        break

            elif action == "list_retired":
                while True:
                    data = m_api.list_retired()
                    chosen = pick_machine(data.get("data", []), "Retired machines")
                    if chosen is not REFRESH:
                        break

            elif action == "active":
                while True:
                    data = m_api.get_active_machine()
                    machine = data.get("info")
                    if machine:
                        console.print(Panel(
                            f"[bold]{machine['name']}[/] (#{machine['id']})\n"
                            f"IP      : [cyan]{machine.get('ip', 'pending…')}[/]\n"
                            f"OS      : {machine.get('os', '?')}\n"
                            f"Expires : {machine.get('expires_at', '?')}",
                            title="Active machine", border_style="cyan"
                        ))
                    else:
                        console.print("[yellow]No active machine.[/]")
                    try:
                        from InquirerPy import inquirer as _q
                        if not _q.confirm("↻ Refresh?", default=False).execute():
                            break
                    except (KeyboardInterrupt, Exception):
                        break

            elif action == "spawn":
                while True:
                    data = m_api.list_active()
                    machine = pick_machine(data.get("data", []), "Spawn — select a machine")
                    if machine is REFRESH:
                        continue
                    if machine:
                        res = m_api.spawn(machine["id"])
                        console.print(f"[dim]{res.get('message', '')}[/]")
                        _wait_for_ip(machine["name"])
                    break

            elif action == "terminate":
                active = m_api.get_active_machine()
                machine = active.get("info")
                if not machine:
                    console.print("[yellow]No active machine.[/]")
                else:
                    try:
                        from InquirerPy import inquirer as _q
                        if _q.confirm(f"Terminate {machine['name']}?").execute():
                            res = m_api.terminate(machine["id"])
                            console.print(f"[yellow]{res.get('message', 'Terminated')}[/]")
                    except KeyboardInterrupt:
                        pass

            elif action == "reset":
                active = m_api.get_active_machine()
                machine = active.get("info")
                if not machine:
                    while True:
                        data = m_api.list_active()
                        machine = pick_machine(data.get("data", []), "Reset — select a machine")
                        if machine is not REFRESH:
                            break
                if machine and machine is not REFRESH:
                    res = m_api.reset(machine["id"])
                    console.print(f"[cyan]{res.get('message', 'Reset')}[/]")

            elif action == "submit":
                active = m_api.get_active_machine()
                machine = active.get("info")
                if not machine:
                    data = m_api.list_active()
                    machine = pick_machine(data.get("data", []), "Submit flag — select a machine")
                if machine and machine is not REFRESH:
                    flag = ask_flag()
                    if flag:
                        diff = ask_difficulty()
                        res = m_api.submit_flag(machine["id"], flag, diff)
                        msg = res.get("message", "")
                        if res.get("success", 0) or "Congratulations" in msg:
                            console.print(f"[bold green]Correct flag![/] {msg}")
                        else:
                            console.print(f"[red]Wrong flag.[/] {msg}")

            elif action == "search":
                q = ask_search_query()
                if q:
                    res = m_api.search(q)
                    items = res.get("machines", res.get("data", []))
                    if items:
                        chosen = pick_machine(items, f"Results: {q}")
                        if chosen and chosen is not REFRESH:
                            console.print(f"  [dim]#{chosen['id']} — {chosen['name']}[/]")
                    else:
                        console.print("[yellow]No results.[/]")

        except httpx.HTTPStatusError as e:
            console.print(f"[red]Error {e.response.status_code}: {e.response.text[:200]}[/]")
        except Exception as e:
            console.print(f"[red]Error: {e}[/]")


# ─── Challenges handler ───────────────────────────────────────────────────────

def handle_challenges() -> None:
    from api import challenges as c_api

    while True:
        action = challenges_menu()
        if action == "back" or action is None:
            break

        try:
            cats_raw = c_api.list_categories()
            cats = {c["id"]: c["name"] for c in cats_raw}

            if action == "list":
                while True:
                    data = c_api.list_all()
                    items = data.get("challenges", data.get("data", []))
                    chosen = pick_challenge(items, "Challenges", categories=cats)
                    if chosen is REFRESH:
                        continue
                    if chosen:
                        _show_challenge(chosen, cats, c_api)
                    break

            elif action == "by_category":
                cat_list = [{"id": k, "name": v} for k, v in sorted(cats.items(), key=lambda x: x[1])]
                cat = pick_from_list(cat_list, "name", "id")
                if cat:
                    while True:
                        data = c_api.list_all(category_id=cat["id"])
                        items = data.get("challenges", [])
                        chosen = pick_challenge(items, f"Category: {cat['name']}", categories=cats)
                        if chosen is REFRESH:
                            continue
                        if chosen:
                            _show_challenge(chosen, cats, c_api)
                        break

        except httpx.HTTPStatusError as e:
            console.print(f"[red]Error {e.response.status_code}: {e.response.text[:200]}[/]")
        except Exception as e:
            console.print(f"[red]Error: {e}[/]")


# ─── Config handler ───────────────────────────────────────────────────────────

def handle_config() -> None:
    current = cfg.load()
    console.print(f"Current API key: [dim]{current.get('api_key', '(empty)')[:10]}...[/]")
    key = Prompt.ask("[cyan]New HTB API key[/] (Enter to keep)", default="")
    if key:
        current["api_key"] = key
        cfg.save(current)
        from api.client import reset_client
        reset_client()
        console.print("[green]Key saved.[/]")


# ─── Auth check ───────────────────────────────────────────────────────────────

def check_auth() -> bool:
    key = cfg.get_api_key()
    if not key:
        console.print(Panel(
            "No API key configured.\n"
            "Get yours at [link]https://app.hackthebox.com/profile/settings[/link] → App Tokens\n\n"
            "Then go to [bold]Configuration[/] in the menu.",
            title="[red]Missing auth[/]", border_style="red"
        ))
        return False
    return True


# ─── Main ─────────────────────────────────────────────────────────────────────

def main() -> None:
    console.print(Panel(
        "[bold green]htbx[/] — HackTheBox CLI\n[dim]by mooder1  |  HTB API v4[/]",
        border_style="green"
    ))

    if not check_auth():
        handle_config()

    while True:
        console.clear()
        action = main_menu()
        if action == "quit" or action is None:
            console.clear()
            console.print("[dim]Bye.[/]")
            break
        elif action == "profile":
            console.clear()
            handle_profile()
            _pause()
        elif action == "machines":
            handle_machines()
        elif action == "challenges":
            handle_challenges()
        elif action == "config":
            handle_config()


if __name__ == "__main__":
    main()
