from InquirerPy import inquirer, get_style
from InquirerPy.base.control import Choice
from InquirerPy.separator import Separator
from rich.console import Console
from rich.prompt import Prompt, IntPrompt

console = Console()

DIFF_LABEL = {
    "Easy": "🟢 Easy", "Medium": "🟡 Medium",
    "Hard": "🔴 Hard", "Insane": "🟣 Insane",
}

REFRESH = object()

_STYLE = get_style({
    "questionmark": "#00ff00 bold",
    "answermark": "#00ff00 bold",
    "answer": "#00bfff bold",
    "input": "#00bfff",
    "question": "bold",
    "answered_question": "bold",
    "instruction": "#888888",
    "long_instruction": "#888888",
    "pointer": "#00ff00 bold",
    "separator": "#444444",
    "skipped": "#888888",
    "marker": "#00ff00 bold",
}, style_override=False)


def _select(message: str, choices: list, instruction: str = "(↑↓ move, Enter select, ESC back)") -> object:
    try:
        return inquirer.select(
            message=message,
            choices=choices,
            style=_STYLE,
            vi_mode=False,
            instruction=instruction,
            mandatory=False,
        ).execute()
    except KeyboardInterrupt:
        return None


def main_menu() -> str | None:
    return _select("Main menu", [
        Choice(value="profile", name="  Profile"),
        Choice(value="machines", name="  Machines"),
        Choice(value="challenges", name="  Challenges"),
        Choice(value="config", name="  Configuration"),
        Separator(),
        Choice(value="quit", name="  Quit"),
    ], instruction="(↑↓ move, Enter select)")


def machines_menu() -> str | None:
    return _select("Machines", [
        Choice(value="list_active", name="  List active"),
        Choice(value="list_retired", name="  List retired"),
        Choice(value="active", name="  Active machine (VPN)"),
        Separator(),
        Choice(value="spawn", name="  Spawn a machine"),
        Choice(value="terminate", name="  Terminate machine"),
        Choice(value="reset", name="  Reset machine"),
        Choice(value="submit", name="  Submit flag"),
        Separator(),
        Choice(value="search", name="  Search"),
        Choice(value="back", name="  ← Back"),
    ])


def challenges_menu() -> str | None:
    return _select("Challenges", [
        Choice(value="list", name="  List all"),
        Choice(value="by_category", name="  Filter by category"),
        Separator(),
        Choice(value="back", name="  ← Back"),
    ])


def pick_machine(machines: list[dict], title: str = "Select a machine") -> dict | object | None:
    if not machines:
        console.print("[red]No machines found.[/]")
        return None

    def _label(m: dict) -> str:
        diff = DIFF_LABEL.get(m.get("difficultyText", ""), m.get("difficultyText", "?"))
        owned_u = "✓" if m.get("authUserInUserOwns") else "·"
        owned_r = "✓" if m.get("authUserInRootOwns") else "·"
        name = m.get("name", "?").ljust(22)
        os_ = (m.get("os") or "?").ljust(10)
        return f"{name} {os_}  {diff:<14}  {owned_u}/{owned_r}"

    choices = [Choice(value=m, name=_label(m)) for m in machines]
    choices.append(Separator())
    choices.append(Choice(value=REFRESH, name="↻ Refresh"))
    choices.append(Choice(value=None, name="← Cancel"))

    return _select(title, choices, instruction="(↑↓ / PgUp PgDn, Enter select, ESC cancel)")


def pick_challenge(challenges: list[dict], title: str = "Select a challenge",
                   categories: dict = None) -> dict | object | None:
    """categories: {id: name}. If provided, groups challenges by category."""
    if not challenges:
        console.print("[red]No challenges found.[/]")
        return None

    def _label(c: dict) -> str:
        diff = DIFF_LABEL.get(c.get("difficulty", ""), c.get("difficulty", "?"))
        solved = "✓" if c.get("authUserSolve") else "·"
        name = c.get("name", "?").ljust(26)
        return f"{name}  {diff:<14}  {solved}"

    choices = []
    if categories:
        from collections import defaultdict
        grouped = defaultdict(list)
        for c in challenges:
            grouped[c.get("challenge_category_id", 0)].append(c)
        for cat_id, items in sorted(grouped.items(), key=lambda x: categories.get(x[0], "?")):
            cat_name = categories.get(cat_id, f"Category {cat_id}")
            choices.append(Separator(f"── {cat_name} ──"))
            for c in items:
                choices.append(Choice(value=c, name=_label(c)))
    else:
        choices = [Choice(value=c, name=_label(c)) for c in challenges]

    choices.append(Separator())
    choices.append(Choice(value=REFRESH, name="↻ Refresh"))
    choices.append(Choice(value=None, name="← Cancel"))

    return _select(title, choices, instruction="(↑↓ / PgUp PgDn, Enter select, ESC cancel)")


def pick_from_list(items: list[dict], key_name: str, key_id: str) -> dict | None:
    if not items:
        console.print("[red]No items found.[/]")
        return None
    choices = [Choice(value=i, name=f"{i[key_name]}  (#{i[key_id]})") for i in items]
    choices.append(Separator())
    choices.append(Choice(value=None, name="← Cancel"))
    return _select("Select", choices)


def ask_flag() -> str | None:
    try:
        return Prompt.ask("[cyan]Flag[/] [dim](Ctrl+C to cancel)[/]")
    except KeyboardInterrupt:
        return None


def ask_difficulty() -> int:
    try:
        d = IntPrompt.ask("[cyan]Difficulty[/] (1-10)", default=5)
        return max(1, min(10, d))
    except KeyboardInterrupt:
        return 5


def ask_search_query() -> str | None:
    try:
        return Prompt.ask("[cyan]Search[/]")
    except KeyboardInterrupt:
        return None
