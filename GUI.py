"""
Memory Management Simulator — PySide6 GUI
Three panels accessible via tab buttons:
  1. MMU / Paging        — virtual → physical address translation
  2. Page Replacement    — LRU / Aging / FIFO / WSClock frame simulation
  3. Free Space          — First Fit / Best Fit / Worst Fit / Quick Fit allocation

NO simulation logic is included — all widgets are pure UI scaffolding.
"""
import random
import sys
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QStackedWidget,
    QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QLineEdit, QComboBox, QPushButton,
    QFrame, QScrollArea, QSizePolicy,
)
from PySide6.QtCore import QTimer, Qt, QSize
from PySide6.QtGui import QFont, QIntValidator


# ============================================================================
# Design tokens
# ============================================================================
C = {
    "bg_primary":          "#FFFFFF",
    "bg_secondary":        "#F5F4EE",
    "bg_tertiary":         "#EDECE5",

    # valid / present
    "valid_bg":            "#EAF3DE",
    "valid_fg":            "#3B6D11",
    "valid_border":        "#C0DD97",

    # invalid / absent
    "invalid_bg":          "#F5F4EE",
    "invalid_fg":          "#888780",
    "invalid_border":      "#D3D1C7",

    # highlight / current
    "highlight_bg":        "#FAEEDA",
    "highlight_fg":        "#854F0B",
    "highlight_border":    "#FAC775",

    # evicted
    "evict_bg":            "#FCEBEB",
    "evict_fg":            "#A32D2D",
    "evict_border":        "#F7C1C1",

    # used / allocated
    "used_bg":             "#E6F1FB",
    "used_fg":             "#185FA5",
    "used_border":         "#B5D4F4",

    # text
    "text_primary":        "#1A1A18",
    "text_secondary":      "#5F5E5A",
    "text_tertiary":       "#888780",

    # info / blue accent
    "info_bg":             "#E6F1FB",
    "info_fg":             "#185FA5",
    "info_border":         "#B5D4F4",
    "info_hover":          "#D0E7F7",

    # danger / red
    "danger_bg":           "#FCEBEB",
    "danger_fg":           "#A32D2D",
    "danger_border":       "#F7C1C1",

    # success / green
    "success_bg":          "#EAF3DE",
    "success_fg":          "#3B6D11",
    "success_border":      "#C0DD97",

    # warning / amber
    "warning_bg":          "#FAEEDA",
    "warning_fg":          "#854F0B",
    "warning_border":      "#FAC775",

    # borders
    "border_light":        "#E8E6DF",
    "border_med":          "#D3D1C7",

    # tab
    "tab_active_bg":       "#FFFFFF",
    "tab_active_border":   "#D3D1C7",
    "tab_inactive_bg":     "transparent",
}

if sys.platform == "win32":
    FONT_SANS, FONT_MONO = "Segoe UI", "Consolas"
elif sys.platform == "darwin":
    FONT_SANS, FONT_MONO = "SF Pro Text", "SF Mono"
else:
    FONT_SANS, FONT_MONO = "Inter", "JetBrains Mono"


# ============================================================================
# Shared helpers
# ============================================================================

def mk_font(size=13, weight=QFont.Weight.Normal, mono=False):
    f = QFont(FONT_MONO if mono else FONT_SANS, size)
    f.setWeight(weight)
    return f


def mk_label(text, size=13, color=None, weight=QFont.Weight.Normal, mono=False):
    lbl = QLabel(text)
    lbl.setFont(mk_font(size, weight, mono))
    lbl.setStyleSheet(f"color: {color or C['text_primary']}; background: transparent;")
    return lbl


def mk_card(radius=12):
    w = QFrame()
    w.setStyleSheet(f"""
        QFrame {{
            background: {C['bg_primary']};
            border: 1px solid {C['border_light']};
            border-radius: {radius}px;
        }}
    """)
    return w


def mk_divider():
    line = QFrame()
    line.setFrameShape(QFrame.Shape.HLine)
    line.setStyleSheet(
        f"border: none; border-top: 1px solid {C['border_light']}; margin: 0;"
    )
    line.setFixedHeight(1)
    return line

def mk_divider_v():
    """Vertical separator."""
    line = QFrame()
    line.setFrameShape(QFrame.Shape.VLine)
    line.setStyleSheet(f"border: none; border-left: 1px solid {C['border_light']}; margin: 0;")
    line.setFixedWidth(1)
    return line


def mk_combo(items, default=0):
    cb = QComboBox()
    cb.addItems(items)
    cb.setCurrentIndex(default)
    cb.setFont(mk_font(13))
    cb.setFixedHeight(34)
    cb.setStyleSheet(f"""
        QComboBox {{
            background: {C['bg_secondary']};
            border: 1px solid {C['border_med']};
            border-radius: 8px;
            padding: 0 10px;
            color: {C['text_primary']};
        }}
        QComboBox::drop-down {{ border: none; width: 20px; }}
        QComboBox QAbstractItemView {{
            background: {C['bg_primary']};
            border: 1px solid {C['border_med']};
            selection-background-color: {C['info_bg']};
            color: {C['text_primary']};
        }}
    """)
    return cb


def mk_input(placeholder="", default="", mono=False, height=36):
    le = QLineEdit(default)
    le.setPlaceholderText(placeholder)
    le.setFont(mk_font(13, mono=mono))
    le.setFixedHeight(height)
    le.setStyleSheet(f"""
        QLineEdit {{
            background: {C['bg_secondary']};
            border: 1px solid {C['border_med']};
            border-radius: 8px;
            padding: 0 10px;
            color: {C['text_primary']};
        }}
        QLineEdit:focus {{
            border-color: {C['info_border']};
            background: {C['bg_primary']};
        }}
    """)
    return le


def mk_btn(text, primary=False, danger=False):
    btn = QPushButton(text)
    btn.setFont(mk_font(13, QFont.Weight.Medium))
    btn.setFixedHeight(34)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if primary:
        bg, fg, border, hover = (
            C["info_bg"], C["info_fg"], C["info_border"], C["info_hover"]
        )
    elif danger:
        bg, fg, border, hover = (
            C["danger_bg"], C["danger_fg"], C["danger_border"], "#F5C0C0"
        )
    else:
        bg, fg, border, hover = (
            C["bg_secondary"], C["text_primary"], C["border_med"], C["bg_tertiary"]
        )
    btn.setStyleSheet(f"""
        QPushButton {{
            background: {bg};
            border: 1px solid {border};
            border-radius: 8px;
            color: {fg};
            padding: 0 14px;
        }}
        QPushButton:hover   {{ background: {hover}; }}
        QPushButton:pressed {{ background: {border}; }}
        QPushButton:disabled {{ opacity: 0.45; }}
    """)
    return btn


