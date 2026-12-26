/* 영어 화면. 화면이 만든 글만 옮기고, 사람이나 AI가 기록한 글은 쓴 언어 그대로 둔다 */
const HAN = /[가-힣]/;
const EN = Object.fromEntries(`요약|Summary
실험|Experiments
모델 구조|Model structure
비교|Compare
가설|Hypotheses
온톨로지|Ontology
데이터|Data
목록|List
펼치기|Expand
접기|Collapse
상태|Status
본 열|Columns used
계산한 행|Rows used
비교한 실험|Compared with
실험 그래프에서 보기|See in the graph
위치|Location
발견|Findings
피처|Features
만든 피처와 결과|Features made and results
아직 안 만든 피처|Features not made yet
안 만든 피처|Not made yet
아직 만든 피처가 없어 효과를 모릅니다.|No feature uses this yet, so its effect is unknown.
다음 실험에 넣기|Add to next experiments
이유와 결과|Why and what happened
만드는 방법|How
열|Columns
효과 있음|Helped
함께 넣음|added together
자세히 보기|Open
데이터에서 보기|Show in Data
이유가 된 발견|Finding behind it
로그 변환|Log transform
최댓값 열만|Worst columns only
최댓값 열만 사용|Worst columns only
크기 × 오목점|Size × points
크기 × 오목점 추가|Add size × concave points
최댓값 / 평균|Worst / mean
최댓값 / 평균 추가|Add worst / mean
BMI × 혈압|BMI × blood pressure
BMI × 혈압 추가|Add BMI × blood pressure
나이 × 성별|Age × sex
나이 × 성별 추가|Add age × sex
곱한 열 두 개|Two product columns
곱한 열 두 개 추가|Add two product columns
s1 제거|Drop s1
PCA 압축|PCA
값의 순서는 그대로|order kept
평균과 편차 20열을 뺌|drops 20 mean and error columns
곱한 열 하나 추가|adds one product
나눈 열 10개 추가|adds 10 ratios
한 열을 뺌|drops one column
BMI × 혈압, 나이 × 성별|BMI × BP, age × sex
다음 실험|Next experiments
Wiki|Wiki
설정|Settings
메뉴 접기|Collapse menu
프로젝트|Project
화면|Display
새 프로젝트|New project
따로 추가하지 않아도 됩니다. AI 앱에서 폴더를 열고 실험을 기록하면 이 목록에 나타납니다.|There is nothing to add by hand. Open a folder in your AI app, record an experiment, and it shows up in this list.
AI 앱에서 프로젝트 폴더를 엽니다|Open the project folder in your AI app
Claude Desktop의 Code 탭, Claude Code, Codex|The Code tab in Claude Desktop, Claude Code, or Codex
이렇게 말합니다|Say this
이 프로젝트의 실험을 MLGraph에 기록해 줘|Record this project's experiments in MLGraph
첫 실험이 기록되면 끝입니다|Done once the first experiment is recorded
폴더 이름이 프로젝트 이름이 됩니다|The folder name becomes the project name
처음 쓰는 컴퓨터라면|First time on this computer
터미널에서 한 번만 실행합니다. 이후에는 모든 폴더에서 쓸 수 있습니다.|Run this once in a terminal. After that it works in every folder.
Claude Desktop의 Code 탭도 함께 연결됩니다|Also connects the Code tab in Claude Desktop
Claude Desktop 채팅|Claude Desktop chat
연결은 터미널에서 합니다. 이 화면은 상태만 보여 줍니다.|You connect from a terminal; this screen only shows the state.
연결하기|Connect
확인하기|Check
문서|Pages
근거 추가|Add evidence
맞는 문서가 없습니다.|No page matches.
정리 전 근거|Not filed yet
다음에 AI가 알맞은 문서에 합칩니다.|Your AI will merge it into the right page next time.
근거가 나온 프로젝트|Evidence came from
이어진 문서|Linked pages
AI가 정리함|Written by AI
변경 기록|History
지금 판 보기|Show current version
이 판으로 되돌리기|Restore this version
내가 고침|Edited by you
쓰인 문서|Used in
아직 없습니다. 다음에 AI가 알맞은 문서에 합칩니다.|None yet. Your AI will merge it into the right page next time.
Wiki에 근거 추가|Add evidence to the wiki
근거로 저장됩니다. 문서는 다음에 AI가 고칩니다.|This is saved as evidence. Your AI updates the page next time.
이 프로젝트에서 Wiki에 쓰기|Write to the wiki from this project
끄면 AI가 새 근거나 문서를 저장하지 않습니다. 읽을 수는 있습니다|When off, your AI saves no new evidence or pages. It can still read them
이 프로젝트는 Wiki에 쓰지 않도록 정해져 있습니다|This project is set not to write to the wiki
근거로 저장했습니다|Saved as evidence
되돌렸습니다. 이전 판도 남아 있습니다|Restored. The earlier versions are still there
근거와 확인 결과|Evidence and checks
확인 전|Not checked yet
닫기|Close
유방암 분류|Breast cancer
당뇨 진행 예측|Diabetes progression
AI 해석|AI reading
최고 모델|Best model
오른 것|What helped
떨어진 것|What hurt
효과 없던 것|No effect
아직 모르는 것|Still unknown
최고 점수가 바뀐 과정|How the best score moved
변경별 점수 차이|Score change by experiment
바로 앞 실험과 비교|Compared with the previous experiment
변경별 점수 차이바로 앞 실험과 비교|Score change by experiment, compared with the previous one
확실한 개선|Clear gain
평균만 최고|Best mean only, unclear
최고를 넘지 못함|Did not set a new best
확실한 차이만 보기|Show clear differences only
60 / 40 분할|60 / 40 split
두 모델 비교|Compare the two
추가|Add
복사|Copy
인사이트|Insight
방법론|Method
정보|Info
다른 곳에서 확인 전|Not checked elsewhere yet
내용|What
맞는 조건|Holds when
나온 곳|Came from
직접 적음|Written by hand
다른 프로젝트에서 확인|Checked in other projects
아직 없습니다.|Nothing yet.
맞음|Holds
맞지 않음|Does not hold
여기서 나옴|Came from here
여기서도 맞음|Holds here too
여기서는 판단 불가|Unclear here
여기서는 맞지 않음|Does not hold here
다음 실험에 넣음|Added to next experiments
맞는 글이 없습니다.|Nothing matches.
연결|Links
전체|All
Wiki에서 찾기|Search the wiki
색|Theme
화이트|White
블랙|Black
시스템|System
언어|Language
이미 기록된 글은 쓴 언어 그대로 보입니다|Recorded text stays in the language it was written in
한국어|한국어
마우스 휠|Mouse wheel
끌면 언제나 이동합니다|Dragging always moves the view
확대, 축소|Zoom
이동|Move
연결 상태|Connections
예시|Example
연결됨|Connected
연결 안 함|Not connected
AI 모델|AI model
연결한 앱에서 고른 모델을 그대로 씁니다. MLGraph에는 모델 키를 넣지 않습니다|Uses the model you picked in the connected app. MLGraph needs no model key
켬|On
끔|Off
열기|Open
보는 중|Open now
그래프|Graph
다음 제안|Proposals
악화, 실패|Worse, failed
불분명, 차이 없음|Unclear, no difference
합친 실험|Combined
확대와 축소|Zoom controls
축소|Zoom out
확대|Zoom in
전체 보기|Fit all
앞 실험|Previous
한 줄 설명|In one line
개선|Improved
악화|Worse
차이 없음|No difference
불분명|Unclear
실패|Failed
기준|Baseline
새 기준|New baseline
지지|Supported
반박|Refuted
판단 불가|Undecided
기준 모델|Baseline model
새 기준 모델|New baseline model
세 모델 다수결|3-model vote
다수결|Majority vote
표준화|Scaling
제곱한 열|Squared cols
겹치는 열 제거|Drop overlaps
클래스 가중치|Class weight
클래스 가중치 균형|Balance classes
규제 강도|Regularization
규제 α|Reg. α
압축|Compression
잠재 차원|Latent dims
트리 깊이|Tree depth
최대 깊이|Max depth
모델|Model
모델 종류|Model
인코더 종류|Encoder
제곱한 열 추가|Squared cols
분할|Split
합치기|Combine
전처리|Preprocessing
피처|Features
선형 모델|Linear model
랜덤 포레스트|Random forest
그래디언트 부스팅|Grad. boosting
오토인코더|Autoencoder
없음|none
압축 없음|none
제한 없음|no limit
균형|balanced
공통|Shared
바뀐 단계|Changed step
시험 데이터가 달라 직접 비교 불가|Different test data, not directly comparable
직접 비교 불가|Not directly comparable
세 예측 중 많은 쪽|The majority of three predictions
열 두 배|Twice the columns
굵은 선은 평균|Thick line is the mean
다른 설정|Other settings
같은 설정|Same settings
두 실험 합치기 제안|Propose combining these two
A와 B 바꾸기|Swap A and B
선형 모델 표준화|Scale linear
규제 강화|Stronger reg.
규제 완화|Weaker reg.
잠재 차원 늘리기|More latent dims
오토인코더로 압축|Autoencoder
트리 앙상블로 교체|Tree ensembles
트리에서 표준화 제거|Unscaled trees
kNN으로 교체|Try kNN
kNN 표준화|Scale kNN
RBF SVM으로 교체|Try RBF SVM
트리 깊이 제한|Limit tree depth
다른 분할에서 표준화|Scale, new split
세 모델 합치기|Combine three
연결망|Network
구조|Structure
전제|Assumption
변경|Change
결과|Result
결론|Conclusion
제안|Proposal
항목 찾기|Find an item
보이는 종류|Kinds shown
검증|tests
바꾼 설정|changes
측정|measures
판정|Verdict
근거|evidence
검증하는 가설|Hypothesis tested
검증한 실험|Tested by
이 전제를 쓰는 가설|Hypotheses using this
적용한 실험|Applied in
이어진 실험|Next experiments
지지하는 가설|Supports
지지하는 결과|Supported by
반박하는 가설|Refutes
반박하는 결과|Refuted by
판단 불가 가설|Undecided about
판단 불가 결과|Undecided results
근거 실험|Evidence
근거로 쓴 글|Cited in
대상 가설|About
다음|Next
대체한 이전 결론|Replaces
새 결론|Replaced by
상세 보기|Details
AI 지시문|Instructions for the AI
보류|Hold
진행|Go
직접 추가할 실험|Your own experiment
직접 추가|Add your own
삭제|Delete
한 일|What was done
해석|Reading
온톨로지에서 보기|Show in ontology
Wiki에 저장|Save to wiki
코드|Code
이전 실험|Previous experiment
비교 화면|Open comparison
합친 뒤 차이|Change after combining
출발점|Start
이어진 가설|Led to
내 의견|Your view
동의|Agree
동의 안 함|Disagree
의견|Comment
방법|How
이유|Why
비용|Cost
조건이나 의견|Conditions or comments
제목|Title
종류|Kind
저장|Save
예: 행이 수백 개인 정형 데이터|e.g. tabular data with a few hundred rows
복사했습니다|Copied
글을 선택했습니다. Ctrl+C로 복사하세요|Text selected. Press Ctrl+C to copy
실험 그래프에 합치기 제안을 넣었습니다|Added the proposal to the experiment graph
맞는 항목이 없습니다|Nothing matches
다음 실험에 넣었습니다|Added to next experiments
점수 없음|no score
표|Table
차이|Difference
실행|Run
오류|Error
A 우세|A is better
B 우세|B is better
서로 다른 실험을 고르세요.|Choose two different experiments.
직접 추가함|Added by you
합친 모델|Combined model
입력 열보다 많은 차원으로는 압축할 수 없어 실행이 멈췄습니다.|The run stopped because it cannot compress to more dims than there are input columns.
실행 실패|Run failed
예측 대상|Predicts
행|Rows
열|Columns
학습|Train
시험|Test
반복|Repeats
합친 실험|Combined
따로 학습하는 값|Values trained separately
학습하는 값|Trained values
인코더|Encoder
디코더|Decoder
활성 함수|Activation
학습률|Learning rate
최대 반복|Max iterations
가중치|Weights
트리|Trees
이웃|Neighbours
커널|Kernel
악성 / 양성|malignant / benign
1년 뒤 진행 정도|progression after one year
세 모델이 각각 예측하고 많은 쪽을 고름|Three models each predict, the majority wins
학습 행에서 상관 0.9 초과|correlation above 0.9 in the training rows
실행 없음|no runs
[할 일]|[To do]
[지지된 가설]|[Supported hypotheses]
[반박된 가설: 반복하지 말 것]|[Refuted hypotheses: do not repeat]
[사용자 의견]|[User's view]
예측을 합치는 방식(다수결이나 평균)을 정하고, 재료 중 가장 좋은 실험과 비교|Choose how to combine the predictions (vote or mean) and compare with the best part
[규칙]|[Rules]
- 한 번에 설정 하나만 변경, 같은 시드 20개로 비교|- Change one setting at a time and compare on the same 20 seeds
- Macro F1 0.01, R² 0.02보다 작은 차이는 개선으로 보지 않음|- Differences under Macro F1 0.01 or R² 0.02 do not count as gains
- 층 구조와 실패한 실행도 기록|- Record layer structure and failed runs too`.split('\n').map(l => { const i = l.indexOf('|'); return [l.slice(0, i), l.slice(i + 1)]; }));
const few = { 실험: 'Experiment', 가설: 'Hypothesis' }, EO = '개선|악화|차이 없음|불분명|실패|새 기준|기준|제안';
const EP = [
  [/^피처 (\d+)개, (.+)$/, (_, n, o) => `${n} feature${n == 1 ? '' : 's'}, ${tr(o).toLowerCase()}`], [/^([\d,]+)행 전체$/, 'all $1 rows'], [/^데이터에서 보기: (.+)$/, (_, t) => 'Show in Data: ' + tr(t)],
  [/^(\S+?)[은는] 피처 (\d+)개를 함께 넣어, 어느 쪽의 효과인지 알 수 없습니다\.$/, '$1 added $2 features together, so it cannot show which one mattered.'], [RegExp(`^(${EO}), (.+)$`), (_, o, t) => `${tr(o)}, ${tr(t)}`],
  [/^앞 실험 (\S+)보다 (\S+), (.+)$/, (_, i, d, o) => `${d} against ${i}, ${tr(o).toLowerCase()}`], [/^(\S+)은 실행에 실패해 점수가 없습니다\.$/, '$1 failed, so it has no score.'], [/^AI 지시문 (\d+)건$/, 'Instructions for the AI, $1'],
  [/^분할이 달라 .*다릅니다\. (\S+)는 (.+), (\S+)는 (.+)\. 점수.*$/, '$1 uses $2 and $3 uses $4, so the test rows differ. The score gap cannot be read as a gap between models.'], [/^(- .+): 판정에 동의하지 않음\.(.*)$/, '$1: disagrees with the verdict.$2'],
  [/^분할이 다른 (\d+)개와 실패한 (\d+)개는 뺐습니다$/, (_, a, b) => `${a} on another split and ${b} failed are left out`],
  [/^확실한 차이가 없는 (\d+)개 보기$/, (_, n) => `Show ${n} without a clear difference`], [/^(Macro F1|R²), 시드 20개 평균$/, (_, m) => m + ', mean of 20 seeds'],
  [/^평균은 (\S+) (.+)\((\S+)\)이 더 높습니다\. 하지만 차이 (\S+)[은는] 우연일 수 있어, 개선이 확인된 (\S+?)[을를] 골랐습니다\.$/, (_, i, n, m, d, b) => `${i} ${tr(n)} has a higher mean (${m}), but the ${d} difference could be chance, so ${b} with its confirmed gain is shown.`],
  [/^(\d+)행 (\d+)열$/, '$1 rows, $2 columns'], [/^학습 (\d+) \/ 시험 (\d+)$/, 'train $1 / test $2'], [/^평균 0, 표준편차 1$/, 'mean 0, std 1'], [/^시드 (\d+)개 평균$/, 'mean of $1 seeds'], [/^시드 (\d+)개$/, '$1 seeds'],
  [/^±?([\d.]+) 안은 의미 없는 차이$/, 'within ±$1 does not matter'], [/^회색 띠 (\S+): 의미 없는 차이$/, 'grey band $1: too small to matter'], [/^차이 \(A − B\)의 95% 구간$/, '95% interval of the difference (A − B)'], [/^차이의 95% 구간$/, '95% interval of the difference'],
  [/^(Macro F1|R²), 학습 점수 (.+)$/, '$1, train score $2'],
  [/^(Macro F1|R²) 차이 (\S+?),? (.+)$/, (_, m, d, o) => `${m} change ${d}, ${tr(o).toLowerCase()}`], [/^시드별 (Macro F1|R²)$/, '$1 by seed'], [/^시드별 (Macro F1|R²),? 가장 좋은 (\S+?)[과와] 비교$/, '$1 by seed, against the best part $2'],
  [/^실험 (\d+)개, (.+)$/, (_, n, o) => `${n} experiments, ${tr(o).toLowerCase()}`], [/^실험 (\d+)개$/, '$1 experiments'], [/^(\d+)개$/, '$1'],
  [/^(.+)에서 나옴$/, (_, p) => 'From ' + tr(p)], [/^(.+)에서도 맞음$/, (_, p) => 'Holds in ' + tr(p)], [/^(.+)에서는 판단 불가$/, (_, p) => 'Unclear in ' + tr(p)], [/^(.+)에서는 맞지 않음$/, (_, p) => 'Does not hold in ' + tr(p)], [/^(.+)에서 고침$/, (_, p) => 'Edited from ' + tr(p)], [/^(.+)에서 씀$/, (_, p) => 'Written from ' + tr(p)], [/^(\d+)판$/, 'Version $1'], [/^근거 (\d+)개$/, (_, n) => `${n} source${n == 1 ? '' : 's'}`], [/^근거 (\d+)$/, 'Source $1'], [/^(\d+)판을 보고 있습니다\. 지금은 (\d+)판입니다\.$/, 'You are reading version $1. The current one is version $2.'], [/^(\d+)판으로 되돌림$/, 'Restored version $1'], [/^(.+)에서 확인해 보기$/, (_, p) => 'Test it in ' + tr(p)], [/^(.+): (여기서.+)$/, (_, p, t) => `${tr(p)}: ${tr(t)}`],
  [/^앞 실험 (\S+) 겹쳐 보기$/, 'Overlay previous $1'], [/^트리 (\d+)개, 깊이 (.+)$/, (_, n, d) => `${n} trees, depth ${tr(d)}`], [/^이웃 (\d+)개$/, '$1 neighbours'], [/^C 1, RBF 커널$/, 'C 1, RBF kernel'], [/^상관 0\.9 초과$/, 'correlation above 0.9'], [/^(\d+)열보다 큰 (\d+)차원$/, '$2 dims exceeds $1 columns'],
  [/^(\s*)(재료|방법|이유|근거|조건): (.+)$/, (_, p, k, t) => `${p}${{ 재료: 'Parts', 방법: 'How', 이유: 'Why', 근거: 'Evidence', 조건: 'Conditions' }[k]}: ${tr(t)}`],
  [/^(\d+)차원으로 압축$/, 'Cut to $1 dims'], [/^오토인코더 (\d+)차원$/, 'Autoenc. $1 dims'], [/^(.+ )?(\d+)차원$/, (_, a, n) => `${a ? tr(a.trim()) + ' ' : ''}${n} dims`], [/^(\d+)회 실행$/, '$1 runs'], [/^(\d+)회$/, '$1'], [/^([\d,]+)개$/, '$1'], [/^(\d+)행$/, '$1 rows'], [/^([\d ~→]+)열$/, '$1 cols'], [/^(.+) \(시드마다\)$/, '$1 (varies by seed)'], [/^(.+) \(학습 때만\)$/, '$1 (training only)'],
  [/^(.+) \(이전 판\)$/, (_, t) => tr(t) + ' (older version)'], [/^(python .*)<MLGraph 폴더>(.*)$/, '$1<MLGraph folder>$2'],
  [/^((?:bc|db)-\d\d)\s+(.+)$/, (_, i, t) => `${i} ${tr(t)}`], [/^(K-\d+) (.+)$/, (_, i, t) => `${i} ${tr(t)}`],
  [RegExp(`^(\\S*\\d\\S*) (${EO})$`), (_, a, o) => `${a} ${tr(o).toLowerCase()}`], [RegExp(`^(.+?) (${EO})$`), (_, a, o) => !HAN.test(tr(a)) ? `${tr(a)}, ${tr(o).toLowerCase()}` : null],
  [/^(전제|가설|실험|변경|결과|결론|제안):? (?!\d+$)(.+)$/, (_, k, t) => `${few[k] || EN[k]}: ${tr(t)}`],
  [/^(실험|결과): (.+)$/, (_, k, t) => `${few[k] || EN[k]}: ${tr(t)}`],
  [/^(.+): (.+) → (.+)$/, (_, k, a, b) => `${tr(k)}: ${tr(a)} → ${tr(b)}`], [/^합치기: (.+)$/, 'Combine: $1'],
  [/^(.+) \+ (.+?)( 다수결)?$/, (_, a, b, v) => `${tr(a)} + ${tr(b)}${v ? ', majority vote' : ''}`],
  [/^(.+?) ([\d.]+|\d+ \/ \d+|켬|끔|제한 없음)$/, (_, k, v) => EN[k] ? `${EN[k]} ${(EN[v] || v).toLowerCase()}` : null],
];
function tr(s) {
  if (U.lang != 'en' || !HAN.test(s)) return s;
  if (EN[s]) return EN[s];
  if (s.includes('\n')) return s.split('\n').map(tr).join('\n');
  for (const [r, f] of EP) if (r.test(s)) { const t = s.replace(r, f); if (t != 'null') return t; }
  return s;
}
const trBack = new WeakMap(); // 다시 그리지 않는 요소의 원래 글
function trAll(root) {
  if (root.nodeType == 3) { const p = root.parentElement; if (p && U.lang == 'en' && HAN.test(root.data) && !p.closest('script,style,[data-ko]')) { const s = root.data.trim(), t = p.closest('dt,th,.lb') && few[s] || tr(s); if (t != s) root.data = root.data.replace(s, () => t); else if (p != document.body) p.lang = 'ko'; } return; }
  if (root.nodeType != 1) return;
  for (const el of [root, ...root.querySelectorAll('[aria-label],[title],[placeholder],optgroup')]) for (const a of ['aria-label', 'title', 'placeholder', 'label']) {
    const v = el.getAttribute(a); if (!v) continue; const m = trBack.get(el) || {}; if (HAN.test(v)) m[a] = v; if (!m[a]) continue; trBack.set(el, m); const t = tr(m[a]); if (t != v) el.setAttribute(a, t);
  }
  if (U.lang == 'en') { const w = document.createTreeWalker(root, 4), l = []; while (w.nextNode()) l.push(w.currentNode); l.forEach(trAll); }
}
new MutationObserver(ms => { for (const m of ms) for (const n of m.addedNodes) if (n.isConnected) trAll(n); }).observe(document.body, { childList: true, subtree: true });

