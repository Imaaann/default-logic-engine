"""Main window: assembles the components and connects them to the model.
UI ONLY: every decision about logic is delegated to DefaultEngine."""

from __future__ import annotations

from default_logic_engine.engine.logic import is_ambiguous
import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from default_logic_engine.engine.grounding import GroundingError
from default_logic_engine.model.model import DefaultEngine
from default_logic_engine.parser.parser import ParsingError

from .components import (
    Example,
    ExtensionsCard,
    InputCard,
    QueryCard,
    SectionHeading,
    TheoryCard,
    TitleBar,
)

HERE = Path(__file__).parent
FONT_DIR = HERE / "fonts"
QSS_PATH = HERE / "theme.qss"

#everything the model can raise because of USER input / files
USER_ERRORS = (ParsingError, GroundingError, ValueError, KeyError, OSError)

PALETTE = {
    "BG": "#2A2A2D",
    "CARD": "#232325",
    "FIELD": "#1C1C1E",
    "INSET": "#2C2C2F",
    "TEXT": "#E8E8EC",
    "MUTED": "#6B6B72",
    "PURPLE": "#B39DDB",
    "YELLOW": "#FFD866",
    "GREEN": "#A9DC76",
    "CYAN": "#78DCE8",
    "PINK": "#FF6188",
    "ORANGE": "#FC9867",
    "FONT": '"JetBrains Mono", "Consolas", monospace',
}

TAB_W, TAB_D, TAB_C = 0, 1, 2
VIEW_GROUP, VIEW_EXTENSIONS = 0, 1


def load_fonts() -> None:
    for ttf in FONT_DIR.glob("*.ttf"):
        if QFontDatabase.addApplicationFont(str(ttf)) == -1:
            print(f"Could not load font {ttf.name}")


def load_stylesheet() -> str:
    qss = QSS_PATH.read_text(encoding="utf-8")
    # longest keys first so @BG never clobbers a longer key that starts with it
    for key in sorted(PALETTE, key=len, reverse=True):
        qss = qss.replace(f"@{key}", PALETTE[key])
    assert "@" not in qss, "Unreplaced @KEY left in theme.qss"
    return qss


