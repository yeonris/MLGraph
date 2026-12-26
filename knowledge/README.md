# Ontology, LLM wiki or GraphRAG?

**English** · [한국어](README.ko.md)

> To record experiments and connect your AI app, see the [user guide](mlgraph/README.md). This page is about the study that decided how MLGraph stores its records.

We applied an ontology, an LLM wiki and GraphRAG to the same experiment records and compared which questions each one answers well. Each can be switched on or off, and results are recorded separately.

## Conclusion

| Option | Recommendation | Reason |
|---|---|---|
| Ontology | Source of truth and default way to query | Returned only the experiments needed, in the least text, and blocks unsupported claims when saving |
| LLM wiki | Readable text generated from the ontology | Finds things well when an LLM picks the pages, but takes about 10 times as much reading as an ontology query (about 3 times when the vocabulary list for choosing conditions is counted) |
| GraphRAG | Off for now | Did not add anything to ontology queries in this test |

Of the roles we first proposed (ontology as the source, wiki for reading, GraphRAG for search), the first two are worth keeping. For search, **letting an LLM turn the question into ontology conditions** is a better first choice than GraphRAG. If long texts that do not fit the schema pile up, such as meeting notes or papers, GraphRAG should be compared again.

With around 30 experiments, giving the LLM the whole record (about 6,300 characters) also works well. A search layer only pays off once there is much more.

## Results

29 experiments and 20 questions, including 2 whose answer is not in the record. The correct evidence was fixed in advance as experiment ids.

| Method | Chosen by | Evidence recall (95% interval) | Precision | Context size (characters) | Declined when there was no answer |
|---|---|---|---|---|---|
| Ontology query | Rules | 0.92 (0.78–1.00) | 0.86 | 676 | 2/2 |
| LLM wiki | Rules | 0.59 (0.39–0.78) | 0.44 | 6,020 | 1/2 |
| GraphRAG | Rules | 0.79 (0.60–0.94) | 0.50 | 1,329 | 1/2 |
| Ontology query | LLM | 0.93 (0.82–1.00) | 0.98 | 610 | 2/2 |
| LLM wiki | LLM | 0.99 (0.96–1.00) | 0.73 | 5,927 | 2/2 |
| GraphRAG | LLM | 0.96 (0.89–1.00) | 0.57 | 1,450 | 2/2 |
| Reference: text search only | Rules | 0.72 (0.53–0.89) | 0.53 | 657 | 1/2 |
| Reference: the whole record | None | 1.00 | 0.09 | 6,255 | 0/2 |

- **When an LLM chooses, no difference in recall is confirmed.** Every 95% interval between the three methods includes or touches 0. What remains is precision and context size.
- **The wiki depends heavily on who picks the pages.** Word search could not choose well from titles and one-line summaries.
- **The ontology is weak on conditions outside its schema.** It could not express "runs above R² 0.45" (a threshold) or "runs that used an autoencoder" (a setting in use, not a changed one). This was left as it was, because the comparison was already done.
- **There is little evidence that the graph beats text search.** The recall difference is +0.07 (-0.17 to +0.31). It helped on questions that go from an assumption to experiments, but there were only 2 of those.
- **Adding GraphRAG as a fallback for the ontology improved no question** (0 of 18).
- **Derived data goes stale.** After adding 9 new experiments without a refresh, recall fell from 0.59 to 0.43 for the wiki and from 0.79 to 0.55 for GraphRAG. The wiki check found 33 problems at that point and 0 after a refresh.

Results by question type and by question are in [output/comparison.md](output/comparison.md) (Korean).

### How far to trust this

- A separate agent wrote the questions from the experiment facts alone, without seeing the search code. They are not questions real people asked.
- The final evaluation is the second round. The first gave the wiki 0.00 and GraphRAG 0.11, because a bug filtered out nearly every document for long questions. We fixed it and evaluated again with new questions. The [first results](docs/round1-first-run.md) (Korean) are kept unchanged. Both times, the commit that fixed the search method comes before the commit that added the questions.
- "Chosen by LLM" replays choices that a Claude Opus subagent made once, saved in a [file](mlgraph_knowledge/questions/round2_llm.json). The agent had already seen the wiki index when it chose ontology conditions and search terms, so those two scores may be slightly high.
- To choose ontology conditions or GraphRAG terms, the LLM reads another 1,406 characters of instructions and vocabulary. The table leaves this out. That list does not grow with more experiments, but the wiki index does.
- Only the ability to find evidence was measured, not answer quality. The wiki text and lessons were written by rules, so whether an LLM-written wiki reads better is not known.
- There are only 20 questions and 2 datasets. Treat results by type as a tendency.

