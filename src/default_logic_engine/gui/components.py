"""Reusable UI components. UI ONLY: no core imports, no logic.

Pattern: each component exposes
  - signals   -> things the user did (main_window connects them to the API)
  - methods   -> set_* / show_* to display data handed in by main_window
"""

from __future__ import annotations

from enum import Enum
from typing import Literal

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMenu,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)


# ============================================================ helpers
def set_prop(widget: QWidget, name: str, value: object) -> None:
    """Set a dynamic property and re-apply the stylesheet (needed after show())."""
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def clear_layout(layout) -> None:
    """Remove and delete everything inside a layout."""
    while layout.count():
        item = layout.takeAt(0)
        if (w := item.widget()) is not None:
            w.deleteLater()
        elif (child := item.layout()) is not None:
            clear_layout(child)


class Example(Enum):
    """Entries of the Examples menu. TODO: set the real JSON file names."""

    TWEETY = "tweety.json"
    NIXON = "nixon.json"
    ZOO = "zoo.json"


# ============================================================ small pieces
class SectionHeading(QLabel):
    """'Theory Input:' (full-width underline) or 'Build Theory' (short, centered)."""

    def __init__(self, text: str, tone: str = "green", parent=None):
        super().__init__(text, parent)
        self.setProperty("role", "section")
        self.setProperty("tone", tone)  # "green" | "cyan"


class ToggleGroup(QWidget):
    """Round exclusive buttons (W D C / G E)."""

    index_changed = Signal(int)  # index of the clicked button

    def __init__(self, labels: list[str], parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        for i, text in enumerate(labels):
            btn = QPushButton(text)
            btn.setProperty("role", "round")
            btn.setCheckable(True)
            btn.setFixedSize(26, 26)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self._group.addButton(btn, i)
            lay.addWidget(btn)
        self._group.button(0).setChecked(True)
        self._group.idClicked.connect(self.index_changed)

    def set_current(self, index: int) -> None:
        """Select a button without the user clicking (does not emit)."""
        self._group.button(index).setChecked(True)


class ColoredCheck(QCheckBox):
    """Checkbox with the indicator on the right and a colored border."""

    def __init__(self, text: str, tone: str = "orange", parent=None):
        super().__init__(text, parent)
        self.setProperty("tone", tone)  # "orange" | "green" | "pink"
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.setCursor(Qt.CursorShape.PointingHandCursor)


class Card(QFrame):
    """Rounded panel: title (+ optional header widget) and a body layout."""

    def __init__(self, title: str, header_widget: QWidget | None = None, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 12, 14, 14)
        outer.setSpacing(10)

        head = QHBoxLayout()
        self.title_label = QLabel(title)
        self.title_label.setProperty("role", "card_title")
        head.addWidget(self.title_label)
        head.addStretch()
        if header_widget is not None:
            head.addWidget(header_widget)
        outer.addLayout(head)

        self.body = QVBoxLayout()  # add your content here
        self.body.setSpacing(8)
        outer.addLayout(self.body)


# ============================================================ title bar
class TitleBar(QWidget):
    clear_clicked = Signal()
    open_clicked = Signal()
    save_clicked = Signal()
    example_selected = Signal(object)  # emits an Example member

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 4, 4, 4)
        lay.setSpacing(10)

        title = QLabel("Default Logic Engine :D")
        title.setObjectName("app_title")
        lay.addWidget(title)
        lay.addStretch()

        for text, signal in (
            ("Clear", self.clear_clicked),
            ("Open", self.open_clicked),
            ("Save", self.save_clicked),
        ):
            btn = self._action_button(text)
            btn.clicked.connect(
                signal
            )  # signal.emit is called with a bool, Qt drops extra args
            lay.addWidget(btn)

        examples = self._action_button("Examples v")
        menu = QMenu(examples)
        for ex in Example:
            menu.addAction(ex.name.title()).setData(ex)
        menu.triggered.connect(lambda act: self.example_selected.emit(act.data()))
        examples.setMenu(menu)
        lay.addWidget(examples)

    @staticmethod
    def _action_button(text: str) -> QPushButton:
        btn = QPushButton(text)
        btn.setProperty("role", "action")
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        return btn


# ============================================================ input card
class InputCard(Card):
    """World / Defaults / Constants: a title and one line edit."""

    submitted = Signal(str)  # user pressed Enter with text

    def __init__(self, title: str, placeholder: str, parent=None):
        super().__init__(title, parent=parent)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(placeholder)
        self.body.addWidget(self.edit)
        self.edit.returnPressed.connect(self._on_enter)

    def _on_enter(self) -> None:
        text = self.edit.text().strip()
        if text:
            self.submitted.emit(text)
            # main_window decides whether to clear (only after a successful add):
            # call card.clear() from there.

    def clear(self) -> None:
        self.edit.clear()
        self.set_invalid(False)

    def set_invalid(self, invalid: bool) -> None:
        """Red border. Call with True when validation fails, False otherwise."""
        set_prop(self.edit, "invalid", "true" if invalid else "false")


