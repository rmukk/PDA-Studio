"""PDA Studio • desktop viewer for Empower raw ASCII files."""

import sys, os, json, copy, tempfile, traceback
from pathlib import Path
from PyQt6.QtCore import QCoreApplication, QDir, QLibraryInfo


def mac_platform_plugins():
    """Expose hidden PyQt platform libraries without modifying installed files."""
    if sys.platform != "darwin":
        return None
    plugins = Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))
    platforms = plugins / "platforms"
    visible = set(QDir(str(platforms)).entryList(QDir.Filter.Files))
    missing = [
        platforms / name
        for name in ("libqcocoa.dylib", "libqoffscreen.dylib", "libqminimal.dylib")
        if name not in visible and (platforms / name).is_file()
    ]
    if not missing:
        return None
    folder = tempfile.TemporaryDirectory(prefix="pda-qt-")
    target = Path(folder.name) / "platforms"
    target.mkdir()
    for library in missing:
        (target / library.name).symlink_to(library)
    QCoreApplication.addLibraryPath(folder.name)
    return folder


from PyQt6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QColor, QShortcut, QKeySequence
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
import numpy as np
from analysis_core import read_run, integrate, suggest, fit_curve

# Qt scans platform plugins when the application starts. Keep the links alive.
_qt_plugins = mac_platform_plugins()

TEAL = "#00786c"
INK = "#173049"
COLORS = ["#ca6c20", "#7563bb", "#3088c6", "#b34872", "#6b8741"]
STYLE = """
QWidget{font-size:13px;color:#19344a;font-family:Arial}
QMainWindow,QWidget#root{background:#eef3f6}
QDialog,QMessageBox,QInputDialog{background-color:#ffffff;color:#142d43}
QDialog QLabel,QMessageBox QLabel,QInputDialog QLabel{background-color:transparent;color:#142d43;font-size:14px}
QDialog QPushButton{background-color:#ffffff;color:#142d43;border:1px solid #8298a8;min-width:64px;padding:7px 12px}
QDialog QPushButton:hover{background-color:#e5f3f1}
QDialog QPushButton:default{background-color:#00695f;color:white;border-color:#00695f}
QDialog QPushButton:default:hover{background-color:#00574e}
QComboBox QAbstractItemView,QMenu{background-color:white;color:#142d43;selection-background-color:#d8f1ed;selection-color:#105b56}
QMenu::item:selected{background-color:#d8f1ed;color:#105b56}
QFrame#panel{background:white;border-radius:10px}
QLabel#title{font-size:21px;font-weight:bold;color:#10364b}
QLabel#section{font-size:14px;font-weight:bold}
QLabel#note{color:#526b7c;font-size:12px}
QPushButton,QComboBox,QDoubleSpinBox,QLineEdit{background:white;border:1px solid #cbd9e2;border-radius:5px;padding:6px}
QPushButton:hover{background:#e5f3f1}
QPushButton#primary,QPushButton:checked{background:#00786c;color:white;border-color:#00786c}
QPushButton:disabled{color:#9aadb9;background:#edf1f3}
QTableWidget{background:white;border:none;gridline-color:#ecf1f4;selection-background-color:#d8f1ed;selection-color:#105b56;alternate-background-color:#f7fafb}
QHeaderView::section{background:#edf3f6;padding:5px;border:none;color:#425e72;font-weight:bold}
QStatusBar{background:#e2ecef}
QToolTip{background:#142d43;color:white;padding:5px}
"""


def label(s, kind=""):
    q = QLabel(s)
    q.setObjectName(kind)
    return q


def button(s, fn, primary=False):
    q = QPushButton(s)
    q.clicked.connect(lambda: fn())
    if primary:
        q.setObjectName("primary")
    return q


def row(*widgets):
    h = QHBoxLayout()
    h.setSpacing(7)
    for w in widgets:
        if w is None:
            h.addStretch()
        else:
            h.addWidget(w)
    return h


def panel():
    p = QFrame()
    p.setObjectName("panel")
    b = QVBoxLayout(p)
    b.setContentsMargins(12, 11, 12, 11)
    return p, b


def number(val, low, high, step, decimals):
    n = QDoubleSpinBox()
    n.setDecimals(decimals)
    n.setRange(low, high)
    n.setSingleStep(step)
    n.setValue(val)
    n.setKeyboardTracking(False)
    n.setMinimumWidth(76)
    return n


def table(cols):
    q = QTableWidget(0, len(cols))
    q.setHorizontalHeaderLabels(cols)
    q.verticalHeader().hide()
    q.verticalHeader().setDefaultSectionSize(30)
    q.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    q.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    q.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    q.setShowGrid(False)
    q.setAlternatingRowColors(True)
    q.horizontalHeader().setStretchLastSection(True)
    return q


def cell(q, i, j, v, color=None):
    item = QTableWidgetItem(str(v))
    q.setItem(i, j, item)
    if color:
        item.setForeground(QColor(color))
    return item


def canvas():
    f = Figure(figsize=(5, 2), dpi=100)
    c = FigureCanvasQTAgg(f)
    c.setMinimumSize(160, 115)
    c.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    return c