def mk_badge(text, bg, fg, border):
    lbl = QLabel(text)
    lbl.setFont(mk_font(11))
    lbl.setStyleSheet(f"""
        background: {bg};
        border: 1px solid {border};
        border-radius: 5px;
        color: {fg};
        padding: 2px 8px;
    """)
    return lbl


def mk_metric_card(value, subtitle, color=None):
    """Small metric card: large number + muted label."""
    w = QFrame()
    w.setStyleSheet(f"""
        QFrame {{
            background: {C['bg_secondary']};
            border: 1px solid {C['border_light']};
            border-radius: 8px;
        }}
    """)
    lay = QVBoxLayout(w)
    lay.setContentsMargins(14, 10, 14, 10)
    lay.setSpacing(2)
    val_lbl = QLabel(value)
    val_lbl.setFont(mk_font(24, QFont.Weight.Medium))
    val_lbl.setStyleSheet(f"color: {color or C['text_primary']}; background: transparent;")
    sub_lbl = mk_label(subtitle, 11, C["text_tertiary"])
    lay.addWidget(val_lbl)
    lay.addWidget(sub_lbl)
    return w, val_lbl


# ============================================================================
# Tab bar widget
# ============================================================================

class TabBar(QWidget):
    """Three-button tab strip that signals which panel to show."""

    LABELS = ["MMU / Paging", "Page Replacement", "Free Space"]

    def __init__(self, on_change, parent=None):
        super().__init__(parent)
        self._on_change = on_change
        self._buttons: list[QPushButton] = []
        self.setStyleSheet("background: transparent;")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        for i, label in enumerate(self.LABELS):
            btn = QPushButton(label)
            btn.setFont(mk_font(13))
            btn.setFixedHeight(34)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setCheckable(True)
            btn.clicked.connect(lambda checked, idx=i: self._select(idx))
            self._buttons.append(btn)
            lay.addWidget(btn)

        lay.addStretch()
        self._select(0)

    def _select(self, index: int):
        for i, btn in enumerate(self._buttons):
            active = i == index
            btn.setChecked(active)
            if active:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: {C['tab_active_bg']};
                        border: 1px solid {C['tab_active_border']};
                        border-radius: 8px;
                        color: {C['text_primary']};
                        font-weight: 500;
                        padding: 0 14px;
                    }}
                """)
            else:
                btn.setStyleSheet(f"""
                    QPushButton {{
                        background: transparent;
                        border: 1px solid transparent;
                        border-radius: 8px;
                        color: {C['text_secondary']};
                        padding: 0 14px;
                    }}
                    QPushButton:hover {{
                        background: {C['bg_secondary']};
                        border-color: {C['border_light']};
                    }}
                """)
        self._on_change(index)


# ============================================================================
# Panel 1 — MMU / Paging  (unchanged from mmu_simulator.py)
# ============================================================================

PAGE_TABLE = [
    {"valid": True,  "frame": 2},
    {"valid": True,  "frame": 5},
    {"valid": False, "frame": 0},
    {"valid": True,  "frame": 1},
    {"valid": True,  "frame": 7},
    {"valid": False, "frame": 0},
    {"valid": True,  "frame": 3},
    {"valid": False, "frame": 0},
]


class PageCell(QFrame):
    def __init__(self, vpn: int, entry: dict, parent=None):
        super().__init__(parent)
        self.vpn = vpn
        self.entry = entry
        self._highlighted = False
        self.setFixedSize(68, 68)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 6, 4, 6)
        lay.setSpacing(1)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_vpn   = QLabel(f"VP{vpn}")
        self.lbl_vpn.setFont(mk_font(10))
        self.lbl_vpn.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_frame = QLabel(f"F{entry['frame']}" if entry["valid"] else "—")
        self.lbl_frame.setFont(mk_font(14, QFont.Weight.Medium))
        self.lbl_frame.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.lbl_bit   = QLabel("V" if entry["valid"] else "✕")
        self.lbl_bit.setFont(mk_font(10))
        self.lbl_bit.setAlignment(Qt.AlignmentFlag.AlignCenter)

        lay.addWidget(self.lbl_vpn)
        lay.addWidget(self.lbl_frame)
        lay.addWidget(self.lbl_bit)
        self._apply_style()

    def _apply_style(self):
        if self._highlighted:
            bg, fg, border = C["highlight_bg"], C["highlight_fg"], C["highlight_border"]
        elif self.entry["valid"]:
            bg, fg, border = C["valid_bg"], C["valid_fg"], C["valid_border"]
        else:
            bg, fg, border = C["invalid_bg"], C["invalid_fg"], C["invalid_border"]

        self.setStyleSheet(f"""
            QFrame {{ background: {bg}; border: 1px solid {border}; border-radius: 8px; }}
        """)
        for w in (self.lbl_vpn, self.lbl_frame, self.lbl_bit):
            w.setStyleSheet(f"color: {fg}; background: transparent;")

    def set_highlighted(self, on: bool):
        self._highlighted = on
        self._apply_style()


class TranslationPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background: {C['bg_secondary']};
                border: 1px solid {C['border_light']};
                border-radius: 10px;
            }}
        """)
        self._outer = QVBoxLayout(self)
        self._outer.setContentsMargins(14, 12, 14, 12)
        self._outer.setSpacing(8)

        self._placeholder = mk_label(
            "Enter a virtual address and click Translate.",
            13, C["text_secondary"]
        )
        self._outer.addWidget(self._placeholder)

        self._gw = QWidget()
        self._gw.setStyleSheet("background: transparent;")
        self._grid = QGridLayout(self._gw)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(20)
        self._grid.setVerticalSpacing(5)
        self._gw.hide()
        self._outer.addWidget(self._gw)

    def _clear(self):
        while self._grid.count():
            item = self._grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    @staticmethod
    def _banner(text, bg, fg, border):
        lbl = QLabel(text)
        lbl.setFont(mk_font(12, QFont.Weight.Medium))
        lbl.setWordWrap(True)
        lbl.setStyleSheet(f"""
            color: {fg}; background: {bg};
            border: 1px solid {border};
            border-radius: 6px; padding: 6px 10px;
        """)
        return lbl

    def show_placeholder(self):
        self._clear()
        self._gw.hide()
        self._placeholder.show()

    def show_error(self, msg):
        self._placeholder.hide()
        self._clear()
        self._grid.addWidget(
            self._banner(msg, C["danger_bg"], C["danger_fg"], C["danger_border"]), 0, 0
        )
        self._gw.show()

    def show_fault(self, va, vpn):
        self._placeholder.hide()
        self._clear()
        for r, (k, v) in enumerate([
            ("Virtual address", str(va)),
            ("VPN", str(vpn)),
            ("Valid bit", "0 — page not in memory"),
        ]):
            self._grid.addWidget(mk_label(k, 12, C["text_secondary"]), r, 0)
            self._grid.addWidget(mk_label(v, 12, C["text_primary"]), r, 1)
        self._grid.addWidget(
            self._banner("Page fault — OS would load page from disk",
                         C["danger_bg"], C["danger_fg"], C["danger_border"]),
            3, 0, 1, 2
        )
        self._gw.show()

    def show_success(self, va, pg_sz, vpn, offset, frame, pa):
        self._placeholder.hide()
        self._clear()
        rows = [
            ("Virtual address", str(va)),
            ("Page size", f"{pg_sz} B"),
            ("VPN  =  VA ÷ page size", str(vpn)),
            ("Offset  =  VA mod page size", str(offset)),
            ("→  Physical frame", str(frame)),
            ("Physical address", str(pa)),
        ]
        for i, (k, v) in enumerate(rows):
            is_key = k.startswith("→") or k == "Physical address"
            fg = C["info_fg"] if is_key else C["text_primary"]
            wt = QFont.Weight.Medium if is_key else QFont.Weight.Normal
            self._grid.addWidget(mk_label(k, 12, C["text_secondary"]), i, 0)
            self._grid.addWidget(mk_label(v, 12, fg, wt), i, 1)
        self._grid.addWidget(
            self._banner(f"✓   PA = {pa}   (frame {frame}, offset {offset})",
                         C["info_bg"], C["info_fg"], C["info_border"]),
            len(rows), 0, 1, 2
        )
        self._gw.show()


class MMUPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        # subtitle
        root.addWidget(
            mk_label("Virtual → Physical address translation", 13, C["text_secondary"])
        )

        # top row
        top = QHBoxLayout()
        top.setSpacing(12)
        top.addWidget(self._build_controls(), 0)
        top.addWidget(self._build_result(), 1)
        root.addLayout(top)

        root.addWidget(self._build_page_table())
        root.addWidget(self._build_legend())
        root.addStretch()

    # ---- controls card ----
    def _build_controls(self):
        c = mk_card()
        c.setFixedWidth(228)
        lay = QVBoxLayout(c)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        lay.addWidget(mk_label("Virtual address (decimal)", 11, C["text_secondary"]))
        self.va_input = mk_input("e.g. 53", "53", mono=True, height=40)
        self.va_input.setFont(mk_font(15, QFont.Weight.Medium, mono=True))
        self.va_input.setValidator(QIntValidator(0, 99999))
        self.va_input.returnPressed.connect(self._translate)
        lay.addWidget(self.va_input)

        lay.addWidget(mk_label("Page size", 11, C["text_secondary"]))
        self.pg_sz = mk_combo(["16 B", "32 B", "64 B"], 1)
        lay.addWidget(self.pg_sz)

        lay.addWidget(mk_divider())

        btn = mk_btn("Translate  →", primary=True)
        btn.setFixedHeight(36)
        btn.clicked.connect(self._translate)
        lay.addWidget(btn)
        lay.addStretch()
        return c

    # ---- result card ----
    def _build_result(self):
        c = mk_card()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)
        lay.addWidget(mk_label("Translation result", 11, C["text_secondary"]))
        self.result = TranslationPanel()
        lay.addWidget(self.result)
        lay.addStretch()
        return c

    # ---- page table card ----
    def _build_page_table(self):
        c = mk_card()
        lay = QVBoxLayout(c)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(10)

        hdr = QHBoxLayout()
        hdr.addWidget(mk_label("Page table", 13, weight=QFont.Weight.Medium))
        hdr.addSpacing(6)
        hdr.addWidget(mk_label(
            "8 virtual pages  ·  highlighted on translate",
            11, C["text_tertiary"]
        ))
        hdr.addStretch()
        lay.addLayout(hdr)
        lay.addWidget(mk_divider())

        row = QHBoxLayout()
        row.setSpacing(8)
        row.setContentsMargins(0, 4, 0, 4)
        self.cells: list[PageCell] = []
        for vpn, entry in enumerate(PAGE_TABLE):
            cell = PageCell(vpn, entry)
            self.cells.append(cell)
            row.addWidget(cell)
        row.addStretch()
        lay.addLayout(row)
        return c

    # ---- legend ----
    def _build_legend(self):
        w = QWidget()
        w.setStyleSheet("background: transparent;")
        lay = QHBoxLayout(w)
        lay.setContentsMargins(2, 0, 0, 0)
        lay.setSpacing(12)
        lay.addWidget(mk_badge("Valid — in memory",  C["valid_bg"],     C["valid_fg"],     C["valid_border"]))
        lay.addWidget(mk_badge("Invalid — on disk",  C["invalid_bg"],   C["invalid_fg"],   C["invalid_border"]))
        lay.addWidget(mk_badge("Last lookup",        C["highlight_bg"], C["highlight_fg"], C["highlight_border"]))
        lay.addStretch()
        return w

    # ---- logic ----
    def _translate(self):
        text = self.va_input.text().strip()
        if not text or not text.isdigit():
            self.result.show_error("Invalid input — please enter a non-negative integer.")
            return
        va    = int(text)
        pg_sz = int(self.pg_sz.currentText().split()[0])
        vpn   = va // pg_sz
        offset = va % pg_sz
        for cell in self.cells:
            cell.set_highlighted(False)
        if vpn >= len(PAGE_TABLE):
            max_va = len(PAGE_TABLE) * pg_sz - 1
            self.result.show_error(
                f"Segmentation fault: VPN {vpn} is out of range.\n"
                f"With page size {pg_sz} B, valid addresses are 0 – {max_va}."
            )
            return
        self.cells[vpn].set_highlighted(True)
        entry = PAGE_TABLE[vpn]
        if not entry["valid"]:
            self.result.show_fault(va, vpn)
        else:
            frame = entry["frame"]
            pa = frame * pg_sz + offset
            self.result.show_success(va, pg_sz, vpn, offset, frame, pa)


# ============================================================================
# Panel 2 — Page Replacement (GUI only, no logic)
# ============================================================================

class FrameSlot(QFrame):
    """Single physical frame slot in the visualisation column."""

    STATES = {
        "empty":     (C["invalid_bg"],   C["invalid_fg"],   C["invalid_border"]),
        "filled":    (C["used_bg"],      C["used_fg"],      C["used_border"]),
        "evicted":   (C["evict_bg"],     C["evict_fg"],     C["evict_border"]),
        "highlight": (C["highlight_bg"], C["highlight_fg"], C["highlight_border"]),
    }

    def __init__(self, index: int, parent=None):
        super().__init__(parent)
        self.index = index
        self.setFixedHeight(42)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 10, 0)
        lay.setSpacing(8)

        self.lbl_index = mk_label(f"Frame {index}", 11, C["text_tertiary"])
        self.lbl_page  = QLabel("—")
        self.lbl_page.setFont(mk_font(14, QFont.Weight.Medium, mono=True))
        self.lbl_page.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_extra = mk_label("", 10, C["text_tertiary"], mono=True)   # aging counter etc.

        lay.addWidget(self.lbl_index)
        lay.addStretch()
        lay.addWidget(self.lbl_page)
        lay.addStretch()
        lay.addWidget(self.lbl_extra)

        self._set_state("empty")

    def _set_state(self, state: str):
        bg, fg, border = self.STATES[state]
        self.setStyleSheet(f"""
            QFrame {{
                background: {bg};
                border: 1px solid {border};
                border-radius: 8px;
            }}
        """)
        self.lbl_page.setStyleSheet(f"color: {fg}; background: transparent;")

    def reset(self):
        self.lbl_page.setText("—")
        self.lbl_extra.setText("")
        self._set_state("empty")

    def set_page(self, page_num: int, state="filled", extra=""):
        self.lbl_page.setText(f"P{page_num}")
        self.lbl_extra.setText(extra)
        self._set_state(state)


