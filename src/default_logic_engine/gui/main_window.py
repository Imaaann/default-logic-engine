"""Main window: assembles the components and exposes the slots to fill.
UI ONLY: every handler below is a stub with a TODO for your API call."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import (
    QApplication,
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)
from default_logic_engine.model.model import DefaultEngine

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

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(20, 16, 20, 20)
        root.setSpacing(14)

        # ---- title bar ----
        self.title_bar = TitleBar()
        root.addWidget(self.title_bar)

        # ---- theory input section ----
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

        # ---- build theory section ----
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

    # ================================================================ wiring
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

    # ================================================================ slots (FILL THESE)
    # Pattern for every slot:
    #   1. read the value from the signal
    #   2. call your API inside try/except (ParseError, TheoryError, ...)
    #   3. on success: card.clear(); refresh displays    on error: card.set_invalid(True) + self.show_error(msg)

    def on_clear(self) -> None:
        # TODO: reset your source state (domain, W, D) and extensions to empty,
        #       then refresh the theory list, query results and group view.
        pass

    def on_open(self) -> None:
        # TODO: QFileDialog.getOpenFileName(self, "Open", "", "JSON (*.json)")
        #       -> load via your storage API -> self.refresh_theory_list()
        pass

    def on_save(self) -> None:
        # TODO: QFileDialog.getSaveFileName(self, "Save", "", "JSON (*.json)")
        #       -> save source + extensions via your storage API
        pass

    def on_example(self, example: Example) -> None:
        # TODO: load HERE / "examples" / example.value through your API
        #       -> self.refresh_theory_list()
        pass

    def on_add_formula(self, text: str) -> None:
        # TODO: validate/add `text` to W via your API.
        #       ok:    self.world_card.clear(); self.refresh_theory_list()
        #       error: self.world_card.set_invalid(True); self.show_error(str(e))
        pass

    def on_add_default(self, text: str) -> None:
        # TODO: same as formula, with "prereq : j1, j2 / conseq".
        #       Inconsistent justification = warning (self.show_warning), not an error.
        pass

    def on_add_constant(self, text: str) -> None:
        # TODO: add to the declared domain (accept "a, b c" -> several constants).
        pass

    def on_theory_tab(self, index: int) -> None:
        # TODO: 0 = W, 1 = D, 2 = C. Remember it and call self.refresh_theory_list().
        pass

    def on_theory_search(self, text: str) -> None:
        # TODO: filter the displayed lines by `text` (case-insensitive) and call
        #       self.theory_card.set_items(filtered).
        pass

    def on_internals_toggled(self, checked: bool) -> None:
        # TODO: switch between source text and the internal/grounded form, then refresh.
        pass

    def on_delete_item(self, row: int) -> None:
        # TODO: delete item `row` of the current tab from your source state, then refresh.
        #       (row index is of the DISPLAYED list; map it back if the search filter is active)
        pass

    def on_query(self, phi: str, credulous: bool, skeptical: bool) -> None:
        # TODO: ground/parse `phi`, run the selected checks against the distinct extensions.
        #       self.query_card.set_results([f"φ: {phi}", "group 0 : false", ...])
        #       parse error: self.query_card.set_invalid(True)
        pass

    def on_query_mode(self, credulous: bool, skeptical: bool) -> None:
        # TODO: optional, e.g. re-run the last query when the mode changes.
        pass

    def on_extensions_view(self, index: int) -> None:
        # TODO: 0 = G (group view), 1 = E (extensions list).
        #       For E: self.extensions_card.set_extensions([...lines...])
        pass

    def on_group_requested(self, text: str) -> None:
        # TODO: int(text) -> look up the group ->
        #       self.extensions_card.show_group(n, world_lines, application_lines)
        #       bad number: self.extensions_card.show_message("No such group")
        pass

    # ================================================================ helpers for you
    def refresh_theory_list(self) -> None:
        # TODO: build the lines for the current tab (W / D / C, internals on/off)
        #       and call self.theory_card.set_items(lines)
        pass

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
