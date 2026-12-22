# Reproducible example results

Source: [GitHub Actions run 17](https://github.com/rohangowda2926/Project-2-/actions/runs/51027243157),
using six fictional scenarios in `examples/scenarios.json` and the two trace
sets in `examples/runs.json`.

```bash
python compare_runs.py --scenarios examples/scenarios.json --runs examples/runs.json
```

| Trace set | Exact success rate | Mean step F1 | Mean dependency accuracy |
|---|---:|---:|---:|
| Synthetic oracle | 1.0000 | 1.0000 | 1.0000 |
| Authored demo | 0.5000 | 0.9345 | 0.7500 |

The synthetic oracle is generated from the expected dependency graphs. It is
a reference for checking the scorer, not an AI model. The authored demo is
also hand-written and deliberately includes wrong ordering, arguments, and
missing calls. These values demonstrate the evaluator's behavior on its
small example set. They do not measure real agent performance or generalization.

A real comparison needs independently authored tasks, recorded model traces,
tool execution outcomes, repeated runs, and a held-out test set. Preserve the
raw traces and model configuration so results can be reproduced.