class RefStringDisplay(QFrame):
    """Horizontal reference string with per-entry state colouring."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background: {C['bg_secondary']};
                border: 1px solid {C['border_light']};
                border-radius: 8px;
            }}
        """)
        self.setFixedHeight(40)

        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(12, 0, 12, 0)
        self._lay.setSpacing(4)

        self._placeholder = mk_label(
            "No reference string yet — click 'New string'",
            12, C["text_tertiary"]
        )
        self._lay.addWidget(self._placeholder)
        self._lay.addStretch()

        self._cells: list[QLabel] = []

    def load(self, pages: list[int]):
        """Populate with page numbers. All shown as pending."""
        # clear
        for lbl in self._cells:
            lbl.deleteLater()
        self._cells.clear()
        self._placeholder.hide()

        for p in pages:
            lbl = QLabel(str(p))
            lbl.setFont(mk_font(13, mono=True))
            lbl.setFixedSize(26, 26)
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet(f"""
                background: {C['bg_primary']};
                border: 1px solid {C['border_light']};
                border-radius: 4px;
                color: {C['text_secondary']};
            """)
            self._lay.insertWidget(self._lay.count() - 1, lbl)
            self._cells.append(lbl)

    def mark(self, index: int, state: str):
        """State: 'current' | 'hit' | 'fault' | 'done'"""
        if index >= len(self._cells):
            return
        lbl = self._cells[index]
        if state == "current":
            lbl.setStyleSheet(f"""
                background: {C['highlight_bg']}; border: 1px solid {C['highlight_border']};
                border-radius: 4px; color: {C['highlight_fg']};
            """)
        elif state == "hit":
            lbl.setStyleSheet(f"""
                background: {C['success_bg']}; border: 1px solid {C['success_border']};
                border-radius: 4px; color: {C['success_fg']};
            """)
        elif state == "fault":
            lbl.setStyleSheet(f"""
                background: {C['evict_bg']}; border: 1px solid {C['evict_border']};
                border-radius: 4px; color: {C['evict_fg']};
            """)
        else:  # done
            lbl.setStyleSheet(f"""
                background: {C['bg_secondary']}; border: 1px solid {C['border_light']};
                border-radius: 4px; color: {C['text_tertiary']};
            """)

    def clear_all(self):
        for lbl in self._cells:
            lbl.deleteLater()
        self._cells.clear()
        self._placeholder.show()


class LogView(QFrame):
    """Scrollable step log."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background: {C['bg_secondary']};
                border: 1px solid {C['border_light']};
                border-radius: 8px;
            }}
        """)
        self.setFixedHeight(110)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        inner = QWidget()
        inner.setStyleSheet("background: transparent;")
        self._log_lay = QVBoxLayout(inner)
        self._log_lay.setContentsMargins(10, 8, 10, 8)
        self._log_lay.setSpacing(3)
        self._log_lay.addStretch()

        scroll.setWidget(inner)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll)

        self._scroll = scroll
        self._inner_lay = self._log_lay

        self._placeholder = mk_label("Step log will appear here.", 11, C["text_tertiary"])
        self._log_lay.insertWidget(0, self._placeholder)

    def append(self, text: str, color: str = None):
        self._placeholder.hide()
        lbl = QLabel(text)
        lbl.setFont(mk_font(11, mono=False))
        lbl.setWordWrap(True)
        lbl.setStyleSheet(f"color: {color or C['text_secondary']}; background: transparent;")
        # insert before the trailing stretch
        self._log_lay.insertWidget(self._log_lay.count() - 1, lbl)
        # scroll to bottom
        sb = self._scroll.verticalScrollBar()
        sb.setValue(sb.maximum())

    def clear(self):
        for i in reversed(range(self._log_lay.count())):
            item = self._log_lay.itemAt(i)
            widget = item.widget()

            if widget and widget is not self._placeholder:
                self._log_lay.removeWidget(widget)
                widget.deleteLater()

        self._placeholder.show()

class PageReplacementSimulator:
    def __init__(self, frame_count: int, algorithm: str):
        self.frame_count = frame_count
        self.algorithm = algorithm
        self.frames = []
        self.queue = []          # for FIFO
        self.last_used = {}      # for LRU
        self.aging_counters = {} # for Aging
        self.ref_bits = {}      # for WSClock
        self.clock_hand = 0     # for WSClock
        self.time = 0
        self.hits = 0
        self.faults = 0

    def step(self, page: int):
        self.time += 1

        if self.algorithm == "Aging":
            for p in self.frames:
                self.aging_counters[p] = self.aging_counters.get(p, 0) >> 1

        # HIT
        if page in self.frames:
            self.hits += 1

            if self.algorithm == "LRU":
                self.last_used[page] = self.time

            if self.algorithm == "WSClock":
                self.ref_bits[page] = 1   

            return {
                "type": "hit",
                "frames": self.frames.copy(),
                "victim": None
            }

        # FAULT
        self.faults += 1

        # Space available
        if len(self.frames) < self.frame_count:
            self.frames.append(page)
            if self.algorithm == "FIFO":
                self.queue.append(page)
            if self.algorithm == "LRU":
                self.last_used[page] = self.time
            if self.algorithm == "Aging":
                self.aging_counters[page] = self.aging_counters.get(page, 0) | 0b10000000
            if self.algorithm == "WSClock":
                self.ref_bits[page] = 1
            

            return {
                "type": "fault",
                "frames": self.frames.copy(),
                "victim": None
            }

        # Replacement needed
        if self.algorithm == "FIFO":
            victim = self.queue.pop(0)
        elif self.algorithm == "LRU":
            victim = min(self.last_used, key=self.last_used.get)
            del self.last_used[victim]
        elif self.algorithm == "Aging":
            victim = min(self.frames, key=lambda p: self.aging_counters.get(p, 0))
            del self.aging_counters[victim]

        elif self.algorithm == "WSClock":
            while True:
                current = self.frames[self.clock_hand]

                if self.ref_bits.get(current, 0) == 0:
                    victim = current
                    break
                else:
                    self.ref_bits[current] = 0
                    self.clock_hand = (self.clock_hand + 1) % self.frame_count

        else:
            victim = self.frames[0]

        self.frames[self.frames.index(victim)] = page

        if self.algorithm == "WSClock":
            self.ref_bits[page] = 1
            del self.ref_bits[victim]
            self.clock_hand = (self.clock_hand + 1) % self.frame_count

        if self.algorithm == "FIFO":
            self.queue.append(page)

        if self.algorithm == "LRU":
            self.last_used[page] = self.time

        return {
            "type": "fault",
            "frames": self.frames.copy(),
            "victim": victim
        }


class PageReplacementPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.sim = None
        self.ref_string = []
        self.current_step = 0

        self.setStyleSheet("background: transparent;")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        root.addWidget(
            mk_label("Simulate page replacement algorithms step by step", 13, C["text_secondary"])
        )

        # ── Controls row ─────────────────────────────────────────────────
        ctrl_card = mk_card()
        ctrl_lay = QHBoxLayout(ctrl_card)
        ctrl_lay.setContentsMargins(14, 12, 14, 12)
        ctrl_lay.setSpacing(16)

        # Algorithm
        algo_col = QVBoxLayout()
        algo_col.setSpacing(4)
        algo_col.addWidget(mk_label("Algorithm", 11, C["text_secondary"]))
        self.algo_combo = mk_combo(["LRU", "Aging", "FIFO", "WSClock"], 0)
        self.algo_combo.setFixedWidth(130)
        algo_col.addWidget(self.algo_combo)
        ctrl_lay.addLayout(algo_col)

        # Frame count
        frame_col = QVBoxLayout()
        frame_col.setSpacing(4)
        frame_col.addWidget(mk_label("Frames", 11, C["text_secondary"]))
        self.frames_combo = mk_combo(["2", "3", "4", "5"], 1)
        self.frames_combo.setFixedWidth(80)
        frame_col.addWidget(self.frames_combo)
        ctrl_lay.addLayout(frame_col)

        ctrl_lay.addWidget(mk_divider_v())

        # Action buttons
        btn_col = QVBoxLayout()
        btn_col.setSpacing(6)
        btn_col.addWidget(mk_label("Actions", 11, C["text_secondary"]))
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.btn_new    = mk_btn("New string")
        self.btn_run    = mk_btn("Run ▶", primary=True)
        self.btn_step   = mk_btn("Step →")
        self.btn_reset  = mk_btn("Reset")
        self.btn_new.clicked.connect(self.generate_reference_string)
        self.btn_step.clicked.connect(self.step_simulation)
        self.btn_run.clicked.connect(self.run_simulation)
        self.btn_reset.clicked.connect(self.reset_all)
        for b in (self.btn_new, self.btn_run, self.btn_step, self.btn_reset):
            btn_row.addWidget(b)
        btn_col.addLayout(btn_row)
        ctrl_lay.addLayout(btn_col)

        ctrl_lay.addStretch()
        root.addWidget(ctrl_card)

        # ── Reference string display ──────────────────────────────────────
        ref_card = mk_card()
        ref_lay = QVBoxLayout(ref_card)
        ref_lay.setContentsMargins(14, 10, 14, 10)
        ref_lay.setSpacing(6)
        ref_lay.addWidget(mk_label("Reference string", 11, C["text_secondary"]))
        self.ref_display = RefStringDisplay()
        ref_lay.addWidget(self.ref_display)
        root.addWidget(ref_card)

        # ── Main area: frames + metrics ───────────────────────────────────
        mid = QHBoxLayout()
        mid.setSpacing(12)

        # Physical frames card
        frames_card = mk_card()
        frames_card.setFixedWidth(240)
        fl = QVBoxLayout(frames_card)
        fl.setContentsMargins(14, 12, 14, 12)
        fl.setSpacing(8)
        fl.addWidget(mk_label("Physical frames", 11, C["text_secondary"]))
        fl.addWidget(mk_divider())

        self.frame_slots: list[FrameSlot] = []
        self.frame_container = QVBoxLayout()
        self.frame_container.setSpacing(6)
        for i in range(5):   # create max slots; show/hide based on combo
            slot = FrameSlot(i)
            self.frame_slots.append(slot)
            self.frame_container.addWidget(slot)
            if i >= 3:
                slot.hide()
        fl.addLayout(self.frame_container)
        fl.addStretch()
        mid.addWidget(frames_card)

        # Right column: metrics + log
        right_col = QVBoxLayout()
        right_col.setSpacing(12)

        # Metrics
        metrics_card = mk_card()
        ml = QVBoxLayout(metrics_card)
        ml.setContentsMargins(14, 12, 14, 12)
        ml.setSpacing(10)
        ml.addWidget(mk_label("Metrics", 11, C["text_secondary"]))
        ml.addWidget(mk_divider())

        metrics_row = QHBoxLayout()
        metrics_row.setSpacing(10)
        (self.hits_card,   self.hits_lbl)   = mk_metric_card("0",  "hits",      C["success_fg"])
        (self.faults_card, self.faults_lbl) = mk_metric_card("0",  "faults",    C["evict_fg"])
        (self.rate_card,   self.rate_lbl)   = mk_metric_card("—",  "hit rate",  C["info_fg"])
        (self.steps_card,  self.steps_lbl)  = mk_metric_card("0",  "steps",     C["text_secondary"])
        for card_ in (self.hits_card, self.faults_card, self.rate_card, self.steps_card):
            metrics_row.addWidget(card_)
        ml.addLayout(metrics_row)
        right_col.addWidget(metrics_card)

        # Step log
        log_card = mk_card()
        ll = QVBoxLayout(log_card)
        ll.setContentsMargins(14, 10, 14, 10)
        ll.setSpacing(6)
        ll.addWidget(mk_label("Step log", 11, C["text_secondary"]))
        self.log_view = LogView()
        ll.addWidget(self.log_view)
        right_col.addWidget(log_card)

        mid.addLayout(right_col)
        root.addLayout(mid)

        # ── Legend ───────────────────────────────────────────────────────
        leg = QWidget()
        leg.setStyleSheet("background: transparent;")
        llay = QHBoxLayout(leg)
        llay.setContentsMargins(2, 0, 0, 0)
        llay.setSpacing(10)
        llay.addWidget(mk_badge("In frame",     C["used_bg"],      C["used_fg"],      C["used_border"]))
        llay.addWidget(mk_badge("Evicted",       C["evict_bg"],     C["evict_fg"],     C["evict_border"]))
        llay.addWidget(mk_badge("Current ref",   C["highlight_bg"], C["highlight_fg"], C["highlight_border"]))
        llay.addWidget(mk_badge("Hit",           C["success_bg"],   C["success_fg"],   C["success_border"]))
        llay.addWidget(mk_badge("Fault",         C["evict_bg"],     C["evict_fg"],     C["evict_border"]))
        llay.addStretch()
        root.addWidget(leg)

        # wire frame count combo → show/hide slots
        self.frames_combo.currentIndexChanged.connect(self._on_frame_count_changed)
        self._on_frame_count_changed(self.frames_combo.currentIndex())

    def _on_frame_count_changed(self, idx):
        n = int(self.frames_combo.currentText())
        for i, slot in enumerate(self.frame_slots):
            slot.setVisible(i < n)

    def generate_reference_string(self):
        self.ref_string = [random.randint(0, 9) for _ in range(12)]
        self.ref_display.load(self.ref_string)
        self.current_step = 0
        self.log_view.clear()

        # reset metrics
        self.hits_lbl.setText("0")
        self.faults_lbl.setText("0")
        self.rate_lbl.setText("—")
        self.steps_lbl.setText("0")

        # reset frames
        for slot in self.frame_slots:
            slot.reset()

        # create simulator
        frames = int(self.frames_combo.currentText())
        algo = self.algo_combo.currentText()
        self.sim = PageReplacementSimulator(frames, algo)


    def step_simulation(self):
        if not self.sim or self.current_step >= len(self.ref_string):
            return

        page = self.ref_string[self.current_step]
        result = self.sim.step(page)

        # highlight current reference
        self.ref_display.mark(self.current_step, "current")

        # update frames
        for i, slot in enumerate(self.frame_slots):
            if i < len(result["frames"]):
                slot.set_page(result["frames"][i])
            else:
                slot.reset()

        # logging + coloring
        if result["type"] == "hit":
            self.log_view.append(f"Page {page} → HIT", C["success_fg"])
            self.ref_display.mark(self.current_step, "hit")
        else:
            if result["victim"] is not None:
                self.log_view.append(
                    f"Page {page} → FAULT (evicted {result['victim']})",
                    C["evict_fg"]
                )
            else:
                self.log_view.append(f"Page {page} → FAULT", C["evict_fg"])
            self.ref_display.mark(self.current_step, "fault")

        # update metrics
        self.hits_lbl.setText(str(self.sim.hits))
        self.faults_lbl.setText(str(self.sim.faults))

        total = self.sim.hits + self.sim.faults
        rate = (self.sim.hits / total) * 100 if total > 0 else 0
        self.rate_lbl.setText(f"{rate:.0f}%")

        self.steps_lbl.setText(str(self.current_step + 1))
        self.current_step += 1


    def run_simulation(self):
        # prevent multiple timers
        if hasattr(self, "timer") and self.timer.isActive():
            return

        self.timer = QTimer()
        self.timer.timeout.connect(self.step_simulation)
        self.timer.start(800)


    def reset_all(self):
        # stop timer if running
        if hasattr(self, "timer"):
            self.timer.stop()

        self.ref_display.clear_all()
        self.log_view.clear()

        for slot in self.frame_slots:
            slot.reset()

        self.hits_lbl.setText("0")
        self.faults_lbl.setText("0")
        self.rate_lbl.setText("—")
        self.steps_lbl.setText("0")

        self.sim = None
        self.current_step = 0

