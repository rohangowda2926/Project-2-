# 20-project AI, ML and data science portfolio roadmap

This is a build queue, not a list of completed work. Each project should have its own
problem statement, documented data provenance, baseline, evaluation, reproducible
commands, and an honest limitations section. Project 1 is underway in this repository.
The ideas draw on the breadth of [expectopatronm's public repositories](https://github.com/expectopatronm?tab=repositories),
especially agent evaluation, document QA, industrial vision, fraud detection and MLOps.
Implementations and datasets must be original or used under their own licenses.

| # | Project | Concrete result to build | Main evaluation |
|---|---|---|---|
| 1 | Agent Trace Audit | Score tool calls against task dependency graphs | Step F1, tool F1, dependency accuracy |
| 2 | Contract Clause Extractor | Extract obligations and dates from public or synthetic contracts | Span F1 and citation accuracy |
| 3 | Invoice Exception Detector | Flag mismatches in synthetic invoice and purchase-order records | Precision at review budget |
| 4 | Multilingual Support Router | Route English/German customer tickets with abstention | Macro F1 and calibration |
| 5 | Time Series Demand Forecaster | Forecast weekly retail demand with lag baselines | Rolling-origin MAE and WAPE |
| 6 | Industrial Defect Triage | Classify public manufacturing images with error analysis | Per-class recall and false alarms |
| 7 | Visual Quality Drift Monitor | Detect image distribution changes before model failure | Detection delay and false alert rate |
| 8 | Fraud Alert Prioritizer | Rank transactions on a public fraud dataset | PR-AUC and precision at top K |
| 9 | Human Activity Recognition | Compare handcrafted features and sequence models on open sensor data | Subject-held-out macro F1 |
| 10 | Railway Delay Predictor | Predict arrival delay using legally reusable timetable data | Time-split MAE and calibration |
| 11 | Job Posting Skill Graph | Extract role skills and map them to verified portfolio evidence | Entity F1 and manual spot checks |
| 12 | Meeting Action Tracker | Extract owners, deadlines and actions from synthetic transcripts | Exact field match and omission rate |
| 13 | SQL Analytics Copilot | Generate read-only SQL over a sandbox schema | Execution accuracy and safety failures |
| 14 | Data Quality Observatory | Profile tables and alert on schema and value anomalies | Detection precision and test coverage |
| 15 | Customer Churn Explainer | Train churn baselines and audit explanations | PR-AUC, calibration, explanation stability |
| 16 | Energy Load Forecast | Predict building load from public weather and energy data | Seasonal baseline improvement |
| 17 | Agent Budget Simulator | Compare plans under tool latency and cost constraints | Success, cost, latency Pareto curves |
| 18 | Document Change Impact | Identify which policy answers change after document revisions | Change recall and false positives |
| 19 | Model Monitoring Workbench | Track data drift, label delay and performance decay | Detection delay and alert precision |
| 20 | Reproducible ML Release | Package a trained model with data card, CI and rollback checks | Reproduction and release gate success |

## Order of work

1. Finish Project 1 with validated CI, example traces, documentation and clear limits.
2. Build Projects 2–6 as distinct repositories, each with a small but defensible dataset
   and baseline. Keep raw confidential data out of Git.
3. Add Projects 7–20 in batches after reviewing job relevance and the quality of the
   earlier results. Publish measured outcomes only after running the experiments.

Related reference repositories:
[AsyncHow agent evaluation](https://github.com/expectopatronm/AsyncHow-Based-Agentic-Systems-Evaluation-Dataset),
[FAQ and QA system](https://github.com/expectopatronm/FAQ-Generation-and-SQuaD-Style-QA-Answering-System),
[industrial defect challenge](https://github.com/expectopatronm/Rommelag-Defect-Identification-Challenge),
[fraud detection](https://github.com/expectopatronm/Credit-Card-fraud-detection),
[Azure MLOps helper](https://github.com/expectopatronm/Azure-MLOPs-Helper).
