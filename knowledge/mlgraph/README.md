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
| Agree or disagree with a verdict, with a comment | Your opinion in `overview` |
| Run or hold a proposal, with a note | Proposals to do first, and ones not to suggest again |
| Add your own next experiment, or combine two runs | A proposal you chose |
| Add wiki evidence, restore a page, turn wiki writing off | Applied to the wiki right away |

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
- **For an experiment without a score, call `run.finding("what you learned")` instead of `run.score`.** Data analysis and audits belong here. It is marked "no score" and left out of comparisons and best scores. You can omit `metric`.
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

### Layers

| Model | What is read |
|---|---|
| scikit-learn, and LightGBM or others with the same interface | Pipeline steps, settings changed from their defaults, column counts, neural network layers, tree count and depth |
| PyTorch | Type and size of every layer. With `sample`, also input and output sizes and how many times a layer is reused |
| Anything else | Pass it yourself, such as `structure=[{"name": "enc", "type": "Dense", "in": 30, "out": 16}]` |

With `sample`, the model runs once. Gradients and dropout are off during that run, and the training state is restored afterwards. Identical layers in a row are grouped with a count. Keras models are not read automatically yet.

## Tools your AI uses

| Tool | What it does |
|---|---|
| `open_project` | Switches project, or sets it when the open folder is unknown |
| `overview` | Best score per dataset, settings tried, hypotheses, conclusions, your opinions, open proposals and gaps |
| `search_experiments` | Finds runs by changed setting, used setting, score, verdict, overfitting and more |
| `get_experiment` | Scores by seed, reading, layers, and texts that cite this run |
| `compare_experiments` | Compares scores, settings and layers of any two runs |
| `record_experiment` | Copies in an experiment that already finished, with or without a score |
| `link_experiments` | Connects two recorded experiments by something other than a score comparison, such as motivation or a borrowed method |
| `add_interpretation` | One run's reading: one line and a longer text |
| `write_summary` | Sums up one dataset: what helped, what hurt, what had no effect, what is still unknown. Shown first on the screen |
| `add_hypothesis`, `add_lesson`, `add_proposal` | Hypotheses, conclusions and next steps |
| `add_user_opinion` | Something you said in the conversation |
| `search_wiki`, `read_wiki_page` | Finds and reads wiki pages |
| `save_wiki_evidence` | Saves something useful to other projects as evidence |
| `write_wiki_page` | Merges evidence into a topic page |
| `check_wiki_evidence` | Records whether evidence from another project also held here |

These rules keep facts and interpretation apart.

- Scores from training code and scores copied in by an AI are marked differently. MLGraph cannot tell whether a copied score is correct.
- The server computes differences, intervals and verdicts. An AI cannot write a verdict.
- Conclusions and proposals are saved only with an experiment that has a result. A conclusion about a hypothesis must cite every experiment that tested it.
- Readings are marked as AI-written. A new reading replaces the old one, which stays in the history. Deleting an experiment deletes its readings too.
- Experiments without a reading appear as gaps in `overview`, except those without a score, whose finding is already a text. The server cannot tell whether a reading is correct.
- The AI gets no tool to edit or delete. Remove a wrong record yourself with `mlgraph remove <id>`, and a wrong link with `mlgraph unlink <id> <kind> <earlier id>`.

Whether `add_user_opinion` holds only what you really said depends on the AI following its instructions. It is safer to have the app ask you before each write.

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

This creates a folder with 29 demo experiments. Add `--ko` for Korean notes.

```bash
python examples/import_demo.py path/to/mlgraph-demo
mlgraph ui --project path/to/mlgraph-demo
```

Open the folder in your AI app and you can ask about the record right away.

There is a PyTorch example in [examples/quickstart_torch.py](../examples/quickstart_torch.py).