# ============================================================================
# Panel 3 — Free Space Management (GUI only, no logic)
# ============================================================================




class MemorySegment(QFrame):
    """Single block in the memory bar visualisation."""

    def __init__(self, size_pct: float, label: str, state: str = "free", parent=None):
        super().__init__(parent)
        self.state = state
        self._size_pct = size_pct

        if state == "free":
            bg, fg, border = C["valid_bg"], C["valid_fg"], C["valid_border"]
        else:
            bg, fg, border = C["used_bg"], C["used_fg"], C["used_border"]

        self.setStyleSheet(f"""
            QFrame {{
                background: {bg};
                border: 1px solid {border};
                border-radius: 0px;
            }}
        """)
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(4, 2, 4, 2)
        lay.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl = QLabel(label)
        self._lbl.setFont(mk_font(10))
        self._lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._lbl.setStyleSheet(f"color: {fg}; background: transparent;")
        lay.addWidget(self._lbl)

    def update_label(self, text: str):
        self._lbl.setText(text)


class MemoryBar(QWidget):
    """
    Proportional horizontal memory visualisation.
    Segments are laid out in a plain QHBoxLayout; the caller is responsible
    for rebuilding the bar when the allocation state changes.
    """

    def __init__(self, total_kb=256, parent=None):
        super().__init__(parent)
        self.total_kb = total_kb
        self.setFixedHeight(38)
        self.setStyleSheet(f"""
            QWidget {{
                background: {C['bg_secondary']};
                border: 1px solid {C['border_light']};
                border-radius: 8px;
            }}
        """)
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(1, 1, 1, 1)
        self._lay.setSpacing(1)

        self._segments: list[MemorySegment] = []
        # Initial state: one full free block
        self._load([{"size": total_kb, "state": "free", "id": None}])

    def _load(self, blocks: list[dict]):
        for seg in self._segments:
            seg.deleteLater()
        self._segments.clear()

        for b in blocks:
            pct = b["size"] / self.total_kb
            label = f"{b['size']}K" if b["size"] >= 16 else ""
            seg = MemorySegment(pct, label, b["state"])
            seg.setSizePolicy(
                QSizePolicy.Policy.Ignored,   # let stretch do the work
                QSizePolicy.Policy.Fixed
            )
            self._lay.addWidget(seg, stretch=b["size"])
            self._segments.append(seg)

    def reload(self, blocks: list[dict]):
        self._load(blocks)


class BlockListRow(QWidget):
    """One row in the detailed block list table."""

    def __init__(self, block_id: int, start: int, size: int, state: str, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 4, 10, 4)
        lay.setSpacing(0)

        badge_state = "free" if state == "free" else "used"
        badge_bg    = C["valid_bg"]    if badge_state == "free" else C["used_bg"]
        badge_fg    = C["valid_fg"]    if badge_state == "free" else C["used_fg"]
        badge_brd   = C["valid_border"] if badge_state == "free" else C["used_border"]

        cols = [
            (f"#{block_id}",         80,  C["text_tertiary"]),
            (f"{start} KB",          100, C["text_secondary"]),
            (f"{size} KB",           100, C["text_secondary"]),
        ]
        for text, width, color in cols:
            lbl = mk_label(text, 12, color, mono=True)
            lbl.setFixedWidth(width)
            lay.addWidget(lbl)

        badge = mk_badge(state.capitalize(), badge_bg, badge_fg, badge_brd)
        lay.addWidget(badge)
        lay.addStretch()


