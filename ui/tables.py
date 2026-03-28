from rich.console import Console
from rich.table import Table
from rich import box

console = Console()


def machines_table(machines: list[dict]) -> None:
    t = Table(box=box.SIMPLE_HEAVY, show_header=True, header_style="bold green")
    t.add_column("ID", style="dim", width=6)
    t.add_column("Name", style="bold white", min_width=20)
    t.add_column("OS", width=10)
    t.add_column("Difficulty", width=12)
    t.add_column("Points", width=7)
    t.add_column("Owned", width=8)
    t.add_column("Rating", width=8)

    diff_colors = {
        "Easy": "green", "Medium": "yellow",
        "Hard": "red", "Insane": "magenta",
    }

    for m in machines:
        diff = m.get("difficultyText", "?")
        owned_u = "✓" if m.get("authUserInUserOwns") else "·"
        owned_r = "✓" if m.get("authUserInRootOwns") else "·"
        t.add_row(
            str(m.get("id", "")),
            m.get("name", ""),
            m.get("os", ""),
            f"[{diff_colors.get(diff, 'white')}]{diff}[/]",
            str(m.get("points", "")),
            f"{owned_u}/{owned_r}",
            f"{m.get('stars', 0):.1f}★",
        )
    console.print(t)


def profile_panel(info: dict, stats: dict = None) -> None:
    from rich.panel import Panel

    u = info.get("info", info)
    s = (stats or {}).get("profile", {})

    rank = s.get("rank") or u.get("rank", "?")
    ranking = s.get("ranking") or u.get("ranking", "?")
    points = s.get("points") or u.get("points", 0)
    user_owns = s.get("user_owns") or u.get("user_owns", 0)
    root_owns = s.get("system_owns") or u.get("system_owns", 0)
    challenge_owns = s.get("challenge_owns") or u.get("challenge_owns", 0)
    respects = s.get("respects") or u.get("respects", 0)
    team = (s.get("team") or u.get("team") or {}).get("name", "—")
    next_rank = s.get("next_rank", "")
    progress = s.get("current_rank_progress", 0)

    lines = [
        f"[bold green]{u.get('name', '?')}[/] — [dim]#{u.get('id')}[/]",
        f"Rank      : [yellow]{rank}[/]  →  {next_rank} ([cyan]{progress}%[/])",
        f"Ranking   : #{ranking}",
        f"Points    : [cyan]{points}[/]",
        f"Respects  : {respects}",
        f"User owns : [green]{user_owns}[/]   Root owns: [red]{root_owns}[/]",
        f"Challenges: [cyan]{challenge_owns}[/]",
        f"Team      : {team}",
    ]
    console.print(Panel("\n".join(lines), title="HTB Profile", border_style="green"))
