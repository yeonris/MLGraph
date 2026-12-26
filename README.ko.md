<div align="center">

# MLGraph

**무엇을 왜 시도했고 무엇을 배웠는지 기억합니다.**

학습 코드와 AI 앱, 사람이 함께 쓰는 머신러닝 실험 기록입니다. 기록은 내 컴퓨터에 저장됩니다.

[English](README.md) · **한국어**

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQLite-local-003B57?logo=sqlite&logoColor=white)](https://sqlite.org/)
[![MCP](https://img.shields.io/badge/MCP-25_tools-111111?logo=modelcontextprotocol&logoColor=white)](https://modelcontextprotocol.io/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-supported-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-supported-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![JavaScript](https://img.shields.io/badge/JavaScript-no_build-F7DF1E?logo=javascript&logoColor=black)](knowledge/mlgraph/ui)
[![License: MIT](https://img.shields.io/badge/License-MIT-green)](LICENSE)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/ko/summary-dark.png">
  <img src="docs/images/ko/summary.png" alt="요약 화면: 최고 모델, 오른 것, 떨어진 것, 최고 점수가 바뀐 과정" width="100%">
</picture>

</div>

## 만든 이유

실험 추적 도구에는 점수가 남습니다. 하지만 왜 그렇게 했는지는 대화와 노트북에 흩어져서 같은 시도를 되풀이하기 쉽습니다. MLGraph는 둘을 함께 기록합니다. 학습 코드가 결과를 남기고, AI가 그 기록을 읽어 해석을 덧붙이고, 사람은 브라우저에서 전체 흐름을 봅니다.

작업은 원래 쓰던 곳에서 합니다. 학습 코드와 Claude Code, Claude Desktop, Codex를 그대로 쓰면 됩니다.

## 기능

- **점수와 함께 바꾼 것을 기록합니다.** 앞 실험과 비교해 어떤 설정이 바뀌었는지 찾습니다.
- **근거가 있을 때만 나아졌다고 합니다.** 같은 시드끼리 짝지어 95% 구간으로 판정합니다. AI는 판정을 써 넣을 수 없습니다.
- **가설과 근거를 잇습니다.** 가설마다 시험한 실험에 따라 지지, 반박, 판단 불가로 표시합니다.
- **데이터 분석을 점수까지 잇습니다.** 알게 된 것, 그것으로 만든 피처, 점수가 올랐는지를 이어 보여줍니다. 효과는 손으로 적지 않고 실험에서 계산합니다.
- **모델 안에서 달라진 곳을 보여줍니다.** scikit-learn과 PyTorch 모델의 층을 읽어 나란히 비교합니다.
- **여러 프로젝트의 Wiki를 만듭니다.** AI가 기록된 근거로 주제별 문서를 쓰고, 모든 문장에 출처를 답니다.
- **한곳만 파고 있으면 알려 줍니다.** 최근 실험이 같은 것만 바꾸고 최고 기록을 넘지 못하면, 안 해 본 방향을 보여 주고 AI가 다른 길을 찾게 합니다.
- **사용자가 정한 것을 기억합니다.** 실험을 보고 다음에 무엇을 할지, 프로젝트 전체에서 무엇을 지킬지 적어 둡니다. 새 대화를 시작한 AI도 규칙부터 읽습니다.

## 화면

<table>
<tr>
<td colspan="2"><img src="docs/images/ko/data.png" alt="데이터에서 알게 된 것과 차트, 그것으로 만든 피처"><br><b>데이터</b><br>분석해서 알게 된 것, 그것으로 만든 피처, 점수가 올랐는지를 봅니다.</td>
</tr>
<tr>
<td width="50%"><img src="docs/images/ko/runs.png" alt="실험 그래프"><br><b>실험</b><br>실험이 어디서 갈라졌고 도움이 됐는지 봅니다.</td>
<td width="50%"><img src="docs/images/ko/detail.png" alt="실험 상세"><br><b>실험 상세</b><br>한 일, 결과, AI의 해석과 내가 정한 다음 일입니다.</td>
</tr>
<tr>
<td><img src="docs/images/ko/model.png" alt="앞 실험과 겹쳐 본 모델 구조"><br><b>모델 구조</b><br>앞 모델과 어디서 달라졌는지 봅니다.</td>
<td><img src="docs/images/ko/compare.png" alt="두 실험 비교"><br><b>비교</b><br>아무 두 실험의 시드별 점수와 차이의 구간입니다.</td>
</tr>
<tr>
<td><img src="docs/images/ko/hypotheses.png" alt="가설과 판정"><br><b>가설</b><br>맞은 것, 틀린 것, 아직 모르는 것입니다.</td>
<td><img src="docs/images/ko/ontology.png" alt="온톨로지 연결망"><br><b>온톨로지</b><br>발견, 피처, 가설, 실험, 결론이 이어진 모습입니다.</td>
</tr>
<tr>
<td><img src="docs/images/ko/next.png" alt="다음 실험 제안"><br><b>다음 실험</b><br>해 본 방향과 안 해 본 방향을 보고, 근거가 붙은 제안과 실험 전인 피처를 실행하거나 보류하고, 직접 추가합니다.</td>
<td><img src="docs/images/ko/wiki.png" alt="출처가 달린 Wiki 문서"><br><b>Wiki</b><br>배운 것을 주제별로 모으고 출처와 변경 기록을 남깁니다.</td>
</tr>
</table>

<sub>사진은 아래 예시 프로젝트의 화면입니다. 점수는 scikit-learn의 공개 데이터로 실제로 돌린 결과이고, 해석과 Wiki 문서는 AI가 썼습니다. 프로젝트 규칙과 결정은 보기로 지어낸 것입니다. Wiki 문서는 예시에 들어 있지 않습니다.</sub>

## 시작하기

Python 3.11 이상이 필요합니다.

```bash
git clone https://github.com/yeonris/MLGraph.git
cd MLGraph/knowledge
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
python -m pip install -e ".[mcp]"
```

**1. 예시로 둘러보기.** 실험 29개, 데이터에서 알게 된 것 10개, 피처 12개가 든 폴더를 만듭니다. `--ko`를 붙이면 해석이 한국어로 들어갑니다.

```bash
python examples/import_demo.py path/to/mlgraph-demo --ko
mlgraph ui --project path/to/mlgraph-demo
```

**2. AI 앱에 연결하기.** 컴퓨터마다 한 번이면 됩니다.

```bash
mlgraph connect
```

앱을 다시 열고 프로젝트 폴더에서 "이 프로젝트의 실험을 MLGraph에 기록해 줘"라고 말합니다.

**3. 학습 코드에서 기록하기.**

```python
import mlgraph

with mlgraph.run(dataset="churn", metric="auc", config=config, parent="exp-001",
                 n_train=len(X_train), n_test=len(X_test)) as run:
    for seed in range(5):
        run.score(seed, test=..., train=...)
    run.model(model)
```

데이터를 분석해 알게 된 것과 피처는 `mlgraph.finding`과 `mlgraph.feature`로 기록합니다.

자세한 사용법은 [사용 설명서](knowledge/mlgraph/README.ko.md)에 있습니다.

## 동작 방식

```mermaid
flowchart LR
    T["학습 코드, 분석 코드"] -- "점수, 설정, 층 구조, 발견" --> O[("프로젝트 기록<br/>.mlgraph/ontology.db")]
    A["AI 앱<br/>Claude Code, Claude Desktop, Codex"] <-- "MCP" --> O
    A <-- "MCP" --> W[("함께 쓰는 Wiki<br/>~/.mlgraph/shared.db")]
    O --> U["브라우저 화면<br/>mlgraph ui"]
    W --> U
    U -- "규칙, 결정" --> O
```

기록은 노드 9종과 관계 21종으로 된 온톨로지입니다. 규칙은 데이터베이스가 지키므로, 누가 쓰든 근거 실험이 없는 결론은 저장되지 않습니다.

## 기술 스택

| 부분 | 쓴 것 |
|---|---|
| 기록 | Python, SQLite |
| 통계 | NumPy, SciPy(시드끼리 짝지은 비교, 보정한 95% 구간) |
| AI 연결 | [Model Context Protocol](https://modelcontextprotocol.io/), 공식 Python SDK |
| 모델 읽기 | scikit-learn, PyTorch(선택) |
| 화면 | JavaScript, SVG, CSS와 Python 내장 웹 서버. 프레임워크, 빌드 과정, CDN 없음 |
| 테스트 | pytest |

## 데이터 저장

기록은 내 컴퓨터에만 저장합니다. MLGraph는 기록을 어디에도 보내지 않고, 화면도 내 컴퓨터에서만 열립니다. 다만 연결한 AI 앱은 읽은 내용을 그 앱의 AI 서비스로 보냅니다.

## 폴더

| 폴더 | 내용 |
|---|---|
| [`knowledge/mlgraph`](knowledge/mlgraph) | 기록, MCP 서버, 명령줄, 화면 |
| [`knowledge/mlgraph_knowledge`](knowledge/mlgraph_knowledge) | 기록 저장소, 온톨로지와 LLM Wiki와 GraphRAG 비교 시험([결과](knowledge/README.ko.md)) |
| [`knowledge/examples`](knowledge/examples) | 예시 프로젝트와 PyTorch 예시 |
| [`prototype`](prototype) | 초기 화면 시안 |

## 현재 상태

초기 버전(0.1.0)이라 저장 형식과 명령이 바뀔 수 있습니다.

- 화면은 영어와 한국어로 볼 수 있습니다. 명령줄과 도구의 메시지, 코드 주석은 아직 한국어입니다.
- Keras 모델의 층은 아직 자동으로 읽지 못합니다. 직접 적어 넣을 수 있습니다.

## 라이선스

[MIT](LICENSE)