class BlockTable(QFrame):
    """Scrollable table of memory blocks."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"""
            QFrame {{
                background: {C['bg_primary']};
                border: 1px solid {C['border_light']};
                border-radius: 8px;
            }}
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Header row
        hdr = QWidget()
        hdr.setFixedHeight(30)
        hdr.setStyleSheet(f"""
            background: {C['bg_secondary']};
            border-bottom: 1px solid {C['border_light']};
            border-top-left-radius: 8px;
            border-top-right-radius: 8px;
        """)
        hdr_lay = QHBoxLayout(hdr)
        hdr_lay.setContentsMargins(10, 0, 10, 0)
        hdr_lay.setSpacing(0)
        for text, width in [("Block", 80), ("Start", 100), ("Size", 100), ("State", 80)]:
            l = mk_label(text, 11, C["text_tertiary"])
            l.setFixedWidth(width)
            hdr_lay.addWidget(l)
        hdr_lay.addStretch()
        outer.addWidget(hdr)

        # Scrollable body
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        scroll.setFixedHeight(140)

        self._body = QWidget()
        self._body.setStyleSheet("background: transparent;")
        self._body_lay = QVBoxLayout(self._body)
        self._body_lay.setContentsMargins(0, 0, 0, 0)
        self._body_lay.setSpacing(0)
        self._body_lay.addStretch()

        scroll.setWidget(self._body)
        outer.addWidget(scroll)
        self._scroll = scroll
        self._rows: list[QWidget] = []

        # placeholder
        self._placeholder = mk_label("No blocks yet.", 11, C["text_tertiary"])
        self._placeholder.setContentsMargins(10, 8, 0, 0)
        self._body_lay.insertWidget(0, self._placeholder)

    def reload(self, blocks: list[dict]):
        for r in self._rows:
            r.deleteLater()
        self._rows.clear()
        self._placeholder.setVisible(len(blocks) == 0)

        for i, b in enumerate(blocks):
            row = BlockListRow(b["id"], b["start"], b["size"], b["state"])
            if i % 2 == 1:
                row.setStyleSheet(f"background: {C['bg_secondary']};")
            self._body_lay.insertWidget(self._body_lay.count() - 1, row)
            self._rows.append(row)

        self._scroll.verticalScrollBar().setValue(
            self._scroll.verticalScrollBar().maximum()
        )


class FreeSpacePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)

        root.addWidget(
            mk_label("Visualise memory allocation strategies on a 256 KB address space", 13, C["text_secondary"])
        )

        # ── Controls ─────────────────────────────────────────────────────
        ctrl_card = mk_card()
        ctrl_lay = QHBoxLayout(ctrl_card)
        ctrl_lay.setContentsMargins(14, 12, 14, 12)
        ctrl_lay.setSpacing(16)

        # Strategy
        strat_col = QVBoxLayout()
        strat_col.setSpacing(4)
        strat_col.addWidget(mk_label("Strategy", 11, C["text_secondary"]))
        self.strat_combo = mk_combo(["First Fit", "Best Fit", "Worst Fit", "Quick Fit"], 0)
        self.strat_combo.setFixedWidth(140)
        strat_col.addWidget(self.strat_combo)
        ctrl_lay.addLayout(strat_col)

        # Request size
        size_col = QVBoxLayout()
        size_col.setSpacing(4)
        size_col.addWidget(mk_label("Request size (KB)", 11, C["text_secondary"]))
        self.size_input = mk_input("e.g. 20", "20", mono=True, height=34)
        self.size_input.setValidator(QIntValidator(1, 256))
        self.size_input.setFixedWidth(100)
        size_col.addWidget(self.size_input)
        ctrl_lay.addLayout(size_col)

        ctrl_lay.addWidget(mk_divider_v())



        # Buttons
        btn_col = QVBoxLayout()
        btn_col.setSpacing(6)
        btn_col.addWidget(mk_label("Actions", 11, C["text_secondary"]))
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.btn_alloc  = mk_btn("Allocate", primary=True)
        self.btn_free   = mk_btn("Free random")
        self.btn_compact = mk_btn("Compact")
        self.btn_reset  = mk_btn("Reset", danger=True)
        for b in (self.btn_alloc, self.btn_free, self.btn_compact, self.btn_reset):
            btn_row.addWidget(b)
        btn_col.addLayout(btn_row)
        ctrl_lay.addLayout(btn_col)

        ctrl_lay.addStretch()
        root.addWidget(ctrl_card)

        # ── Memory bar card ───────────────────────────────────────────────
        bar_card = mk_card()
        bl = QVBoxLayout(bar_card)
        bl.setContentsMargins(14, 12, 14, 12)
        bl.setSpacing(8)

        bar_hdr = QHBoxLayout()
        bar_hdr.addWidget(mk_label("256 KB address space", 13, weight=QFont.Weight.Medium))
        bar_hdr.addStretch()
        self.frag_badge = mk_badge("No fragmentation", C["valid_bg"], C["valid_fg"], C["valid_border"])
        bar_hdr.addWidget(self.frag_badge)
        bl.addLayout(bar_hdr)

        bl.addWidget(mk_divider())
        self.mem_bar = MemoryBar(total_kb=256)
        bl.addWidget(self.mem_bar)

        # axis ticks
        ticks = QHBoxLayout()
        ticks.setContentsMargins(0, 0, 0, 0)
        for kb in [0, 64, 128, 192, 256]:
            lbl = mk_label(f"{kb}K", 10, C["text_tertiary"])
            ticks.addWidget(lbl)
            if kb < 256:
                ticks.addStretch()
        bl.addLayout(ticks)

        root.addWidget(bar_card)

        # ── Metrics + block table ─────────────────────────────────────────
        mid = QHBoxLayout()
        mid.setSpacing(12)

        # Metrics
        stats_card = mk_card()
        stats_card.setFixedWidth(260)
        sl = QVBoxLayout(stats_card)
        sl.setContentsMargins(14, 12, 14, 12)
        sl.setSpacing(10)
        sl.addWidget(mk_label("Statistics", 11, C["text_secondary"]))
        sl.addWidget(mk_divider())

        (self.used_card,   self.used_lbl)   = mk_metric_card("0 KB",  "used",         C["info_fg"])
        (self.free_card,   self.free_lbl)   = mk_metric_card("256 KB","free",          C["valid_fg"])
        (self.blocks_card, self.blocks_lbl) = mk_metric_card("1",     "free blocks",  C["text_secondary"])
        (self.allocs_card, self.allocs_lbl) = mk_metric_card("0",     "allocations",  C["highlight_fg"])

        for card_ in (self.used_card, self.free_card, self.blocks_card, self.allocs_card):
            sl.addWidget(card_)
        sl.addStretch()
        mid.addWidget(stats_card)

        # Block list
        table_card = mk_card()
        tl = QVBoxLayout(table_card)
        tl.setContentsMargins(14, 12, 14, 12)
        tl.setSpacing(8)
        tl.addWidget(mk_label("Block list", 11, C["text_secondary"]))
        self.block_table = BlockTable()
        tl.addWidget(self.block_table)

        # Activity log
        tl.addWidget(mk_label("Activity log", 11, C["text_secondary"]))
        self.log_view = LogView()
        tl.addWidget(self.log_view)

        mid.addWidget(table_card)
        root.addLayout(mid)

        # ── Legend ────────────────────────────────────────────────────────
        leg = QWidget()
        leg.setStyleSheet("background: transparent;")
        llay = QHBoxLayout(leg)
        llay.setContentsMargins(2, 0, 0, 0)
        llay.setSpacing(10)
        llay.addWidget(mk_badge("Free",      C["valid_bg"], C["valid_fg"], C["valid_border"]))
        llay.addWidget(mk_badge("Allocated", C["used_bg"],  C["used_fg"],  C["used_border"]))
        llay.addStretch()
        root.addWidget(leg)

        # seed the block table with the initial single free block
        self.block_table.reload([
            {"id": 0, "start": 0, "size": 256, "state": "free"}
        ])

        # Internal memory representation
        self.blocks = [
            {"id": 0, "start": 0, "size": 256, "state": "free"}
        ]
        self.next_id = 1

        self.btn_alloc.clicked.connect(self.allocate)
        self.btn_free.clicked.connect(self.free_random)
        self.btn_compact.clicked.connect(self.compact_memory)
        self.btn_reset.clicked.connect(self.reset_memory)
    
    
    def allocate(self):
        strategy = self.strat_combo.currentText()
        size = int(self.size_input.text())

        candidate_index = -1

        # -------------------------------
        # FIRST FIT
        # -------------------------------
        if strategy == "First Fit":
            for i, block in enumerate(self.blocks):
                if block["state"] == "free" and block["size"] >= size:
                    candidate_index = i
                    break

        # -------------------------------
        # BEST FIT
        # -------------------------------
        elif strategy == "Best Fit":
            best_size = float("inf")
            for i, block in enumerate(self.blocks):
                if block["state"] == "free" and block["size"] >= size:
                    if block["size"] < best_size:
                        best_size = block["size"]
                        candidate_index = i

        # -------------------------------
        # WORST FIT
        # -------------------------------
        elif strategy == "Worst Fit":
            worst_size = -1
            for i, block in enumerate(self.blocks):
                if block["state"] == "free" and block["size"] >= size:
                    if block["size"] > worst_size:
                        worst_size = block["size"]
                        candidate_index = i

        # -------------------------------
        # QUICK FIT (simplified)
        # -------------------------------
        elif strategy == "Quick Fit":
            # Try exact match first
            for i, block in enumerate(self.blocks):
                if block["state"] == "free" and block["size"] == size:
                    candidate_index = i
                    break

            # fallback → first fit
            if candidate_index == -1:
                for i, block in enumerate(self.blocks):
                    if block["state"] == "free" and block["size"] >= size:
                        candidate_index = i
                        break

        # -------------------------------
        # NO BLOCK FOUND
        # -------------------------------
        if candidate_index == -1:
            self.update_ui("Allocation failed ❌", error=True)
            return

        # -------------------------------
        # SPLIT BLOCK
        # -------------------------------
        block = self.blocks[candidate_index]

        new_block = {
            "id": self.next_id,
            "start": block["start"],
            "size": size,
            "state": "used"
        }
        self.next_id += 1

        remaining = block["size"] - size

        self.blocks[candidate_index] = new_block

        if remaining > 0:
            self.blocks.insert(candidate_index + 1, {
                "id": self.next_id,
                "start": block["start"] + size,
                "size": remaining,
                "state": "free"
            })
            self.next_id += 1

        self.update_ui(f"{strategy}: Allocated {size} KB")
    
    def free_random(self):
        used_blocks = [b for b in self.blocks if b["state"] == "used"]

        if not used_blocks:
            self.update_ui("No blocks to free")
            return

        block = random.choice(used_blocks)
        block["state"] = "free"

        self.merge_free_blocks()
        self.update_ui(f"Freed block #{block['id']}")

    def merge_free_blocks(self):
        i = 0
        while i < len(self.blocks) - 1:
            if self.blocks[i]["state"] == "free" and self.blocks[i+1]["state"] == "free":
                self.blocks[i]["size"] += self.blocks[i+1]["size"]
                del self.blocks[i+1]
            else:
                i += 1

    def compact_memory(self):
        new_blocks = []
        current_start = 0

        # Move used blocks
        for block in self.blocks:
            if block["state"] == "used":
                new_blocks.append({
                    "id": block["id"],
                    "start": current_start,
                    "size": block["size"],
                    "state": "used"
                })
                current_start += block["size"]

        # Add one big free block
        free_size = 256 - current_start
        if free_size > 0:
            new_blocks.append({
                "id": self.next_id,
                "start": current_start,
                "size": free_size,
                "state": "free"
            })
            self.next_id += 1

        self.blocks = new_blocks
        self.update_ui("Memory compacted")

    def reset_memory(self):
        self.blocks = [
            {"id": 0, "start": 0, "size": 256, "state": "free"}
        ]
        self.next_id = 1
        self.update_ui("Reset memory")

    def update_ui(self, message, error=False):
        self.mem_bar.reload(self.blocks)
        self.block_table.reload(self.blocks)

        used = sum(b["size"] for b in self.blocks if b["state"] == "used")
        free = sum(b["size"] for b in self.blocks if b["state"] == "free")
        free_blocks = sum(1 for b in self.blocks if b["state"] == "free")

        self.used_lbl.setText(f"{used} KB")
        self.free_lbl.setText(f"{free} KB")
        self.blocks_lbl.setText(str(free_blocks))

        allocations = sum(1 for b in self.blocks if b["state"] == "used")
        self.allocs_lbl.setText(str(allocations))

        if error:
            self.log_view.append(message, C["evict_fg"])
        else:
            self.log_view.append(message, C["text_secondary"])


# ============================================================================
# Main window
# ============================================================================

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Memory Management Simulator")
        self.setMinimumSize(900, 660)
        self.resize(1020, 740)
        self.setStyleSheet(
            f"QMainWindow, QWidget#central {{ background: {C['bg_tertiary']}; }}"
        )

        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)

        # ── App title ──────────────────────────────────────────────────────
        title_row = QHBoxLayout()
        title_row.addWidget(
            mk_label("Memory Management Simulator", 18, weight=QFont.Weight.Medium)
        )
        title_row.addStretch()
        root.addLayout(title_row)

        # ── Tab bar ────────────────────────────────────────────────────────
        self._stack = QStackedWidget()
        self._stack.setStyleSheet("background: transparent;")

        self._tab_bar = TabBar(self._stack.setCurrentIndex)
        root.addWidget(self._tab_bar)

        root.addWidget(mk_divider())

        # ── Panels ────────────────────────────────────────────────────────
        self._mmu_panel  = MMUPanel()
        self._rep_panel  = PageReplacementPanel()
        self._free_panel = FreeSpacePanel()

        self._stack.addWidget(self._mmu_panel)
        self._stack.addWidget(self._rep_panel)
        self._stack.addWidget(self._free_panel)

        root.addWidget(self._stack)


# ============================================================================
# Entry point
# ============================================================================

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Memory Management Simulator")
    app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()