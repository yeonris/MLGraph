/* 영어 화면. 화면이 만든 글만 옮기고, 사람이나 AI가 기록한 글은 쓴 언어 그대로 둔다 */
const HAN = /[가-힣]/;
const EN = Object.fromEntries(`한 방향에 머물러 있습니다|Stuck in one direction
최고 기록을 확실히 넘은 실험은 없습니다.|None of them clearly beat the best score.
해 본 방향|Directions tried
안 해 본 방향|Directions not tried
이름으로 방향을 알 수 없는 설정|Settings whose direction the name does not show
MLGraph 기록을 보고 이 데이터에 맞는 다른 방향을 찾아서 다음 실험으로 제안해 줘|Look at the MLGraph record, find other directions that suit this data and propose them as next experiments
피처와 입력|Features and input
전처리|Preprocessing
묶어서 낸 통계, 비율, 시차, 입력 길이|group statistics, ratios, lags, input length
값 변환, 빠진 값과 이상값 처리, 범주 바꾸기|value transforms, missing values, outliers, category encoding
차원 축소와 표현|Reduction and representation
주성분, 임베딩, 미리 학습한 표현|principal components, embeddings, pretrained representations
데이터 양과 균형|Data amount and balance
증강, 다시 뽑기, 가중치, 외부 데이터|augmentation, resampling, weights, external data
모델 종류|Model type
계열이 다른 모델, 미리 학습한 모델|another model family, pretrained models
모델 세부 설정|Model settings
크기, 학습률, 규제|size, learning rate, regularization
손실 함수와 목표|Loss and target
평가 지표에 맞춘 손실, 목표값 변환|a loss that matches the metric, target transforms
앙상블|Ensembles
평균, 투표, 스태킹|averaging, voting, stacking
후처리|Post-processing
기준값 조정, 확률 보정|threshold tuning, probability calibration
검증 방식|Validation
묶음이나 시간 순서로 나누기, 겹수|splitting by group or time, number of folds
프로젝트 규칙|Project rules
규칙 추가|Add a rule
규칙 고치기|Edit rule
규칙 내리기|Retire this rule
규칙|Rule
앞으로 계속 지킬 것을 적어 두면 AI가 먼저 읽습니다. 예: 비상업용 모델은 쓰지 않는다|Write down what should always hold, and your AI reads it first. For example: no models with a non-commercial license
예: 비상업용 모델은 쓰지 않는다|For example: no models with a non-commercial license
없으면 비워 두세요|Leave empty if none
고치거나 내려도 지난 규칙에 남습니다.|Edited and retired rules stay in the history.
새 대화를 시작한 AI도 가장 먼저 읽습니다.|Your AI reads this first, even in a new conversation.
규칙을 내렸습니다|Rule retired
직접 적음|Added here
내 결정|Your decisions
결정|Decision
결정 적기|Write a decision
이 실험을 보고 정한 것|What you decided from this experiment
다음에 할 실험|Next experiment to run
이어서 한 실험|Led to
보류함|On hold
요약|Summary
실험|Experiments
모델 구조|Model structure
비교|Compare
목록|List
펼치기|Expand
접기|Collapse
상태|Status
본 열|Columns used
본 행|Rows used
비교한 실험|Compared with
위치|Location
발견|Findings
피처|Features
발견 없이 만든 피처|Features without a finding
만든 피처와 결과|Features made and results
아직 실험하지 않은 피처|Features not tried yet
실험 전인 피처|Feature, not tried yet
실험하지 않은 것도 보기|Show untried
아직 실험한 피처가 없어 효과를 모릅니다.|No feature from this has been tried, so its effect is unknown.
다음 실험에 넣기|Add to next experiments
이유와 결과|Why and what happened
만드는 방법|How
효과 있음|Helped
효과 있음, 개선|Helped, improved
조건에 따라 다름|Depends
확인 전|Not tried
피처 없음|No features
자세히 보기|Open
크게 보기|Open as window
숫자로 보기|Show the numbers
데이터에서 보기|Show in Data
분석 코드로 기록|Recorded by code
학습용 행만|Training rows only
시험용까지 모든 행|All rows, including test
시험용 행까지 보고 알게 된 것입니다. 이것으로 고른 피처의 점수는 실제보다 좋게 나올 수 있습니다.|This finding also looked at test rows. Scores of features chosen from it may look better than they really are.
아직 데이터에서 알게 된 것이 없습니다|No findings yet
데이터를 분석해 알게 된 것과, 그것으로 만든 피처가 점수를 올렸는지 한곳에서 봅니다.|See what the data analysis found, and whether the features made from it raised the score.
이 데이터를 분석해서 알게 된 것과 만들어 볼 피처를 MLGraph에 남겨 줘|Analyze this data and save what you find, and features worth trying, to MLGraph
넣음, 뺌|adds, removes
가설|Hypotheses
온톨로지|Ontology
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
Claude Desktop의 Code 탭도 함께 연결됩니다|Also connects the Code tab in Claude Desktop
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
AI 해석|AI reading
최고 모델|Best model
오른 것|What helped
떨어진 것|What hurt
효과 없던 것|No effect
아직 모르는 것|Still unknown
최고 점수가 바뀐 과정|How the best score moved
변경별 점수 차이|Score change by experiment
확실한 개선|Clear gain
평균만 최고|Best mean only, unclear
최고를 넘지 못함|Did not set a new best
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
모델|Model
분할|Split
합치기|Combine
없음|none
공통|Shared
시험 데이터가 달라 직접 비교 불가|Different test data, not directly comparable
직접 비교 불가|Not directly comparable
굵은 선은 평균|Thick line is the mean
다른 설정|Other settings
두 실험 합치기 제안|Propose combining these two
A와 B 바꾸기|Swap A and B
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
대체한 이전 기록|Replaces
새로 쓴 기록|Replaced by
넣은 피처|Features added
이 피처를 넣은 실험|Experiments that add it
뺀 피처|Features removed
이 피처를 뺀 실험|Experiments that remove it
이유가 된 발견|Findings behind it
이 발견으로 만든 피처|Features made from it
나온 실험|Found in
이 실험에서 나온 발견|Findings from this experiment
상세 보기|Details
AI 지시문|Instructions for the AI
보류|Hold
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
불분명, 차이 없음, 점수 없음|Unclear, no difference, no score
동기와 기법 연결|Motivation and method links
동기, 기법, 점검|Motivation, method, audit
이어받은 실험|Builds on
이 실험을 이어받은 실험|Built on by
동기가 된 실험|Motivated by
이 실험이 동기가 된 실험|Motivated
기법을 가져온 실험|Borrows from
이 기법을 쓴 실험|Method used in
점검한 실험|Audits
이 실험을 점검한 실험|Audited by
참고한 실험|Refers to
이 실험을 참고한 실험|Referred to by
점수가 없는 실험이 있어 비교할 수 없습니다|One of the experiments has no score, so they cannot be compared
표|Table
차이|Difference
실행|Run
오류|Error
A 우세|A is better
B 우세|B is better
직접 추가함|Added by you
실행 실패|Run failed
행|Rows
열|Columns
학습|Train
시험|Test
반복|Repeats
학습하는 값|Trained values
바로 앞 실험과 비교|Compared with the previous experiment
데이터|Data
작을수록 좋음|lower is better
모델과 설정|Model and settings
설정 그대로|Same settings
프로젝트 없음|No projects
아직 프로젝트가 없습니다|No projects yet
아직 실험이 없습니다|No experiments yet
AI 앱에서 프로젝트 폴더를 열고 실험을 기록하면 여기에 나타납니다.|Open the project folder in your AI app and record an experiment. It shows up here.
AI 앱에 이렇게 말하세요|Tell your AI app
비교할 실험이 아직 하나뿐입니다|There is only one experiment so far
아직 가설이 없습니다|No hypotheses yet
실험 전에 확인할 생각을 남기면, 결과가 나왔을 때 점수로 판정합니다.|Write down what you expect before a run. The scores then decide the verdict.
다음 실험으로 확인할 가설을 MLGraph에 남겨 줘|Add a hypothesis to MLGraph for the next experiment
Wiki가 비어 있습니다|The wiki is empty
여러 프로젝트에서 함께 쓸 만한 것을 AI가 주제별 문서로 정리합니다. 문장마다 근거 실험이 달립니다.|Your AI writes pages by topic on what is useful across projects. Every sentence cites its experiments.
이 프로젝트에서 배운 것 중 다른 프로젝트에서도 쓸 만한 것을 MLGraph Wiki에 정리해 줘|Write what we learned here that is useful in other projects to the MLGraph wiki
MLGraph 기록을 보고 이 데이터의 요약을 써 줘|Read the MLGraph records and write a summary for this dataset
아직 요약이 없습니다.|No summary yet.
아직 문서가 없습니다.|No pages yet.
앞 실험을 정해 기록한 실험이 생기면 나옵니다.|Shown once an experiment names the one it is compared with.
평균이 가장 좋은 실험입니다. 같은 시드로 반복한 비교가 없어 우연인지는 확인하지 못했습니다.|This has the best mean. There is no comparison over the same seeds, so chance cannot be ruled out.
아직 없습니다. AI가 다음에 기록을 볼 때 채웁니다.|None yet. Your AI fills this in next time it reads the records.
남은 제안이 없습니다.|No proposals left.
사용자|You
메모|Note
개선, 악화|Improved, worse
판단 불가, 실험 전|Undecided, not run
실험 전|Not run yet
점수|Score
방식|Method
시드마다 다시 나눔|new split for each seed
시험 데이터 고정|fixed test data
이름|Name
입력|Input
출력|Output
같은 층|Same layer
반복 계산|Calls
안쪽 층|Inner layers
안쪽 층 펼치기|Show inner layers
접기|Collapse
이 실험에는 층 구조가 기록되지 않았습니다|No layer structure was recorded for this experiment
우연인지 확인 못 함|Chance not ruled out
이전|Previous
설정이 같습니다.|The settings are the same.
설정과 코드|Settings and code
파일|File
커밋|Commit
기록|Recorded
다른 지표|Other metrics
아직 확인한 실험이 없습니다.|No experiment has tested this yet.
판정에 동의하는지|Do you agree with the verdict
의견. AI가 다음 실험을 고를 때 먼저 봅니다|Comment. Your AI reads it first when choosing the next experiment
의견 저장|Save
고르지 않음|Clear choice
AI에게 전할 조건이나 의견|Conditions or comments for the AI
합칠 실험|Experiments to combine
고장|Broken
AI 앱 연결|AI app connections
고른 제안은 이미 저장되어 AI도 볼 수 있습니다. 바로 시키고 싶을 때 붙여 넣으세요.|Your choices are saved and your AI can see them. Paste this to start right away.
MLGraph에 기록된 아래 제안을 실행하고 결과를 기록해 줘.|Run the MLGraph proposals below and record the results.
한 번에 설정 하나만 바꾸고, 앞 실험과 같은 시드로 비교해 줘.|Change one setting at a time and compare on the same seeds as the previous experiment.
조건|Conditions
지울까요? 되돌릴 수 없습니다.|Delete this? It cannot be undone.
화면 서버가 꺼져 있습니다. 터미널에서 다시 켜 주세요|The MLGraph server is off. Start it again in a terminal
지운 실험입니다|That experiment was deleted
지운 프로젝트|Deleted project
동의 여부나 의견을 넣어 주세요|Pick agree or disagree, or write a comment
저장했습니다. AI도 볼 수 있습니다|Saved. Your AI can see it too
실행에 실패한 실험이 있어 비교할 수 없습니다|One of the runs failed, so they cannot be compared
데이터가 다릅니다|The datasets differ
지표가 다릅니다|The metrics differ
시드 번호가 없어 같은 시드끼리 짝지을 수 없습니다|There are no seed numbers to pair the runs by
두 실험이 함께 쓴 시드가 2개보다 적습니다|The runs share fewer than 2 seeds
데이터를 나눈 방식이 다릅니다|The data was split differently
학습 행 수와 시험 행 수가 없습니다|The number of training and test rows is missing
학습 행 수나 시험 행 수가 다릅니다|The number of training or test rows differs
. 점수 차이를 모델 차이로 볼 수 없습니다.|. The score gap cannot be read as a gap between models.
빈칸을 채워 주세요|Fill in the empty fields
아직 실험이 없는 가설에는 의견을 남길 수 없습니다|You can only comment on a hypothesis that has been tested`.split('\n').map(l => { const i = l.indexOf('|'); return [l.slice(0, i), l.slice(i + 1)]; }));
const few = { 실험: 'Experiment', 가설: 'Hypothesis', 발견: 'Finding', 피처: 'Feature' }, EO = '개선|악화|차이 없음|불분명|실패|점수 없음|새 기준|기준|제안', low = s => tr(s).toLowerCase(), many = (n, w) => `${n} ${w}${n == 1 ? '' : 's'}`;
const EP = [
  [/^피처 (\d+)개, (.+)$/, (_, n, o) => `${many(n, 'feature')}, ${low(o)}`], [/^피처: (.+)$/, 'Feature: $1'], [/^(.+), 피처를 뺌$/, (_, o) => `${tr(o)}, removed`], [/^(.+), 다른 것도 바꿈$/, (_, o) => `${tr(o)}, not alone`],
  [/^(\S+?)[은는] 다른 것도 함께 바꿔, 이 피처의 효과인지 알 수 없습니다\.$/, '$1 also changed something else, so it cannot show what this feature did.'],
  [/^앞 실험 (\S+)보다 (\S+), (.+)$/, (_, i, d, o) => `${d} against ${i}, ${low(o)}`], [/^AI 지시문 ?(\d*)건?$/, (_, n) => 'Instructions for the AI' + (n && ', ' + n)],
  [/^이 글을 쓴 뒤의 실험 (\d+)개는 들어 있지 않습니다\.$/, (_, n) => `${many(n, 'later experiment')} not included.`],
  [/^(?:조건이 다른 (\d+)개)?(?:, )?(?:실패한 (\d+)개)?(?:, )?(?:점수 없는 (\d+)개)?는 뺐습니다$/, (_, a, b, c) => [a && `${a} under other conditions`, b && `${b} failed`, c && `${c} without a score`].filter(Boolean).join(', ') + ' left out'],
  [/^나머지 (\d+)개 보기$/, 'Show the other $1'],
  [/^평균은 (\S+) (.+)\((\S+)\)이 더 좋습니다\. 하지만 개선이 확인된 (\S+?)[을를] 골랐습니다\.$/, (_, i, n, m, b) => `${i} ${tr(n)} has a better mean (${m}), but ${b} with its confirmed gain is shown.`],
  [/^평균은 (\S+) (.+)\((\S+)\)이 더 좋습니다\. 하지만 확실히 나아진 실험이 없어 기준인 (\S+?)[을를] 골랐습니다\.$/, (_, i, n, m, b) => `${i} ${tr(n)} has a better mean (${m}), but no gain is confirmed, so the baseline ${b} is shown.`],
  [/^(.+), 시드 (\d+)개 평균$/, '$1, mean of $2 seeds'], [/^(.+), (\d+)회 평균$/, '$1, mean of $2 runs'], [/^시드 (\d+)개 평균$/, 'mean of $1 seeds'], [/^(\d+)회 평균$/, 'mean of $1 runs'], [/^시드 (\d+)개$/, '$1 seeds'], [/^(\d+)회$/, '$1 runs'],
  [/^학습 ([\d,]+) \/ 시험 ([\d,]+)$/, 'train $1 / test $2'], [/^단계 (\d+)개$/, '$1 steps'], [/^(\d+)개 값$/, '$1 values'], [/^값 ([\d,]+)개$/, '$1 values'],
  [/^±?([\d.e-]+) 안은 의미 없는 차이$/, 'within ±$1 does not matter'], [/^회색 띠 (\S+): 의미 없는 차이$/, 'grey band $1: too small to matter'], [/^차이 \(A − B\)의 95% 구간$/, '95% interval of the difference (A − B)'],
  [/^(.+), 학습 점수 (.+)$/, '$1, train score $2'], [/^차이 (\S+), 우연인지 확인 못 함$/, 'change $1, chance not ruled out'], [/^차이 (\S+), (.+)$/, (_, d, o) => `change ${d}, ${low(o)}`],
  [/^시드별 (.+), 가장 좋은 (\S+?)[과와] 비교$/, '$1 by seed, against the best part $2'], [/^시드별 (.+)$/, '$1 by seed'],
  [/^실험 (\d+)개, (.+)$/, (_, n, o) => `${many(n, 'experiment')}, ${low(o)}`], [/^실험 (\d+)개$/, (_, n) => many(n, 'experiment')], [/^([\d,]+)개$/, '$1'], [/^([\d,]+)번$/, '$1'], [/^([\d,]+)행$/, '$1 rows'],
  [/^(.+)에서 나옴$/, (_, p) => 'From ' + tr(p)], [/^(.+)에서도 맞음$/, (_, p) => 'Holds in ' + tr(p)], [/^(.+)에서는 판단 불가$/, (_, p) => 'Unclear in ' + tr(p)], [/^(.+)에서는 맞지 않음$/, (_, p) => 'Does not hold in ' + tr(p)], [/^(.+)에서 고침$/, (_, p) => 'Edited from ' + tr(p)], [/^(.+)에서 씀$/, (_, p) => 'Written from ' + tr(p)],
  [/^최근 실험 (\d+)개가 모두 (.+)만 바꿨습니다\.$/, (_, n, t) => `The last ${n} experiments only changed: ${tr(t)}.`], [/^최근 실험 (\d+)개 중 (\d+)개가 (.+)만 바꿨습니다\.$/, (_, n, k, t) => `${k} of the last ${n} experiments only changed: ${tr(t)}.`], [/^다른 방향 제안 (\d+)개 보기$/, (_, n) => `See ${many(n, 'proposal')} in other directions`],
  [/^지난 규칙 (\d+)개$/, (_, n) => many(n, 'past rule')], [/^(.+)가 적음$/, 'Noted by $1'], [/^(.+)에 (바꿈|내림)$/, (_, d, k) => `${k == '바꿈' ? 'Replaced' : 'Retired'} ${d}`],
  [/^(\d+)판$/, 'Version $1'], [/^근거 (\d+)개$/, (_, n) => many(n, 'source')], [/^근거 (\d+)$/, 'Source $1'], [/^(\d+)판을 보고 있습니다\. 지금은 (\d+)판입니다\.$/, 'You are reading version $1. The current one is version $2.'], [/^(\d+)판으로 되돌림$/, 'Restored version $1'], [/^지웠거나 새 근거로 바뀐 근거입니다 \((.+)\)$/, 'This evidence was deleted or replaced ($1)'],
  [/^(.+)에서 확인해 보기$/, (_, p) => 'Test it in ' + tr(p)], [/^(.+): (여기서.+)$/, (_, p, t) => `${tr(p)}: ${tr(t)}`], [/^앞 실험 (\S+) 겹쳐 보기$/, 'Overlay previous $1'],
  [/^((?:exp|hyp|prop|les)-\d+)\s+(.+)$/, (_, i, t) => `${i} ${tr(t)}`], [/^(K-\d+) (.+)$/, (_, i, t) => `${i} ${tr(t)}`],
  [/^(.*?)트리 (\d+)개, 가장 깊은 트리 (\d+)단계$/, '$1$2 trees, deepest $3 levels'], [/^(\d+)층$/, 'Layer $1'],
  [/^(\d+)개 실험 합치기$/, 'Combine $1 experiments'], [/^(.+) 외 (\d+)개$/, (_, a, n) => `${tr(a)} and ${n} more`], [/^(.+) 합치기$/, 'Combine $1'],
  [/^(AI가 옮겨 적음|학습 코드가 직접 기록), (.+)$/, (_, a, d) => `${a[0] == 'A' ? 'Copied in by the AI' : 'By the training code'}, ${d}`], [/^(\S+) \(커밋 안 된 변경 있음\)$/, '$1 (with uncommitted changes)'], [/^(\d+)자까지 쓸 수 있습니다$/, 'Up to $1 characters'],
  [/^(\s*)(이유|합칠 실험|조건): (.+)$/, (_, p, k, t) => `${p}${tr(k)}: ${tr(t)}`], [/^(.+) \(이전 판\)$/, (_, t) => tr(t) + ' (older version)'],
  [RegExp(`^(\\S*\\d\\S*) (${EO})$`), (_, a, o) => `${a} ${low(o)}`], [RegExp(`^(.+?) (${EO})$`), (_, a, o) => !HAN.test(tr(a)) ? `${tr(a)}, ${low(o)}` : null],
  [/^(전제|가설|실험|변경|결과|결론|결정|제안|발견|피처):? (?!\d+$)(.+)$/, (_, k, t) => `${few[k] || EN[k]}: ${tr(t)}`], [/^(\D+) (\d+)$/, (_, k, n) => EN[k] ? `${EN[k]} ${n}` : null], [/^(\s*)(\d+)층: (.+)$/, '$1Layer $2: $3'],
  [/^([^\s가-힣]+ (?:켬|끔|없음|\S+)), ([^\s가-힣]+ (?:켬|끔|없음|[^가-힣]+))$/, (_, a, b) => `${tr(a)}, ${tr(b)}`], [/^([^\s가-힣]+) (켬|끔|없음)$/, (_, k, v) => `${k} ${low(v)}`],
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

const rowsEn = e => e.ntr && e.nte ? `${num(e.ntr)} training and ${num(e.nte)} test rows` : '';
function repeatEn(e) {
  if (!e.s) return ''; const n = e.s.length, r = rowsEn(e), t = n == 1 ? 'once' : `${n} times`;
  return e.split == 'fixed' ? `Trained ${t} on the same split${r ? ` of ${r}` : ''}.` : r ? `The data was split into ${r} ${t}.` : `Trained ${t}.`;
}
function didEn(e) {
  if (e.o == 'unscored' && !e.p) return '';
  if (e.ps) return `Combined the results of ${e.ps.join(', ')}. ${repeatEn(e)}`;
  if (!e.p) return `Trained a ${tr(recipe(e))} model. ${repeatEn(e)}`;
  const v = x => tr(show(x)).toLowerCase(), one = c => c.a === false && c.b === true ? `turned ${c.k} on` : c.a === true && c.b === false ? `turned ${c.k} off` : c.b == null ? `removed ${c.k} (${show(c.a)})` : c.a == null ? `set ${c.k} to ${show(c.b)}` : `changed ${c.k} from ${show(c.a)} to ${show(c.b)}`;
  const t = !e.ch.length ? 'ran the same settings again.' : e.ch.length == 1 ? `${one(e.ch[0])}. Everything else stayed the same.` : `changed ${e.ch.length} settings at once: ${e.ch.slice(0, 6).map(c => `${c.k} ${v(c.a)} → ${v(c.b)}`).join(', ')}${e.ch.length > 6 ? ' and more' : ''}.`;
  return `Starting from ${e.p} (${tr(name(E[e.p]))}), ${t} ${repeatEn(e)}`;
}
function gotEn(e) {
  const p = E[e.p]; if (e.o == 'unscored') return found(e, 'This experiment has no score.'); if (e.m == null) return 'The run stopped, so there is no score.';
  const less = e.hi ? '' : ' Lower is better.', at = `Mean ${e.met} is ${fx(e.m)}.${less}`;
  if (!p) return at; if (p.m == null) return p.o == 'unscored' ? `${at} ${p.id} before it has no score, so they were not compared.` : `${at} ${p.id} before it failed, so there is no score to compare with.`;
  if (e.o == 'rebase') return `${at} ${tr(e.why)}, so it cannot be compared directly with ${p.id}. It becomes a new baseline.`;
  const r = stat(p, e), move = `${e.ps ? `Compared with ${p.id}, the part with the best mean. ` : ''}Mean ${e.met} ${e.d ? `${e.d > 0 ? 'rose' : 'fell'} by ${fx(Math.abs(e.d), e.m)}, from ${fx(p.m)} to ${fx(e.m)}` : `stayed at ${fx(e.m)}`}.${less} `;
  if (r.why) return `${move}${tr(r.why)}, so chance cannot be ruled out.`;
  const n = r.d.length, up = r.d.filter(x => x > 0).length, dn = r.d.filter(x => x < 0).length, tie = n - up - dn, side = e.hi == (e.o == 'improved') ? 'above' : 'below';
  return `${move}Seed by seed, it ${up == n ? `rose all ${n} times` : dn == n ? `fell all ${n} times` : `rose ${up} and fell ${dn} times out of ${n}`}${tie ? ` (${tie} tied)` : ''}. `
    + ({ improved: `The 95% interval of the difference is entirely ${side} 0, so this counts as a gain.`, worsened: `The 95% interval of the difference is entirely ${side} 0, so this counts as worse.`, equivalent: `The 95% interval of the difference is within ±${show(e.mg)}, so this counts as no difference.`, unclear: `The 95% interval runs from ${sg(r.lo, e.m)} to ${sg(r.hi, e.m)}, so chance cannot be ruled out.` }[e.o] || '');
}
