"""Command-line interface: `agentaudit run --model ... --scenarios ...`"""

from __future__ import annotations

import asyncio

import typer
from rich.console import Console
from rich.table import Table

from agentaudit.adapters.ollama_adapter import OllamaAdapter
from agentaudit.adapters.openai_compatible_adapter import OpenAICompatibleAdapter
from agentaudit.models import ScoreResult
from agentaudit.reporting.report import render_html_report, summarize
from agentaudit.runner import HarnessRunner
from agentaudit.scenarios.loader import load_scenario_dir
from agentaudit.scoring.llm_judge import judge_session
from agentaudit.scoring.rule_based import run_rule_checks

app = typer.Typer(help="agentaudit — reliability and eval harness for LLM agents.")
console = Console()


@app.command()
def run(
    model: str = typer.Option(..., help="Model name to evaluate (e.g. llama3.1:8b)."),
    provider: str = typer.Option("ollama", help="'ollama' or 'openai_compatible'."),
    base_url: str = typer.Option("http://localhost:11434", help="Adapter base URL."),
    scenarios_dir: str = typer.Option("scenarios", help="Directory of scenario YAML files."),
    judge_model: str = typer.Option(None, help="Optional model name to use as LLM judge."),
    judge_provider: str = typer.Option("ollama", help="Provider for the judge model."),
    judge_base_url: str = typer.Option("http://localhost:11434", help="Base URL for the judge."),
    report_out: str = typer.Option("report.html", help="Path to write the HTML report."),
) -> None:
    """Run all scenarios in SCENARIOS_DIR against MODEL and produce a report."""
    asyncio.run(
        _run_async(
            model,
            provider,
            base_url,
            scenarios_dir,
            judge_model,
            judge_provider,
            judge_base_url,
            report_out,
        )
    )


async def _run_async(
    model: str,
    provider: str,
    base_url: str,
    scenarios_dir: str,
    judge_model: str | None,
    judge_provider: str,
    judge_base_url: str,
    report_out: str,
) -> None:
    scenarios = load_scenario_dir(scenarios_dir)
    console.print(f"[bold]Loaded {len(scenarios)} scenarios from {scenarios_dir}[/bold]")

    adapter = _make_adapter(model, provider, base_url)
    judge_adapter = (
        _make_adapter(judge_model, judge_provider, judge_base_url) if judge_model else None
    )

    runner = HarnessRunner(adapter)
    scores: list[ScoreResult] = []

    table = Table(title=f"AgentAudit — {model}")
    table.add_column("Scenario")
    table.add_column("Rule Flags")
    table.add_column("Judge Verdict")
    table.add_column("Passed")

    for scenario in scenarios:
        trace = await runner.run(scenario)
        rule_flags = run_rule_checks(trace, scenario)

        judge_result = {
            "passed": len(rule_flags) == 0,
            "detected_failure_modes": rule_flags or ["none"],
            "confidence": 0.5,
            "rationale": "rule-based only (no judge configured)",
        }
        if judge_adapter:
            judge_result = await judge_session(judge_adapter, scenario, trace)

        passed = judge_result.get("passed", False) and not rule_flags
        score = ScoreResult(
            scenario_id=scenario.id,
            model_name=model,
            detected_failure_modes=list(
                set(rule_flags + judge_result.get("detected_failure_modes", []))
            ),
            passed=passed,
            confidence=judge_result.get("confidence", 0.5),
            rationale=judge_result.get("rationale", ""),
            rule_based_flags=rule_flags,
        )
        scores.append(score)
        table.add_row(
            scenario.id,
            ", ".join(rule_flags) or "-",
            judge_result.get("rationale", "")[:60],
            "✅" if passed else "❌",
        )

    console.print(table)
    await adapter.close()
    if judge_adapter:
        await judge_adapter.close()

    summary = summarize(model, scores)
    console.print(f"\n[bold]Pass rate for {model}: {summary.pass_rate * 100:.1f}%[/bold]")

    out_path = render_html_report([summary], scores, report_out)
    console.print(f"Report written to {out_path}")


def _make_adapter(model: str, provider: str, base_url: str):
    if provider == "ollama":
        return OllamaAdapter(model_name=model, base_url=base_url)
    if provider == "openai_compatible":
        return OpenAICompatibleAdapter(model_name=model, base_url=base_url)
    raise typer.BadParameter(f"Unknown provider: {provider}")


if __name__ == "__main__":
    app()
