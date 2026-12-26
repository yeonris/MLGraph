# MLGraph user guide

**English** · [한국어](README.ko.md)

Your training code records experiments. Claude Code, Claude Desktop and Codex read the record and add interpretations. You view it with `mlgraph ui`.

```
training code ── mlgraph.run ──▶ .mlgraph/ontology.db ◀── mlgraph serve (MCP) ──▶ Claude Code, Claude Desktop, Codex
                                          ▲
                                          └──── mlgraph ui (browser screen) ──▶ you
```

The record is a single file in the project folder, `.mlgraph/ontology.db`. There is no server to keep running. The AI app starts and stops `mlgraph serve` when it needs it.

Command line messages and tool messages are in Korean for now. The screen is available in English and Korean.

## Install and connect

You need Python 3.11 or later. Install the `knowledge/` folder into the environment you train in.

```bash
python -m pip install -e "<MLGraph folder>/knowledge[mcp]"
```

Then run this once, from any folder.

```bash
mlgraph connect
```

It adds MLGraph to the user settings of Claude Code and Codex, if you have used them on this computer. **Once per computer is enough. You do not connect each project.** Add `--dry-run` to see what would be written without changing any file.

| App | File it edits | To connect only this one |
|---|---|---|
| Claude Code, and the Code tab in Claude Desktop | `~/.claude.json` | `mlgraph connect claude-code` |
| Codex | `~/.codex/config.toml` | `mlgraph connect codex` |
| Chat in Claude Desktop | `claude_desktop_config.json` | `mlgraph connect claude-desktop` |

You have to choose the chat connection yourself. The Code tab reads both settings, so connecting chat as well lists the same server twice there. Other settings are left alone, and the previous file is kept as `.bak`. To use MLGraph in one project only, add `--here` in that folder.

## Projects

**There is nothing to add by hand.** Open a folder in your AI app and record the first experiment, and that folder becomes a project. Recording from training code with `mlgraph.run` does the same. Nothing is created in the folder before that.

When the server starts, it looks for the folder the app has open. Claude Code tells it which one. In a git worktree, records go to the original repository. Codex does not document this, so there the folder is used only if it is a git repository or already has records. If the folder is unknown, MLGraph does not guess; it asks the AI to choose with `open_project`. In Claude Desktop chat, just say the project name.

| Command | What it does |
|---|---|
| `mlgraph projects` | Lists projects and when each app last used them |
| `mlgraph check` | Reads the app settings and starts the server to see whether it answers |
| `mlgraph init --name "Customer churn"` | Renames the project in this folder |

`check` looks at the settings file and the server. Whether the app allowed the server can only be seen from the last-used time. The model is the one you picked in the connected app, so MLGraph needs no model key.

## Screen

```bash
mlgraph ui
```

This opens the record in your browser. You can see every project from any folder, and starting it in a project folder shows that project first. When your code or AI records something new, the screen follows within a few seconds. The port is 7878, or the next free one. Change it with `--port`.

The screen follows your browser's language. You can switch language and theme in Settings.

What you do on the screen is saved to the same record, so your AI can read it.

| On the screen | What your AI sees |
|---|---|
| Add, edit or retire a project rule | Rules at the top of `overview` |
| Write what you decided from an experiment, with the next one to run | Your decision, and a proposal to do first |
| Agree or disagree with a verdict, with a comment | Your opinion in `overview` |
| Run or hold a proposal or an untried feature, with a note | Proposals to do first, and ones not to suggest again |
| Add your own next experiment, or combine two runs | A proposal you chose |
| Add wiki evidence, restore a page, turn wiki writing off | Applied to the wiki right away |

Use a rule for what should always hold, such as "no models with a non-commercial license". Use a decision for what to do after one experiment, such as "2 dimensions are too few, try 5". A decision links to the experiment that followed it. If you tell your AI to choose for itself, its choice is saved as its own proposal, not as your decision. Edited and retired rules stay in the history.

