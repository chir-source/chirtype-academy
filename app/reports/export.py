"""Export user data: CSV (stdlib) and PDF (Qt QPdfWriter)."""

from __future__ import annotations

import csv
import html
from pathlib import Path

from app import APP_NAME
from app.data.db import Database
from app.data.repositories import StatisticsQueries


def _csv_safe(value):
    """Neutralise spreadsheet formula injection: a category/title
    starting with =, +, - or @ must not execute when the CSV is
    opened in a spreadsheet."""
    if isinstance(value, str) and value[:1] in ("=", "+", "-", "@", "\t", "\r"):
        return "'" + value
    return value


def export_sessions_csv(db: Database, profile_id: int, path: Path | str) -> Path:
    rows = db.conn.execute(
        "SELECT started_at, kind, language, category, duration_s,"
        " total_units, correct_units, error_units, backspaces,"
        " gross_wpm, net_wpm, accuracy, completed FROM sessions"
        " WHERE profile_id=? ORDER BY started_at", (profile_id,)).fetchall()
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["started_at", "kind", "language", "category",
                         "duration_s", "total_units", "correct_units",
                         "error_units", "backspaces", "gross_wpm",
                         "net_wpm", "accuracy", "completed"])
        for row in rows:
            writer.writerow([_csv_safe(row[k]) for k in row.keys()])
    return path


def export_daily_csv(db: Database, profile_id: int, path: Path | str) -> Path:
    rows = db.conn.execute(
        "SELECT day, language, practice_s, sessions, units_typed,"
        " correct_units, best_net_wpm FROM daily_stats"
        " WHERE profile_id=? ORDER BY day", (profile_id,)).fetchall()
    path = Path(path)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["day", "language", "practice_s", "sessions",
                         "units_typed", "correct_units", "best_net_wpm"])
        for row in rows:
            writer.writerow([_csv_safe(row[k]) for k in row.keys()])
    return path


def export_pdf_report(db: Database, profile_id: int, profile_name: str,
                      path: Path | str) -> Path:
    from PySide6.QtGui import QGuiApplication, QPageSize, QPdfWriter, QTextDocument
    if QGuiApplication.instance() is None:
        # QTextDocument aborts the process without an application object.
        raise RuntimeError("PDF export requires a running application.")

    queries = StatisticsQueries(db)
    series = queries.daily_series(profile_id, days=30)
    records = queries.records(profile_id)
    history = queries.session_history(profile_id, limit=20)

    record_rows = "".join(
        f"<tr><td>{html.escape(str(r['language']))}</td>"
        f"<td>{html.escape(str(r['category']))}</td>"
        f"<td>{r['target_duration_s']}s</td><td>{r['net_wpm']:.0f}</td>"
        f"<td>{r['accuracy']:.1f}%</td></tr>" for r in records)
    history_rows = "".join(
        f"<tr><td>{html.escape(str(r['started_at'])[:10])}</td>"
        f"<td>{html.escape(str(r['kind']))}</td>"
        f"<td>{html.escape(str(r['category']))}</td><td>{r['net_wpm']:.0f}</td>"
        f"<td>{r['accuracy']:.1f}%</td></tr>" for r in history)
    total_min = sum(d["practice_min"] for d in series)
    document_html = f"""
    <h1>{APP_NAME} — Progress Report</h1>
    <p>Profile: <b>{html.escape(str(profile_name))}</b> · Practice in the last 30 days:
    <b>{total_min:.0f} minutes</b></p>
    <h2>Personal records</h2>
    <table border="1" cellspacing="0" cellpadding="4">
    <tr><th>Language</th><th>Category</th><th>Duration</th>
    <th>Net WPM</th><th>Accuracy</th></tr>{record_rows or
    '<tr><td colspan="5">No records yet.</td></tr>'}</table>
    <h2>Recent sessions</h2>
    <table border="1" cellspacing="0" cellpadding="4">
    <tr><th>Date</th><th>Kind</th><th>Category</th>
    <th>Net WPM</th><th>Accuracy</th></tr>{history_rows or
    '<tr><td colspan="5">No sessions yet.</td></tr>'}</table>
    <p>Net WPM = correct characters ÷ 5 ÷ minutes. Accuracy = correct
    keystrokes ÷ all character keystrokes.</p>
    """
    writer = QPdfWriter(str(path))
    writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
    writer.setTitle(f"{APP_NAME} — Progress Report")
    document = QTextDocument()
    document.setHtml(document_html)
    document.print_(writer)
    return Path(path)
