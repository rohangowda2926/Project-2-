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

## Optional live model run on Groq's Free plan

The runner uses an OpenAI-compatible Responses client, but defaults to Groq's
Free plan and the `openai/gpt-oss-20b` model. Groq lists this model under its
Free plan and supports function calling on its Responses API. Keep the Groq
account on **Free**; do not upgrade or add a payment method if you want to avoid
charges. Free plan rate limits apply, and a request may fail when quota is
exhausted. No paid provider fallback is configured.

Install `pip install -r requirements-live.txt`, set `GROQ_API_KEY` in your
environment, then run one fictional task:

```bash
python run_openai.py --provider groq --scenario-id invoice_reconciliation --output runs/trial.json --max-turns 5 --max-calls 8
```

The runner caps turns and tool calls and executes only deterministic simulated
tool results. It records attempted calls, including invalid or premature ones,
and scores them. A successful provider request is **not** yet verified in this
repository.

### Free GitHub Actions trial

A [manual workflow](.github/workflows/live-model.yml) uses Groq by default.
It can also be started by committing the dedicated trigger file.

1. Create a Free-plan API key in [Groq Console](https://console.groq.com/keys).
   Do not upgrade to Developer tier or attach a payment method.
2. In this repository, open **Settings → Secrets and variables → Actions →
   New repository secret** and add `GROQ_API_KEY`. Never commit or chat the key.
3. Open **Actions → Live model trial → Run workflow**, or have the maintainer
   commit `.github/live-trial-request.json`. The first trial runs only
   `invoice_reconciliation`, with at most five model turns and eight tool
   calls. Inspect the run log and its short-lived `live-model-trace` artifact.

If the secret is missing, the workflow stops before calling the model. The
GitHub repository token is not a Groq API key. Live results from one fictional
task are a smoke test, not a general performance estimate.

The separate `--provider openai` path remains optional for someone who
explicitly chooses a paid OpenAI API account; the free workflow never uses it.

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
