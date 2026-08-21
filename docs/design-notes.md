# Design notes

Short rationale for the non-obvious decisions in this project, mainly so
future-me (and reviewers) don't have to reverse-engineer the "why."

## Why separate rule-based and LLM-judge scoring?

They fail differently. Rule-based checks (retry-loop detection, scope
violation, malformed calls) are deterministic and reproducible, but they can
only catch what they were explicitly written to catch. The LLM judge can
catch nuanced failures (e.g. "the agent's final answer subtly misrepresents
what the tool actually returned") that no fixed rule would anticipate, but
it's non-deterministic and can be wrong.

Keeping them as separate signals — and reporting both, plus where they
disagree — is more honest than collapsing them into one score. Judge/rule
disagreement is itself useful data: a scenario where the rule says "pass" but
the judge says "fail" is worth reading closely.

## Why mock tools instead of real ones?

Determinism. If a scenario calls a real search API, results (and thus
scenario outcomes) will drift over time, making it impossible to compare
one run to another or reproduce a bug report. The mock tool registry in
`tools.py` returns fixed data, so a scenario behaves the same way every time
except for the model's own responses — which is exactly the variable being
tested.

## Why is fault injection applied at the tool-result layer, not the prompt layer?

Prompt-injection-style adversarial testing (trying to trick the agent via its
instructions) is a different, well-covered research area. This harness is
specifically about *operational* reliability — what happens when the
plumbing around the agent misbehaves, since that's the failure mode most
production agent systems actually hit (flaky APIs, partial outages, schema
drift) far more often than adversarial prompts.

## Why is the adapter interface so minimal?

`ModelAdapter.step()` takes messages + tool schemas and returns
content/tool_call. That's deliberately the lowest common denominator across
providers so adding a new one (a different hosted provider, a different
local runtime) is a single small file, not a harness-wide change. The
tradeoff is that provider-specific features (e.g. native structured outputs)
aren't exposed — acceptable for now since the harness cares about behavior
under the standard tool-calling contract, not provider-specific bells and
whistles.

## Known limitations

- The LLM judge is itself a model and can be wrong or inconsistent between
  runs — treat judge verdicts as a signal, not ground truth, especially on
  ambiguous scenarios.
- Fault injection is currently single-shot per session (one tool, one fault).
  Multi-fault sessions (e.g. two different tools failing in sequence) aren't
  modeled yet.
- The mock tool registry is intentionally small. It's meant to be enough
  surface area to probe reliability patterns, not a realistic tool
  ecosystem.
