"""Export power-budget simulation results."""

from __future__ import annotations

from csv import DictWriter
from html import escape
from pathlib import Path
from typing import Dict, Iterable, List, Mapping

from .simulate import SimulationResult


def export_reports(result: SimulationResult, export_dir: Path | str) -> None:
    """Write Markdown, CSV, and HTML outputs for the simulator."""
    export_path = Path(export_dir)
    export_path.mkdir(parents=True, exist_ok=True)
    _write_text(export_path / "power-budget-summary.md", _render_summary_markdown(result))
    _write_csv(export_path / "scenario-summary.csv", result.scenario_rows)
    _write_csv(export_path / "timeline.csv", result.timeline_rows)
    _write_csv(export_path / "low-margin-events.csv", result.event_rows)
    _write_text(export_path / "power-budget-dashboard.html", _render_dashboard_html(result))


def _write_text(path: Path, content: str) -> None:
    path.write_text(content, encoding="utf-8")


def _write_csv(path: Path, rows: Iterable[Mapping[str, str]]) -> None:
    row_list = list(rows)
    if not row_list:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = DictWriter(handle, fieldnames=list(row_list[0].keys()))
        writer.writeheader()
        writer.writerows(row_list)


def _render_summary_markdown(result: SimulationResult) -> str:
    summary = result.summary
    errors = "\n".join(f"- {message}" for message in result.errors) or "- None"
    warnings = "\n".join(f"- {message}" for message in result.warnings) or "- None"
    scenario_lines = "\n".join(
        f"- {row['scenario_name']}: minimum SOC {row['minimum_soc_percent']}%, final SOC {row['final_soc_percent']}%, status {row['status']}"
        for row in result.scenario_rows
    ) or "- None"
    return (
        "# Power Budget Summary\n\n"
        f"- Satellite: {summary['satellite_name']}\n"
        f"- Scenarios: {summary['scenario_count']}\n"
        f"- Passing scenarios: {summary['passing_count']}\n"
        f"- Failing scenarios: {summary['failing_count']}\n"
        f"- Worst-case scenario: {summary['worst_scenario_name']} ({summary['worst_scenario_id']})\n"
        f"- Worst-case minimum SOC: {summary['worst_minimum_soc_percent']}%\n"
        f"- Errors: {summary['error_count']}\n"
        f"- Warnings: {summary['warning_count']}\n\n"
        "## Scenario Results\n\n"
        f"{scenario_lines}\n\n"
        "## Errors\n\n"
        f"{errors}\n\n"
        "## Warnings\n\n"
        f"{warnings}\n"
    )


def _render_dashboard_html(result: SimulationResult) -> str:
    summary = result.summary
    cards = [
        ("Scenarios", str(summary["scenario_count"])),
        ("Passing", str(summary["passing_count"])),
        ("Worst-case scenario", summary["worst_scenario_id"]),
        ("Worst-case minimum SOC", f"{summary['worst_minimum_soc_percent']}%"),
    ]
    card_html = "\n".join(
        f"<article class=\"card\"><span>{escape(label)}</span><strong>{escape(value)}</strong></article>"
        for label, value in cards
    )
    scenario_table = _render_table(
        result.scenario_rows,
        ["scenario_name", "orbit_count", "solar_input_w", "minimum_soc_percent", "final_soc_percent", "status"],
        "No scenario rows available.",
    )
    events_table = _render_table(
        result.event_rows,
        ["scenario_name", "time_min", "orbit", "phase", "segment", "soc_percent", "margin_percent"],
        "No low-margin events recorded.",
    )
    chart_html = _render_scenario_charts(result.timeline_rows)
    error_items = "".join(f"<li>{escape(message)}</li>" for message in (result.errors or ["None"]))
    warning_items = "".join(f"<li>{escape(message)}</li>" for message in (result.warnings or ["None"]))

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Satellite Power Budget Simulator</title>
  <style>
    :root {{
      --bg: #edf3f7;
      --panel: rgba(255, 255, 255, 0.88);
      --ink: #1f2730;
      --muted: #627180;
      --accent: #115e8c;
      --accent-dark: #0a3c59;
      --line: rgba(31, 39, 48, 0.12);
      --shadow: 0 18px 40px rgba(20, 40, 60, 0.08);
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: "Avenir Next", "Segoe UI", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(17, 94, 140, 0.16), transparent 28%),
        radial-gradient(circle at top right, rgba(12, 84, 96, 0.10), transparent 22%),
        linear-gradient(180deg, #f7fbfe 0%, var(--bg) 100%);
    }}
    main {{
      width: min(1180px, calc(100% - 32px));
      margin: 0 auto;
      padding: 32px 0 56px;
    }}
    .hero {{
      border-radius: 28px;
      padding: 30px;
      color: #f7fbfe;
      background: linear-gradient(135deg, rgba(17, 94, 140, 0.95), rgba(10, 60, 89, 0.95));
      box-shadow: var(--shadow);
    }}
    h1, h2 {{
      margin: 0 0 12px;
      font-family: "Baskerville", "Georgia", serif;
      letter-spacing: 0.02em;
    }}
    .metrics {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 16px;
      margin: 22px 0;
    }}
    .card, section {{
      background: var(--panel);
      border: 1px solid var(--line);
      box-shadow: var(--shadow);
    }}
    .card {{
      border-radius: 22px;
      padding: 20px;
      min-height: 120px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }}
    .card span {{
      color: var(--muted);
      text-transform: uppercase;
      font-size: 0.84rem;
      letter-spacing: 0.07em;
    }}
    .card strong {{
      color: var(--accent-dark);
      font-size: 1.9rem;
    }}
    .grid {{
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 18px;
    }}
    section {{
      border-radius: 24px;
      padding: 22px;
      overflow: hidden;
    }}
    .wide {{
      grid-column: 1 / -1;
    }}
    .section-head {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      gap: 12px;
      margin-bottom: 14px;
    }}
    .section-head span {{
      color: var(--muted);
      font-size: 0.92rem;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 0.94rem;
    }}
    th, td {{
      text-align: left;
      padding: 10px 12px;
      border-bottom: 1px solid var(--line);
      vertical-align: top;
    }}
    th {{
      color: var(--muted);
      text-transform: uppercase;
      font-size: 0.8rem;
      letter-spacing: 0.06em;
    }}
    tr:last-child td {{
      border-bottom: 0;
    }}
    .chart-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
      gap: 16px;
    }}
    .chart-card {{
      border: 1px solid var(--line);
      border-radius: 20px;
      padding: 14px;
      background: rgba(255, 255, 255, 0.66);
    }}
    svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    ul {{
      margin: 0;
      padding-left: 20px;
    }}
    .footnote {{
      margin-top: 18px;
      color: var(--muted);
      font-size: 0.92rem;
    }}
    @media (max-width: 860px) {{
      .grid {{
        grid-template-columns: 1fr;
      }}
      main {{
        width: min(100% - 18px, 1180px);
      }}
    }}
  </style>