You can delete only text you wrote yourself. Remove an experiment with `mlgraph remove <id>`. Summaries, readings and conclusions are written by the AI and marked that way. Scores, differences, verdicts and the "What was done" and "Result" texts are generated from the record.

The screen opens only on this computer (127.0.0.1). Requests from other websites are refused.

## Record from training code

```python
import mlgraph

with mlgraph.run(dataset="churn", metric="auc", config=config, parent="exp-001",
                 n_train=len(X_train), n_test=len(X_test), margin=0.005) as run:
    for seed in range(5):
        run.score(seed, test=..., train=...)
    run.model(model, sample=x[:2])   # sample is used for PyTorch only
```

- **Changed settings are found for you**, by comparing with the `parent` config. Change one thing at a time, or you cannot tell what caused the difference.
- **If you combined several experiments, pass `combines` instead of `parent`.** Give two or more, such as `combines=["exp-002", "exp-005"]`, and put the method, such as voting or averaging, in `config`. The result is compared with every part, and the part with the best mean decides whether it is a gain.
- **For an experiment without a score, call `run.finding("what you learned")` instead of `run.score`.** Audits and runs that only show a difference belong here. What you learn about the data itself goes into `mlgraph.finding`, described below. It is marked "no score" and left out of comparisons and best scores. You can omit `metric`.
- **Connect an earlier experiment that is not the baseline with `links`**, such as `links={"motivated_by": ["exp-001"]}`. The table below lists the kinds.
- **An error inside the block is recorded as a failed experiment.** Stopping with Ctrl+C is not recorded.
- **Scores are not lost if saving is refused.** The values go to `.mlgraph/unsaved/` with the reason.
- If you already have the scores, record them in one call with `mlgraph.log(scores=[...], seeds=[...], ...)`.

| Value | Meaning |
|---|---|
| `n_train`, `n_test` | Rows per repeat. Needed for the confidence interval |
| `split` | `resampled` (default) if each seed splits the data again, `fixed` if the test data stays the same and only the initial values change |
| `margin` | Differences smaller than this do not matter. Later experiments inherit it |
| `higher_is_better` | Only needed when the metric name does not tell |
| `hypothesis`, `proposal` | The id of the hypothesis being tested and the proposal being followed |

| Kind of `links` | Meaning |
|---|---|
| `builds_on` | Uses code, a model or predictions from the earlier experiment. Drawn as a dashed line in the experiment graph |
| `motivated_by` | Started because of the earlier result |
| `borrows_from` | Takes only the method |
| `audits` | Checks whether the earlier experiment is right |
| `refers_to` | Any other reference |

`parent` is the baseline for the score, so its dataset and metric must match. `links` play no part in comparisons or verdicts, so those may differ.

With `fixed`, the interval covers only the variation from initial values. It does not include the variation you would see with different test data.

If fewer than two seeds can be paired, or the row counts are unknown, **no interval is made and the reason is written down.** The hypothesis then stays undecided.

### Findings and features

What you learn from the data, and the features you make from it, show up in the Data tab.

```python
f = mlgraph.finding("area error has a long right tail", "Skew is 5.4. A log brings it to 1.5.",
                    dataset="churn", columns=["area error"], rows="train", n_rows=len(X_train),
                    chart={"type": "hist", "caption": "Rows per range", "x": edges, "series": [{"y": counts}]})
x = mlgraph.feature("Log of area error", "log(1 + value / median)", dataset="churn", findings=[f])

with mlgraph.run(..., parent="exp-001", adds=[x]) as run:
    ...
```

- **State the conclusion in the title**, not the task. "area error has a long right tail" says more than "Check distributions".
- **Say which rows you looked at.** Use `rows="train"` if you only looked at training rows and `rows="all"` if you also saw test rows. Scores of features chosen from test rows may look better than they are, and the screen says so.
- **A feature's effect is computed, not written.** It comes from experiments that added it (`adds`) or took it out (`removes`), compared with their `parent`. If a run changed something else too, the effect stays unclear.
- **A feature can come from several findings**, or from none if you give a reason in `why`.
- **Charts hold summary numbers, not raw data.** Limits keep a full dataset out: for example 40 bars, 60 histogram ranges, or 600 points.