function didEn(e) {
  const p = E[e.p], c = e.cfg, s = ds(e), rows = c.test_size ? [341, 228] : pre(e.id) == 'bc' ? [455, 114] : [353, 89], rep = `split the data into ${rows[0]} training and ${rows[1]} test rows 20 times`;
  if (!p) return `Trained a linear model with no preprocessing, and ${rep}.`;
  if (e.ps) return `Combined the predictions of ${e.ps.join(', ')} by majority vote, and ${rep}.`;
  const k = diff(e, p)[0], a = p.cfg[k], b = c[k], m = x => tr(MN[x]).replace('Grad.', 'gradient').replace(/^(?!RBF|kNN)./, x => x.toLowerCase());
  const t = { model: () => `changed the model from ${m(a)} to ${m(b)}`, scale: () => b ? 'turned scaling on' : 'turned scaling off', regularization: () => `${b > a ? 'raised' : 'lowered'} regularization α from ${a} to ${b}`, encoder: () => a ? `replaced PCA with an autoencoder of the same ${c.latent_dim} dims` : `reduced the ${s.cols} input columns to ${c.latent_dim} dims with PCA`,
    latent_dim: () => `raised the latent dims from ${a} to ${b}`, max_depth: () => `limited tree depth to ${b}`, class_weight: () => 'gave the smaller class more weight to balance the two', square: () => 'added the square of every column', drop: () => 'dropped columns with correlation above 0.9', feat: () => ({ log: 'took the log of every column', worst: 'kept only the 10 worst columns', sizept: 'added worst radius × worst concave points', ratio: 'added 10 columns of worst divided by mean', bmibp: 'added BMI × blood pressure', agesex: 'added age × sex', both: 'added BMI × blood pressure and age × sex together', nos1: 'dropped s1' })[b], test_size: () => 'changed the split from 80 / 20 to 60 / 40' }[k]();
  return `Starting from ${p.id} (${tr(name(p))}), ${t}. Everything else stayed the same, and the run ${rep}.`;
}
function gotEn(e) {
  const p = E[e.p], s = ds(e);
  if (e.m == null) return 'The run stopped, so there is no score.';
  if (!p) return `Mean ${s.met} is ${e.m.toFixed(4)}. Later experiments start from this score.`;
  if (!fair(e, p)) return `Mean ${s.met} is ${e.m.toFixed(4)}. The test rows differ, so it cannot be compared directly with ${p.id}. It becomes the new baseline for this split.`;
  const r = stat(p, e), up = r.d.filter(x => x > 0).length, dn = r.d.filter(x => x < 0).length, tie = 20 - up - dn;
  if (tie == 20) return `Mean ${s.met} is ${e.m.toFixed(4)}, the same as ${p.id}. All 20 seeds scored exactly the same, so this counts as no difference.`;
  return `${e.ps ? `Compared with ${p.id}, the part with the best mean. ` : ''}Mean ${s.met} ${e.d > 0 ? 'rose' : 'fell'} by ${f4(e.d)}, from ${p.m.toFixed(4)} to ${e.m.toFixed(4)}. Seed by seed, it ${up == 20 ? 'rose all 20 times' : dn == 20 ? 'fell all 20 times' : `rose ${up} times and fell ${dn} times out of 20`}${tie ? ` (${tie} tied)` : ''}. `
    + { improved: 'The 95% interval of the difference is entirely above 0, so this counts as a gain.', worsened: 'The 95% interval of the difference is entirely below 0, so this counts as worse.', equivalent: `The 95% interval of the difference is within ±${s.m}, so this counts as no difference.`, unclear: `The 95% interval runs from ${sg(r.lo)} to ${sg(r.hi)}, so chance cannot be ruled out.` + (e.v == 'refutes' ? ` A gain of ${s.m} or more is unlikely, though, so the hypothesis is refuted.` : '') }[e.o];
}
const GISTEN = {
  bc: () => [['What helped', 'Scaling had the clearest effect. The linear model and kNN both rose, and it still rose with a 60 / 40 split. Going from 2 to 8 dims raised the autoencoder.'],
    ['What hurt', 'Raising regularization to α 100 or reducing the input to 2 dims lowered the score.'],
    ['No effect', 'Random forest, gradient boosting and RBF SVM did not beat the linear model.'],
    ['Still unknown', 'Weaker regularization, squared columns dropping overlapping columns and the log transform suggested by the EDA could not be told apart from chance.']],
  db: () => [['What helped', 'Scaling helped. Going from 2 to 5 dims raised PCA, but its mean stays below the uncompressed db-02.'],
    ['What hurt', 'Reducing the input to 2 dims or switching to gradient boosting lowered the score.'],
    ['No effect', `Random forest did not help. Its train score is ${E['db-04'].tr.toFixed(4)} but its test score is ${M4('db-04')}, which looks like it memorised the training rows.`],
    ['Still unknown', 'Stronger regularization, squared columns and limiting tree depth could not be told apart from chance. The two product columns together (db-12) have the highest mean, but that is not certain either.']],
};
