from pathlib import Path

from textual.app import App, ComposeResult
from textual.containers import Vertical
from textual.widgets import Footer, Header, Input, OptionList, Static


SUBDIRECTORIES = [
    "camera",
    "exported",
    "shots",
    "screen",
    "pictures",
    "tests",
    "gen",
    "seq",
]

MODES = [
    "Create new project",
    "Check existing folder",
    "Use manual path",
]


class CreateProjectApp(App):
    """Keyboard-first wizard for creating or repairing project structure."""

    CSS = """
    Screen {
        align: center middle;
    }

    #panel {
        width: 70;
        padding: 1 2;
        border: round $accent;
    }

    #title {
        content-align: center middle;
        text-style: bold;
    }

    #hint {
        content-align: center middle;
        color: $text-muted;
        margin-top: 1;
    }

    #status {
        margin-top: 1;
    }

    OptionList,
    Input,
    #check_empty {
        margin-top: 1;
    }
    """

    BINDINGS = [
        ("1", "choose_new", "New"),
        ("2", "choose_check", "Check"),
        ("3", "choose_manual", "Manual"),
        ("escape", "go_back", "Back"),
        ("ctrl+c", "quit", "Quit"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self.view = "menu"

    def compose(self) -> ComposeResult:
        yield Header()
        with Vertical(id="panel"):
            yield Static("Project Structure Tool", id="title")
            yield Static("", id="hint")

            with Vertical(id="menu_view"):
                yield Static("Select an action:")
                yield OptionList(*MODES, id="menu_options")

            with Vertical(id="new_view"):
                yield Static("Enter new project directory name:")
                yield Input(placeholder="project-name", id="new_input")

            with Vertical(id="check_view"):
                yield Static("Select existing folder to check/update:")
                yield OptionList(id="check_options")
                yield Static("No folders found in current directory.", id="check_empty")

            with Vertical(id="manual_view"):
                yield Static("Enter manual path to an existing folder:")
                yield Input(placeholder="E:\\Projects\\my-project", id="manual_input")

            yield Static("", id="status")
        yield Footer()

    def on_mount(self) -> None:
        self._refresh_existing_folders()
        self._show_view("menu")

    def action_quit(self) -> None:
        self.exit()

    def _set_status(self, message: str) -> None:
        self.query_one("#status", Static).update(message)

    def _set_visible(self, selector: str, visible: bool) -> None:
        self.query_one(selector).display = visible

    def _refresh_existing_folders(self) -> None:
        options = sorted(path.name for path in Path.cwd().iterdir() if path.is_dir())
        check_options = self.query_one("#check_options", OptionList)
        check_options.clear_options()
        if options:
            check_options.add_options(options)
            self._set_visible("#check_options", True)
            self._set_visible("#check_empty", False)
        else:
            self._set_visible("#check_options", False)
            self._set_visible("#check_empty", True)

    def _ensure_structure(self, root: Path) -> list[str]:
        created = []
        for subdir in SUBDIRECTORIES:
            target = root / subdir
            if not target.exists():
                target.mkdir(parents=True, exist_ok=True)
                created.append(subdir)
        return created

    def _show_view(self, view: str) -> None:
        self.view = view
        self._set_visible("#menu_view", view == "menu")
        self._set_visible("#new_view", view == "new")
        self._set_visible("#check_view", view == "check")
        self._set_visible("#manual_view", view == "manual")

        if view == "menu":
            self.query_one("#hint", Static).update("Use 1/2/3 or arrows + Enter. Esc/Q to quit.")
            self.query_one("#menu_options", OptionList).focus()
            return

        if view == "new":
            self.query_one("#hint", Static).update("Type name and press Enter. Esc to go back.")
            self.query_one("#new_input", Input).focus()
            return

        if view == "check":
            self._refresh_existing_folders()
            self.query_one("#hint", Static).update("Use arrows + Enter to check/update. Esc to go back.")
            if self.query_one("#check_options", OptionList).display:
                self.query_one("#check_options", OptionList).focus()
            return

        self.query_one("#hint", Static).update("Type path and press Enter. Esc to go back.")
        self.query_one("#manual_input", Input).focus()

    def _create_new_project(self, name: str) -> None:
        project_name = name.strip()
        if not project_name:
            self._set_status("[red]Please enter a directory name.[/]")
            return

        root = Path.cwd() / project_name
        if root.exists():
            self._set_status(f"[red]'{project_name}' already exists.[/]")
            return

        root.mkdir(parents=True, exist_ok=False)
        self._ensure_structure(root)
        self._set_status(f"[green]Created '{project_name}' with the project structure. Exiting...[/]")
        self.exit()

    def _check_and_update(self, root: Path) -> None:
        if not root.exists() or not root.is_dir():
            self._set_status(f"[red]'{root}' is not an existing directory.[/]")
            return

        created = self._ensure_structure(root)
        if created:
            joined = ", ".join(created)
            self._set_status(f"[yellow]Added missing folders:[/] {joined}. Exiting...")
            self.exit()
            return

        self._set_status("[green]All required folders already exist.[/]")

    def _open_mode(self, mode: str) -> None:
        self._set_status("")
        self._show_view(mode)

    def action_choose_new(self) -> None:
        if self.view == "menu":
            self._open_mode("new")

    def action_choose_check(self) -> None:
        if self.view == "menu":
            self._open_mode("check")

    def action_choose_manual(self) -> None:
        if self.view == "menu":
            self._open_mode("manual")

    def action_go_back(self) -> None:
        if self.view == "menu":
            self.exit()
            return
        self._set_status("")
        self._show_view("menu")

    def on_option_list_option_selected(self, event: OptionList.OptionSelected) -> None:
        if event.option_list.id == "menu_options":
            if event.option_index == 0:
                self._open_mode("new")
            elif event.option_index == 1:
                self._open_mode("check")
            elif event.option_index == 2:
                self._open_mode("manual")
            return

        if event.option_list.id == "check_options":
            self._check_and_update(Path.cwd() / str(event.option.prompt))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "new_input":
            self._create_new_project(event.value)
            return

        if event.input.id == "manual_input":
            manual_input = event.value.strip()
            if not manual_input:
                self._set_status("[red]Please provide a manual path.[/]")
                return
            self._check_and_update(Path(manual_input).expanduser())


if __name__ == "__main__":
    CreateProjectApp().run()