| Chart `type` | What it needs |
|---|---|
| `bar`, `dots` | `x` names, `series` with one value per name. `dots` can use `log` |
| `line` | `x` numbers or names in order, `series` |
| `hist` | `x` range edges (one more than the bars), `series` with counts |
| `heatmap` | `x`, `y`, `values` by row, and optional `counts` |
| `scatter` | `series`, each with its own `x` and `y` |

Every chart needs a `caption`. `x_label` and `y_label` are optional.

A record file made before this feature is converted the first time you save a finding or feature. A copy of the old file stays next to it as `ontology-v1.db`. After that, older versions of MLGraph cannot open the file.

### Layers

| Model | What is read |
|---|---|
| scikit-learn, and LightGBM or others with the same interface | Pipeline steps, settings changed from their defaults, column counts, neural network layers, tree count and depth |
| PyTorch | Type and size of every layer. With `sample`, also input and output sizes and how many times a layer is reused |
| Anything else | Pass it yourself, such as `structure=[{"name": "enc", "type": "Dense", "in": 30, "out": 16}]` |

With `sample`, the model runs once. Gradients and dropout are off during that run, and the training state is restored afterwards. Identical layers in a row are grouped with a count. Keras models are not read automatically yet.

## When the work is stuck in one direction

Every changed setting belongs to a direction: features, preprocessing, representation, data balance, model type, model settings, loss, ensembles, post-processing or validation. MLGraph reads it from the name of the setting, and from the features a run added or removed.

It speaks up when at least five runs in a row, or four out of five, changed only one direction and none of them clearly beat the best score so far. Changing `lr`, then `depth`, then `dropout` counts as one direction. A run that is better only than a worse parent does not count as progress.

- Your AI sees it at the top of `overview`, and right after recording a run. It is asked to propose something in another direction and to check with you.
- You see it on the Summary and Next experiments screens, with the directions not tried yet.
- It stops asking once a proposal in another direction exists, even if you put that proposal on hold. If you want to keep going, just say so.

A setting with an unusual name, such as `tau`, is listed as unknown instead of being guessed. "Not tried" means only that the record shows no such change. Changes made in code but not in `config` cannot be seen.

## Tools your AI uses

| Tool | What it does |
|---|---|
| `open_project` | Switches project, or sets it when the open folder is unknown |
| `overview` | Project rules, best score per dataset, settings tried, hypotheses, conclusions, your opinions, open proposals and gaps |
| `search_experiments` | Finds runs by changed setting, used setting, score, verdict, overfitting and more |
| `get_experiment` | Scores by seed, reading, layers, and texts that cite this run |
| `compare_experiments` | Compares scores, settings and layers of any two runs |
| `record_experiment` | Copies in an experiment that already finished, with or without a score |
| `link_experiments` | Connects two recorded experiments by something other than a score comparison, such as motivation or a borrowed method |
| `search_findings` | Findings about the data, the features made from them and whether they helped |
| `add_finding`, `add_feature` | Something learned from the data, with a chart, and a feature to build from it |
| `link_feature` | Says which feature a recorded run added or removed |
| `add_interpretation` | One run's reading: one line and a longer text |
| `write_summary` | Sums up one dataset: what helped, what hurt, what had no effect, what is still unknown. Shown first on the screen |
| `add_hypothesis`, `add_lesson`, `add_proposal` | Hypotheses, conclusions and next steps, with the direction each step takes |
| `add_rule`, `end_rule` | Something you want kept across the whole project, and one you no longer want kept |
| `add_decision` | What you decided after seeing one experiment, and the next experiment it leads to |
| `add_user_opinion` | Any other comment you made in the conversation |
| `search_wiki`, `read_wiki_page` | Finds and reads wiki pages |
| `save_wiki_evidence` | Saves something useful to other projects as evidence |
| `write_wiki_page` | Merges evidence into a topic page |
| `check_wiki_evidence` | Records whether evidence from another project also held here |