## Run it

You need Python 3.11 or later. Run these in the `knowledge/` folder.

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
python -m pip install -e ".[test]"
python -m mlgraph_knowledge all
python -m pytest
```

`all` runs the experiments, stores the ontology, builds the wiki and index, and compares them. It took about 15 seconds on a 12-core PC.

The study's search rules and questions are in Korean, so ask in Korean.

```bash
python -m mlgraph_knowledge ask "잠재 차원을 늘려 효과가 있었나?" --layers ontology,graphrag    # Did more latent dimensions help?
python -m mlgraph_knowledge note "표준화는 기본으로 켜 두자" --evidence bc-02 db-02 --about h-scale-linear    # Keep scaling on by default
python -m mlgraph_knowledge refresh
python -m mlgraph_knowledge lint
python -m mlgraph_knowledge history --layer wiki
```

`all` stops if there are human opinions or hand-edited wiki pages. Use `all --force` to delete them and start over.

## Experiment records

29 real experiments ran on two datasets built into scikit-learn, with 20 seeds each. Each one changes one setting from its parent and tests one hypothesis. The verdicts are 6 supported, 12 refuted and 9 undecided, plus 2 baselines. Runs that stopped with an error, such as latent dimension 40, are kept with the error. Scores by seed are in [output/records.json](output/records.json).

Verdicts use a 95% confidence interval corrected for training data that overlaps between repeated splits (Nadeau and Bengio's method). Differences below 0.01 macro F1 or 0.02 R² count as too small to matter. So "refuted" does not mean harmful. It means **the expected effect did not appear at a meaningful size**. There is no correction for testing several hypotheses at once.

## Schema

One SQLite file holds 9 node types and 21 relations. The definitions are in [schema.py](mlgraph_knowledge/schema.py) and the rules in [store.py](mlgraph_knowledge/store.py).

| Node | Meaning | Source |
|---|---|---|
| experiment, change, result | An experiment, a setting change, a result | Measured facts only (measured) |
| hypothesis, assumption | A hypothesis or assumption. Not yet tested, so it may stand without evidence | rule, llm, human |
| finding, feature | Something learned from the data, and a feature to build. Not in the comparison test records | llm, human |
| lesson, proposal | A conclusion or a next step. Must have a supporting experiment | rule, llm, human |

| Relation | Direction |
|---|---|
| tests, applies, produced, compared_to | Experiment → hypothesis, change, result, compared experiment |
| supports, refutes, inconclusive | Result → hypothesis |
| assumes | Hypothesis → assumption |
| evidence | Lesson, proposal → supporting experiment |
| about, supersedes | Lesson → its hypothesis, the earlier lesson. A finding can also supersede an earlier finding |
| leads_to | Lesson → proposal → experiment |
| observed_in, derived_from | Finding → experiment it came from, feature → finding behind it |
| adds, removes | Experiment → feature it added or removed |
| builds_on, motivated_by, borrows_from, audits, refers_to | Experiment → earlier experiment. No scores are compared, and the comparison test records contain none |

Database triggers and constraints enforce these rules, so writing SQL directly cannot break them.

- A lesson or proposal that does not cite an experiment with a result is not saved. The last piece of evidence cannot be deleted.
- Supports and refutes come only from the result of an experiment that tested the hypothesis and finished normally.
- Text from an LLM or a person cannot be stored as a measured fact.
- Saved nodes are not edited. A new lesson replaces the old one, which stays in the history.

## The three methods

| Method | What it builds | How it answers |
|---|---|---|
| Ontology | `ontology.db` (the source) | Turns the question into conditions such as setting, model or verdict, and looks them up |
| LLM wiki | `wiki/` Markdown | Reads the index, picks up to 3 pages and reads them whole |
| GraphRAG | `graphrag.db` | Starts from nodes found by text search and collects neighbors along relations |

Turning ontology queries off keeps the source file. The wiki and GraphRAG answer from their own files only, so they work without the others. No separate graph database is used, and none was needed at this size. The wiki follows [Karpathy's LLM Wiki pattern](https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f) and ends every sentence with a link to its experiment. GraphRAG covers neighbor search only, without community summaries or embedding search.

## Using an LLM

The default is rule-based (`rule:v1`) and needs no key. Every lesson and page shows who wrote it. To change the provider, implement one method, `run(task, payload)`, in [llm.py](mlgraph_knowledge/llm.py).

To use Claude, install the SDK with `pip install -e ".[claude]"`, set the `ANTHROPIC_API_KEY` environment variable, and put `--llm claude --allow-paid` before the command name. Every call costs money. The request format was tested only with fake responses, and **the real API has not been called yet.**