class MainWindow(QMainWindow):
    def __init__(self, model: DefaultEngine) -> None:
        super().__init__()
        self.model = model
        self.setWindowTitle("Default Logic Engine")
        self.resize(820, 900)
        self.setMinimumSize(760, 760)

        # ---- UI state (the widgets hold no state the window needs) ----
        self.current_tab = TAB_W
        self.show_internals = False
        self.search_text = ""
        self.extensions_view = VIEW_GROUP
        self._visible_indices: list[int] = []   # displayed row -> index in the full list
        self._last_query: str | None = None

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(20, 16, 20, 20)
        root.setSpacing(14)

        #title bar
        self.title_bar = TitleBar()
        root.addWidget(self.title_bar)

        #theory input section
        root.addWidget(SectionHeading("Theory Input:", "green"))

        input_row = QHBoxLayout()
        input_row.setSpacing(12)

        left = QVBoxLayout()
        left.setSpacing(10)
        self.world_card = InputCard("World", "Add formula...")
        self.defaults_card = InputCard("Defaults", "Add Default...")
        self.constants_card = InputCard("Constants", "Add Constant...")
        left.addWidget(self.world_card)
        left.addWidget(self.defaults_card)
        left.addWidget(self.constants_card)
        left.addStretch()

        self.theory_card = TheoryCard()
        input_row.addLayout(left, stretch=1)
        input_row.addWidget(self.theory_card, stretch=1)
        root.addLayout(input_row, stretch=1)

        #build theory section
        root.addWidget(
            SectionHeading("Build Theory", "cyan"),
            alignment=Qt.AlignmentFlag.AlignHCenter,
        )

        build_row = QHBoxLayout()
        build_row.setSpacing(12)
        self.query_card = QueryCard()
        self.extensions_card = ExtensionsCard()
        build_row.addWidget(self.query_card, stretch=1)
        build_row.addWidget(self.extensions_card, stretch=1)
        root.addLayout(build_row, stretch=1)

        self._connect_signals()
        QShortcut(QKeySequence("Ctrl+B"), self, activated=self.on_build)  # pyright: ignore[reportCallIssue]

        self._reset_results()
        self.refresh_theory_list()

    #==============================wiring
    def _connect_signals(self) -> None:
        # title bar
        self.title_bar.clear_clicked.connect(self.on_clear)
        self.title_bar.open_clicked.connect(self.on_open)
        self.title_bar.save_clicked.connect(self.on_save)
        self.title_bar.example_selected.connect(self.on_example)
        # inputs
        self.world_card.submitted.connect(self.on_add_formula)
        self.defaults_card.submitted.connect(self.on_add_default)
        self.constants_card.submitted.connect(self.on_add_constant)
        # theory list
        self.theory_card.tab_changed.connect(self.on_theory_tab)
        self.theory_card.search_changed.connect(self.on_theory_search)
        self.theory_card.internals_toggled.connect(self.on_internals_toggled)
        self.theory_card.item_delete_requested.connect(self.on_delete_item)
        # query
        self.query_card.query_requested.connect(self.on_query)
        self.query_card.mode_changed.connect(self.on_query_mode)
        # extensions
        self.extensions_card.view_changed.connect(self.on_extensions_view)
        self.extensions_card.group_requested.connect(self.on_group_requested)

    #=========================title bar slots
    def on_clear(self) -> None:
        if self.model.formulas or self.model.defaults or self.model.domain:
            answer = QMessageBox.question(self, "Clear", "Discard the current theory?")
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.model.clear()
        for card in (self.world_card, self.defaults_card, self.constants_card):
            card.clear()
        self._after_edit(TAB_W)

    def on_open(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Open theory", "", "JSON (*.json)")
        if not path:
            return
        try:
            self.model.load_theory_from_file(path)
        except USER_ERRORS as e:
            self.show_error(f"Could not open the file:\n{e}")
            return
        self._after_load()

    def on_save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save theory", "", "JSON (*.json)")
        if not path:
            return
        if not path.endswith(".json"):
            path += ".json"
        if not self._ensure_built():            #saving needs the extensions
            return
        try:
            self.model.set_theory_name(Path(path).stem)
            self.model.save_to_file(path)
        except USER_ERRORS as e:
            self.show_error(f"Could not save the file:\n{e}")

    def on_example(self, example: Example) -> None:
        try:
            self.model.load_example_theory(example.value)
        except USER_ERRORS as e:
            self.show_error(f"Could not load example '{example.name}':\n{e}")
            return
        self._after_load()

    def on_build(self) -> None:
        """Ctrl+B: force a rebuild and refresh the extensions panel."""
        if self._ensure_built(force=True):
            self._refresh_extensions()

    #=================================input slots
    def on_add_formula(self, text: str) -> None:
        try:
            self.model.add_formula(text)
        except USER_ERRORS as e:
            self.world_card.set_invalid(True)
            self.show_error(str(e))
            return
        self.world_card.clear()
        self._after_edit(TAB_W)

    def on_add_default(self, text: str) -> None:
        try:
            warnings = self.model.add_default(text)     #list[str], may be empty
        except USER_ERRORS as e:
            self.defaults_card.set_invalid(True)
            self.show_error(str(e))
            return
        self.defaults_card.clear()
        self._after_edit(TAB_D)
        if warnings:
            self.show_warning("\n".join(warnings))

    def on_add_constant(self, text: str) -> None:
        try:
            self.model.add_constant(text)
        except USER_ERRORS as e:
            self.constants_card.set_invalid(True)
            self.show_error(str(e))
            return
        self.constants_card.clear()
        self._after_edit(TAB_C)

    # ================theory list slots
    def on_theory_tab(self, index: int) -> None:
        self.current_tab = index
        self.refresh_theory_list()

    def on_theory_search(self, text: str) -> None:
        self.search_text = text
        self.refresh_theory_list()

    def on_internals_toggled(self, checked: bool) -> None:
        self.show_internals = checked
        self.refresh_theory_list()

    def on_delete_item(self, row: int) -> None:
        if self.show_internals:
            self.show_warning("Internal (grounded) data is read-only.\n"
                              "Turn off 'Show Internals' to delete items.")
            return
        if not 0 <= row < len(self._visible_indices):
            return
        index = self._visible_indices[row]              #map back through the search filter
        try:
            if self.current_tab == TAB_W:
                self.model.remove_formula(index)
            elif self.current_tab == TAB_D:
                self.model.remove_default(index)
            else:
                self.model.remove_constant(index)
        except IndexError:
            return
        self._after_edit()

    # ====================================query slots
    def on_query(self, phi: str, credulous: bool, skeptical: bool) -> None:
        if not self._ensure_built():
            return
        try:
            outcome = self.model.query_outcome(phi)
        except USER_ERRORS as e:
            self.query_card.set_invalid(True)
            self.show_error(str(e))
            return

        self.query_card.set_invalid(False)
        self._last_query = phi

        lines = [f"φ: {phi}"]
        if not outcome.per_group:
            lines.append("no extensions")
        else:
            for group, holds in sorted(outcome.per_group.items()):
                lines.append(f"group {group} : {str(holds).lower()}")
            if credulous:
                lines.append(f"credulous : {str(outcome.credulous).lower()}")
            if skeptical:
                lines.append(f"skeptical : {str(outcome.skeptical).lower()}")
        self.query_card.set_results(lines)

    def on_query_mode(self, credulous: bool, skeptical: bool) -> None:
        if self._last_query is not None:                # re-run with the new modes
            self.on_query(self._last_query, credulous, skeptical)

    # ====================================================extensions slots
    def on_extensions_view(self, index: int) -> None:
        self.extensions_view = index
        # E builds on demand; G only refreshes if something is already built
        if index == VIEW_EXTENSIONS or self.model.theory is not None:
            self._refresh_extensions()

    def on_group_requested(self, text: str) -> None:
        if not self._ensure_built():
            return
        try:
            num = int(text) if text else 0              #empty box -> group 0
        except ValueError:
            self.extensions_card.show_message("Group number must be an integer")
            return
        try:
            _, (world, applications) = self.model.get_group(num)
        except (KeyError, ValueError):
            if not self.model.get_pretty_groups():
                self.extensions_card.show_message("No extensions")
            else:
                self.extensions_card.show_message(f"No group {num}")
            return
        self.extensions_card.show_group(num, world, applications)

    # ===================================helpers
    def refresh_theory_list(self) -> None:
        """Rebuild the displayed list for (current tab, internals, search)."""
        try:
            items = self._current_items()
            default_mask = self._current_default_mask()
        except USER_ERRORS as e:                        #internals need a built theory
            self.show_error(str(e))
            self.show_internals = False
            self.theory_card.internals.setChecked(False)   #re-enters refresh with internals off
            return

        text = self.search_text.strip().lower()
        pairs = [
            (i, render)
            for i, (key, render) in enumerate(items)
            if not text or text in key.lower() or text in render.lower()
        ]
        
        default_mask = default_mask if self.current_tab == TAB_D and not self.show_internals else None
        self._visible_indices = [i for i, _ in pairs]
        self.theory_card.set_items([render for _, render in pairs], default_mask)

    def _current_default_mask(self):
        return [self.model.get_default_type(d) for d in self.model.defaults]
    
    def _current_items(self) -> list[tuple[str, str]]:
        """(search key, rendered line) for the current tab."""
        if not self.show_internals:
            if self.current_tab == TAB_W:
                return [(str(f), f.present()) for f in self.model.formulas]
            if self.current_tab == TAB_D:
                return [(str(d), d.present()) for d in self.model.defaults] 
            return [(c, c) for c in self.model.domain]

        if not self._ensure_built(raise_errors=True):
            return []
        if self.current_tab == TAB_C:
            return [
                (name, f"{name} (auto)" if auto else name)
                for name, auto in self.model.get_effective_domain()
            ]
        formulas, defaults = self.model.get_full_theory_data()
        if self.current_tab == TAB_W:
            return [(str(f), f.present()) for f in formulas]
        # grounded defaults are named d0, d1, ... in the same order as the Applications column
        return [(str(d), f"d{i}  {d.present()}") for i, d in enumerate(defaults)]


    def _ensure_built(self, force: bool = False, raise_errors: bool = False) -> bool:
        """Build the theory if missing (or forced). Returns False on failure."""
        if self.model.theory is not None and not force:
            return True
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        QApplication.processEvents()
        try:
            self.model.build_theory()
        except USER_ERRORS as e:
            if raise_errors:
                raise
            self.show_error(str(e))
            return False
        finally:
            QApplication.restoreOverrideCursor()
        theory = self.model.theory
        if theory is not None:
            if theory.is_inconsistent_world:
                self.show_warning("The initial world is inconsistent.")
            elif is_ambiguous(theory.extensions):
                self.show_warning("Theory is ambiguous: extensions are jointly inconsistent.")
        return True

    def _refresh_extensions(self) -> None:
        if self.extensions_view == VIEW_GROUP:
            self.on_group_requested(self.extensions_card.group_edit.text().strip())
            return
        if not self._ensure_built():
            return
        groups = self.model.get_pretty_groups()         # {"group(0)": (world, applications)}
        if not groups:
            self.extensions_card.set_extensions(["No extensions"])
            return
        self.extensions_card.set_extensions(
            [f"{name} ({len(apps)} orders): {', '.join(world)}"
             for name, (world, apps) in groups.items()]
        )

    def _select_tab(self, index: int) -> None:
        self.current_tab = index
        self.theory_card.tabs.set_current(index)        # set_current does not emit

    def _reset_results(self) -> None:
        """Query results and extensions are stale after any edit."""
        self._last_query = None
        self.query_card.set_results([])
        self.query_card.set_invalid(False)
        self.extensions_card.set_extensions([])
        self.extensions_card.show_message("Not built yet (Ctrl+B)")

    def _after_edit(self, tab: int | None = None) -> None:
        if tab is not None:
            self._select_tab(tab)
        self._reset_results()
        self.refresh_theory_list()

    def _after_load(self) -> None:
        self._select_tab(TAB_W)
        self._reset_results()
        self.refresh_theory_list()
        if self.model.theory is not None:               # loaded files carry their extensions
            self._refresh_extensions()

    def show_error(self, message: str) -> None:
        QMessageBox.critical(self, "Error", message)

    def show_warning(self, message: str) -> None:
        QMessageBox.warning(self, "Warning", message)


def run_gui(model: DefaultEngine) -> None:
    app = QApplication(sys.argv)
    load_fonts()
    app.setFont(QFont("JetBrains Mono"))
    app.setStyleSheet(load_stylesheet())
    win = MainWindow(model)
    win.show()
    sys.exit(app.exec())