These rules keep facts and interpretation apart.

- Scores from training code and scores copied in by an AI are marked differently. MLGraph cannot tell whether a copied score is correct.
- The server computes differences, intervals and verdicts. An AI cannot write a verdict.
- An AI cannot write whether a feature helped. That comes from the experiments that added or removed it.
- Conclusions and proposals are saved only with an experiment that has a result. A conclusion about a hypothesis must cite every experiment that tested it.
- Readings are marked as AI-written. A new reading replaces the old one, which stays in the history. Deleting an experiment deletes its readings too.
- Experiments without a reading appear as gaps in `overview`, except those without a score, whose finding is already a text. The server cannot tell whether a reading is correct.
- The AI gets no tool to edit or delete. A replaced or retired rule stays in the history. Remove a wrong record yourself with `mlgraph remove <id>`, and a wrong link with `mlgraph unlink <id> <kind> <earlier id>`.

Whether `add_rule`, `add_decision` and `add_user_opinion` hold only what you really said depends on the AI following its instructions. It is safer to have the app ask you before each write.

## Wiki

Each project has its own experiment record. What is useful beyond one project goes into the wiki. It follows [Karpathy's LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f): the connected AI writes pages by topic, such as "Scaling" or "Combining models", and updates them as new evidence arrives. It needs no extra model key.

| Layer | Contents |
|---|---|
| Evidence (`K-1`, `K-2` …) | An insight, a method or a fact, with its project, experiment ids and results, the conditions it holds under, and results from other projects |
| Page | Markdown written from the evidence. Sentences cite evidence with `[K-1]` and link to other pages with `[[Regularization]]` |

Everything is in `~/.mlgraph/shared.db` in your user folder and shared by all connected projects. Change the location with the `MLGRAPH_HOME` environment variable.

- **A sentence without evidence is not saved.** Unchecked statements may only go on lines starting with `>`. The server cannot tell whether a sentence means the same as its evidence.
- **Nothing is overwritten unseen.** A write is refused if the page changed since it was read. It is also refused if earlier evidence goes missing, unless that is stated as intended.
- **Every version is kept.** You can see who changed what, from which project, and restore it.
- **It points out what needs work:** pages whose evidence changed or was deleted, pages missing a new check result, links to pages that do not exist, and evidence not yet on any page.
- A test in another project is recorded as holds, fails or unclear. An AI cannot change evidence left by another project or by you.

Pages do not update by themselves. They change only when your AI calls these tools while working. You can also just say "Tidy up the wiki."

| Command | What it does |
|---|---|
| `mlgraph wiki [text]` | Finds pages. Without text, shows the index and what needs work |
| `mlgraph wiki --read Scaling` | Reads a page with its evidence and history. Add `--version 2` for an older version |
| `mlgraph wiki --restore Scaling --version 2` | Goes back to version 2. The current version is kept too |
| `mlgraph wiki --export folder` | Writes Markdown files. Editing them does not change the wiki |
| `mlgraph wiki --remove K-3` | Deletes evidence or a page. This cannot be undone |
| `mlgraph share off` | Stops this project from writing to the wiki. What is already there stays |

The AI is told not to include customer names or raw data, but the server cannot check the contents. For a confidential project, `share off` is safer. Search works on overlapping characters, so it may miss text that means the same in different words. That is why the AI also sees the full index.

## Try it

This creates a folder with 29 demo experiments, 10 findings and 12 features. Add `--ko` for Korean notes.

```bash
python examples/import_demo.py path/to/mlgraph-demo
mlgraph ui --project path/to/mlgraph-demo
```

Open the folder in your AI app and you can ask about the record right away.

There is a PyTorch example in [examples/quickstart_torch.py](../examples/quickstart_torch.py).
