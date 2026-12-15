"""Statistics page: history charts, error/finger analysis, exports."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QMessageBox,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from app.data.repositories import StatisticsQueries
from app.engine.layouts import FINGER_COLOURS, FINGER_NAMES
from app.reports.export import (
    export_daily_csv, export_pdf_report, export_sessions_csv,
)
from app.ui.context import PageContext
from app.ui.shrink import shrink
from app.ui.widgets.charts import CategoryBarChart, LineChart, WeeklyBarChart
from app.ui.widgets.virtual_keyboard import VirtualKeyboard


def _card(title: str):
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 14, 18, 12)
    label = QLabel(title)
    label.setObjectName("sectionTitle")
    label.setWordWrap(True)
    layout.addWidget(shrink(label))
    return frame, layout


class StatisticsPage(QWidget):
    def __init__(self, ctx: PageContext, parent=None):
        super().__init__(parent)
        self.ctx = ctx
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        outer.addWidget(scroll)
        content = QWidget()
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(14)

        title = QLabel("Statistics")
        title.setObjectName("pageTitle")
        title.setWordWrap(True)
        layout.addWidget(shrink(title))

        controls = QHBoxLayout()
        self._range = QComboBox()
        self._range.addItem("Last 7 days", 7)
        self._range.addItem("Last 30 days", 30)
        self._range.addItem("Last 90 days", 90)
        self._range.setCurrentIndex(1)
        self._language = QComboBox()
        self._language.addItem("English", "en")
        self._language.addItem("বাংলা (Bengali)", "bn")
        for combo in (self._range, self._language):
            combo.setMinimumContentsLength(6)
            combo.setSizeAdjustPolicy(
                QComboBox.SizeAdjustPolicy
                .AdjustToMinimumContentsLengthWithIcon)
        self._csv_btn = QPushButton("Export CSV…")
        self._pdf_btn = QPushButton("Export PDF report…")
        controls.addWidget(shrink(QLabel("Range")))
        controls.addWidget(shrink(self._range))
        controls.addWidget(shrink(QLabel("Analysis language")))
        controls.addWidget(shrink(self._language))
        controls.addStretch(1)
        controls.addWidget(shrink(self._csv_btn))
        controls.addWidget(shrink(self._pdf_btn))
        layout.addLayout(controls)

        self._summary = QLabel("")
        self._summary.setWordWrap(True)
        layout.addWidget(shrink(self._summary))

        frame, box = _card("Best net WPM per day")
        self._wpm_chart = LineChart()
        box.addWidget(self._wpm_chart)
        layout.addWidget(frame)

        frame, box = _card("Accuracy per day (%)")
        self._acc_chart = LineChart()
        box.addWidget(self._acc_chart)
        layout.addWidget(frame)

        frame, box = _card("Practice minutes per day (last 7 days)")
        self._practice_chart = WeeklyBarChart()
        box.addWidget(self._practice_chart)
        layout.addWidget(frame)

        frame, box = _card("Most frequent errors (count)")
        self._error_chart = CategoryBarChart()
        box.addWidget(self._error_chart)
        layout.addWidget(frame)

        frame, box = _card("Finger performance (errors)")
        self._finger_chart = CategoryBarChart()
        box.addWidget(self._finger_chart)
        layout.addWidget(frame)

        frame, box = _card("Weak-key heatmap (red = more errors)")
        self._heatmap_kb = VirtualKeyboard()
        box.addWidget(self._heatmap_kb)
        layout.addWidget(frame)

        self._records = QLabel("")
        self._records.setWordWrap(True)
        layout.addWidget(shrink(self._records))
        layout.addStretch(1)

        self._range.currentIndexChanged.connect(lambda _i: self.refresh())
        self._language.currentIndexChanged.connect(lambda _i: self.refresh())
        self._csv_btn.clicked.connect(self._export_csv)
        self._pdf_btn.clicked.connect(self._export_pdf)

    def refresh(self) -> None:
        queries = StatisticsQueries(self.ctx.db)
        profile_id = self.ctx.profile_id()
        palette = self.ctx.palette()
        days = int(self._range.currentData())
        language = self._language.currentData()
        series = queries.daily_series(profile_id, days=days)

        self._wpm_chart.set_data([d["best_wpm"] for d in series], palette)
        self._acc_chart.set_data([d["accuracy"] for d in series], palette, "%")
        last7 = series[-7:]
        self._practice_chart.set_data(
            [d["practice_min"] for d in last7],
            [d["day"].strftime("%a") for d in last7], palette)

        errors = queries.error_frequency(profile_id, language)
        self._error_chart.set_data(
            [(f"“{r['unit']}”", float(r["errors"]), palette.danger)
             for r in errors], palette)
        fingers = queries.finger_stat_rows(profile_id, language)
        self._finger_chart.set_data(
            [(FINGER_NAMES.get(r["finger"], str(r["finger"])),
              float(r["errors"]), FINGER_COLOURS.get(r["finger"], palette.accent))
             for r in fingers if r["attempts"] > 0], palette)

        total_min = sum(d["practice_min"] for d in series)
        improvement = queries.improvement_percent(profile_id, language)
        improvement_text = (
            f"Test speed change (last 10 vs previous 10 tests): "
            f"{improvement:+.1f}%."
            if improvement is not None else
            "Improvement percentage needs 20 completed tests in this language.")
        self._summary.setText(
            f"Practice in range: {total_min:.0f} minutes. {improvement_text}")

        self._heatmap_kb.set_layout(self.ctx.layout_for(language))
        self._heatmap_kb.set_palette(palette)
        self._heatmap_kb.set_heatmap({
            r["unit"]: r["errors"] / r["attempts"]
            for r in queries.key_stat_rows(profile_id, language)
            if r["attempts"] >= 5 and r["errors"]})

        records = queries.records(profile_id)
        if records:
            self._records.setText("Personal records — " + " · ".join(
                f"{r['language']} {r['category']} {r['target_duration_s']}s: "
                f"{r['net_wpm']:.0f} WPM" for r in records))
        else:
            self._records.setText("No personal records yet.")

    def _export_csv(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export sessions CSV", "typing-sessions.csv",
            "CSV files (*.csv)")
        if not path:
            return
        try:
            export_sessions_csv(self.ctx.db, self.ctx.profile_id(), path)
            from pathlib import Path as _Path
            p = _Path(path)
            daily = str(p.with_name(p.stem + "-daily" + (p.suffix or ".csv")))
            export_daily_csv(self.ctx.db, self.ctx.profile_id(), daily)
        except OSError as exc:
            QMessageBox.warning(self, "Export failed", str(exc))
            return
        QMessageBox.information(
            self, "Exported", f"Sessions and daily statistics exported to:\n{path}")

    def _export_pdf(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self, "Export PDF report", "typing-report.pdf",
            "PDF files (*.pdf)")
        if not path:
            return
        from app.data.repositories import ProfileRepository
        profile = ProfileRepository(self.ctx.db).get(self.ctx.profile_id())
        try:
            export_pdf_report(self.ctx.db, self.ctx.profile_id(),
                              profile.name if profile else "", path)
        except Exception as exc:  # Qt writer errors
            QMessageBox.warning(self, "Export failed", str(exc))
            return
        QMessageBox.information(self, "Exported", f"Report saved to:\n{path}")