</head>
<body>
  <main>
    <section class="hero">
      <h1>Satellite Power Budget Simulator</h1>
      <p>{escape(summary['satellite_name'])} power-budget review pack. The dashboard compares orbit-by-orbit state of charge across mission scenarios and surfaces low-margin battery events.</p>
    </section>
    <div class="metrics">{card_html}</div>
    <div class="grid">
      <section>
        <div class="section-head"><h2>Scenario Summary</h2><span>Minimum and final SOC by scenario</span></div>
        {scenario_table}
      </section>
      <section>
        <div class="section-head"><h2>Low-Margin Events</h2><span>First entry into reserve-plus-15% band</span></div>
        {events_table}
      </section>
      <section class="wide">
        <div class="section-head"><h2>State Of Charge Trends</h2><span>One chart per scenario</span></div>
        {chart_html}
      </section>
      <section>
        <div class="section-head"><h2>Validation Errors</h2><span>Must be fixed before review</span></div>
        <ul>{error_items}</ul>
      </section>
      <section>
        <div class="section-head"><h2>Validation Warnings</h2><span>Review observations</span></div>
        <ul>{warning_items}</ul>
      </section>
    </div>
    <p class="footnote">Generated from machine-readable orbit and load assumptions using the local simulator CLI. Intended for portfolio and engineering review use.</p>
  </main>
</body>
</html>
"""


def _render_scenario_charts(timeline_rows: List[Mapping[str, str]]) -> str:
    grouped: Dict[str, List[Mapping[str, str]]] = {}
    names: Dict[str, str] = {}
    for row in timeline_rows:
        grouped.setdefault(row["scenario_id"], []).append(row)
        names[row["scenario_id"]] = row["scenario_name"]

    cards = []
    palette = ["#115e8c", "#d97706", "#0f766e", "#7c3aed", "#b91c1c"]
    for index, scenario_id in enumerate(sorted(grouped)):
        rows = grouped[scenario_id]
        points = _build_polyline_points(rows)
        min_soc = min(float(row["soc_percent"]) for row in rows)
        final_soc = float(rows[-1]["soc_percent"])
        color = palette[index % len(palette)]
        cards.append(
            f"<article class=\"chart-card\">"
            f"<h3>{escape(names[scenario_id])}</h3>"
            f"<p>Min SOC {min_soc:.2f}% | Final SOC {final_soc:.2f}%</p>"
            f"<svg viewBox=\"0 0 320 150\" role=\"img\" aria-label=\"SOC chart for {escape(names[scenario_id])}\">"
            f"<rect x=\"0\" y=\"0\" width=\"320\" height=\"150\" fill=\"white\" rx=\"14\"></rect>"
            f"<line x1=\"24\" y1=\"18\" x2=\"24\" y2=\"126\" stroke=\"#cbd5e1\" stroke-width=\"1\"></line>"
            f"<line x1=\"24\" y1=\"126\" x2=\"300\" y2=\"126\" stroke=\"#cbd5e1\" stroke-width=\"1\"></line>"
            f"<polyline fill=\"none\" stroke=\"{color}\" stroke-width=\"3\" points=\"{points}\"></polyline>"
            f"</svg>"
            f"</article>"
        )
    return f"<div class=\"chart-grid\">{''.join(cards)}</div>"


def _build_polyline_points(rows: List[Mapping[str, str]]) -> str:
    if not rows:
        return ""
    max_time = max(float(row["time_min"]) for row in rows) or 1.0
    points = []
    for row in rows:
        x = 24 + (float(row["time_min"]) / max_time) * 276
        soc = float(row["soc_percent"])
        y = 126 - (soc / 100.0) * 108
        points.append(f"{x:.1f},{y:.1f}")
    return " ".join(points)


def _render_table(rows: Iterable[Mapping[str, str]], columns: list[str], empty_message: str) -> str:
    row_list = list(rows)
    if not row_list:
        return f"<p>{escape(empty_message)}</p>"
    header_html = "".join(f"<th>{escape(column.replace('_', ' '))}</th>" for column in columns)
    body_html = []
    for row in row_list:
        body_html.append(
            "<tr>" + "".join(f"<td>{escape(str(row.get(column, '')))}</td>" for column in columns) + "</tr>"
        )
    return f"<table><thead><tr>{header_html}</tr></thead><tbody>{''.join(body_html)}</tbody></table>"

