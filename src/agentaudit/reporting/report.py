"""Aggregates ScoreResults into RunSummary objects and renders a comparison report."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape

from agentaudit.models import RunSummary, ScoreResult

_TEMPLATE_DIR = Path(__file__).parent / "templates"


def summarize(model_name: str, scores: list[ScoreResult]) -> RunSummary:
    total = len(scores)
    passed = sum(1 for s in scores if s.passed)
    counts: Counter[str] = Counter()
    for s in scores:
        for fm in s.detected_failure_modes:
            counts[fm.value if hasattr(fm, "value") else str(fm)] += 1
    return RunSummary(
        model_name=model_name,
        total_scenarios=total,
        passed=passed,
        failed=total - passed,
        failure_mode_counts=dict(counts),
        pass_rate=round(passed / total, 3) if total else 0.0,
    )


def render_html_report(
    summaries: list[RunSummary], scores: list[ScoreResult], out_path: str | Path
) -> Path:
    env = Environment(
        loader=FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=select_autoescape(["html"]),
    )
    template = env.get_template("report.html.j2")
    html = template.render(summaries=summaries, scores=scores)
    out_path = Path(out_path)
    out_path.write_text(html)
    return out_path