# ============================================================ theory card (W / D / C)
class TheoryCard(Card):
    tab_changed = Signal(int)  # 0 = W, 1 = D, 2 = C
    search_changed = Signal(str)
    internals_toggled = Signal(bool)
    item_delete_requested = Signal(int)  # row index (Delete key on a selected row)

    def __init__(self, parent=None):
        self.tabs = ToggleGroup(["W", "D", "C"])
        super().__init__("Theory", header_widget=self.tabs, parent=parent)

        self.search = QLineEdit()
        self.search.setPlaceholderText("Search...")

        self.internals = ColoredCheck("Show Internals ?", "orange")
        row = QHBoxLayout()
        row.addWidget(self.internals)
        row.addStretch()

        self.list = QListWidget()
        self.list.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)

        self.body.addWidget(self.search)
        self.body.addLayout(row)
        self.body.addWidget(self.list, stretch=1)

        self.tabs.index_changed.connect(self.tab_changed)
        self.search.textChanged.connect(self.search_changed)
        self.internals.toggled.connect(self.internals_toggled)
        QShortcut(
            QKeySequence(Qt.Key.Key_Delete),
            self.list,  # pyright: ignore[reportCallIssue]
            activated=self._on_delete,
        )

    def _on_delete(self) -> None:
        row = self.list.currentRow()
        if row >= 0:
            self.item_delete_requested.emit(row)

    def set_items(self, lines: list[str], defaults_mask: list[str] | None = None) -> None:
        """Replace the list content (main_window passes already formatted strings)."""
        self.list.clear()
        
        if defaults_mask is not None:
            for line, mask in zip(lines, defaults_mask):
                self.list.addItem(f"· {line:<80}({mask})")
            return
        
        for line in lines:
            self.list.addItem(f"· {line}")


# ============================================================ query card
class QueryCard(Card):
    query_requested = Signal(str, bool, bool)  # phi text, credulous?, skeptical?
    mode_changed = Signal(bool, bool)  # credulous?, skeptical?

    def __init__(self, parent=None):
        super().__init__("Query Theory", parent=parent)

        self.edit = QLineEdit()
        self.edit.setPlaceholderText("Enter φ")

        self.credulous = ColoredCheck("Credulous", "green")
        self.skeptical = ColoredCheck("Skeptical", "pink")
        row = QHBoxLayout()
        row.addWidget(self.credulous)
        row.addStretch()
        row.addWidget(self.skeptical)
        row.setContentsMargins(24, 0, 24, 0)

        self.results = QListWidget()

        self.body.addWidget(self.edit)
        self.body.addLayout(row)
        self.body.addWidget(self.results, stretch=1)

        self.edit.returnPressed.connect(self._on_enter)
        self.credulous.toggled.connect(self._on_mode)
        self.skeptical.toggled.connect(self._on_mode)

    def _on_enter(self) -> None:
        text = self.edit.text().strip()
        if text:
            self.query_requested.emit(
                text, self.credulous.isChecked(), self.skeptical.isChecked()
            )

    def _on_mode(self) -> None:
        self.mode_changed.emit(self.credulous.isChecked(), self.skeptical.isChecked())

    def set_results(self, lines: list[str]) -> None:
        self.results.clear()
        for line in lines:
            self.results.addItem(f"· {line}")

    def add_result(self, line: str) -> None:
        self.results.addItem(f"· {line}")
        self.results.scrollToBottom()

    def set_invalid(self, invalid: bool) -> None:
        set_prop(self.edit, "invalid", "true" if invalid else "false")


# ============================================================ extensions card
class GroupView(QScrollArea):
    """One group: its World formulas and the Applications (orders of defaults)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("inset")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._content = QWidget()
        self._root = QVBoxLayout(self._content)
        self._root.setContentsMargins(12, 12, 12, 12)
        self._root.setSpacing(8)
        self._root.addStretch()
        self.setWidget(self._content)

    def show_group(
        self, group_id: int, world: list[str], applications: list[str]
    ) -> None:
        clear_layout(self._root)
        self._root.addWidget(QLabel(f"· Group {group_id}:"))

        cols = QHBoxLayout()
        cols.setContentsMargins(16, 0, 0, 0)
        cols.setSpacing(14)
        cols.addLayout(self._column("World:", world), stretch=1)
        line = QFrame()
        line.setObjectName("vline")
        cols.addWidget(line)
        cols.addLayout(self._column("Applications:", applications), stretch=1)

        self._root.addLayout(cols)
        self._root.addStretch()

    def show_message(self, text: str) -> None:
        clear_layout(self._root)
        self._root.addWidget(QLabel(text))
        self._root.addStretch()

    @staticmethod
    def _column(title: str, lines: list[str]) -> QVBoxLayout:
        col = QVBoxLayout()
        col.setSpacing(6)
        head = QLabel(title)
        head.setProperty("role", "sub")
        col.addWidget(head)
        for line in lines:
            col.addWidget(QLabel(f"· {line}"))
        col.addStretch()
        return col


class ExtensionsCard(Card):
    view_changed = Signal(int)  # 0 = G (group), 1 = E (extensions)
    group_requested = Signal(str)  # text typed in the group number box

    def __init__(self, parent=None):
        self.tabs = ToggleGroup(["G", "E"])
        super().__init__("Extenstions", header_widget=self.tabs, parent=parent)

        self.group_edit = QLineEdit()
        self.group_edit.setPlaceholderText("Group number...")

        self.group_view = GroupView()  # page 0 (G)
        self.extension_list = QListWidget()  # page 1 (E)
        self.stack = QStackedWidget()
        self.stack.addWidget(self.group_view)
        self.stack.addWidget(self.extension_list)

        self.body.addWidget(self.group_edit)
        self.body.addWidget(self.stack, stretch=1)

        self.tabs.index_changed.connect(self._on_tab)
        self.group_edit.returnPressed.connect(
            lambda: self.group_requested.emit(self.group_edit.text().strip())
        )

    def _on_tab(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.view_changed.emit(index)

    # ---- display API (called by main_window) ----
    def show_group(
        self, group_id: int, world: list[str], applications: list[str]
    ) -> None:
        self.group_view.show_group(group_id, world, applications)

    def show_message(self, text: str) -> None:
        self.group_view.show_message(text)

    def set_extensions(self, lines: list[str]) -> None:
        self.extension_list.clear()
        for line in lines:
            self.extension_list.addItem(f"· {line}")