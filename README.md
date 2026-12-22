# Agent Trace Audit

An original, dependency-aware evaluator for AI agent tool-use traces. A task is
described as expected tool calls with arguments and dependency edges. Given an
observed sequence, the evaluator reports coverage, extra or incorrect calls,
and whether required calls happened in a valid order.

This is **Project 1 of a planned 20-project portfolio**. See
[PORTFOLIO_ROADMAP.md](PORTFOLIO_ROADMAP.md) for the build queue. It is separate
from the Grounded RAG Evaluator.

## Run

Python 3.11+; no third-party packages or API keys:

```bash
python agent_trace_audit.py --scenarios examples/scenarios.json --traces examples/traces.json
python -m unittest discover -s tests -v
python benchmark.py --scenarios examples/scenarios.json
python compare_runs.py --scenarios examples/scenarios.json --runs examples/runs.json
```

The example now has six fictional workflows covering invoices, support, expenses,
incidents, shipments and research. Three traces are exact successes; the others
include an order error, a wrong argument and a missing call. The support trace
calls `route_ticket` before `read_policy`, so it has full step coverage but
fails one dependency. This makes the difference between selecting tools and
executing a sound plan visible.

`benchmark.py` generates a valid topological trace for each scenario and four
single-fault diagnostic variants: a missing call, extra call, wrong arguments,
and dependency inversion. It reports scores by variant. These synthetic
mutations are regression checks for the scorer; they are **not evaluations of
an AI agent**.

## Optional model run

Install the optional SDK with `pip install -r requirements-live.txt`, set
`OPENAI_API_KEY` in your environment, and choose a model available to your API
account. A single-scenario trial limits usage:

```bash
python run_openai.py --model YOUR_MODEL --scenario-id invoice_reconciliation --output runs/trial.json
```

To run all six tasks and score the resulting traces:

```bash
python run_openai.py --model YOUR_MODEL --output runs/all.json
python agent_trace_audit.py --scenarios examples/scenarios.json --traces runs/all.json
```

These calls can incur API charges. The runner caps each scenario at eight model
turns and twelve tool calls by default; both limits can be lowered with
`--max-turns` and `--max-calls`. It presents strict function schemas through
the [OpenAI Responses API](https://developers.openai.com/api/docs/guides/function-calling)
and returns only deterministic simulated statuses. It never executes a real
invoice, payment, shipment, or messaging action. It records attempted calls,
including invalid or premature ones, before scoring them. The runner has
offline stub tests, but a live API run has **not** yet been verified.

### GitHub Actions live trial

A [manual workflow](.github/workflows/live-model.yml) runs one fictional task
with `gpt-4.1-mini` by default, at most five model turns and eight tool calls.
It saves the trace as a short-lived workflow artifact. It makes paid API requests only when manually started or when the dedicated
`.github/live-trial-request.json` trigger file is committed.

1. In this repository, open **Settings → Secrets and variables → Actions →
   New repository secret** and add `OPENAI_API_KEY` from your OpenAI Platform
   account. Do not put an API key in source code or a chat message.
2. Open **Actions → Live model trial → Run workflow**, or ask the repository
   maintainer to commit the dedicated trigger file after the secret is set. Keep the default
   `invoice_reconciliation` scenario for the first run, or choose another ID.
3. Inspect the run log and its `live-model-trace` artifact. The trace contains
   only calls to simulated functions. The result is a single fictional trial,
   not a reliable performance estimate.

If the secret is missing, the workflow stops before installing the SDK or
calling the model. The GitHub token used for repository access is not an
OpenAI API key.

## Input format

`scenarios.json` is a list of objects with unique `id` and nonempty `steps`.
Each step has a unique `id`, a `tool`, an `args` object, and an optional
`depends_on` list of step IDs. The graph must be acyclic and expected
tool/argument pairs must be unique. `traces.json` maps every scenario ID to
a list of observed `{"tool": "...", "args": {...}}` calls in execution order.
Arguments are matched exactly, including their types. An extra call is
penalized even if it repeats a correct one. Unmatched calls are labeled as
`duplicate_call`, `wrong_arguments`, or `unexpected_tool`.

## Metrics

- **Step precision/recall/F1:** exact tool and argument matches, with extra
  calls lowering precision and missing steps lowering recall.
- **Tool F1:** multiset match of tool names, ignoring arguments.
- **Dependency accuracy:** fraction of required parent-to-child edges where
  both calls occurred and the parent appeared first. A task without edges
  receives 1.0.
- **Exact success:** all expected steps matched, no extra calls, and all
  dependencies respected.

The `compare_runs.py` command scores named trace maps on the same scenarios.
Its leaderboard sorts by exact success rate, then step F1, dependency accuracy,
tool F1, and name. The included `synthetic_oracle` is a generated gold trace,
not a real agent; `authored_demo` is a hand-written set of example traces.

See [CI-verified example results](docs/example-results.md) for the measured
sample comparison and its limits.

The summary averages metrics equally across scenarios. It does not weight
longer tasks more heavily. These authored examples are smoke tests, not a
claim about model quality.

## Limits and next experiments

The optional runner can record an LLM's tool calls, but no real tool action is
executed and the evaluator cannot verify an external outcome. Exact argument equality is intentionally strict. It
does not assess semantic equivalence, answer correctness, side effects,
parallel timestamps, or whether the chosen plan was optimal. A future
benchmark should add independently authored tasks, execution outcomes, cost
and latency, blind baselines, and held-out traces.

Inspired by the evaluation focus of
[AsyncHow agentic systems evaluation](https://github.com/expectopatronm/AsyncHow-Based-Agentic-Systems-Evaluation-Dataset);
the scenarios, implementation and metrics here are independently written.