def axes(c, x, y):
    f = c.figure
    f.clear()
    w, h = f.get_size_inches() * 100
    ax = f.add_axes(
        [
            min(0.28, 66 / w),
            min(0.4, 44 / h),
            max(0.5, 1 - 91 / w),
            max(0.46, 1 - 60 / h),
        ]
    )
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color("#c5d3de")
    ax.tick_params(labelsize=8, length=2, colors="#426079")
    ax.grid(axis="y", color="#e8eff2", lw=0.7)
    ax.set_xlabel(x, fontsize=9, color=INK)
    ax.set_ylabel(y, fontsize=9, color=INK)
    ax.yaxis.set_major_locator(MaxNLocator(5))
    return ax


class Loader(QThread):
    result = pyqtSignal(object, str, str)

    def __init__(self, paths):
        super().__init__()
        self.paths = paths

    def run(self):
        for p in self.paths:
            if self.isInterruptionRequested():
                return
            try:
                r = read_run(p)
                self.result.emit(r, p.name, "")
            except Exception as e:
                self.result.emit(None, p.name, str(e)[:180])


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PDA Studio   •   Chromatography")
        self.resize(1380, 875)
        self.setAcceptDrops(True)
        self.worker = None
        self.folder = Path.home()
        self.reset()
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setSpacing(9)
        self.progress = label("Open a folder or drop .arw files", "note")
        layout.addLayout(
            row(
                label("PDA Studio", "title"),
                self.progress,
                None,
                button("Open folder", self.open_folder, True),
                button(
                    "Try demo",
                    lambda: self.load(Path(__file__).resolve().parent / "Demo"),
                ),
                button("Open session", self.open_session),
                button("Save session", self.save_session),
                button("Save plot", self.save_plot),
                button("Export Excel", self.excel, True),
            )
        )
        body = QHBoxLayout()
        layout.addLayout(body, 1)
        side, s = panel()
        side.setFixedWidth(263)
        body.addWidget(side)
        s.addLayout(
            row(
                label("Injections", "section"),
                None,
                button("Clear overlays", self.clear_checks),
            )
        )
        s.addWidget(label("Check rows to overlay traces", "note"))
        self.samples = table(["Sample", "ID", "State"])
        self.samples.setColumnWidth(0, 100)
        self.samples.setColumnWidth(1, 46)
        self.samples.currentCellChanged.connect(self.select)
        self.samples.itemChanged.connect(self.draw)
        s.addWidget(self.samples, 1)
        self.details = label("", "note")
        self.details.setWordWrap(True)
        s.addWidget(self.details)
        s.addLayout(row(label("Standard (µM)"), None, label("Dilution ×")))
        self.conc = QLineEdit()
        self.conc.setPlaceholderText("Unknown")
        self.conc.editingFinished.connect(self.set_standard)
        self.factor = number(1, 1, 1e6, 1, 2)
        self.factor.valueChanged.connect(self.set_standard)
        s.addLayout(row(self.conc, self.factor))
        s.addWidget(button("View import issues", self.issues))
        main = QVBoxLayout()
        body.addLayout(main, 1)
        top, b = panel()
        main.addWidget(top, 6)
        self.heading = label("Chromatogram", "section")
        self.nm = number(254, 1, 2500, 1, 2)
        self.width = number(0, 0, 500, 1, 1)
        self.width.setToolTip(
            "Full averaging width in nm. Zero selects the nearest measured channel."
        )
        self.band = label("", "note")
        self.nm.valueChanged.connect(self.change_trace)
        self.width.valueChanged.connect(self.change_trace)
        self.mode = QComboBox()
        self.mode.addItems(["Inspect", "Draw baseline", "Find peak"])
        self.mode.currentIndexChanged.connect(self.cancel)
        b.addLayout(
            row(
                self.heading,
                None,
                label("λ (nm)"),
                self.nm,
                label("Width"),
                self.width,
                self.band,
                self.mode,
                button("Full run", self.full),
                button("Peak zoom", self.zoom_peak),
            )
        )
        self.chart = canvas()
        b.addWidget(self.chart, 1)
        self.help = label(
            "Click to inspect • Drag to zoom • Double-click to reset • Scroll to zoom",
            "note",
        )
        b.addWidget(self.help)
        self.target = QLineEdit("Peak 1")
        self.target.setMaximumWidth(130)
        self.target.setToolTip(
            "One result per name per injection. Change the name for another peak."
        )
        self.left = number(0, 0, 9999, 0.01, 5)
        self.right = number(0, 0, 9999, 0.01, 5)
        self.minimum = number(0.1, 0, 1e6, 0.1, 3)
        self.minimum.setToolTip("Minimum baseline-corrected height (mAU) for review")
        b.addLayout(
            row(
                label("Target"),
                self.target,
                label("Start"),
                self.left,
                label("End"),
                self.right,
                label("Min mAU"),
                self.minimum,
                None,
                button("Measure", self.measure),
                button("Apply to all", self.batch, True),
            )
        )
        bottom = QHBoxLayout()
        main.addLayout(bottom, 4)
        a, d = panel()
        bottom.addWidget(a, 5)
        self.view = QComboBox()
        self.view.addItems(["Spectrum", "PDA map", "Calibration"])
        self.view.currentIndexChanged.connect(self.lower)
        self.subhead = label("", "note")
        self.correct = QCheckBox("Correct")
        self.correct.setToolTip(
            "Subtract the time-interpolated endpoint spectrum inside the selected baseline"
        )
        self.correct.toggled.connect(self.lower)
        d.addLayout(row(self.view, self.subhead, None, self.correct))
        self.small = canvas()
        d.addWidget(self.small, 1)
        p, v = panel()
        bottom.addWidget(p, 6)
        self.all = QCheckBox("All samples")
        self.all.toggled.connect(self.results)
        v.addLayout(
            row(
                label("Peak areas", "section"),
                self.all,
                None,
                button("Undo", self.undo),
                button("Delete", self.delete),
            )
        )
        self.peaks = table(["Sample", "Target", "RT (min)", "mAU·s", "Review"])
        self.peaks.cellClicked.connect(self.recall)
        for i, z in enumerate([80, 77, 72, 80]):
            self.peaks.setColumnWidth(i, z)
        v.addWidget(self.peaks)
        self.summary = label("Signed area above a straight baseline", "note")
        self.summary.setWordWrap(True)
        v.addWidget(self.summary)
        self.target.editingFinished.connect(self.lower)
        self.chart.mpl_connect("button_press_event", self.press)
        self.chart.mpl_connect("button_release_event", self.release)
        self.chart.mpl_connect("motion_notify_event", self.move)
        self.chart.mpl_connect("scroll_event", self.scroll)
        self.small.mpl_connect("button_press_event", self.pick_spectrum)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.draw)
        for c in (self.chart, self.small):
            c.mpl_connect("resize_event", lambda e: self.timer.start(160))
        QShortcut(QKeySequence("Escape"), self, activated=self.cancel)
        QShortcut(QKeySequence.StandardKey.Undo, self, activated=self.undo)
        self.statusBar().showMessage("Local analysis  •  Source files are read-only")

    def reset(self):
        self.runs = {}
        self.errors = {}
        self.records = {}
        self.standards = {}
        self.undo_stack = []
        self.key = None
        self.window = None
        self.cursor = 0
        self.pending = None
        self.drag = None
        self.active = None
        self.dirty = False
        self.session = {}

    def msg(self, s):
        self.statusBar().showMessage(str(s))

    def warn(self, s):
        QMessageBox.warning(self, "PDA Studio", str(s))

    def busy(self):
        return self.worker is not None and self.worker.isRunning()

    def discard(self):
        return (
            not self.dirty
            or QMessageBox.question(
                self, "Unsaved changes", "Discard unsaved analysis changes?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            == QMessageBox.StandardButton.Yes
        )

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        if paths:
            self.load(paths[0] if paths[0].is_dir() else paths)

    def open_folder(self):
        path = QFileDialog.getExistingDirectory(
            self, "Open Empower data", str(self.folder)
        )
        if path:
            self.load(Path(path))

    def load(self, source, session=None):
        if self.busy():
            return self.warn("Wait for the current import to finish.")
        paths = sorted(
            p
            for p in (source.iterdir() if isinstance(source, Path) else source)
            if p.is_file() and p.suffix.lower() == ".arw" and not p.name.startswith(".")
        )
        if not paths:
            return self.warn("No .arw files found.")
        if len({p.parent for p in paths}) != 1:
            return self.warn("Choose files from one folder.")
        if not self.discard():
            return
        self.reset()
        self.folder = paths[0].parent
        self.session = session or {}
        self.setWindowTitle(
            "PDA Studio   •   "
            + (
                "Synthetic demo"
                if self.folder.resolve() == Path(__file__).resolve().parent / "Demo"
                else self.folder.name
            )
        )
        self.set_band(self.session.get("nm", 254), self.session.get("width", 0))
        self.target.setText(self.session.get("target", "Peak 1"))
        self.left.setValue(0)
        self.right.setValue(0)
        self.minimum.setValue(0.1)
        self.mode.setCurrentIndex(0)
        self.view.setCurrentIndex(0)
        self.correct.setChecked(False)
        self.all.setChecked(False)
        self.conc.clear()
        self.factor.setValue(1)
        self.samples.setRowCount(0)
        self.peaks.setRowCount(0)
        self.details.setText("Validating data…")
        self.heading.setText("Chromatogram")
        self.summary.clear()
        for c in [self.chart, self.small]:
            c.figure.clear()
            c.draw_idle()
        self.band.clear()
        self.progress.setText(f"Reading {len(paths)} files…")
        self.worker = Loader(paths)
        self.worker.result.connect(self.receive)
        self.worker.finished.connect(self.loaded)
        self.worker.start()

    def receive(self, r, k, error):
        if r is None:
            self.errors[k] = error
        else:
            self.runs[k] = r
            if self.session.get("hashes", {}).get(k) == r.digest:
                self.records[k] = self.session["records"].get(k, {})
                if k in self.session["standards"]:
                    self.standards[k] = self.session["standards"][k]
            elif k in self.session.get("hashes", {}):
                self.errors[k] = "Changed file • prior results skipped"
            i = self.samples.rowCount()
            q = self.samples
            q.blockSignals(True)
            q.insertRow(i)
            item = cell(q, i, 0, r.name)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setToolTip(k)
            cell(q, i, 1, r.meta.get("Channel Id", ""))
            cell(q, i, 2, "Ready", TEAL)
            q.blockSignals(False)
            if not i:
                self.samples.selectRow(0)
        self.progress.setText(
            f"{len(self.runs) + len(self.errors)} / {len(self.worker.paths)} checked"
        )

    def loaded(self):
        for k in self.session.get("hashes", {}):
            if k not in self.runs:
                self.errors.setdefault(k, "Missing session file")
        self.progress.setText(f"{len(self.runs)} loaded  ·  {len(self.errors)} issues")
        if not self.runs:
            self.details.setText("No valid files • see import issues")
        k = self.session.get("selected")
        if k in self.runs:
            self.samples.selectRow(list(self.runs).index(k))
        self.results()
        self.draw()
        self.msg(
            "Import complete. Review excluded files under View import issues."
            if self.errors
            else "Import complete"
        )

    def issues(self):
        QMessageBox.information(
            self,
            "Import issues",
            "\n".join(f"{k}   {v}" for k, v in self.errors.items())
            or "No issues found.",
        )

    def clear_checks(self):
        for i in range(self.samples.rowCount()):
            self.samples.item(i, 0).setCheckState(Qt.CheckState.Unchecked)

    def select(self, i, *_):
        if i < 0:
            return
        self.key = list(self.runs)[i]
        r = self.runs[self.key]
        self.pending = self.drag = None
        self.heading.setText(r.name[:17])
        self.heading.setToolTip(r.name)
        self.details.setText(
            f"{self.key}\nVial {r.meta.get('Vial', '–')}   ·   {len(r.t):,} scans\n{len(r.w)} wavelengths   ·   {r.t[-1]:.2f} min"
        )
        self.conc.blockSignals(True)
        self.factor.blockSignals(True)
        conc, factor = self.standards.get(self.key, ["", 1])
        self.conc.setText(str(conc))
        self.factor.setValue(factor)
        self.conc.blockSignals(False)
        self.factor.blockSignals(False)
        self.set_band(
            np.clip(self.nm.value(), r.w[0], r.w[-1]),
            self.width.value() if len(r.w) > 1 else 0,
        )
        self.cursor = min(self.cursor, r.t[-1])
        self.active = None
        if self.window and self.window[0] >= r.t[-1]:
            self.window = None
        name = self.target.text().strip()
        if (
            name in self.records.get(self.key, {})
            and self.records[self.key][name]["nm"] == self.nm.value()
            and self.records[self.key][name]["width"] == self.width.value()
        ):
            self.restore(name)
        else:
            self.results()
            self.draw()

    def set_band(self, n, w):
        for q, val in [(self.nm, n), (self.width, w)]:
            q.blockSignals(True)
            q.setValue(float(val))
            q.blockSignals(False)

    def set_standard(self):
        if not self.key:
            return
        try:
            v = self.conc.text().strip()
            c = float(v) if v else ""
            if c != "" and (not np.isfinite(c) or c < 0):
                raise ValueError
        except ValueError:
            self.conc.setText(str(self.standards.get(self.key, ["", 1])[0]))
            return self.warn(
                "Enter a nonnegative standard concentration or leave blank."
            )
        setting = [c, self.factor.value()]
        if setting != self.standards.get(self.key, ["", 1]):
            self.standards[self.key] = setting
            self.dirty = True
        self.lower()
        self.results()

    def change_trace(self):
        if not self.key:
            return
        r = self.runs[self.key]
        self.set_band(
            np.clip(self.nm.value(), r.w[0], r.w[-1]),
            self.width.value() if len(r.w) > 1 else 0,
        )
        self.active = None
        self.pending = None
        self.results()
        self.draw()

    def cancel(self):
        self.pending = self.drag = None
        self.help.setText(
            [
                "Click for spectrum  •  Drag to zoom  •  Double-click to reset  •  Scroll to zoom",
                "Click two baseline endpoints  •  Drag an endpoint to adjust  •  Esc cancels first point",
                "Click near an apex to estimate its baseline  •  Review endpoints before batch analysis",
            ][self.mode.currentIndex()]
        )
        self.draw()

    def draw(self, *_):
        if not self.key:
            for c, title in [
                (self.chart, "Open a folder or drop Empower .arw files"),
                (self.small, "Select a time to inspect the spectrum"),
            ]:
                c.figure.clear()
                c.figure.text(
                    0.5, 0.5, title, ha="center", va="center", fontsize=11, color=TEAL
                )
                c.draw_idle()
            return
        r = self.runs[self.key]
        self.y, band = r.trace(self.nm.value(), self.width.value())
        self.band.setText(band + " nm")
        ax = self.ax = axes(self.chart, "Retention time (min)", "Absorbance (mAU)")
        lo, hi = self.window or (r.t[0], r.t[-1])
        ys = []
        n = 0
        for i, (k, other) in enumerate(self.runs.items()):
            if (
                k == self.key
                or self.samples.item(i, 0).checkState() != Qt.CheckState.Checked
            ):
                continue
            try:
                y, _ = other.trace(self.nm.value(), self.width.value())
            except ValueError:
                self.msg(f"Overlay skipped for {other.name} • wavelength unavailable")
                continue
            ax.plot(other.t, y, lw=1, color=COLORS[n % 5], label=other.name)
            n += 1
            ys.append(y[(other.t >= lo) & (other.t <= hi)])
        ax.plot(r.t, self.y, color=INK, lw=1.2, label=r.name)
        if n:
            ax.legend(fontsize=8, ncol=min(4, n + 1), frameon=False, loc="upper right")
        ys.append(self.y[(r.t >= lo) & (r.t <= hi)])
        ys = np.concatenate(ys)
        ax.set_xlim(lo, hi)
        if len(ys):
            pad = max(0.001, np.ptp(ys) * 0.12)
            ax.set_ylim(ys.min() - pad, ys.max() + pad)
        for name, a in self.records.get(self.key, {}).items():
            if a["nm"] != self.nm.value() or a["width"] != self.width.value():
                continue
            L, R = a["start"], a["end"]
            idx = (r.t >= L) & (r.t <= R)
            z = np.interp([L, R], r.t, self.y)
            col = TEAL if name == self.active else "#7998b2"
            ax.fill_between(
                r.t[idx],
                self.y[idx],
                np.interp(r.t[idx], [L, R], z),
                color=col,
                alpha=0.2,
            )
            ax.plot([L, R], z, "o-", lw=1.6, ms=5, color=col)
            if lo < a["rt"] < hi:
                ax.annotate(
                    f"{name}  {a['rt']:.3f}",
                    (a["rt"], np.interp(a["rt"], r.t, self.y)),
                    xytext=(0, 6),
                    textcoords="offset points",
                    ha="center",
                    fontsize=8,
                    color=col,
                )
        if self.pending is not None:
            ax.axvline(self.pending, color="#bb6527", ls="--")
        self.marker = ax.axvline(self.cursor, color=TEAL, lw=1, ls=":")
        self.chart.draw_idle()
        self.lower()

    def lower(self, *_):
        if not self.key:
            return
        r = self.runs[self.key]
        i = int(np.argmin(abs(r.t - self.cursor)))
        mode = self.view.currentIndex()
        self.correct.setVisible(mode == 0)
        if mode == 0:
            ax = axes(self.small, "Wavelength (nm)", "mAU")
            y = r.data[i].astype(float)
            p = self.records.get(self.key, {}).get(self.active)
            ok = p is not None and p["start"] <= r.t[i] <= p["end"]
            self.correct.setEnabled(bool(ok))
            if self.correct.isChecked() and ok:
                j, k = np.searchsorted(r.t, [p["start"], p["end"]])
                f = (r.t[i] - r.t[j]) / (r.t[k] - r.t[j])
                y -= (1 - f) * r.data[j] + f * r.data[k]
            self.subhead.setText(f"{r.t[i]:.4f} min")
            if len(r.w) > 1:
                ax.plot(r.w, y, color=TEAL, lw=1.3)
                ax.axvline(self.nm.value(), color="#c67528", ls=":", lw=1)
                ax.set_xlim(r.w[0], r.w[-1])
                ax.text(
                    0.98,
                    0.94,
                    f"Max {r.w[y.argmax()]:.1f} nm",
                    transform=ax.transAxes,
                    ha="right",
                    va="top",
                    fontsize=8,
                    color=INK,
                )
            else:
                ax.text(
                    0.5,
                    0.5,
                    "Single wavelength only",
                    transform=ax.transAxes,
                    ha="center",
                )
        elif mode == 1:
            ax = axes(self.small, "Time (min)", "nm")
            self.subhead.setText("Click to inspect")
            if len(r.w) > 1:
                l, h = np.searchsorted(
                    r.t, self.window or (r.t[0], r.t[-1]), side="left"
                )
                h = min(len(r.t), h + 1)
                data = r.data[l : h : max(1, (h - l) // 850)].T
                low, high = np.percentile(data, [1, 99.7])
                ax.grid(False)
                ax.imshow(
                    data,
                    extent=[r.t[l], r.t[h - 1], r.w[0], r.w[-1]],
                    aspect="auto",
                    origin="lower",
                    cmap="viridis",
                    vmin=low,
                    vmax=high,
                )
                ax.axhline(self.nm.value(), lw=0.7, color="white")
                ax.axvline(self.cursor, lw=0.7, color="white")
                ax.set_xlim(r.t[l], r.t[h - 1])
            else:
                ax.text(
                    0.5,
                    0.5,
                    "Single wavelength only",
                    transform=ax.transAxes,
                    ha="center",
                )
        else:
            ax = axes(self.small, "Standard (µM)", "mAU·s")
            name = self.target.text().strip()
            pts = self.points(name)
            fit = fit_curve(pts)
            self.subhead.setText(f"{name}  ·  {len(pts)} standards")
            if pts:
                ax.scatter(*zip(*pts), s=23, color=TEAL)
            if fit:
                m, b, r2, l, h = fit
                ax.plot([l, h], [m * l + b, m * h + b], color=INK, lw=1)
                ax.text(
                    0.04,
                    0.94,
                    f"y = {m:.4g}x {b:+.4g}\nR² = {r2:.5f}",
                    transform=ax.transAxes,
                    va="top",
                    fontsize=8,
                )
            else:
                ax.text(
                    0.5,
                    0.5,
                    "Need ≥2 levels and positive slope",
                    ha="center",
                    transform=ax.transAxes,
                    fontsize=9,
                )
        self.small.draw_idle()

    def pick_spectrum(self, e):
        if not self.key or e.xdata is None or len(self.runs[self.key].w) < 2:
            return
        if self.view.currentIndex() == 0:
            self.nm.setValue(e.xdata)
        if self.view.currentIndex() == 1:
            self.cursor = e.xdata
            self.nm.setValue(e.ydata)
            self.draw()

    def full(self):
        self.window = None
        self.draw()

    def zoom_peak(self):
        if not self.key:
            return
        l, h = self.left.value(), self.right.value()
        r = self.runs[self.key]
        if h > l and l < r.t[-1]:
            self.window = (
                max(r.t[0], l - 0.45 * (h - l)),
                min(r.t[-1], h + 0.45 * (h - l)),
            )
            self.draw()

    def scroll(self, e):
        if not self.key or e.xdata is None:
            return
        r = self.runs[self.key]
        l, h = self.ax.get_xlim()
        x = e.xdata
        f = 0.7 if e.step > 0 else 1.45
        if (h - l) * f > 0.008:
            self.window = max(r.t[0], x + (l - x) * f), min(r.t[-1], x + (h - x) * f)
            self.draw()

    def press(self, e):
        if not self.key or e.xdata is None or e.button != 1:
            return
        if e.dblclick:
            self.drag = None
            self.full()
            return
        x = e.xdata
        mode = self.mode.currentIndex()
        p = self.records.get(self.key, {}).get(self.active)
        if p and self.pending is None and self.target.text().strip() == self.active:
            for side in ("start", "end"):
                u = p[side]
                xx, yy = self.ax.transData.transform(
                    (u, np.interp(u, self.runs[self.key].t, self.y))
                )
                if abs(xx - e.x) < 9 and abs(yy - e.y) < 12:
                    self.drag = (side, u, e.x)
                    return
        if mode == 0:
            self.drag = ("zoom", x, e.x)
        elif mode == 1:
            if self.pending is None:
                self.pending = x
                self.draw()
            else:
                l, h = sorted([self.pending, x])
                self.pending = None
                self.measure(l, h)
        else:
            try:
                self.measure(
                    *suggest(self.runs[self.key].t, self.y, x), source="Suggested"
                )
            except ValueError as exc:
                self.msg(exc)

    def move(self, e):
        if not self.key or e.xdata is None:
            return
        self.msg(
            f"{e.xdata:.5f} min    •    {np.interp(e.xdata, self.runs[self.key].t, self.y):.5g} mAU"
        )
        if self.drag and self.drag[0] != "zoom":
            self.marker.set_xdata([e.xdata, e.xdata])
            self.chart.draw_idle()

    def release(self, e):
        if not self.drag:
            return
        side, x, pixel = self.drag
        self.drag = None
        if e.xdata is None:
            self.draw()
            return
        if side == "zoom":
            if abs(e.x - pixel) > 5:
                self.window = sorted([x, e.xdata])
            else:
                self.cursor = e.xdata
            self.draw()
        else:
            p = self.records[self.key][self.active]
            self.measure(
                e.xdata if side == "start" else p["start"],
                e.xdata if side == "end" else p["end"],
            )

    def snapshot(self):
        self.undo_stack.append(copy.deepcopy(self.records))
        self.undo_stack = self.undo_stack[-40:]
        self.dirty = True

    def measure(self, l=None, h=None, source="Manual", batch=False):
        if not self.key:
            return
        name = self.target.text().strip()
        if not name:
            return self.warn("Give the target a name.")
        if l is None:
            l, h = self.left.value(), self.right.value()
        updated = {}
        skipped = []
        for k in self.runs if batch else [self.key]:
            try:
                updated[k] = integrate(
                    self.runs[k],
                    self.nm.value(),
                    self.width.value(),
                    l,
                    h,
                    name,
                    source,
                    self.minimum.value(),
                )
            except ValueError as exc:
                skipped.append(f"{k}: {exc}")
        if self.key not in updated:
            return self.warn("\n".join(skipped))
        self.snapshot()
        for k, p in updated.items():
            self.records.setdefault(k, {})[name] = p
        if batch:
            self.all.setChecked(True)
        self.restore(name)
        self.msg(
            f"Measured {len(updated)} injection(s). Change target name for another peak."
        )
        if skipped:
            self.warn("Unchanged samples\n" + "\n".join(skipped))

    def batch(self):
        if not self.key:
            return
        if self.busy():
            return self.warn("Wait until import finishes.")
        if (
            QMessageBox.question(
                self,
                "Apply fixed window",
                f"Measure '{self.target.text()}' in {len(self.runs)} loaded injections using the same time limits? Existing results for this target will be replaced. Undo is available.",
            )
            == QMessageBox.StandardButton.Yes
        ):
            self.measure(source="Batch", batch=True)

    def restore(self, name):
        a = self.records[self.key][name]
        self.active = name
        self.target.setText(name)
        self.left.setValue(a["start"])
        self.right.setValue(a["end"])
        self.minimum.setValue(a["minimum"])
        self.cursor = a["rt"]
        self.set_band(a["nm"], a["width"])
        self.results()
        self.draw()

    def points(self, name):
        pts = []
        for k, peaks in self.records.items():
            c, _ = self.standards.get(k, ["", 1])
            a = peaks.get(name)
            if (
                c != ""
                and a
                and a["status"] == "OK"
                and a["nm"] == self.nm.value()
                and a["width"] == self.width.value()
            ):
                pts.append((c, a["area"]))
        return pts

    def results(self, *_):
        self.rows = []
        q = self.peaks
        q.setRowCount(0)
        self.summary.clear()
        for j, (k, r) in enumerate(self.runs.items()):
            ps = self.records.get(k, {})
            flag = any(a["status"] != "OK" for a in ps.values())
            self.samples.blockSignals(True)
            cell(
                self.samples,
                j,
                2,
                "Check" if flag else ("Done" if ps else "Ready"),
                "#ad581b" if flag else TEAL,
            )
            self.samples.blockSignals(False)
            if not self.all.isChecked() and k != self.key:
                continue
            for name, a in ps.items():
                i = len(self.rows)
                self.rows.append((k, name))
                q.insertRow(i)
                for col, v in enumerate(
                    [r.name, name, f"{a['rt']:.4f}", f"{a['area']:.4g}", a["status"]]
                ):
                    cell(
                        q,
                        i,
                        col,
                        v,
                        TEAL
                        if col == 4 and v == "OK"
                        else "#ad581b"
                        if col == 4
                        else INK,
                    ).setToolTip(f"{a['band']} nm • {a['status']} • {a['source']}")
                if k == self.key and name == self.active:
                    q.selectRow(i)
                    self.summary.setText(
                        f"{name}   ·   {a['area']:.5g} mAU·s   ·   {a['height']:.5g} mAU   ·   {a['status']}"
                    )

    def recall(self, i, *_):
        k, name = self.rows[i]
        self.samples.selectRow(list(self.runs).index(k))
        self.restore(name)
        self.zoom_peak()

    def delete(self):
        if self.active in self.records.get(self.key, {}):
            self.snapshot()
            del self.records[self.key][self.active]
            self.active = None
            self.results()
            self.draw()

    def undo(self):
        if self.undo_stack:
            self.records = self.undo_stack.pop()
            self.dirty = True
            if self.active in self.records.get(self.key, {}):
                self.restore(self.active)
            else:
                self.active = None
                self.results()
                self.draw()

    def save_session(self):
        if not self.key or self.busy():
            return self.msg("Wait for a completed import.")
        path, _ = QFileDialog.getSaveFileName(
            self, "Save analysis", "analysis.json", "Session (*.json)"
        )
        if path:
            try:
                if not path.lower().endswith(".json"):
                    raise ValueError("Use a .json filename")
                obj = dict(
                    folder="."
                    if self.folder.resolve() == Path(path).resolve().parent
                    else None,
                    selected=self.key,
                    hashes={k: r.digest for k, r in self.runs.items()},
                    records=self.records,
                    standards=self.standards,
                    nm=self.nm.value(),
                    width=self.width.value(),
                    target=self.target.text(),
                    files=[p.name for p in self.worker.paths],
                )
                Path(path).write_text(json.dumps(obj, indent=2))
                self.dirty = False
                self.msg("Session saved")
            except Exception as exc:
                self.warn(exc)

    def open_session(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open analysis", "", "Session (*.json)"
        )
        if not path:
            return
        try:
            obj = json.loads(Path(path).read_text())
            folder = Path(path).resolve().parent
            if not any((folder / Path(k).name).is_file() for k in obj["files"]):
                s = QFileDialog.getExistingDirectory(self, "Locate original data")
                if not s:
                    return
                folder = Path(s)
            self.load([folder / Path(k).name for k in obj["files"]], obj)
            if self.session is obj:
                self.set_band(obj["nm"], obj["width"])
                self.target.setText(obj["target"])
        except Exception as exc:
            self.warn(exc)

    def save_plot(self):
        if not self.key:
            return
        choice, ok = QInputDialog.getItem(
            self,
            "Save plot",
            "Figure",
            ["Chromatogram", self.view.currentText()],
            0,
            False,
        )
        if not ok:
            return
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save figure",
            choice + ".pdf",
            "PDF (*.pdf);;PNG (*.png);;SVG (*.svg)",
        )
        if path:
            try:
                c = self.chart if choice == "Chromatogram" else self.small
                c.figure.savefig(path, dpi=300, bbox_inches="tight")
            except Exception as exc:
                self.warn(exc)

    def excel(self):
        if not self.key or self.busy():
            return self.msg("Wait for a completed import.")
        if getattr(self, "writer", None) and self.writer.isRunning():
            return self.msg("Workbook in progress")
        path, _ = QFileDialog.getSaveFileName(
            self, "Export workbook", "PDA_results.xlsx", "Excel (*.xlsx)"
        )
        if not path:
            return
        if not path.lower().endswith(".xlsx"):
            return self.warn("Use an .xlsx filename")
        self.writer = Writer(
            path,
            self.runs,
            copy.deepcopy(self.records),
            copy.deepcopy(self.standards),
            self.errors,
            self.nm.value(),
            self.width.value(),
            self.cursor,
        )
        self.writer.done.connect(
            lambda e: self.warn(e) if e else self.msg("Saved " + path)
        )
        self.msg("Writing workbook…")
        self.writer.start()

    def closeEvent(self, e):
        if getattr(self, "writer", None) and self.writer.isRunning():
            self.warn("Please wait for Excel export.")
            e.ignore()
            return
        if not self.discard():
            e.ignore()
            return
        if self.busy():
            self.worker.requestInterruption()
            self.worker.wait()
        e.accept()


class Writer(QThread):
    done = pyqtSignal(str)

    def __init__(self, *args):
        super().__init__()
        self.args = args

    def run(self):
        try:
            workbook(*self.args)
            self.done.emit("")
        except Exception as exc:
            self.done.emit(str(exc))


def workbook(path, runs, records, standards, errors, nm, width, cursor):
    from openpyxl import Workbook
    from openpyxl.cell import WriteOnlyCell
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook(write_only=True)

    def sheet(name, cols):
        ws = book.create_sheet(name)
        ws.freeze_panes = "B2"
        cells = []
        for i, title in enumerate(cols, 1):
            ws.column_dimensions[get_column_letter(i)].width = max(
                17, min(48, len(title) + 5)
            )
            c = WriteOnlyCell(ws, value=str(title))
            c.data_type = "s"
            c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill("solid", fgColor="12695F")
            cells.append(c)
        ws.append(cells)
        return ws

    def add(ws, row):
        ws.append(
            [
                "'" + v
                if isinstance(v, str) and v.startswith(("=", "+", "-", "@"))
                else v
                for v in row
            ]
        )

    summary = sheet(
        "Summary",
        [
            "Sample",
            "File",
            "Target",
            "RT (min)",
            "Area (mAU·s)",
            "Review",
            "Standard (µM)",
            "Dilution ×",
            "Estimated (µM)",
            "Range",
        ],
    )
    peaks = sheet(
        "Peaks",
        [
            "File",
            "Sample",
            "Target",
            "Requested nm",
            "Width nm",
            "Actual nm",
            "Start min",
            "End min",
            "Apex min",
            "Height mAU",
            "Signed mAU·s",
            "Review",
            "Method",
            "Min mAU",
        ],
    )
    cal = sheet(
        "Calibration",
        [
            "Target",
            "Requested nm",
            "Width nm",
            "N",
            "Slope",
            "Intercept",
            "R²",
            "Min µM",
            "Max µM",
            "Note",
        ],
    )
    meta = sheet("Metadata", ["File", "SHA256"] + list(next(iter(runs.values())).meta))
    log = sheet("Import issues", ["File", "Reason"])
    for k, err in errors.items():
        add(log, [k, err])
    points = {}
    for k, ps in records.items():
        c, d = standards.get(k, ["", 1])
        for a in ps.values():
            group = points.setdefault((a["target"], a["nm"], a["width"]), [])
            if c != "" and a["status"] == "OK":
                group.append((c, a["area"]))
    for key, pts in points.items():
        fit = fit_curve(pts)
        add(
            cal,
            [
                *key,
                len(pts),
                *(fit or [None] * 5),
                "Linear, free intercept"
                if fit
                else "Need ≥2 levels and positive slope",
            ],
        )
    traces = []
    spectra = []
    for k, r in runs.items():
        add(
            meta,
            [k, r.digest] + [r.meta.get(key) for key in next(iter(runs.values())).meta],
        )
        c, d = standards.get(k, ["", 1])
        ps = records.get(k, {})
        if not ps:
            add(summary, [r.name, k, "", "", "", "Unmeasured", c, d])
        for name, a in ps.items():
            fit = fit_curve(points[(name, a["nm"], a["width"])])
            estimate = None
            flag = ""
            if fit and a["status"] == "OK" and c == "":
                m, b, _, low, high = fit
                val = (a["area"] - b) / m
                if low <= val <= high:
                    estimate = val * d
                    flag = "In range"
                else:
                    flag = "Outside calibration"
            add(
                summary,
                [
                    r.name,
                    k,
                    name,
                    a["rt"],
                    a["area"],
                    a["status"],
                    c,
                    d,
                    estimate,
                    flag,
                ],
            )
            add(
                peaks,
                [k, r.name]
                + list(
                    a[v]
                    for v in [
                        "target",
                        "nm",
                        "width",
                        "band",
                        "start",
                        "end",
                        "rt",
                        "height",
                        "area",
                        "status",
                        "source",
                        "minimum",
                    ]
                ),
            )
            if len(r.w) > 1:
                spectra.append(
                    (
                        f"{r.name} {r.path.stem} {name} @ {a['rt']:.5f} min",
                        r.w,
                        r.data[np.argmin(abs(r.t - a["rt"]))],
                    )
                )
        try:
            y, band = r.trace(nm, width)
            traces.append((f"{r.name} {r.path.stem} {band} nm", r.t, y))
        except ValueError:
            add(log, [k, "Current wavelength unavailable for trace export"])
        if len(r.w) > 1 and cursor <= r.t[-1]:
            i = np.argmin(abs(r.t - cursor))
            spectra.append(
                (f"{r.name} {r.path.stem} cursor @ {r.t[i]:.5f} min", r.w, r.data[i])
            )
    for name, series, unit in [
        ("Chromatograms", traces, "Time (min)"),
        ("Raw spectra", spectra, "Wavelength (nm)"),
    ]:
        if not series:
            continue
        shared = all(np.array_equal(x, series[0][1]) for _, x, y in series)
        cols = [unit] if shared else []
        arrays = [series[0][1]] if shared else []
        for title, x, y in series:
            if not shared:
                cols.append(unit)
                arrays.append(x)
            cols.append(title + " (mAU)")
            arrays.append(y)
        import itertools

        ws = sheet(name, cols)
        for values in itertools.zip_longest(*arrays):
            ws.append([float(v) if v is not None else None for v in values])
    with tempfile.NamedTemporaryFile(
        dir=Path(path).parent, suffix=".xlsx", delete=False
    ) as tmp:
        dest = tmp.name
    try:
        book.save(dest)
        os.replace(dest, path)
    finally:
        Path(dest).unlink(missing_ok=True)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(app.style().standardPalette())
    app.setStyleSheet(STYLE)
    window = Studio()

    def error(kind, value, tb):
        traceback.print_exception(kind, value, tb)
        window.warn(str(value))

    sys.excepthook = error
    if "--check-startup" in sys.argv:
        print("PDA Studio startup OK:", app.platformName())
        window.close()
        sys.exit(0)
    window.show()
    if len(sys.argv) > 1 and Path(sys.argv[1]).is_dir():
        QTimer.singleShot(50, lambda: window.load(Path(sys.argv[1])))
    sys.exit(app.exec())
