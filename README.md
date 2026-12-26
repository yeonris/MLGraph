<div align="center">

# MLGraph

**Remember what you tried, why you tried it, and what you learned.**

A local experiment memory for machine learning, shared by your training code, your AI assistant, and you.

**English** · [한국어](README.ko.md)

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-local-003B57?logo=sqlite&logoColor=white)](https://sqlite.org/)
[![MCP](https://img.shields.io/badge/MCP-25_tools-111111?logo=modelcontextprotocol&logoColor=white)](https://modelcontextprotocol.io/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-supported-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-supported-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![JavaScript](https://img.shields.io/badge/JavaScript-no_build-F7DF1E?logo=javascript&logoColor=black)](knowledge/mlgraph/ui)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/en/summary-dark.png">
  <img src="docs/images/en/summary.png" alt="Summary screen: best model, what helped, what hurt, and how the best score moved" width="100%">
</picture>

</div>

## Why

Experiment trackers keep the scores. The reasons usually end up scattered across chats and notebooks, so the same idea gets tried twice. MLGraph records both. Your training code writes the results, your AI assistant reads them and adds its interpretation, and you follow the whole story in the browser.

You keep working where you already work: your own training scripts, and Claude Code, Claude Desktop or Codex.

## Features

- **Records the change, not only the score.** MLGraph compares each run with its parent and works out which setting changed.
- **Calls a result better only when the data supports it.** Runs are paired by seed, and the verdict comes from a 95% interval. An AI cannot write a verdict.
- **Connects hypotheses to evidence.** Each hypothesis is marked supported, refuted or undecided by the experiments that tested it.
- **Follows data analysis through to the score.** Findings, the features made from them, and whether those features helped are linked. The effect is computed from experiments, never written by hand.
- **Shows what changed inside the model.** Layers are read from scikit-learn and PyTorch models and compared side by side.
- **Builds a wiki across projects.** Your AI writes topic pages from recorded evidence, and every sentence must cite its source.
- **Notices when the work is stuck in one direction.** If the last runs only turned the same knobs without beating the best score, MLGraph says so and lists the directions not tried yet, so your AI looks elsewhere.
- **Listens to you.** Say what to do next after a run, and set rules for the whole project. Your AI reads the rules first in every new conversation.

## Screens

<table>
<tr>
<td colspan="2"><img src="docs/images/en/data.png" alt="A finding about the data, with its chart and the feature made from it"><br><b>Data</b><br>What the analysis found, the features made from it, and whether they helped.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/en/runs.png" alt="Experiments as a graph"><br><b>Experiments</b><br>How each run branched off, and whether it helped.</td>
<td width="50%"><img src="docs/images/en/detail.png" alt="Details of one experiment"><br><b>Experiment details</b><br>What was done, the result, the AI's reading, and what you decided next.</td>
</tr>
<tr>
<td><img src="docs/images/en/model.png" alt="Model structure with the previous run overlaid"><br><b>Model structure</b><br>Where the model splits off from the previous one.</td>
<td><img src="docs/images/en/compare.png" alt="Comparison of two experiments"><br><b>Compare</b><br>Any two runs, seed by seed, with the interval of the difference.</td>
</tr>
<tr>
<td><img src="docs/images/en/hypotheses.png" alt="Hypotheses and their verdicts"><br><b>Hypotheses</b><br>What held up, what did not, and what is still open.</td>
<td><img src="docs/images/en/ontology.png" alt="Ontology network"><br><b>Ontology</b><br>How findings, features, hypotheses, runs and conclusions connect.</td>
</tr>
<tr>
<td><img src="docs/images/en/next.png" alt="Proposed next experiments"><br><b>Next experiments</b><br>Directions tried and not tried, proposals with their evidence, and features not tried yet. Run, hold, or add your own.</td>
<td><img src="docs/images/en/wiki.png" alt="A wiki page with cited sources"><br><b>Wiki</b><br>What was learned, by topic, with sources and history.</td>
</tr>
</table>

<sub>The screenshots show the demo project below. Its scores are real runs on scikit-learn's public datasets, and an AI wrote the notes and wiki pages. The project rules and decisions are made up as examples. The wiki pages are not part of the demo.</sub>

## Quick start

You need Python 3.11 or later.

```bash
git clone https://github.com/yeonris/MLGraph.git
cd MLGraph/knowledge
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
python -m pip install -e ".[mcp]"
```

**1. Look around with the demo.** It creates a folder with 29 experiments, 10 findings about the data and 12 features.

```bash
python examples/import_demo.py path/to/mlgraph-demo
mlgraph ui --project path/to/mlgraph-demo
```

**2. Connect your AI app.** Once per computer is enough.

```bash
mlgraph connect
```

Reopen the app, open your project folder and say *"Record this project's experiments in MLGraph."*

**3. Or record from your training code.**

```python
import mlgraph

with mlgraph.run(dataset="churn", metric="auc", config=config, parent="exp-001",
                 n_train=len(X_train), n_test=len(X_test)) as run:
    for seed in range(5):
        run.score(seed, test=..., train=...)
    run.model(model)
```

Findings and features from your data analysis are recorded with `mlgraph.finding` and `mlgraph.feature`.

The [user guide](knowledge/mlgraph/README.md) covers everything else.

## How it works

```mermaid
flowchart LR
    T["Training and analysis code"] -- "scores, settings, layers, findings" --> O[("Project record<br/>.mlgraph/ontology.db")]
    A["AI app<br/>Claude Code, Claude Desktop, Codex"] <-- "MCP" --> O
    A <-- "MCP" --> W[("Shared wiki<br/>~/.mlgraph/shared.db")]
    O --> U["Browser screen<br/>mlgraph ui"]
    W --> U
    U -- "rules, decisions" --> O
```

The record is an ontology of 9 node types and 21 relations. Database rules enforce it, so a conclusion without a supporting experiment cannot be saved, whoever writes it.

## Tech stack

| Part | Built with |
|---|---|
| Record | Python, SQLite |
| Statistics | NumPy, SciPy (paired runs, corrected 95% interval) |
| AI connection | [Model Context Protocol](https://modelcontextprotocol.io/), official Python SDK |
| Model reading | scikit-learn, PyTorch (optional) |
| Screen | Plain JavaScript, SVG and CSS on Python's built-in web server. No framework, build step or CDN |
| Tests | pytest |

## Your data

Records stay on your computer. MLGraph sends them nowhere, and the screen opens only on your own machine. The AI app you connect does send what it reads to its own AI service.

## Project layout

| Folder | Contents |
|---|---|
| [`knowledge/mlgraph`](knowledge/mlgraph) | Recording, MCP server, command line, screen |
| [`knowledge/mlgraph_knowledge`](knowledge/mlgraph_knowledge) | Record store, and the study that compared an ontology, an LLM wiki and GraphRAG ([results](knowledge/README.md)) |
| [`knowledge/examples`](knowledge/examples) | Demo project and a PyTorch example |
| [`prototype`](prototype) | Early mock-up of the screen |

## Status

This is an early version (0.1.0), so the storage format and commands may change.

- The screen is available in English and Korean. Command line messages, tool messages and code comments are in Korean for now.
- Keras layers are not read automatically yet. You can pass them by hand.

## License

[MIT](LICENSE)
