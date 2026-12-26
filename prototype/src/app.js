const D = JSON.parse(document.getElementById('rec').textContent);
const E = Object.fromEntries(D.E.map(e => [e.id, e]));
const H = Object.fromEntries(D.H.map(h => [h.id, h]));
const N = Object.fromEntries(D.N.map(([id, k, t, b, p, g]) => [id, { id, k, t, b, p, g }]));
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => '&#' + c.charCodeAt() + ';');
const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
const sg = x => (x < 0 ? '−' : '+') + Math.abs(x).toFixed(4);
const num = x => x.toLocaleString('ko-KR');

const DS = {
  bc: { n: '유방암 분류', met: 'Macro F1', m: .01, cols: 30, rows: 569, r: 114 / 455, out: '악성 / 양성' },
  db: { n: '당뇨 진행 예측', met: 'R²', m: .02, cols: 10, rows: 442, r: 89 / 353, out: '1년 뒤 진행 정도' },
};
const pre = id => id.slice(0, 2), ds = e => DS[pre(e.id)];

/* 이름 */
const MN = { linear: '선형 모델', knn: 'kNN', random_forest: '랜덤 포레스트', gradient_boosting: '그래디언트 부스팅', svm_rbf: 'RBF SVM', vote: '세 모델 다수결' };
const LAB = { model: '모델', scale: '표준화', regularization: '규제 α', encoder: '압축', latent_dim: '잠재 차원', max_depth: '트리 깊이', class_weight: '클래스 가중치', square: '제곱한 열', drop: '겹치는 열 제거', feat: '피처', test_size: '분할' };
// 피처 실험: 이름, 설명, 코드, 한 일
const FN = {
  log: ['로그 변환', '값의 순서는 그대로', 'FunctionTransformer(log_ratio)', '모든 열에 로그를 씌웠습니다'], worst: ['최댓값 열만', '평균과 편차 20열을 뺌', 'ColumnSelector(slice(20, 30))', '최댓값 10열만 남겼습니다'],
  sizept: ['크기 × 오목점', '곱한 열 하나 추가', 'AddProducts([(20, 27)])', '최댓값 반지름과 최댓값 오목점을 곱한 열을 더했습니다'], ratio: ['최댓값 / 평균', '나눈 열 10개 추가', 'FunctionTransformer(add_ratios)', '최댓값을 평균으로 나눈 열 10개를 더했습니다'],
  bmibp: ['BMI × 혈압', '곱한 열 하나 추가', "AddProducts([('bmi', 'bp')])", 'BMI와 혈압을 곱한 열을 더했습니다'], agesex: ['나이 × 성별', '곱한 열 하나 추가', "AddProducts([('age', 'sex')])", '나이와 성별을 곱한 열을 더했습니다'],
  both: ['곱한 열 두 개', 'BMI × 혈압, 나이 × 성별', "AddProducts([('bmi', 'bp'), ('age', 'sex')])", 'BMI × 혈압 열과 나이 × 성별 열을 함께 더했습니다'], nos1: ['s1 제거', '한 열을 뺌', "DropColumns(['s1'])", 's1 열을 뺐습니다'],
};
const val = (k, v) => k == 'test_size' ? (v ? '60 / 40' : '80 / 20') : k == 'feat' ? (v ? FN[v][0] : '없음') : k == 'drop' ? (v ? '상관 0.9 초과' : '끔') : k == 'model' ? MN[v] : k == 'encoder' ? { pca: 'PCA', autoencoder: '오토인코더' }[v] || '없음' : k == 'scale' || k == 'square' ? (v ? '켬' : '끔')
  : v == null ? (k == 'max_depth' ? '제한 없음' : '없음') : v == 'balanced' ? '균형' : v;
const diff = (a, b) => a && b ? Object.keys(LAB).filter(k => (a.cfg[k] ?? null) !== (b.cfg[k] ?? null)) : [];
function name(e) {
  const k = diff(e, E[e.p]), c = e.cfg;
  if (!k.length) return '기준 모델';
  if (e.ps) return MN.vote;
  if (k.includes('encoder') || k.includes('latent_dim')) return `${val('encoder', c.encoder)} ${c.latent_dim}차원`;
  return { model: MN[c.model], scale: '표준화 ' + val('scale', c.scale), regularization: '규제 α ' + c.regularization, max_depth: '트리 깊이 ' + c.max_depth, class_weight: '클래스 가중치', square: '제곱한 열', drop: '겹치는 열 제거', feat: FN[c.feat]?.[0], test_size: '분할 ' + val('test_size', c.test_size) }[k[0]];
}
const HT = { 'h-scale-linear': '선형 모델 표준화', 'h-scale-knn': 'kNN 표준화', 'h-latent-more': '잠재 차원 늘리기', 'h-tree-linear': '트리 앙상블로 교체', 'h-rbf': 'RBF SVM으로 교체', 'h-knn-linear': 'kNN으로 교체', 'h-ae-pca': '오토인코더로 압축', 'h-latent-small': '2차원으로 압축', 'h-balance': '클래스 가중치 균형', 'h-scale-tree': '트리에서 표준화 제거', 'h-depth': '트리 깊이 제한', 'h-reg-strong': '규제 강화', 'h-reg-weak': '규제 완화', 'h-square': '제곱한 열 추가', 'h-split': '다른 분할에서 표준화', 'h-drop': '겹치는 열 제거', 'h-vote': '세 모델 합치기', 'h-log': '로그 변환', 'h-worst': '최댓값 열만 사용', 'h-sizept': '크기 × 오목점 추가', 'h-ratio': '최댓값 / 평균 추가', 'h-bmibp': 'BMI × 혈압 추가', 'h-agesex': '나이 × 성별 추가', 'h-both': '곱한 열 두 개 추가', 'h-nos1': 's1 제거' };
const NOTE = { 'h-log': '20번 중 10번은 점수가 같음. 구간이 0을 걸침', 'h-worst': '열을 셋 중 하나로 줄여도 평균은 비슷하지만 구간이 넓음', 'h-sizept': '20번 모두 bc-02와 점수가 같음', 'h-ratio': '의미 있는 상승 없음', 'h-bmibp': '평균은 조금 올랐지만 구간이 0을 걸침', 'h-agesex': '평균은 조금 올랐지만 구간이 0을 걸침', 'h-both': '당뇨 데이터에서 평균은 가장 높지만 구간이 0을 걸침', 'h-nos1': '한 열을 빼도 점수 유지', 'h-split': '60 / 40으로 나눠도 점수 상승', 'h-drop': '30열을 21열로 줄여도 평균은 비슷하지만 구간이 넓음', 'h-vote': '평균은 가장 높지만 bc-08과의 차이가 0.0009뿐', 'h-scale-linear': '두 데이터 모두 점수 상승. 당뇨는 열 크기가 이미 같아 규제 완화 효과일 수 있음', 'h-scale-knn': '유방암에서 가장 큰 상승. 당뇨는 시험 전', 'h-scale-tree': '트리는 값의 순서만 쓰므로 차이 없음', 'h-latent-small': '두 데이터 모두 점수 하락', 'h-latent-more': '2차원에서 늘릴 때만 상승. 5차원 이후는 차이가 불분명', 'h-ae-pca': '2차원에서만 비교. 의미 있는 상승 없음', 'h-knn-linear': '표준화를 끈 조건. 켠 뒤의 비교는 아직 없음', 'h-rbf': '의미 있는 상승 없음', 'h-tree-linear': '네 번 모두 상승 없음. 학습 점수가 훨씬 높아 과적합 의심', 'h-square': '구간이 넓어 판단 불가', 'h-balance': '악성 37%로 불균형이 약해 효과 없음', 'h-depth': '유방암은 효과 없음, 당뇨는 가능성 남음', 'h-reg-strong': '유방암은 하락, 당뇨는 판단 불가', 'h-reg-weak': '소폭 하락, 우연일 수 있음' };
const PROP = [
  { id: 'why', t: '당뇨 데이터의 표준화 효과 원인', why: '열 크기가 이미 같은 데이터라, 규제가 약해진 효과일 수 있음', how: '표준화 없이 규제만 낮춰 db-02와 비교', cost: '60회 실행', ev: ['db-01', 'db-02'], from: { db: 'db-01' }, to: { db: ['규제 α 0.1', '규제 α 0.01', '규제 α 0.001'] } },
  { id: 'std', t: '표준화를 기본 설정으로', why: '시험한 세 경우 모두 상승, 트리 모델에는 영향 없음', how: '이후 실험의 기준을 표준화를 켠 모델로 변경', cost: '실행 없음', ev: ['bc-02', 'bc-17', 'db-02', 'bc-14'], from: { bc: 'bc-02', db: 'db-02' }, to: { bc: ['새 기준 모델'], db: ['새 기준 모델'] } },
  { id: 'big', t: '판단 불가 가설 재검증', why: '같은 데이터를 더 나눠도 구간이 충분히 줄지 않음', how: '행이 수만 개인 공개 데이터에서 같은 시드로 재실행', cost: '120회 실행', ev: ['db-09', 'db-03', 'bc-04', 'bc-20', 'db-07'], from: { bc: 'bc-02', db: 'db-02' }, to: { bc: ['규제 α 0.01', '제곱한 열'], db: ['규제 α 100', '제곱한 열', '트리 깊이 3'] } },
  { id: 'dim', t: '잠재 차원 상한 찾기', why: '마지막으로 시험한 차원에서도 점수가 상승', how: '차원만 늘려 상승이 멈추는 지점 확인', cost: '100회 실행', ev: ['bc-11', 'db-06'], from: { bc: 'bc-11', db: 'db-06' }, to: { bc: ['오토인코더 12차원', '오토인코더 16차원', '오토인코더 20차원'], db: ['PCA 7차원', 'PCA 9차원'] } },
  { id: 'fix', t: '실패한 40차원 재실행', why: '입력이 30열이라 40차원은 불가능. 20차원이 이미 원본과 같은 점수라 우선순위 낮음', how: '잠재 차원을 30 이하로 수정', cost: '20회 실행', ev: ['bc-09', 'bc-08'], from: { bc: 'bc-08' }, to: { bc: ['PCA 30차원'] } },
];

/* 결과 표시 */
const OC = { improved: ['개선', 'ok', 'up'], worsened: ['악화', 'no', 'down'], equivalent: ['차이 없음', 'un', 'eq'], unclear: ['불분명', 'un', 'q'], failed: ['실패', 'no', 'x'], baseline: ['기준', 'trunk', 'dot'], rebase: ['새 기준', 'trunk', 'split'] };
const HS = { ok: ['지지', 'ok', 'ck'], no: ['반박', 'no', 'x'], un: ['판단 불가', 'un', 'q'] };
const VC = { supports: 'ok', refutes: 'no', inconclusive: 'un' };
const status = es => { const v = new Set(es.map(e => VC[e.v])); return v.size > 1 ? 'un' : [...v][0]; };
for (const h of D.H) { h.e = D.E.filter(e => e.h == h.id); h.st = status(h.e); }
const inDs = h => h.e.filter(e => pre(e.id) == V.ds);

const I = k => `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true">${IC[k]}</svg>`;
const IC = {
  merge: '<path d="M5 4v4c0 5 7 4 7 10v3M19 4v4c0 5-7 4-7 10"/>', filter: '<path d="M4 5v14M9 5v14M15 5v14M20 5v14"/><path d="M12.500 9l5 6M17.500 9l-5 6"/>', home: '<path d="M4 4h7v9H4zM13 4h7v5h-7zM13 11h7v9h-7zM4 15h7v5H4z"/>', tree: '<circle cx="5" cy="12" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="19" cy="18" r="2"/><path d="M7 12h4c4 0 2-6 6-6M11 12c4 0 2 6 6 6"/>', layers: '<path d="M7 3h10v5H7zM7 16h10v5H7zM12 8v8"/>', net: '<circle cx="12" cy="5" r="2"/><circle cx="5" cy="17" r="2"/><circle cx="19" cy="17" r="2"/><circle cx="12" cy="13" r="1.500"/><path d="M12 7v4M10.700 14l-4 2M13.300 14l4 2"/>', side: '<path d="M4 5h16v14H4zM9 5v14"/>',
  up: '<path d="M12 19V5M6 11l6-6 6 6"/>', down: '<path d="M12 5v14M6 13l6 6 6-6"/>', eq: '<path d="M5 9h14M5 15h14"/>', q: '<path d="M4 12c3-5 5-5 8 0s5 5 8 0"/>', x: '<path d="m6 6 12 12M18 6 6 18"/>', ck: '<path d="m5 12.500 4.500 4.500L19 7.500"/>', dot: '<circle cx="12" cy="12" r="4"/>',
  data: '<path d="M4 5h16v14H4zM4 10h16M4 14.500h16M10 5v14"/>', split: '<path d="M12 4v5M12 9c0 5-6 3-6 11M12 9c0 5 6 3 6 11"/>', scale: '<path d="M4 8h9M17 8h3M4 16h3M11 16h9"/><circle cx="15" cy="8" r="2"/><circle cx="9" cy="16" r="2"/>', square: '<path d="M4 18c3 0 4-12 8-12s5 12 8 12"/>', enc: '<path d="M4 4h16l-5 16H9z"/>', ae: '<path d="M4 4h16l-6 8 6 8H4l6-8z"/>',
  linear: '<path d="M5 5l13 7M5 12h13M5 19l13-7"/><circle cx="19" cy="12" r="2"/>', random_forest: '<path d="M7 4 3 11M7 4l4 7M7 4v16M17 6l-3.500 6M17 6l3.500 6M17 6v14"/>', gradient_boosting: '<path d="M4 19V9M10 19V12M16 19v-4M21 19v-2M4 9l6 3 6 3 5 2"/>', knn: '<circle cx="12" cy="12" r="8" stroke-dasharray="3 3"/><circle cx="12" cy="12" r="1.500"/><path d="M8 9v.1M15 8v.1M15.500 15v.1M9 16v.1"/>', svm_rbf: '<path d="M4 19C6 4 18 4 20 19"/><path d="M11 13v.1M13.500 16v.1M4 8v.1M20 8v.1"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M10.300 3.500h3.400l.5 2.400 1.700 1 2.300-.8 1.700 3-1.800 1.600v2l1.800 1.600-1.700 3-2.300-.8-1.700 1-.5 2.400h-3.400l-.5-2.400-1.700-1-2.300.8-1.700-3 1.800-1.600v-2L4.100 9.100l1.700-3 2.300.8 1.700-1z"/>', book: '<path d="M5 4h12a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2zM5 18a2 2 0 0 1 2-2h12M9 8h6"/>',
  sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.600 5.600 7 7M17 17l1.400 1.400M18.400 5.600 17 7M7 17l-1.400 1.400"/>', moon: '<path d="M19.500 14.500A8 8 0 0 1 9.500 4.500a8 8 0 1 0 10 10z"/>',
  score: '<path d="M5 20V11M12 20V4M19 20v-6"/>', idea: '<path d="M9 18h6M10 21h4M8 14a6 6 0 1 1 8 0c-.8.8-1 1.500-1 2H9c0-.5-.2-1.200-1-2z"/>', base: '<path d="M4 7h16M4 12h16M4 17h16"/>', next: '<path d="M4 12h15M13 6l6 6-6 6"/>', fold: '<path d="m9 6 6 6-6 6"/>', prev: '<path d="M20 12H5M11 6l-6 6 6 6"/>', swap: '<path d="M4 8h15M15 4l4 4-4 4M20 16H5M9 12l-4 4 4 4"/>', close: '<path d="m6 6 12 12M18 6 6 18"/>', minus: '<path d="M6 12h12"/>', plus: '<path d="M6 12h12M12 6v12"/>',
};
const pill = ([t, c, i]) => `<span class="pill" style="--c:var(--${c})">${I(i)}${t}</span>`;

/* 상태. 이전 시안에서 남긴 판단도 읽는다 */
const KEY = 'mlgraph-review-1';
let U = { J: {}, P: {}, own: [], K: [], W: {}, noshare: [], lang: 'ko', wheel: 'zoom', A: 'bc-02', B: 'bc-08' };
let V = { ds: 'bc', runs: 'graph', data: 'list', dp: 'funit', dt: { funit: true }, pg: false, know: 'list', wp: 'scale', wv: null, kq: '', slim: false, sort: 'id', model: 'bc-10', ref: true, onto: 'net', kinds: ['assumption', 'hypothesis', 'experiment', 'lesson', 'proposal'], sel: null, cam: {}, dlg: null };
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(U)); } catch { } };

/* 계산 */
const par = e => e.ps || (e.p ? [e.p] : []);
const fair = (a, b) => (a.cfg.test_size ?? .2) == (b.cfg.test_size ?? .2);
const rat = e => e.cfg.test_size ? 228 / 341 : ds(e).r;
const stat = (a, b) => { // b - a
  const d = b.s.map((x, i) => x - a.s[i]), m = mean(d), v = d.reduce((s, x) => s + (x - m) ** 2, 0) / (d.length - 1), h = 2.093024 * Math.sqrt((1 / d.length + rat(a)) * v);
  return { d, m, lo: m - h, hi: m + h };
};
const verdict = (r, m) => r.lo > -m && r.hi < m ? 'equivalent' : r.lo > 0 ? 'improved' : r.hi < 0 ? 'worsened' : 'unclear';
const STG = { split: ['분할', ['test_size']], prep: ['전처리', ['scale']], feat: ['피처', ['drop', 'square', 'feat']], enc: ['압축', ['encoder', 'latent_dim']], model: ['모델', ['model', 'max_depth', 'regularization', 'class_weight']], mix: ['합치기', []] };
const stg = e => { if (e.ps) return 'mix'; const d = diff(e, E[e.p]); return Object.keys(STG).find(k => STG[k][1].some(x => d.includes(x))) || 'base'; };
const exps = () => D.E.filter(e => pre(e.id) == V.ds);
const best = k => D.E.filter(e => pre(e.id) == k && !e.cfg.test_size && ['baseline', 'improved'].includes(e.o)).sort((a, b) => b.m - a.m)[0];
const topMean = k => D.E.filter(e => pre(e.id) == k && !e.cfg.test_size && e.m != null).sort((a, b) => b.m - a.m)[0];

/* 모델 단계 */
function blocks(e) {
  const c = e.cfg, s = ds(e), clf = s == DS.bc, b = []; let w = s.cols;
  const add = (k, t, sub, o, icon, kv, code, more = {}) => { b.push({ k, t, sub, i: w, o, icon, kv, code, ...more }); w = o; };
  add('data', s.n, `${s.rows}행 ${s.cols}열`, w, 'data', [['행', s.rows], ['열', s.cols], ['예측 대상', s.out]]);
  const tr = Math.round(s.rows * (1 - (c.test_size ?? .2)));
  add('split', '분할', c.test_size ? '학습 60 / 시험 40' : '학습 80 / 시험 20', w, 'split', [['학습', tr + '행'], ['시험', s.rows - tr + '행'], ['반복', '시드 20개']]);
  if (e.ps) { add('vote', '다수결', '세 예측 중 많은 쪽', 1, 'merge', [['합친 실험', e.ps.join(', ')], ['방법', '세 모델이 각각 예측하고 많은 쪽을 고름'], ['따로 학습하는 값', '없음']]); return b; }
  if (c.drop) add('drop', '겹치는 열 제거', '상관 0.9 초과', 21, 'filter', [['열', `${w} → ${e.cols[0]}~${e.cols[1]} (시드마다)`], ['기준', '학습 행에서 상관 0.9 초과']], 'DropCorrelated(0.9)');
  if (c.feat) { const f = FN[c.feat]; add('feat', f[0], f[1], e.cols, 'plus', [['열', `${w} → ${e.cols}`], ['한 일', f[3].replace(/습니다$/, '음').replace(/했음$/, '함')]], f[2]); }
  const std = k => add(k, '표준화', '평균 0, 표준편차 1', w, 'scale', [['열', w], ['학습하는 값', num(w * 2) + '개']], 'StandardScaler()');
  if (c.scale) std('scale');
  if (c.square) { add('square', '제곱한 열', '열 두 배', w * 2, 'square', [['열', `${w} → ${w * 2}`]], 'FunctionTransformer(add_squares)'); std('scale2'); }
  if (c.encoder == 'pca') { const f = c.latent_dim > w; add('enc', 'PCA', f ? `${w}열보다 큰 ${c.latent_dim}차원` : c.latent_dim + '차원', c.latent_dim, 'enc', [['열', `${w} → ${c.latent_dim}`]], `PCA(${c.latent_dim}, random_state=seed)`, { fail: f }); }
  if (c.encoder == 'autoencoder') {
    const L = c.latent_dim;
    add('ae', '오토인코더', `${w} → 16 → ${L}`, L, 'ae', [['인코더', `${w} → 16 → ${L}`], ['디코더', `${L} → 16 → ${w} (학습 때만)`], ['활성 함수', 'tanh'], ['학습하는 값', num(w * 16 + 16 + 16 * L + L + L * 16 + 16 + 16 * w + w) + '개'], ['학습률', '0.005'], ['최대 반복', '600회']], `Encoder(${L}, seed)`, { layers: [w, 16, L] });
    std('scale3');
  }
  const a = c.regularization, dep = c.max_depth, cw = c.class_weight ? ", class_weight='balanced'" : '', C = clf ? 'Classifier' : 'Regressor';
  const M = {
    linear: [c.class_weight ? '클래스 가중치 균형' : '규제 α ' + a, [['규제 α', a], ['가중치', w + 1 + '개'], ...(clf ? [['클래스 가중치', val('class_weight', c.class_weight)]] : [])], clf ? `LogisticRegression(alpha=${a}, max_iter=5000${cw})` : `Ridge(alpha=${a})`],
    random_forest: [`트리 200개, 깊이 ${dep ?? '제한 없음'}`, [['트리', '200개'], ['최대 깊이', val('max_depth', dep)]], `RandomForest${C}(200, max_depth=${dep ?? 'None'}, random_state=seed)`],
    gradient_boosting: ['트리 100개, 깊이 3', [['트리', '100개'], ['최대 깊이', 3], ['학습률', 0.1]], `GradientBoosting${C}(random_state=seed)`],
    knn: ['이웃 5개', [['이웃', '5개']], `KNeighbors${C}(5)`], svm_rbf: ['C 1, RBF 커널', [['C', 1], ['커널', 'RBF']], clf ? 'SVC()' : 'SVR()'],
  }[c.model];
  add('model', MN[c.model], M[0], 1, c.model, M[1], M[2]);
  return b;
}
const code = e => e.ps ? `VotingClassifier([\n${e.ps.map(i => `    ('${i}', ${code(E[i]).replace(/\n/g, '\n    ')}),`).join('\n')}\n], voting='hard')` : `make_pipeline(\n${blocks(e).filter(x => x.code).map(x => '    ' + x.code + ',').join('\n')}\n)`;
const recipe = e => e.ps ? e.ps.map(i => MN[E[i].cfg.model]).join(' + ') + ' 다수결' : blocks(e).slice(2).filter(b => !/^scale[23]/.test(b.k)).map(b => b.k == 'enc' ? 'PCA ' + b.o : b.k == 'ae' ? '오토인코더 ' + b.o : b.t).join(' + ');

/* 그림 조각 */
const box = o => `<${o.flat ? 'div' : 'button'} class="n c-${o.c} ${o.cls || ''} ${o.flat ? 'flat' : ''}" ${o.attr || ''} style="--c:var(--${o.c});left:${o.x}px;top:${o.y}px;width:${o.w}px;height:${o.h}px">${o.icon ? `<i>${I(o.icon)}</i>` : ''}<span><b>${o.t}</b>${o.s ? `<small>${o.s}</small>` : ''}${o.more || ''}</span></${o.flat ? 'div' : 'button'}>`;
const line = (d, c, cls = '', ft = '') => `<path class="e c-${c} ${cls}" ${ft} d="${d}" style="--c:var(--${c})"/>`;
const down = (x1, y1, x2, y2) => `M${x1} ${y1}C${x1} ${(y1 + y2) / 2} ${x2} ${(y1 + y2) / 2} ${x2} ${y2}`;
const side = (x1, y1, x2, y2) => `M${x1} ${y1}C${(x1 + x2) / 2} ${y1} ${(x1 + x2) / 2} ${y2} ${x2} ${y2}`;
const ft = (f, t) => `data-f="${f}" data-t="${t}"`;
const tag = (x, y, t, c) => `<span class="tag" style="left:${x}px;top:${y}px;${c ? `color:var(--${c})` : ''}">${t}</span>`;

/* 위에서 아래로 흐르는 모델 그림. 처음 달라지는 단계에서 갈라지고, 합친 실험은 다수결에서 다시 모인다 */
function flow(e, ref) {
  const G = 42, grp = [e, ref].filter(Boolean).map((x, i) => ({ x, rs: par(x).length > 1 ? x.ps.map((id, j) => ({ id, bl: blocks(E[id]), c: ref ? 'ab'[i] : ['b', 'a', 'k2'][j] })) : [{ id: x.id, bl: blocks(x), c: ref ? 'ab'[i] : 'trunk' }] }));
  const rs = grp.flatMap(g => g.rs), n = rs.length, W = 236, w = n > 2 ? 178 : W, step = n > 2 ? 190 : 256, tot = Math.max(n * step, W + 20), cx = tot / 2, out = [], L = [], T = [];
  const same = (p, q) => q && p.k == q.k && p.t == q.t && p.sub == q.sub && p.i == q.i;
  let cut = n > 1 ? 0 : rs[0].bl.length; if (n > 1) while (rs.every(z => z.bl[cut] && same(rs[0].bl[cut], z.bl[cut]))) cut++;
  let y = 4;
  const put = (b, x, top, c, id, wd, dead) => {
    const h = b.layers ? 140 : 62;
    out.push(box({ x: x - wd / 2, y: top, w: wd, h, c: b.fail ? 'no' : c, icon: b.icon, t: b.t, s: b.sub, cls: (b.fail ? 'dash ' : '') + (dead ? 'off' : ''), attr: `data-b="${id}:${b.k}"`, more: b.layers ? `<div class="ly">${b.layers.map(v => `<u style="--w:${Math.round(20 + v * (wd < 200 ? 2 : 3))}px">${v}</u>`).join('')}</div>` : '' }));
    return { x, y0: top, y1: top + h };
  };
  const link = (p, q, c, label, dead) => { L.push(line(down(p.x, p.y1, q.x, q.y0), c, dead ? 'off' : '')); if (label) T.push(tag((p.x + q.x) / 2, (p.y1 + q.y0) / 2, label)); };
  const run = (list, x, top, c, id, wd, from, name) => { let p = from, dead = false; list.forEach((b, i) => { const q = put(b, x, top, c, id, wd, dead); if (p) link(p, q, c, i || !name ? b.i + '열' : '', dead); if (!i && name) T.push(tag((p.x + q.x * 2) / 3, q.y0 - 13, id, c)); p = q; top = q.y1 + G; dead ||= b.fail; }); return { ...p, dead }; };
  const c0 = 'trunk', stem = run(rs[0].bl.slice(0, cut), cx, y, c0, rs[0].id, W, null); y = stem.y1 + G;
  let ends = [{ p: stem, c: c0 }];
  if (n > 1) {
    y += 14; let i = 0; const tips = grp.map(g => ({ g, t: g.rs.map(z => ({ p: run(z.bl.slice(cut), step * (i++ + .5), y, z.c, z.id, w, stem, true), c: z.c })) }));
    const low = Math.max(...tips.flatMap(t => t.t.map(v => v.p.y1)));
    ends = tips.flatMap(({ g, t }) => { if (t.length == 1) return t; const v = blocks(g.x).at(-1), q = put(v, mean(t.map(z => z.p.x)), low + G + 10, ref ? t[0].c : c0, g.x.id, W); t.forEach(z => link(z.p, q, z.c)); return [{ p: q, c: ref ? t[0].c : c0 }]; });
    y = Math.max(...ends.map(z => z.p.y1)) + G + 6;
  }
  const s = ds(e), W2 = ref ? 330 : W; let t = e.m == null ? '실행 실패' : `${s.met} ${e.m.toFixed(4)}`, sub = e.m == null ? '점수 없음' : '시드 20개 평균', c = e.m == null ? 'no' : c0;
  if (ref && e.m != null && ref.m != null) { t = `<span style="color:var(--a)">${e.m.toFixed(4)}</span>  /  <span style="color:var(--b)">${ref.m.toFixed(4)}</span>`; if (fair(e, ref)) { const v = stat(ref, e); sub = `${s.met} 차이 ${sg(v.m)}, ${OC[verdict(v, s.m)][0]}`; } else sub = '시험 데이터가 달라 직접 비교 불가'; }
  const f = { x: cx, y0: y }; ends.forEach(z => link(z.p, f, z.c, '', z.p.dead));
  out.push(box({ x: cx - W2 / 2, y, w: W2, h: 62, c, icon: e.m == null ? 'x' : 'score', t, s: sub, flat: 1 }));
  return { w: Math.max(tot, W2), h: y + 70, html: `<svg width="1" height="1">${L.join('')}</svg>${out.join('')}${T.join('')}` };
}

/* 실험 나무: 왼쪽에서 오른쪽. 앞 실험이 여럿이면 선이 한 노드로 모인다 */
const mixes = () => U.own.filter(p => p.ps && pre(p.ps[0]) == V.ds);
function tree() {
  const W = 188, H0 = 54, PX = 216, PY = 69, pos = {}, B = [], L = []; let row = 0;
  const all = [...exps(), ...(V.pro ? PROP.filter(p => p.from[V.ds]).map(p => ({ id: 'zz' + p.id, p: p.from[V.ds], q: p })) : []), ...mixes().map(p => ({ id: 'zz' + p.id, ps: p.ps, q: p }))];
  const kids = id => all.filter(e => !e.ps && e.p == id).sort((a, b) => a.id < b.id ? -1 : 1);
  const walk = (e, d) => { const k = kids(e.id); if (!k.length) pos[e.id] = [d, row++]; else { k.forEach(x => walk(x, d + 1)); pos[e.id] = [d, (pos[k[0].id][1] + pos[k.at(-1).id][1]) / 2]; } };
  walk(all.find(e => !e.p && !e.ps), 0);
  for (const e of all.filter(e => e.ps)) {
    const ps = e.ps.map(p => pos[p]), d = Math.max(...ps.map(p => p[0])) + 1, near = [...ps].sort((a, b) => a[0] - b[0]).slice(0, -1), hit = y => Object.values(pos).some(p => p[0] == d && Math.abs(p[1] - y) < 1);
    let y = mean((ps.length > 2 ? near : ps).map(p => p[1])); while (hit(y)) y += .5;
    pos[e.id] = [d, y]; kids(e.id).forEach((k, i) => { pos[k.id] = [d + 1, y + i]; }); row = Math.max(row, y + 1);
  }
  const road = new Set(); for (let e = best(V.ds); e; e = E[e.p]) road.add(e.id);
  const xy = id => [pos[id][0] * PX + 6, pos[id][1] * PY + 6];
  for (const e of all) {
    const [x, y] = xy(e.id), o = e.q ? ['제안', 'b', 'next'] : OC[e.o], many = par(e).length > 1;
    for (const p of par(e)) { const [a, b] = xy(p); L.push(line(`M${a + W} ${b + H0 / 2}H${x - PX + W}` + side(x - PX + W, b + H0 / 2, x, y + H0 / 2).replace(/^M[^C]*/, ''), many && !e.q ? 'k2' : o[1], e.q ? 'd' : road.has(e.id) ? 'w' : '', ft(p, e.id))); }
    B.push(e.q ? box({ x, y, w: W, h: H0, c: 'b', icon: many ? 'merge' : 'next', t: esc(e.q.t), cls: 'dash wrap', attr: `data-p="${e.q.id}" data-key="${e.id}"` })
      : box({ x, y, w: W, h: H0, c: many ? 'k2' : o[1], icon: many ? 'merge' : o[2], t: name(e), s: e.m == null ? '실패' : `${e.m.toFixed(4)} ${e.d == null ? (e.o == 'rebase' ? o[0] : '') : `<em>${sg(e.d)}</em>`}`, cls: e.o == 'failed' ? 'dash' : '', attr: `data-x="${e.id}" data-key="${e.id}" aria-label="${e.id} ${esc(name(e))} ${o[0]}"` }));
  }
  return { w: Math.max(...all.map(e => pos[e.id][0])) * PX + W + 12, h: row * PY, html: `<svg width="1" height="1">${L.join('')}</svg>${B.join('')}` };
}

/* 가설 지도: 어떤 실험에서 다음 가설이 나왔는지. 여러 실험에서 나온 가설로는 선이 모인다 */
function hypMap() {
  const hs = [...D.H.filter(h => inDs(h).length), ...mixes().map(p => ({ id: 'zz' + p.id, q: p }))], root = V.ds + '-01', lvl = {}, y = {}, at = {};
  const from = h => h.q ? h.q.ps : [...new Set(inDs(h).flatMap(par).filter(p => E[p].h != h.id))], src = p => E[p].h && H[E[p].h];
  const depth = h => lvl[h.id] ??= 1 + Math.max(0, ...from(h).map(p => src(p) ? depth(src(p)) : 0));
  hs.forEach(depth);
  const W = 200, H0 = 58, PX = 260, PY = 74, order = [], busy = (l, r) => (at[l] ??= []).some(v => Math.abs(v - r) < 1);
  const visit = h => { if (order.includes(h)) return; order.push(h); hs.filter(k => from(k).some(p => src(p) == h)).forEach(visit); };
  hs.filter(h => from(h).some(p => !src(p))).forEach(visit); hs.forEach(visit);
  const two = order.filter(h => lvl[h.id] == 2); two.forEach((h, i) => { y[h.id] = i; (at[2] ??= []).push(i); });
  let last = -1; for (const h of order.filter(h => lvl[h.id] == 1)) { const k = two.filter(t => from(t).some(p => src(p) == h)); last = Math.max(last + 1, k.length ? mean(k.map(t => y[t.id])) : 0); y[h.id] = last; (at[1] ??= []).push(last); }
  for (const h of order.filter(h => lvl[h.id] > 2).sort((a, b) => lvl[a.id] - lvl[b.id])) { // 가까운 빈 줄. 건너뛰는 선이 지나갈 칸도 비어 있어야 한다
    const l = lvl[h.id], lo = Math.min(...from(h).map(p => src(p) ? lvl[src(p).id] : 0)) + 1, want = mean(from(h).map(p => src(p) ? y[src(p).id] : 0));
    const r = [...Array(40).keys()].map(i => i / 2).filter(v => { for (let c = lo; c <= l; c++) if (busy(c, v)) return false; return true; }).sort((a, b) => Math.abs(a - want) - Math.abs(b - want))[0]; y[h.id] = r; at[l].push(r);
  }
  const xy = h => [lvl[h.id] * PX + 6, y[h.id] * PY + 6], ry = mean(at[1]) * PY + 6, L = [], T = [];
  for (const h of hs) for (const p of from(h)) {
    const g = src(p), [x2, y2] = xy(h), [x1, y1] = g ? xy(g) : [6, ry], many = from(h).length > 2 || h.q, c = h.q ? 'b' : many ? 'k2' : g ? OC[E[p].o][1] : 'trunk';
    L.push(line(side(x1 + W, y1 + H0 / 2, x1 + PX, y2 + H0 / 2) + `H${x2}`, c, h.q ? 'd' : '', ft(g ? g.id : root, h.id)));
    if (g ? inDs(g).length > 1 : p != root) T.push([x1 + W + (PX - W) / 2, (y1 + y2 + H0) / 2, p]);
  }
  const B = hs.map(h => { const [x, yy] = xy(h); if (h.q) return box({ x, y: yy, w: W, h: H0, c: 'b', icon: 'merge', t: esc(h.q.t), cls: 'dash wrap', attr: `data-p="${h.q.id}" data-key="${h.id}"` }); const es = inDs(h), s = HS[status(es)]; return box({ x, y: yy, w: W, h: H0, c: s[1], icon: s[2], t: HT[h.id], s: es.length > 1 ? `실험 ${es.length}개, ${s[0]}` : `${es[0].id} <em>${es[0].d == null ? '실패' : sg(es[0].d)}</em>`, attr: `data-h="${h.id}" data-key="${h.id}"` }); });
  B.push(box({ x: 6, y: ry, w: W, h: H0, c: 'trunk', icon: 'base', t: '기준 모델', s: `${root} ${E[root].m.toFixed(4)}`, attr: `data-x="${root}" data-key="${root}"` }));
  return { w: Math.max(...Object.values(lvl)) * PX + W + 12, h: (Math.max(...Object.values(y)) + 1) * PY, html: `<svg width="1" height="1">${L.join('')}</svg>${B.join('')}${T.map(([x, y, t]) => tag(x, y, t)).join('')}` };
}

/* 문장. 한 일, 결과는 기록에서 만들고 해석만 사람이나 AI가 쓴 글이다 */
const bat = s => { const c = String(s).at(-1), n = '0136780'.includes(c) && /\d/.test(c); if (/\d/.test(c)) return n ? ('178'.includes(c) ? 2 : 1) : 0; if (/[MNmn]/.test(c)) return 1; if (/[LRl]/.test(c)) return 2; const k = (c.charCodeAt() - 44032) % 28; return k > 0 ? (k == 8 ? 2 : 1) : 0; };
const jo = (s, a, b) => s + (bat(s) ? a : b), ro = s => s + (bat(s) == 1 ? '으로' : '로');
const f4 = x => Math.abs(x).toFixed(4);
function did(e) {
  if (U.lang == 'en') return didEn(e);
  const p = E[e.p], c = e.cfg, s = ds(e), rows = c.test_size ? [341, 228] : pre(e.id) == 'bc' ? [455, 114] : [353, 89], rep = `학습 ${rows[0]}행, 시험 ${rows[1]}행으로 나누는 일을 20번 반복했습니다.`;
  if (!p) return `전처리 없이 선형 모델만 학습했습니다. ${rep}`;
  if (e.ps) return `${e.ps.join(', ')}의 예측을 다수결로 합쳤습니다. ${rep}`;
  const k = diff(e, p)[0], a = p.cfg[k], b = c[k];
  const t = { model: () => `모델을 ${MN[a]}에서 ${ro(MN[b])} 바꿨습니다`, scale: () => b ? '표준화를 켰습니다' : '표준화를 껐습니다', regularization: () => `규제 α를 ${a}에서 ${ro(b)} ${b > a ? '키웠습니다' : '줄였습니다'}`,
    encoder: () => a ? `PCA를 같은 ${c.latent_dim}차원의 오토인코더로 바꿨습니다` : `입력 ${s.cols}열을 PCA로 ${c.latent_dim}차원까지 줄였습니다`, latent_dim: () => `잠재 차원을 ${a}에서 ${ro(b)} 늘렸습니다`, max_depth: () => `트리 깊이를 ${ro(b)} 제한했습니다`,
    class_weight: () => '적은 쪽 클래스의 가중치를 높여 균형을 맞췄습니다', square: () => '모든 열의 제곱을 새 열로 더했습니다', drop: () => '상관이 0.9를 넘는 열을 뺐습니다', feat: () => FN[b][3], test_size: () => '분할을 80 / 20에서 60 / 40으로 바꿨습니다' }[k]();
  return `${p.id}(${name(p)})에서 ${t}. 다른 설정은 그대로 두고, ${rep}`;
}
function got(e) {
  if (U.lang == 'en') return gotEn(e);
  const p = E[e.p], s = ds(e), J = s.met == 'R²' ? '는' : '은';
  if (e.m == null) return '실행이 멈춰 점수가 없습니다.';
  if (!p) return `${s.met} 평균은 ${e.m.toFixed(4)}입니다. 이후 실험은 이 점수에서 출발합니다.`;
  if (!fair(e, p)) return `${s.met} 평균은 ${e.m.toFixed(4)}입니다. 시험에 쓴 행이 달라 ${jo(p.id, '과', '와')} 점수를 바로 비교할 수 없습니다. 이 분할의 새 기준으로 씁니다.`;
  const r = stat(p, e), up = r.d.filter(x => x > 0).length, dn = r.d.filter(x => x < 0).length, m = s.m, tie = 20 - up - dn;
  if (tie == 20) return `${s.met} 평균이 ${ro(e.m.toFixed(4))} ${jo(p.id, '과', '와')} 같습니다. 20번 모두 점수가 똑같아 차이가 없다고 봅니다.`;
  return `${e.ps ? `재료 중 평균이 가장 좋은 ${jo(p.id, '과', '와')} 비교했습니다. ` : ''}${s.met} 평균이 ${p.m.toFixed(4)}에서 ${ro(e.m.toFixed(4))} ${f4(e.d)} ${e.d > 0 ? '올랐습니다' : '내렸습니다'}. 같은 시드끼리 비교하면 ${up == 20 ? '20번 모두 올랐습니다' : dn == 20 ? '20번 모두 내렸습니다' : `20번 중 ${up}번 오르고 ${dn}번 내렸습니다`}${tie ? `(${tie}번은 같음)` : ''}. `
    + { improved: '차이의 95% 구간이 모두 0보다 커서 개선으로 봅니다.', worsened: '차이의 95% 구간이 모두 0보다 작아 악화로 봅니다.', equivalent: `차이의 95% 구간이 ±${m} 안에 들어 차이가 없다고 봅니다.`, unclear: `차이의 95% 구간이 ${sg(r.lo)}부터 ${sg(r.hi)}까지라 우연인지 실제 차이인지 가릴 수 없습니다.` + (e.v == 'refutes' ? ` 다만 ${m} 이상 오를 가능성은 낮아 가설은 반박됐습니다.` : '') }[e.o];
}
const READ = {
  'bc-01': ['모든 비교의 출발점', '이 데이터는 열마다 단위가 크게 달라, 값이 큰 열이 학습을 끌고 갈 수 있습니다. 그래서 다음 실험으로 표준화를 골랐습니다.'],
  'bc-02': ['가장 믿을 만한 개선', '열의 단위를 맞추자 규제가 모든 열에 고르게 걸린 것으로 보입니다. 같은 분할에서는 이후 어떤 실험도 이 모델보다 확실히 낫지 않았습니다.'],
  'bc-03': ['규제가 너무 강해 덜 배움', '학습 점수도 0.9872에서 0.9489로 함께 떨어졌습니다. 과적합을 막았다기보다, 모델이 데이터를 충분히 배우지 못한 쪽에 가깝습니다.'],
  'bc-04': ['과적합 쪽으로 움직였지만 확정은 못 함', '학습 점수는 0.9908로 올랐는데 시험 점수는 내렸습니다. 과적합이 조금 늘어난 모습이지만, 구간이 0을 걸쳐 확정할 수 없습니다.'],
  'bc-05': ['2차원으로는 정보가 부족', '30열을 2개로 줄이면서 예측에 필요한 정보도 버려진 것으로 보입니다. 학습 점수가 0.9872에서 0.9496으로 함께 떨어진 점이 이를 뒷받침합니다.'],
  'bc-06': ['차원을 늘리는 방향은 맞아 보임', '대부분의 시드에서 올랐지만 시드마다 오른 폭이 달라 구간이 0을 조금 걸쳤습니다. 2차원이 너무 좁았다는 점은 bc-11에서도 똑같이 나타났습니다.'],
  'bc-07': ['5차원 이후로는 오르는 폭이 작음', '필요한 정보가 5차원에 이미 대부분 담긴 것으로 보입니다. 압축하지 않은 bc-02와도 점수가 거의 같습니다.'],
  'bc-08': ['20차원이면 원본과 같은 수준', '30열을 20개로 줄이고도 압축하지 않은 bc-02와의 차이가 ±0.01 안에 들었습니다. 차원을 더 찾아도 얻을 것은 적어 보입니다.'],
  'bc-09': ['불가능한 설정이라 멈춤', '입력이 30열이라 PCA로 만들 수 있는 차원은 최대 30입니다. 모델이 나쁜 것이 아니라 40이라는 값이 잘못됐습니다. 30 이하로 고치면 다시 돌릴 수 있습니다.'],
  'bc-10': ['오토인코더의 이점이 보이지 않음', '학습할 값은 1,088개인데 학습 행은 455개라 잘 배우기 어려웠을 수 있습니다. 2차원에서만 비교했으므로 다른 차원의 결과는 알 수 없습니다.'],
  'bc-11': ['2차원이 너무 좁았음', '8차원으로 늘리자 확실히 올랐습니다. 그래도 표준화만 한 bc-02보다 평균이 0.0096 낮아, 이 데이터에서 오토인코더를 쓸 이유는 아직 없습니다.'],
  'bc-12': ['학습 행을 외웠지만 나아지지 않음', '학습 점수는 1.0인데 시험 점수는 0.9603입니다. 선형 모델로도 잘 나뉘는 데이터라 복잡한 모델의 이점이 적은 것으로 보입니다.'],
  'bc-13': ['외우는 정도만 줄고 점수는 그대로', '학습 점수가 1.0에서 0.9777로 내려가 외우는 정도는 줄었습니다. 시험 점수는 한 번도 오르지 않아, 깊이가 문제의 핵심은 아니었던 것으로 보입니다.'],
  'bc-14': ['트리에는 표준화가 필요 없음', '트리는 값의 크기가 아니라 순서로 나누기 때문에 단위를 맞추지 않아도 결과가 거의 같습니다. 트리 모델에서는 표준화를 빼도 됩니다.'],
  'bc-15': ['대부분의 시드에서 선형 모델보다 낮음', '랜덤 포레스트처럼 학습 점수가 1.0입니다. 기본 설정 하나만 시험했으므로 학습률이나 트리 수를 조절한 결과는 아직 모릅니다.'],
  'bc-16': ['단위를 맞추지 않아 불리한 비교', 'kNN은 거리로 이웃을 찾으므로 값이 큰 열이 거리를 거의 결정합니다. 이 결과만으로 kNN이 나쁘다고 할 수 없어 표준화를 켜고 다시 봤습니다.'],
  'bc-17': ['이 데이터에서 가장 크게 오른 변경', '단위를 맞추자 모든 열이 거리 계산에 고르게 들어간 것으로 보입니다. 그래도 평균은 표준화한 선형 모델 bc-02보다 0.0078 낮습니다.'],
  'bc-18': ['곡선 경계를 써도 나아지지 않음', '직선에 가까운 경계로도 잘 나뉘는 데이터라는 뜻일 수 있습니다. 기본 설정 하나만 시험했으므로 C와 커널 폭을 조절하면 달라질 수 있습니다.'],
  'bc-19': ['균형을 맞춰도 얻는 것이 없음', '악성이 37%라 불균형이 심하지 않습니다. 가중치로 고칠 문제가 처음부터 크지 않았던 것으로 보입니다.'],
  'bc-20': ['시드마다 결과가 엇갈림', '열이 30개에서 60개로 늘어 학습 점수는 0.9903으로 올랐지만 시험 점수는 오르지 않았습니다. 효과가 있는지 없는지 말하려면 행이 더 많은 데이터가 필요합니다.'],
  'bc-21': ['다른 분할에서 쓸 새 기준', '모델은 bc-01과 같고 시험 행만 114개에서 228개로 늘렸습니다. 표준화 효과가 분할을 바꿔도 나오는지 확인하려고 만들었습니다.'],
  'bc-22': ['분할을 바꿔도 표준화 효과가 나옴', '표준화 효과가 80 / 20 분할에서만 나온 우연이 아니라는 근거입니다.'],
  'bc-23': ['열을 줄여도 평균은 비슷', `30열이 ${E['bc-23'].cols.join('~')}열로 줄었습니다. 평균은 조금 낮을 뿐이지만 구간이 ±0.01을 벗어나, 점수가 유지된다고 확정하지 못했습니다.`],
  'bc-24': ['평균은 1위지만 이득은 확인 안 됨', '재료 중 가장 좋은 bc-08과 거의 같습니다. 세 모델이 같은 표본에서 틀리면 다수결로 고칠 수 있는 것이 적습니다. 모델 세 개를 돌리는 비용만큼의 이득은 보이지 않습니다.'],
  'bc-25': ['평균은 조금 높지만 우연과 구분 안 됨', '20번 중 10번은 bc-02와 점수가 똑같습니다. 표준화만으로도 이미 잘 맞는 모델이라, 치우친 값을 펴서 얻을 것이 적었던 것으로 보입니다.'],
  'bc-26': ['10열만으로도 평균은 비슷', '열을 셋 중 하나로 줄였는데 평균은 0.0024만 낮아졌습니다. 다만 시드마다 오르내림이 커서, 점수가 유지된다고 확정하지는 못했습니다.'],
  'bc-27': ['점수가 한 번도 바뀌지 않음', '20번 모두 시험 점수가 bc-02와 같습니다. 두 열이 이미 모델에 들어 있어, 곱한 열이 더해 준 정보가 거의 없었던 것으로 보입니다.'],
  'bc-28': ['열을 10개 늘려도 나아지지 않음', '학습 점수는 0.9872에서 0.9888로 올랐지만 시험 점수는 11번 내렸습니다. 나누기 전의 두 열이 이미 있어 새 정보가 적었던 것으로 보입니다.'],
  'db-01': ['모든 비교의 출발점', 'R²는 1에 가까울수록 좋고, 0이면 평균값만 답하는 것과 같습니다. 0.4120은 환자마다 다른 진행 정도를 일부만 설명한다는 뜻입니다.'],
  'db-02': ['확실히 올랐지만 이유는 확인이 필요', '이 데이터는 열 크기가 이미 맞춰져 있습니다. 단위를 맞춘 효과가 아니라, 표준화로 규제가 약해진 효과일 수 있습니다.'],
  'db-03': ['규제를 100배로 키워도 비슷함', '오른 시드와 내린 시드가 10개씩입니다. 표준화한 뒤에는 이 범위의 규제가 점수를 크게 바꾸지 않는 것으로 보입니다.'],
  'db-04': ['학습 행을 외운 모습', '학습 점수는 0.9231인데 시험 점수는 0.4034입니다. 353행을 외우고 새 환자에는 잘 맞지 않은 모습입니다.'],
  'db-05': ['이 데이터에서 가장 크게 떨어진 변경', '10열을 2개로 줄이자 모든 시드에서 떨어졌습니다. 열마다 서로 다른 정보가 들어 있어 2차원에는 다 담기지 않은 것으로 보입니다.'],
  'db-06': ['2차원에서 잃은 점수를 되찾음', '모든 시드에서 올랐고 이 데이터에서 가장 크게 오른 변경입니다. 다만 압축하지 않은 db-02보다는 평균이 0.0078 낮습니다.'],
  'db-07': ['열을 두 배로 늘려도 평균은 그대로', '학습 점수는 0.5242에서 0.5477로 올랐지만 시험 점수는 거의 같습니다. 제곱한 열이 새 정보를 거의 더하지 못한 것으로 보입니다.'],
  'db-08': ['과적합이 크게 나타남', '학습 점수는 0.8445인데 시험 점수는 0.3667입니다. 행이 353개뿐이라 복잡한 모델이 불리했던 것으로 보입니다.'],
  'db-09': ['도움이 되는 방향이지만 확정은 못 함', '학습 점수가 0.9231에서 0.5873으로 내려가 외우는 정도가 크게 줄었습니다. 시험 점수도 대부분의 시드에서 올랐지만 구간이 0을 걸쳤습니다.'],
  'db-10': ['오른 시드가 더 많지만 확정은 못 함', '20번 중 13번 올랐습니다. EDA에서 본 차이가 실제로 도움이 될 수 있지만, 442행으로는 우연과 구분되지 않습니다.'],
  'db-11': ['오른 시드가 더 많지만 확정은 못 함', '20번 중 14번 올랐습니다. 오른 폭이 0.0037로 작아, 확인하려면 행이 더 많은 데이터가 필요합니다.'],
  'db-12': ['이 데이터에서 평균은 가장 높음', '두 열을 함께 넣었으므로 어느 열 덕분인지는 이 실험만으로 알 수 없습니다. 하나씩 넣은 db-10, db-11도 차이가 불분명합니다.'],
  'db-13': ['한 열을 빼도 점수가 그대로', 's1의 정보가 s2와 다른 열에 거의 남아 있는 것으로 보입니다. 열을 줄이고 싶다면 빼도 되는 열입니다.'],
};
const idl = s => s.replace(/\b(?:bc|db)-\d\d\b/g, i => `<button class="id" data-x="${i}">${i}</button>`);
const say = l => `<dl class="say">${l.filter(x => x[1]).map(([t, b]) => `<dt>${t}</dt><dd>${idl(b)}</dd>`).join('')}</dl>`;
const ai = '<small class="by">AI 해석</small>';
const polite = s => s.replace(/았다\./g, '았습니다.').replace(/있다\./g, '있습니다.').replace(/쓴다\./g, '씁니다.').replace(/한다\./g, '합니다.');
const story = e => { const k = D.E.filter(x => par(x).includes(e.id)).map(x => x.id); return say([['한 일', did(e)], ['가설', e.h && `<button class="hy" data-h="${e.h}">${esc(H[e.h].t)}</button> ${pill(HS[VC[e.v]])}<br>${polite(esc(H[e.h].why))}`], ['결과', got(e)], ['해석' + ai, READ[e.id][1]], ['이어진 실험', k.join(', ')]]).replace(new RegExp(`<button class="id" data-x="${e.id}">(.*?)</button>`, 'g'), '$1'); };
const M4 = i => E[i].m.toFixed(4);
const GIST = {
  bc: () => [['오른 것', '표준화의 효과가 가장 뚜렷합니다. 선형 모델과 kNN 모두 올랐고, 학습 60 / 시험 40으로 나눠도 올랐습니다. 오토인코더는 2차원에서 8차원으로 늘리자 올랐습니다.'],
    ['떨어진 것', '규제를 α 100으로 키우거나 입력을 2차원으로 줄이면 떨어졌습니다.'],
    ['효과 없던 것', '랜덤 포레스트, 그래디언트 부스팅, RBF SVM으로 바꿔도 선형 모델보다 나아지지 않았습니다.'],
    ['아직 모르는 것', '규제를 줄이거나, 제곱한 열을 더하거나, 겹치는 열을 뺀 효과는 우연과 구분되지 않았습니다. EDA를 보고 만든 로그 변환도 마찬가지입니다.']],
  db: () => [['오른 것', '표준화로 올랐습니다. PCA는 2차원에서 5차원으로 늘리면 오르지만, 압축하지 않은 db-02에는 평균이 못 미칩니다.'],
    ['떨어진 것', '입력을 2차원으로 줄이거나 그래디언트 부스팅으로 바꾸면 떨어졌습니다.'],
    ['효과 없던 것', `랜덤 포레스트로 바꿔도 나아지지 않았습니다. 학습 점수는 ${E['db-04'].tr.toFixed(4)}인데 시험 점수는 ${ro(M4('db-04'))}, 학습 행을 외운 모습입니다.`],
    ['아직 모르는 것', '규제를 키우거나, 제곱한 열을 더하거나, 트리 깊이를 제한한 효과는 우연과 구분되지 않았습니다. 곱한 열 두 개를 함께 넣은 db-12의 평균이 가장 높지만 이것도 확실하지 않습니다.']],
};
/* 평균이 그때까지의 최고를 넘은 실험마다 계단 하나 */
// 점수 차이 목록. 기본은 확실한 차이만
const effects = all => exps().filter(e => e.d != null && (all || ['improved', 'worsened'].includes(e.o))).sort((a, b) => b.d - a.d);
function stairs() {
  const st = []; for (const e of exps()) if (e.m != null && !e.cfg.test_size) { const p = st.at(-1)?.r; if (!p || e.m > p.m) st.push({ r: e, rest: [], v: p ? verdict(stat(p, e), DS[V.ds].m) : 'baseline', d: p ? stat(p, e).m : null }); else st.at(-1).rest.push(e); }
  return st;
}


/* Wiki: AI가 MLGraph 도구로 시험 기록을 읽고 쓴 글이다. import_wiki.py가 옮긴다 */
const KK = { insight: ['인사이트', 'k2', 'idea'], method: ['방법론', 'k4', 'layers'], info: ['정보', 'k1', 'base'] };
const { know: KNOW, docs: DOCS } = JSON.parse(document.getElementById('wiki').textContent);
const know = () => [...KNOW, ...U.K];
const prj = () => [{ id: 'bc', n: '유방암 분류' }, { id: 'db', n: '당뇨 진행 예측' }], pn = id => prj().find(p => p.id == id)?.n || '지운 프로젝트';
const seenK = k => k.from == V.ds ? '여기서 나옴' : (c => c ? (c.ok ? '여기서도 맞음' : c.ok === null ? '여기서는 판단 불가' : '여기서는 맞지 않음') : '여기서는 아직 확인 전')(k.ck.find(c => c.p == V.ds));
/* 문서의 판은 오래된 것부터, s는 요약, b는 본문, n은 바꾼 내용, p는 고친 프로젝트 */
if (U.wk != 1) { U.K.forEach((k, i) => k.id = 'K-' + (KNOW.length + 1 + i)); U.own.forEach(o => delete o.k); U.W = {}; U.wk = 1; } // 예시 Wiki를 쓰던 브라우저에 남은 번호를 옮긴다
const citesOf = b => [...new Set([...b.matchAll(/\[(K-\d+)\]/g)].map(m => m[1]))], linksOf = b => [...new Set([...b.matchAll(/\[\[([^\]]+)\]\]/g)].map(m => m[1]))];
const vers = d => { const v = [...d.v]; for (const i of U.W?.[d.id] || []) if (v[i - 1]) v.push({ ...v[i - 1], n: `${i}판으로 되돌림`, me: true }); return v; };
const live = d => vers(d).at(-1), byT = t => DOCS.find(d => d.t == t), using = k => DOCS.filter(d => citesOf(live(d).b).includes(k)), loose = () => know().filter(k => !using(k.id).length);
const has = (...t) => (V.kq || '').toLowerCase().split(/\s+/).filter(Boolean).every(w => t.join(' ').toLowerCase().includes(w));
const dfind = () => DOCS.filter(d => has(d.t, live(d).s, live(d).b));
function md(b, no) { // 문서에 쓰는 만큼의 마크다운
  const thin = x => x.replace(/((?:\s*\[K-\d+\])+)([.!?])(?=[^\n]*?((?:\s*\[K-\d+\])+)[.!?])/g, (m, c, e, n) => c.trim() == n.trim() ? e : m); // 바로 다음 문장과 근거가 같으면 번호는 마지막에 한 번만
  const inl = x => esc(thin(x)).replace(/((?:\s*\[K-\d+\])+)([.!?]?)/g, (_, c, e) => e + citesOf(c).map(k => `<button class="ref" data-kk="${k}" title="${esc(know().find(x => x.id == k)?.t || k)}" aria-label="근거 ${no.indexOf(k) + 1}">${no.indexOf(k) + 1}</button>`).join('')).replace(/\[\[([^\]]+)\]\]/g, (_, t) => byT(t) ? `<button class="lnk" data-w="${byT(t).id}">${t}</button>` : t).replace(/([^\s<>]+)((?:<button class="ref"[^>]*>\d+<\/button>)+)/g, '<span class="nb">$1$2</span>').replace(/^제안: /, `<b class="sug">${tr('제안')}</b>`);
  const out = []; let tag = '';
  for (const l of b.split('\n')) {
    if (/^관련 문서:/.test(l)) continue; // 아래 '이어진 문서'에 나온다
    const m = /^(## |> |- |\d+\. )?(.*)$/.exec(l), t = { '## ': 'h3', '> ': 'aside', '- ': 'ul' }[m[1]] || (m[1] ? 'ol' : m[2] ? 'p' : ''), li = t == 'ul' || t == 'ol';
    if (tag != t) { if (['ul', 'ol', 'aside'].includes(tag)) out.push(`</${tag}>`); if (['ul', 'ol', 'aside'].includes(t)) out.push(`<${t}>${t == 'aside' ? `<b>${tr('확인 전')}</b>` : ''}`); tag = t; }
    if (t) out.push(li ? `<li>${inl(m[2])}</li>` : t == 'aside' ? `<p>${inl(m[2])}</p>` : `<${t}>${inl(m[2])}</${t}>`);
  }
  if (['ul', 'ol', 'aside'].includes(tag)) out.push(`</${tag}>`); return out.join('');
}
const srcs = ks => ks.map((id, i) => { const k = know().find(k => k.id == id); if (!k) return ''; const bad = k.ck.filter(c => c.ok === false), yes = k.ck.filter(c => c.ok), un = k.ck.filter(c => c.ok === null); return `<li><button class="src" data-kk="${id}"><i>${i + 1}</i><span><b data-ko>${esc(k.t)}</b><span class="kf"><span>${esc(pn(k.from))}에서 나옴</span>${yes.map(c => `<span class="ok">${I('ck')}${esc(pn(c.p))}에서도 맞음</span>`).join('')}${bad.map(c => `<span class="no">${I('x')}${esc(pn(c.p))}에서는 맞지 않음</span>`).join('')}${un.map(c => `<span class="un">${I('q')}${esc(pn(c.p))}에서는 판단 불가</span>`).join('')}${k.ck.length ? '' : '<span class="m">다른 곳에서 확인 전</span>'}</span></span></button></li>`; }).join('');
function article(d) {
  const all = vers(d), n = V.wv && V.wv < all.length ? V.wv : all.length, v = all[n - 1], ks = citesOf(v.b), rel = DOCS.filter(o => o != d && (linksOf(v.b).includes(o.t) || linksOf(live(o).b).includes(d.t)));
  return `<article class="wa"><button class="btn bk" data-bk>${I('prev')}목록</button>${n < all.length ? `<div class="old"><span>${n}판을 보고 있습니다. 지금은 ${all.length}판입니다.</span><button class="btn" data-ver="">지금 판 보기</button><button class="btn p" data-back="${n}">이 판으로 되돌리기</button></div>` : ''}
<h2 data-ko>${esc(d.t)}</h2><p class="wm"><small class="by">AI가 정리함</small><span>${n}판</span><span>근거 ${ks.length}개</span></p><p class="ws" data-ko>${esc(v.s)}</p>
<div class="wb" data-ko>${md(v.b, ks)}</div>
<section><h3>근거와 확인 결과</h3><ol class="srcs">${srcs(ks)}</ol></section>
${rel.length ? `<section><h3>이어진 문서</h3><div class="acts2">${rel.map(o => `<button class="btn" data-w="${o.id}" data-ko>${esc(o.t)}</button>`).join('')}</div></section>` : ''}
<section><h3>변경 기록</h3><ul class="hist">${all.map((x, i) => `<li><button data-ver="${i + 1 == all.length ? '' : i + 1}" aria-pressed="${i + 1 == n}"><b>${i + 1}판</b><span ${x.me ? '' : 'data-ko'}>${esc(x.n)}</span><span class="m">${x.me ? '내가 고침' : `${esc(pn(x.p))}에서 ${i ? '고침' : '씀'}`}</span></button></li>`).reverse().join('')}</ul></section></article>`;
}
function kmap() { // 왼쪽은 프로젝트, 오른쪽은 문서. 문서끼리는 오른쪽 바깥으로 잇는다
  const ds = dfind(), H0 = 62, PY = 88, X = 440, W = 330, mid = i => i * PY + 6 + H0 / 2, L = [], B = [], kn = d => citesOf(live(d).b).map(id => know().find(k => k.id == id)).filter(Boolean);
  const ps = prj().filter(p => ds.some(d => kn(d).some(k => k.from == p.id || k.ck.some(c => c.p == p.id)))), h = Math.max(ds.length, ps.length * 2, 1) * PY, py = i => (i + .5) * h / ps.length - H0 / 2; let out = 0;
  ds.forEach((d, i) => {
    ps.forEach((p, j) => { const ks = kn(d), l = [ks.some(k => k.from == p.id) && 'trunk', ks.some(k => k.ck.some(c => c.p == p.id && c.ok)) && 'ok', ks.some(k => k.ck.some(c => c.p == p.id && c.ok === false)) && 'no', ks.some(k => k.ck.some(c => c.p == p.id && c.ok === null)) && 'un'].filter(Boolean); l.forEach((c, n) => { const o = (n - (l.length - 1) / 2) * 9; L.push(line(side(206, py(j) + H0 / 2 + o, X, mid(i) + o), c, c == 'no' || c == 'un' ? 'd' : '', ft('p' + p.id, d.id))); }); });
    ds.forEach((o, j) => { if (j > i && (linksOf(live(d).b).includes(o.t) || linksOf(live(o).b).includes(d.t))) { const w = 40 + (j - i) * 26; out = Math.max(out, w); L.push(line(`M${X + W} ${mid(i)}C${X + W + w} ${mid(i)} ${X + W + w} ${mid(j)} ${X + W} ${mid(j)}`, 'k2', '', ft(d.id, o.id))); } });
    B.push(box({ x: X, y: i * PY + 6, w: W, h: H0, c: 'trunk', icon: 'book', t: `<span data-ko>${esc(d.t)}</span>`, s: `근거 ${kn(d).length}개`, attr: `data-w="${d.id}" data-key="${d.id}"` }));
  });
  ps.forEach((p, i) => B.push(box({ x: 6, y: py(i), w: 200, h: H0, c: 'trunk', icon: 'data', t: esc(p.n), s: '프로젝트', attr: `data-prj="${p.id}" data-key="p${p.id}"` })));
  return { w: X + W + out * .75 + 12, h: h + 12, html: `<svg width="1" height="1">${L.join('')}</svg>${B.join('')}` };
}

/* 연결은 AI 앱 쪽에서 한 번 하고, 프로젝트는 폴더를 열어 기록하면 저절로 생긴다 */
const cmd = (t, id) => `<div class="cmd"><pre id="${id}" tabindex="0">${esc(t)}</pre><button class="btn" data-copy="${id}">복사</button></div>`;

/* 온톨로지 */
const KN = { assumption: ['전제', 'k1'], hypothesis: ['가설', 'k2'], experiment: ['실험', 'k3'], change: ['변경', 'k4'], result: ['결과', 'k5'], lesson: ['결론', 'k7'], proposal: ['제안', 'k6'] };
const RN = { tests: ['검증하는 가설', '검증한 실험'], assumes: ['전제', '이 전제를 쓰는 가설'], applies: ['바꾼 설정', '적용한 실험'], compared_to: ['앞 실험', '이어진 실험'], produced: ['결과', '실험'], supports: ['지지하는 가설', '지지하는 결과'], refutes: ['반박하는 가설', '반박하는 결과'], inconclusive: ['판단 불가 가설', '판단 불가 결과'], evidence: ['근거 실험', '근거로 쓴 글'], about: ['대상 가설', '결론'], leads_to: ['다음', '나온 곳'], supersedes: ['대체한 이전 결론', '새 결론'] };
const nodeName = n => tr(nodeKo(n)), nodeKo = n => n.k == 'experiment' ? `${n.id} ${name(E[n.id])}` : n.k == 'result' ? `${n.id.slice(2)} ${E[n.id.slice(2)].m?.toFixed(4) ?? '실패'}` : n.k == 'hypothesis' ? HT[n.id] : n.k == 'lesson' ? '결론: ' + (HT[D.X.find(x => x[0] == n.id && x[1] == 'about')?.[2]] || n.t) + (D.X.some(x => x[1] == 'supersedes' && x[2] == n.id) ? ' (이전 판)' : '') : n.t.replace(/alpha=/g, 'α ');
function scope() { // 고른 데이터와 이어진 항목만
  const keepIds = new Set(D.N.filter(n => /^(r-|c-)?(bc|db)-\d\d$/.test(n[0]) && n[0].includes(V.ds + '-')).map(n => n[0]));
  for (const [r, i, j] of [['tests', 0, 2], ['assumes', 0, 2], ['evidence', 2, 0]]) for (const x of D.X) if (x[1] == r && keepIds.has(x[i])) keepIds.add(x[j]);
  return keepIds;
}
const layouts = {};
function force(ids, links, key) {
  if (layouts[key]) return layouts[key];
  let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, P = ids.map((id, i) => ({ id, x: Math.cos(i * 2.4) * 26 * Math.sqrt(i + 1), y: Math.sin(i * 2.4) * 26 * Math.sqrt(i + 1) + rnd(), vx: 0, vy: 0 }));
  const at = Object.fromEntries(P.map(p => [p.id, p])), S = links.map(x => [at[x[0]], at[x[2]]]);
  for (let t = 0; t < 420; t++) {
    const a = 1 - t / 420;
    for (let i = 0; i < P.length; i++) for (let j = 0; j < i; j++) { const p = P[i], q = P[j], dx = p.x - q.x, dy = p.y - q.y, r = Math.max(dx * dx + dy * dy, 60), f = (N[p.id].k == 'hypothesis' || N[q.id].k == 'hypothesis' ? 11000 : 6500) / r * a / Math.sqrt(r); p.vx += dx * f; p.vy += dy * f; q.vx -= dx * f; q.vy -= dy * f; }
    for (const [p, q] of S) { const dx = q.x - p.x, dy = q.y - p.y, r = Math.hypot(dx, dy) || 1, f = (r - 92) * .06 * a / r; p.vx += dx * f; p.vy += dy * f; q.vx -= dx * f; q.vy -= dy * f; }
    for (const p of P) { p.vx -= p.x * .006 * a; p.vy -= p.y * .014 * a; p.x += p.vx *= .82; p.y += p.vy *= .82; }
  }
  const x0 = Math.min(...P.map(p => p.x)) - 60, y0 = Math.min(...P.map(p => p.y)) - 40; P.forEach(p => { p.x -= x0; p.y -= y0; });
  return layouts[key] = { at, w: Math.max(...P.map(p => p.x)) + 60, h: Math.max(...P.map(p => p.y)) + 50 };
}
function net() {
  const sc = scope(), ids = D.N.filter(n => sc.has(n[0]) && V.kinds.includes(n[1])).map(n => n[0]), on = new Set(ids);
  const links = D.X.filter(x => on.has(x[0]) && on.has(x[2]));
  // 결과를 숨기면 가설과 실험은 검증 관계로 이어져 있다
  const g = force(ids, links, V.ds + V.kinds.join()), near = V.sel && on.has(V.sel) ? new Set([V.sel, ...links.filter(x => x[0] == V.sel || x[2] == V.sel).flatMap(x => [x[0], x[2]])]) : null;
  const deg = {}; links.forEach(x => { deg[x[0]] = (deg[x[0]] || 0) + 1; deg[x[2]] = (deg[x[2]] || 0) + 1; });
  const L = links.map(x => { const p = g.at[x[0]], q = g.at[x[2]], hot = near && (x[0] == V.sel || x[2] == V.sel); return `<path d="M${p.x} ${p.y}L${q.x} ${q.y}" stroke="var(--${hot ? 'ink' : 'un'})" stroke-width="${hot ? 2.5 : 1.3}" opacity="${near && !hot ? .12 : hot ? 1 : .5}"/>`; });
  const B = ids.map(id => { const n = N[id], p = g.at[id], ex = n.k == 'experiment', r = ex ? 19 : n.k == 'hypothesis' ? 15 : 8 + Math.min(4, deg[id] || 0), show = n.k == 'hypothesis' || near?.has(id) && !ex; const t = nodeName(n); return `<g class="g ${V.sel == id ? 'on' : ''}" data-n="${id}" role="button" tabindex="0" aria-label="${n.k == 'lesson' ? '' : KN[n.k][0] + ' '}${esc(t)}" transform="translate(${p.x} ${p.y})" style="--c:var(--${KN[n.k][1]})" opacity="${near && !near.has(id) ? .18 : 1}"><title>${n.k == 'lesson' ? '' : KN[n.k][0] + ': '}${esc(t)}</title><circle r="${r}"/>${ex ? `<text class="in" y="4">${id.slice(3)}</text>` : ''}${show ? `<text y="${r + 16}">${esc(t.length > 18 ? t.slice(0, 17) + '…' : t)}</text>` : ''}</g>`; });
  return { w: g.w, h: g.h, html: `<svg class="net" width="${g.w}" height="${g.h}">${L.join('')}${B.join('')}</svg>` };
}
const RT = { tests: '검증', assumes: '전제', applies: '변경', compared_to: '비교', produced: '측정', judge: '판정', evidence: '근거', about: '해석', leads_to: '다음', supersedes: '대체' };
function schema() {
  const P = { assumption: [40, 0], hypothesis: [330, 0], experiment: [330, 190], change: [40, 190], result: [620, 95], lesson: [330, 380], proposal: [620, 380] }, W = 170, H0 = 62;
  const sc = scope(), cnt = (k) => D.N.filter(n => n[1] == k && sc.has(n[0])).length, c = k => { const [x, y] = P[k]; return { l: [x, y + H0 / 2], r: [x + W, y + H0 / 2], t: [x + W / 2, y], b: [x + W / 2, y + H0] }; };
  const R = [['hypothesis', 'l', 'assumption', 'r', '전제', 'assumes'], ['experiment', 't', 'hypothesis', 'b', '검증', 'tests'], ['experiment', 'l', 'change', 'r', '바꾼 설정', 'applies'], ['experiment', 'r', 'result', 'b', '측정', 'produced'], ['result', 't', 'hypothesis', 'r', '판정', 'supports refutes inconclusive'], ['lesson', 't', 'experiment', 'b', '근거', 'evidence'], ['lesson', 'r', 'proposal', 'l', '다음 제안', 'leads_to'], ['proposal', 't', 'experiment', 'r', '근거', 'evidence']];
  const L = [], T = [];
  for (const [a, i, b, j, t, r] of R) { const [x1, y1] = c(a)[i], [x2, y2] = c(b)[j], v = i == 't' || i == 'b', w = j == 't' || j == 'b', n = D.X.filter(x => r.split(' ').includes(x[1]) && N[x[0]].k == a && N[x[2]].k == b && sc.has(x[0]) && sc.has(x[2])).length; const k = 55; L.push(`<path class="e" marker-end="url(#ar)" d="M${x1} ${y1}C${v ? x1 : x1 + (i == 'l' ? -k : k)} ${v ? y1 + (i == 't' ? -k : k) : y1} ${w ? x2 : x2 + (j == 'l' ? -k : k)} ${w ? y2 + (j == 't' ? -k : k) : y2} ${x2} ${y2}" style="--c:var(--un)"/>`); T.push(tag((x1 + x2) / 2 + (v && !w ? (i == 't' && x1 > 500 ? 40 : 0) : 0), (y1 + y2) / 2 + (v != w ? (a == 'result' ? -10 : 14) : 0), `${t} ${n}`)); }
  return { w: 830, h: 450, html: `<svg width="1" height="1"><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L8 4L0 8z" fill="var(--un)"/></marker>${L.join('')}</svg>${Object.entries(P).map(([k, [x, y]]) => box({ x, y, w: W, h: H0, c: KN[k][1], icon: { assumption: 'base', hypothesis: 'idea', experiment: 'split', change: 'scale', result: 'score', lesson: 'ck', proposal: 'next' }[k], t: KN[k][0], s: cnt(k) + '개', attr: `data-kind="${k}"` })).join('')}${T.join('')}` };
}

/* 화면 */
const stage = (id, g) => `<div class="stage" data-cam="${id}" data-w="${g.w}" data-h="${g.h}"><div class="world" style="width:${g.w}px;height:${g.h}px">${g.html}</div></div>`;
const zoom = `<div class="tools" role="group" aria-label="확대와 축소"><button data-z="-1" aria-label="축소">${I('minus')}</button><button data-z="0" id="zv" aria-label="전체 보기">100%</button><button data-z="1" aria-label="확대">${I('plus')}</button></div>`;
const seg = (k, o) => `<div class="seg" role="group">${o.map(([v, t]) => `<button id="sg-${k}-${v}" data-set="${k}" data-v="${v}" aria-pressed="${V[k] == v}">${t}</button>`).join('')}</div>`;
const key = l => `<div class="key">${l.map(([t, c]) => `<span><i style="--c:var(--${c})"></i>${t}</span>`).join('')}</div>`;
const opts = sel => { const o = e => `<option value="${e.id}" ${e.id == sel ? 'selected' : ''}>${e.id}  ${esc(name(e))}</option>`; return exps().filter(e => stg(e) == 'base').map(o).join('') + Object.entries(STG).map(([k, [t]]) => { const l = exps().filter(e => stg(e) == k); return l.length ? `<optgroup label="${t}">${l.map(o).join('')}</optgroup>` : ''; }).join(''); };

const R = {
  summary() {
    const b = best(V.ds), t = topMean(V.ds), r = t != b && stat(b, t), l = exps(), sp = l.filter(e => e.cfg.test_size).length, bad = l.filter(e => e.m == null).length, n = effects(true).length - effects().length;
    return `<div class="sum"><section class="hero"><div><h2>최고 모델</h2><button data-x="${b.id}"><span class="big">${b.m.toFixed(4)}</span><br><span class="m">${ds(b).met}, 시드 20개 평균</span><br><b>${recipe(b)}</b> <span class="m">${b.id}</span></button></div>
<div class="pipe">${blocks(b).map((x, i) => (i ? `<span class="ar">${x.i}열</span>` : '') + box({ x: 0, y: 0, w: 0, h: 0, c: 'trunk', icon: x.icon, t: x.t, s: x.sub, attr: `data-b="${b.id}:${x.k}"` })).join('')}</div>
${r ? `<div class="why"><p>평균은 ${t.id} ${name(t)}(${t.m.toFixed(4)})이 더 높습니다. 하지만 차이 ${jo(f4(r.m), '은', '는')} 우연일 수 있어, 개선이 확인된 ${jo(b.id, '을', '를')} 골랐습니다.</p><button class="btn" data-cmp="${b.id},${t.id}">두 모델 비교</button></div>` : ''}</section>
<section class="${V.eff ? 'top' : ''}"><h2>요약 ${ai}</h2>${say((U.lang == 'en' ? GISTEN : GIST)[V.ds]())}</section>
<section><h2>변경별 점수 차이<small>바로 앞 실험과 비교</small></h2><div data-chart="effect" style="height:${effects(V.eff).length * 27 + 24}px;flex:none"></div>${n ? `<button class="btn" id="eff" aria-expanded="${!!V.eff}">${V.eff ? '확실한 차이만 보기' : `확실한 차이가 없는 ${n}개 보기`}</button>` : ''}</section>
<section class="wide"><h2>최고 점수가 바뀐 과정</h2><div data-chart="stairs" class="stairs"></div><ol class="steps">${stairs().map(x => `<li><button data-x="${x.r.id}"><b>${name(x.r)}</b> ${x.r.m.toFixed(4)}${x.d == null ? '' : ` <span class="m">${sg(x.d)} ${OC[x.v][0]}</span>`}</button></li>`).join('')}</ol>
<div class="mark"><span><i class="big1 ok"></i>확실한 개선</span><span><i class="big1"></i>평균만 최고</span><span><i></i>최고를 넘지 못함</span>${sp + bad ? `<span class="m">${[sp && `분할이 다른 ${sp}개`, bad && `실패한 ${bad}개`].filter(Boolean).join('와 ')}는 뺐습니다</span>` : ''}</div></section></div>`;
  },
  runs() {
    const sw = `<div class="dock">${seg('runs', [['graph', '그래프'], ['table', '표']])}${V.runs == 'graph' ? `<button class="btn" id="pro" aria-pressed="${!!V.pro}">다음 제안</button>` : ''}</div>`;
    if (V.runs == 'graph') return stage('runs' + V.ds + !!V.pro, tree()) + sw + zoom + key([['개선', 'ok'], ['악화, 실패', 'no'], ['불분명, 차이 없음', 'un'], ['기준', 'trunk'], ...(exps().some(e => e.ps) ? [['합친 실험', 'k2']] : [])]);
    const l = exps().sort((a, b) => V.sort == 'id' ? (a.id < b.id ? -1 : 1) : (b[V.sort] ?? -9) - (a[V.sort] ?? -9)), th = (k, t) => `<th class="r" ${V.sort == k ? 'aria-sort="descending"' : ''}><button data-sort="${k}">${t}</button></th>`;
    return `<div class="page" style="padding-top:72px"><table><thead><tr><th><button data-sort="id">실험</button></th><th>변경</th><th>앞 실험</th>${th('m', DS[V.ds].met)}${th('d', '차이')}<th>결과</th><th>한 줄 설명</th></tr></thead><tbody>${l.map(e => `<tr data-x="${e.id}"><td><button><b>${e.id}</b></button></td><td>${name(e)}</td><td>${e.p || ''}</td><td class="r">${e.m?.toFixed(4) ?? ''}</td><td class="r ${OC[e.o][1]}">${e.d == null ? '' : sg(e.d)}</td><td>${pill(OC[e.o])}</td><td>${READ[e.id][0]}</td></tr>`).join('')}</tbody></table></div>${sw}`;
  },
  model() {
    const e = E[V.model], ref = V.ref && e.p && !e.ps ? E[e.p] : null, sg0 = stg(e);
    return stage('model' + e.id + !!ref, flow(e, ref)) + `<div class="dock"><select class="c" id="mod" aria-label="실험">${opts(e.id)}</select><div class="seg" role="group" aria-label="바뀐 단계">${Object.entries(STG).filter(([k]) => exps().some(x => stg(x) == k)).map(([k, [t]]) => `<button id="st-${k}" data-st="${k}" aria-pressed="${sg0 == k}">${t}</button>`).join('')}</div>${e.p && !e.ps ? `<button class="btn" id="ref" aria-pressed="${V.ref}">앞 실험 ${e.p} 겹쳐 보기</button>` : ''}</div>` + zoom + (ref ? key([[`${e.id} ${name(e)}`, 'a'], [`${ref.id} ${name(ref)}`, 'b'], ['공통', 'trunk']]) : e.ps ? key(e.ps.map((p, i) => [`${p} ${name(E[p])}`, ['b', 'a', 'k2'][i]])) : '');
  },
  compare() {
    const a = E[U.A], b = E[U.B], both = a.m != null && b.m != null, ok = both && fair(a, b), r = ok && stat(b, a), v = ok && OC[verdict(r, ds(a).m)];
    return `<div class="cmp"><div class="pick"><label style="--c:var(--a)"><i>A</i><select class="c" id="A">${opts(a.id)}</select></label><button class="ib" id="swap" aria-label="A와 B 바꾸기">${I('swap')}</button><label style="--c:var(--b)"><i>B</i><select class="c" id="B">${opts(b.id)}</select></label></div>
<div class="box">${a == b ? '' : stage('cmp' + a.id + b.id, flow(a, b)) + zoom}</div><div class="res">${a == b ? '<p>서로 다른 실험을 고르세요.</p>' : !both ? `<p>${a.m == null ? a.id : b.id}은 실행에 실패해 점수가 없습니다.</p>${cfgTable(a, b)}` : !ok ? `${vs(a, b, '<b>직접 비교 불가</b>')}${unfair(a, b)}${cfgTable(a, b)}` : `<div class="vs"><div style="--c:var(--a)"><b>${a.id}</b><strong>${a.m.toFixed(4)}</strong></div>${pill([v[0] == '개선' ? 'A 우세' : v[0] == '악화' ? 'B 우세' : v[0], v[1], v[2]])}<div style="--c:var(--b)"><b>${b.id}</b><strong>${b.m.toFixed(4)}</strong></div></div>
<div><h3>시드별 ${ds(a).met}</h3><div class="strip" data-chart="strip" data-a="${a.id}" data-r="${b.id}"></div></div><div><h3>차이 (A − B)의 95% 구간</h3><span class="m">회색 띠 ±${ds(a).m}: 의미 없는 차이</span><div class="ci" data-chart="ci" data-a="${a.id}" data-r="${b.id}"></div></div>${cfgTable(a, b)}<div><button class="btn" id="mix">${I('merge')}두 실험 합치기 제안</button></div>`}</div></div>`;
  },
  hypotheses: () => stage('hyp' + V.ds, hypMap()) + zoom + key([['지지', 'ok'], ['반박', 'no'], ['판단 불가', 'un']]),
  ontology() {
    const sc = scope();
    return stage('onto' + V.onto + V.ds + V.kinds.join(), V.onto == 'net' ? net() : schema()) + `<div class="dock">${seg('onto', [['net', '연결망'], ['schema', '구조']])}${V.onto == 'net' ? `<input class="c" id="nq" type="search" list="nl" placeholder="항목 찾기" aria-label="항목 찾기"><datalist id="nl">${[...sc].map(i => `<option value="${esc(nodeName(N[i]))}">`).join('')}</datalist>` : ''}</div>` + zoom
      + (V.onto == 'net' ? `<div class="leg" role="group" aria-label="보이는 종류">${Object.entries(KN).map(([k, [t, c]]) => `<button data-k="${k}" id="k-${k}" aria-pressed="${V.kinds.includes(k)}" style="--c:var(--${c})"><i></i>${t}<b>${D.N.filter(n => n[1] == k && sc.has(n[0])).length}</b></button>`).join('')}</div>` : '');
  },
  know() {
    const l = dfind(), un = loose().filter(k => has(k.t, k.b, k.w)), find = `<input class="c" id="kq" type="search" placeholder="Wiki에서 찾기" aria-label="Wiki에서 찾기" value="${esc(V.kq)}">`, add = `<button class="btn" id="knew">${I('plus')}근거 추가</button>`, sg = seg('know', [['list', '문서'], ['map', '연결']]);
    if (V.know == 'map') return stage('know' + V.kq, kmap()) + `<div class="dock">${sg}${find}${add}</div>` + zoom + key([['근거가 나온 프로젝트', 'trunk'], ['여기서도 맞음', 'ok'], ['맞지 않음', 'no'], ['판단 불가', 'un'], ['이어진 문서', 'k2']]);
    const d = DOCS.find(d => d.id == V.wp) || DOCS[0];
    return `<div class="wk ${V.pg ? 'on' : ''}"><aside class="wl"><div class="wh"><h2>Wiki</h2>${sg}</div>${find}<ul>${l.map(o => `<li><button data-w="${o.id}" ${o == d ? 'aria-current="true"' : ''}><span data-ko>${esc(o.t)}</span></button></li>`).join('') || '<li class="m">맞는 문서가 없습니다.</li>'}</ul>${un.length ? `<div class="wu"><h3>정리 전 근거</h3><p class="m">다음에 AI가 알맞은 문서에 합칩니다.</p><ul>${un.map(k => `<li><button data-kk="${k.id}"><span data-ko>${esc(k.t)}</span></button></li>`).join('')}</ul></div>` : ''}${add}</aside>${article(d)}</div>`;
  },
  next() {
    const go = all().filter(p => U.P[p.id]?.v == 'go').length;
    return `<div class="page"><div style="display:flex;align-items:center;gap:12px;margin-bottom:18px"><h2 style="flex:1;font-size:22px">다음 실험</h2><button class="btn p" id="send" ${go ? '' : 'disabled'}>AI 지시문 ${go ? go + '건' : ''}</button></div><div class="nx">${all().filter(p => p.ps ? pre(p.ps[0]) == V.ds : p.ds ? p.ds == V.ds : !p.from || p.from[V.ds]).map(p => {
      const s = U.P[p.id]?.v, fs = p.ps ? p.ps.map(i => E[i]) : p.from ? [E[p.from[V.ds]]] : [], f = fs[0];
      return `<article class="row ${s || ''}"><div><h3><button data-p="${p.id}">${esc(p.t)}</button></h3><span class="m">${p.why || '직접 추가함'}${p.cost ? `<br>${p.cost}` : ''}</span></div>${f ? `<div class="path"><div class="fs">${fs.map(f => box({ x: 0, y: 0, w: 170, h: 52, c: OC[f.o][1], icon: OC[f.o][2], t: name(f), s: `${f.id} ${f.m.toFixed(4)}`, attr: `data-x="${f.id}"` }).replace(/width:170px;height:52px/, 'width:100%')).join('')}</div><svg viewBox="0 0 44 20"><path class="e d" d="M4 10H34" style="--c:var(--b)"/><path d="M32 4l8 6-8 6z" fill="var(--b)"/></svg><div class="to">${(p.ps ? ['합친 모델'] : p.to[V.ds]).map(t => `<div class="n dash flat" style="--c:var(--b)"><span><b>${t}</b></span></div>`).join('')}</div></div>` : '<div></div>'}
<div class="acts"><button class="btn" id="g-${p.id}" data-pr="${p.id}" data-v="go" aria-pressed="${s == 'go'}">실행</button><button class="btn" id="d-${p.id}" data-pr="${p.id}" data-v="drop" aria-pressed="${s == 'drop'}">보류</button></div></article>`;
    }).join('')}<form id="add" style="display:flex;gap:8px"><input class="c" id="own" maxlength="120" style="flex:1" placeholder="직접 추가" aria-label="직접 추가할 실험"><button class="btn">추가</button></form></div></div>`;
  },
};
const NI = { data: 'data', know: 'book', summary: 'home', runs: 'tree', model: 'layers', compare: 'swap', hypotheses: 'idea', ontology: 'net', next: 'next' };
const VIEWS = { summary: '요약', data: '데이터', runs: '실험', model: '모델 구조', compare: '비교', hypotheses: '가설', ontology: '온톨로지', next: '다음 실험', know: 'Wiki' };
const vs = (a, b, mid) => `<div class="vs"><div style="--c:var(--a)"><b>${a.id}</b><strong>${a.m.toFixed(4)}</strong></div>${mid}<div style="--c:var(--b)"><b>${b.id}</b><strong>${b.m.toFixed(4)}</strong></div></div>`;
const unfair = (a, b) => `<p class="note">분할이 달라 시험에 쓴 행이 다릅니다. ${a.id}는 ${val('test_size', a.cfg.test_size)}, ${b.id}는 ${val('test_size', b.cfg.test_size)}. 점수 차이를 모델 차이로 볼 수 없습니다.</p>`;
const cfgTable = (a, b) => `<div><h3>다른 설정</h3><table><thead><tr><th></th><th style="color:var(--a)">${a.id}</th><th style="color:var(--b)">${b.id}</th></tr></thead><tbody>${diff(a, b).map(k => `<tr><td class="m">${LAB[k]}</td><td><b>${val(k, a.cfg[k])}</b></td><td><b>${val(k, b.cfg[k])}</b></td></tr>`).join('')}</tbody></table></div>`;
const all = () => [...PROP, ...U.own];

/* 차트: 놓인 크기에 맞춰 그린다 */
const CH = {
  stairs(w, h) {
    const st = stairs(), all = st.flatMap(x => [x.r, ...x.rest]), lo = Math.min(...all.map(e => e.m)), hi = Math.max(...all.map(e => e.m)), slim = w < 600, L = 46, T = slim ? 24 : 68, B = 28, min = slim ? 30 : 134, gap = (w - L - min * st.length) / st.reduce((n, x) => n + x.rest.length, 0);
    const y = v => T + (hi - v) / (hi - lo) * (h - T - B - 8), tk = V.ds == 'bc' ? .01 : .05, ticks = []; for (let v = Math.ceil(lo / tk) * tk; v <= hi; v += tk) ticks.push(v);
    let x = L, d = '', out = '';
    st.forEach((s, i) => {
      const n = s.rest.length, W = min + n * gap, yy = y(s.r.m), c = `var(--${OC[s.v][1]})`, step = (W - 26) / Math.max(n, 1); d += (i ? 'V' : `M${x} `) + yy + `H${x + W}`;
      out += s.rest.map((e, k) => `<g class="pt" data-x="${e.id}"><rect class="hit" x="${x + 26 + k * step - 1}" y="${T}" width="${step}" height="${h - T - B}"/><circle cx="${x + 26 + (k + .5) * step}" cy="${y(e.m)}" r="4.5" fill="var(--un)" stroke="var(--panel)" stroke-width="1.500"/></g>`).join('')
        + `<g class="pt" data-x="${s.r.id}"><rect class="hit" x="${x}" y="${yy - (slim ? 22 : 62)}" width="${slim ? 26 : min - 6}" height="${slim ? 34 : 74}"/>${slim ? `<text class="t" x="${x + 11}" y="${yy - 13}" text-anchor="middle">${i + 1}</text>` : `<text class="t" x="${x + 4}" y="${yy - 47}" style="font-size:14px">${name(s.r)}</text><text x="${x + 4}" y="${yy - 30}">${s.r.m.toFixed(4)}</text><text class="m" x="${x + 4}" y="${yy - 14}">${s.d == null ? '출발점' : sg(s.d) + ' ' + OC[s.v][0]}</text>`}<circle cx="${x + 11}" cy="${yy}" r="7" fill="${c}" stroke="var(--panel)" stroke-width="2"/></g>`
        + (slim ? '' : `<text class="m" x="${x + 4}" y="${h - 6}">${s.r.id}${n ? '~' + s.rest.at(-1).id.slice(3) : ''}</text>`) + (i ? `<path d="M${x} ${T}V${h - B}" stroke="var(--line)" stroke-dasharray="2 4"/>` : '');
      x += W;
    });
    return ticks.map(v => `<path d="M${L} ${y(v)}H${w}" stroke="var(--line)"/><text class="m" x="${L - 8}" y="${y(v) + 4}" text-anchor="end">${v.toFixed(2)}</text>`).join('') + `<path d="${d}" fill="none" stroke="var(--ink)" stroke-width="2.500" stroke-linejoin="round"/>` + out;
  },
  effect(w, h) {
    const l = effects(V.eff), M = Math.max(...effects(true).flatMap(e => e.ci.map(Math.abs))), L = Math.min(178, w * .42), Rr = 66, rh = (h - 22) / l.length, x = v => L + (v / M + 1) / 2 * (w - L - Rr), m = DS[V.ds].m;
    return `<rect x="${x(-m)}" y="0" width="${x(m) - x(-m)}" height="${h - 22}" fill="var(--soft)"/><path d="M${x(0)} 0V${h - 22}" stroke="var(--un)"/><text class="m" x="${x(0)}" y="${h - 5}" text-anchor="middle">±${m} 안은 의미 없는 차이</text>`
      + l.map((e, i) => { const y = i * rh + rh / 2, c = `var(--${OC[e.o][1]})`, bh = Math.min(13, rh * .56); return `<g class="pt" data-x="${e.id}"><rect class="hit" x="0" y="${y - rh / 2}" width="${w}" height="${rh}" opacity=".6"/><text x="0" y="${y + 4.5}">${name(e)}${effects(true).filter(q => name(q) == name(e)).length > 1 ? ` <tspan fill="var(--mute)">${e.cfg.test_size ? '60 / 40 분할' : MN[e.cfg.model]}</tspan>` : ''}</text><rect x="${Math.min(x(0), x(e.d))}" y="${y - bh / 2}" width="${Math.abs(x(e.d) - x(0))}" height="${bh}" fill="${c}" rx="2"/><path d="M${x(e.ci[0])} ${y}H${x(e.ci[1])}" stroke="var(--ink)" stroke-width="1.300" opacity=".65"/><text class="t" x="${w}" y="${y + 4.5}" text-anchor="end" style="fill:${c}">${sg(e.d)}</text></g>`; }).join('');
  },
  strip(w, h, a, b) {
    const v = [...a.s, ...b.s], lo = Math.min(...v), hi = Math.max(...v), x = s => 10 + (s - lo) / (hi - lo || 1) * (w - 20), ya = 30, yb = h - 52;
    const dots = (e, y, c) => e.s.map(s => `<circle cx="${x(s)}" cy="${y}" r="5" fill="var(--${c})" opacity=".62"/>`).join('') + `<path d="M${x(e.m)} ${y - 15}v30" stroke="var(--${c})" stroke-width="4" stroke-linecap="round"/>`;
    return a.s.map((s, i) => `<path d="M${x(s)} ${ya}L${x(b.s[i])} ${yb}" stroke="var(--un)" opacity=".4"/>`).join('') + dots(a, ya, 'a') + dots(b, yb, 'b')
      + `<text class="m" x="10" y="${h - 6}">${lo.toFixed(3)}</text><text class="m" x="${w - 10}" y="${h - 6}" text-anchor="end">${hi.toFixed(3)}</text><text class="m" x="${w / 2}" y="${h - 6}" text-anchor="middle">굵은 선은 평균</text>`;
  },
  ci(w, h, a, b) {
    const r = stat(b, a), m = ds(a).m, M = Math.max(Math.abs(r.lo), Math.abs(r.hi), m * 2) * 1.12, x = v => w / 2 + v / M * w / 2, c = `var(--${OC[verdict(r, m)][1]})`;
    return `<rect x="${x(-m)}" y="6" width="${x(m) - x(-m)}" height="${h - 34}" fill="var(--soft)"/><path d="M${w / 2} 6V${h - 28}" stroke="var(--un)"/><path d="M${x(r.lo)} 42H${x(r.hi)}" stroke="${c}" stroke-width="4" stroke-linecap="round"/><circle cx="${x(r.m)}" cy="42" r="8" fill="${c}"/><text class="t" x="${x(r.m)}" y="24" text-anchor="middle">${sg(r.m)}</text><text class="m" x="${Math.max(x(r.lo), 26)}" y="${h - 8}" text-anchor="middle">${sg(r.lo)}</text><text class="m" x="${Math.min(x(r.hi), w - 26)}" y="${h - 8}" text-anchor="middle">${sg(r.hi)}</text>`;
  },
};
const draw = () => $$('[data-chart]').forEach(el => { const w = el.clientWidth, h = el.clientHeight; if (w > 60 && h > 40) el.innerHTML = `<svg width="${w}" height="${h}" role="img" aria-label="${el.previousElementSibling?.textContent || ''}">${CH[el.dataset.chart](w, h, E[el.dataset.a], E[el.dataset.r], el)}</svg>`; });

/* 팝업 */
const DLG = {
  x(id) {
    const e = E[id], p = E[e.p], ok = p && e.m != null && fair(e, p), g = flow(e, innerWidth < 640 || e.ps ? null : p), l = D.E.filter(x => pre(x.id) == pre(id)), i = l.indexOf(e);
    return [`<button class="ib" data-x="${l[i - 1]?.id || ''}" ${i ? '' : 'disabled'} aria-label="이전 실험">${I('prev')}</button><button class="ib" data-x="${l[i + 1]?.id || ''}" ${i < l.length - 1 ? '' : 'disabled'} aria-label="다음 실험">${I('next')}</button><h2>${e.id} ${name(e)}</h2>${pill(OC[e.o])}`,
    `<div class="db"><div class="l"><div class="fig" style="width:${g.w}px;height:${g.h}px">${g.html}</div></div><div class="d">
${e.m == null ? `<div><h3>오류</h3><pre style="white-space:pre-wrap">${esc(e.err)}</pre></div>${story(e)}` : p && !ok ? vs(e, p, '<b>직접 비교 불가</b>') + story(e) : p ? `${e.ps ? `<div><span class="big">${e.m.toFixed(4)}</span><table><thead><tr><th>합친 실험</th><th class="r">${ds(e).met}</th><th class="r">합친 뒤 차이</th><th></th></tr></thead><tbody>${e.ps.map(i => { const r = stat(E[i], e), o = OC[verdict(r, ds(e).m)]; return `<tr data-x="${i}"><td><button><b>${i}</b> ${name(E[i])}</button></td><td class="r">${E[i].m.toFixed(4)}</td><td class="r">${sg(r.m)}</td><td>${pill(o)}</td></tr>`; }).join('')}</tbody></table></div>` : vs(e, p, `<b class="${OC[e.o][1]}" style="font-size:20px">${sg(e.d)}</b>`)}${story(e)}<div><h3>시드별 ${ds(e).met}${e.ps ? `, 가장 좋은 ${jo(p.id, '과', '와')} 비교` : ''}</h3><div class="strip" data-chart="strip" data-a="${e.id}" data-r="${p.id}"></div></div><div><h3>차이의 95% 구간</h3><span class="m">회색 띠 ±${ds(e).m}: 의미 없는 차이</span><div class="ci" data-chart="ci" data-a="${e.id}" data-r="${p.id}"></div></div>` : `<div><span class="big">${e.m.toFixed(4)}</span><br><span class="m">${ds(e).met}, 학습 점수 ${e.tr.toFixed(4)}</span></div>${story(e)}`}
<div class="acts2">${ok ? `<button class="btn" data-cmp="${e.id},${p.id}">비교 화면</button>` : ''}${FEAT.filter(x => x.ex.includes(e.id)).map(x => `<button class="btn" data-open="x${x.id}">데이터에서 보기${FEAT.filter(y => y.ex.includes(e.id)).length > 1 ? ': ' + x.t : ''}</button>`).join('')}<button class="btn" data-go="ontology-${e.id}">온톨로지에서 보기</button><button class="btn" data-kn="${e.id}">Wiki에 저장</button></div>
<details><summary>코드</summary><pre>${esc(code(e))}</pre></details></div></div>`];
  },
  h(id) {
    const h = H[id], es = inDs(h).length ? inDs(h) : h.e, starts = [...new Set(es.flatMap(par).filter(p => E[p].h != id))], st = HS[status(es)], j = U.J[id] || {};
    const nextH = [...new Set(D.E.filter(e => e.h && e.h != id && par(e).some(p => es.some(x => x.id == p))).map(e => e.h))], pr = PROP.filter(p => p.from?.[pre(es[0].id)] && p.ev.some(i => es.some(e => e.id == i)));
    const n = (cls, c, icon, t, s, attr) => box({ x: 0, y: 0, w: 0, h: 0, c, icon, t, s, attr, cls: cls + ' wrap', flat: !attr }).replace(/left:.*?px;height:0px/, '');
    const ex = e => n('w3', OC[e.o][1], OC[e.o][2], name(e), `${e.id} <em>${e.d == null ? '실패' : sg(e.d)}</em>`, `data-x="${e.id}"`);
    const fan = (n, out) => { if (innerWidth < 640) n = 1; const w = n * 188 - 10, X = i => i * 188 + 89; return `<svg class="fan" width="${w}" height="36">${[...Array(n).keys()].map(i => line(out ? down(w / 2, 0, X(i), 36) : down(X(i), 0, w / 2, 36), 'trunk')).join('')}</svg>`; };
    const row = (l, b, last) => `<div class="ch"><div class="lb">${l}</div><div class="bd">${b}</div>${last ? `<div></div>${last}` : ''}</div>`;
    return [`<h2>${HT[id]}</h2>${pill(st)}`, `<div class="db one">
${row('출발점', starts.map(p => n('w3', E[p].ps ? 'k2' : OC[E[p].o][1], E[p].ps ? 'merge' : OC[E[p].o][2], name(E[p]), `${p} ${E[p].m.toFixed(4)}`, `data-x="${p}"`)).join(''), fan(Math.min(starts.length, 3)))}
${row('가설', n('w1', 'k2', 'idea', esc(h.t), esc(h.why)) + `<div class="pre">${h.a.map(a => `<button data-go="ontology-${a}"><span>전제</span>${esc(N[a].t)}</button>`).join('')}</div>`, fan(1))}
${row('실험', es.map(ex).join(''), fan(1))}
${row('판정', n('w1', st[1], st[2], st[0], NOTE[id]), !nextH.length && !pr.length ? '' : nextH.length + pr.length < 4 ? fan(nextH.length + pr.length, true) : fan(1))}
${nextH.length || pr.length ? row('다음', nextH.map(k => n('w3', HS[status(inDs(H[k]))][1], 'idea', HT[k], '이어진 가설', `data-h="${k}"`)).join('') + pr.map(p => n('w3 dash', 'b', 'next', p.t, '제안', `data-p="${p.id}"`)).join(''), '') : ''}
<div class="acts2" style="align-items:center"><b>내 의견</b><button class="btn" id="jy" data-j="${id}" data-v="yes" aria-pressed="${j.v == 'yes'}">동의</button><button class="btn" id="jn" data-j="${id}" data-v="no" aria-pressed="${j.v == 'no'}">동의 안 함</button></div><textarea id="jc" data-jc="${id}" aria-label="의견" placeholder="의견">${esc(j.c || '')}</textarea></div>`, 's'];
  },
  p(id) {
    const p = all().find(q => q.id == id), s = U.P[id] || {};
    return [`<h2>${esc(p.t)}</h2>`, `<div class="db one">${p.ps ? `<div class="acts2">${p.ps.map(i => `<button class="btn" data-x="${i}">${i} ${name(E[i])}</button>`).join('')}</div>` : p.how ? `<dl class="kv"><dt>이유</dt><dd>${p.why}</dd><dt>방법</dt><dd>${p.how}</dd><dt>비용</dt><dd>${p.cost}</dd></dl><div>${p.f ? `<h3 style="margin-bottom:8px">이유가 된 발견</h3><div class="acts2"><button class="btn" data-open="f${p.f}">${FIND.find(f => f.id == p.f).t}</button></div></div><div hidden>` : ''}<h3 style="margin-bottom:8px">근거 실험</h3><div class="acts2">${p.ev.map(i => `<button class="btn" data-x="${i}">${i} ${name(E[i])}</button>`).join('')}</div></div>` : ''}<textarea id="pc" data-pc="${id}" aria-label="조건이나 의견" placeholder="조건이나 의견">${esc(s.c || '')}</textarea><div class="acts2"><button class="btn" id="pg" data-pr="${id}" data-v="go" aria-pressed="${s.v == 'go'}">실행</button><button class="btn" id="pd" data-pr="${id}" data-v="drop" aria-pressed="${s.v == 'drop'}">보류</button>${p.how ? '' : `<button class="btn" data-rm="${id}">삭제</button>`}</div></div>`, 's'];
  },
  k(id) {
    const k = know().find(k => k.id == id), b = l => l.map(i => `<button class="btn" data-x="${i}">${i} ${name(E[i])}</button>`).join(''), here = k.from == V.ds || k.ck.some(c => c.p == V.ds), on = U.own.some(p => p.k == id && p.ds == V.ds);
    return [`<h2 data-ko>${esc(k.t)}</h2>${pill([KK[k.k][0], KK[k.k][1], KK[k.k][2]])}`, `<div class="db one"><dl class="say"><dt>내용</dt><dd data-ko style="white-space:pre-line">${esc(k.b)}</dd><dt>맞는 조건</dt><dd data-ko>${esc(k.w)}</dd><dt>나온 곳</dt><dd><b>${esc(pn(k.from))}</b><div class="acts2 ev">${b(k.ev) || '<span class="m">직접 적음</span>'}</div></dd><dt>쓰인 문서</dt><dd>${using(id).length ? `<div class="acts2" style="margin:0">${using(id).map(d => `<button class="btn" data-w="${d.id}" data-ko>${esc(d.t)}</button>`).join('')}</div>` : '<span class="m">아직 없습니다. 다음에 AI가 알맞은 문서에 합칩니다.</span>'}</dd><dt>다른 프로젝트에서 확인</dt><dd>${k.ck.map(c => `<div class="ckd"><b>${esc(pn(c.p))}</b> ${pill(c.ok ? ['맞음', 'ok', 'ck'] : c.ok === null ? ['판단 불가', 'un', 'q'] : ['맞지 않음', 'no', 'x'])}${c.n ? `<br><span class="m" data-ko>${esc(c.n)}</span>` : ''}<div class="acts2 ev">${b(c.ev)}</div></div>`).join('') || '<span class="m">아직 없습니다.</span>'}</dd></dl>
<div class="acts2">${here ? `<span class="m">${esc(pn(V.ds))}: ${seenK(k)}</span>` : `<button class="btn p" id="ktry" data-try="${id}" ${on ? 'disabled' : ''}>${on ? '다음 실험에 넣음' : `${esc(pn(V.ds))}에서 확인해 보기`}</button>`}${U.K.includes(k) ? `<button class="btn" data-krm="${id}">삭제</button>` : ''}</div></div>`, 's'];
  },
  kn(id) {
    const e = E[id];
    return ['<h2>Wiki에 근거 추가</h2>', `<form class="db one form" id="fk"><p class="m">근거로 저장됩니다. 문서는 다음에 AI가 고칩니다.</p><label>종류<select class="c" id="k0">${Object.entries(KK).map(([k, [t]]) => `<option value="${k}">${t}</option>`).join('')}</select></label><label>제목<input class="c" id="k1" maxlength="100" required value="${e ? esc(READ[id][0]) : ''}"></label><label>내용<textarea id="k2" required>${e ? esc(READ[id][1]) : ''}</textarea></label><label>맞는 조건<input class="c" id="k3" maxlength="300" required placeholder="예: 행이 수백 개인 정형 데이터"></label>${e ? `<div><b>근거 실험</b><div class="acts2 ev"><button type="button" class="btn" data-x="${id}">${id} ${name(e)}</button></div></div>` : ''}<div class="acts2"><button class="btn p">저장</button></div></form>`, 's'];
  },
  np: () => ['<h2>새 프로젝트</h2>', `<div class="db one"><p>따로 추가하지 않아도 됩니다. AI 앱에서 폴더를 열고 실험을 기록하면 이 목록에 나타납니다.</p><ol class="how"><li><b>AI 앱에서 프로젝트 폴더를 엽니다</b><span class="m">Claude Desktop의 Code 탭, Claude Code, Codex</span></li><li><b>이렇게 말합니다</b>${cmd('이 프로젝트의 실험을 MLGraph에 기록해 줘', 'c1')}</li><li><b>첫 실험이 기록되면 끝입니다</b><span class="m">폴더 이름이 프로젝트 이름이 됩니다</span></li></ol>
<section style="margin-top:28px"><h3>처음 쓰는 컴퓨터라면</h3><p class="m">터미널에서 한 번만 실행합니다. 이후에는 모든 폴더에서 쓸 수 있습니다.</p>${cmd('python -m pip install -e "<MLGraph 폴더>/knowledge[mcp]"\nmlgraph connect', 'c2')}</section></div>`, 's'],
  s() {
    const sg = (k, now, o) => `<div class="seg" role="group">${o.map(([v, t]) => `<button id="s-${k}-${v}" data-opt="${k}" data-v="${v}" aria-pressed="${now == v}">${t}</button>`).join('')}</div>`, row = (t, m, c) => `<div class="st"><div><b>${t}</b>${m ? `<span class="m">${m}</span>` : ''}</div>${c}</div>`;
    return ['<h2>설정</h2>', `<div class="db one"><section><h3>화면</h3>${row('색', '', sg('tone', U.tone || 'auto', [['light', '화이트'], ['dark', '블랙'], ['auto', '시스템']]))}${row('언어', '이미 기록된 글은 쓴 언어 그대로 보입니다', sg('lang', U.lang, [['ko', '한국어'], ['en', 'English']]))}${row('마우스 휠', '끌면 언제나 이동합니다', sg('wheel', U.wheel, [['zoom', '확대, 축소'], ['pan', '이동']]))}</section>
<section><h3>연결 상태 <small class="by">예시</small></h3>${row('Claude Code', 'Claude Desktop의 Code 탭도 함께 연결됩니다', pill(['연결됨', 'ok', 'ck']))}${row('Codex', '', pill(['연결 안 함', 'un', 'minus']))}${row('Claude Desktop 채팅', '', pill(['연결 안 함', 'un', 'minus']))}${row('AI 모델', '연결한 앱에서 고른 모델을 그대로 씁니다. MLGraph에는 모델 키를 넣지 않습니다', '')}<p class="m" style="margin:10px 0 0">연결은 터미널에서 합니다. 이 화면은 상태만 보여 줍니다.</p><div class="two"><div><b>연결하기</b>${cmd('mlgraph connect', 'c4')}</div><div><b>확인하기</b>${cmd('mlgraph check', 'c5')}</div></div></section>
<section><h3>Wiki</h3>${row('이 프로젝트에서 Wiki에 쓰기', '끄면 AI가 새 근거나 문서를 저장하지 않습니다. 읽을 수는 있습니다', sg('share', U.noshare.includes(V.ds) ? 'off' : 'on', [['on', '켬'], ['off', '끔']]))}</section>
<section><h3>프로젝트</h3>${prj().map(p => row(p.n, `실험 ${D.E.filter(e => pre(e.id) == p.id).length}개`, p.id == V.ds ? '<span class="m">보는 중</span>' : `<button class="btn" data-prj="${p.id}">열기</button>`)).join('')}</section></div>`, 's'];
  },
  t: () => ['<h2>AI 지시문</h2><button class="btn p" id="copy">복사</button>', `<div class="db one"><pre class="t" id="pr" tabindex="0">${esc(brief())}</pre></div>`, 's'],
};
function brief() {
  const go = all().filter(p => U.P[p.id]?.v == 'go'), hs = k => D.H.filter(h => h.st == k && U.J[h.id]?.v != 'no').map(h => `- ${h.t} (${h.e.map(e => e.id).join(', ')})`).join('\n');
  const say = D.H.filter(h => U.J[h.id]?.v == 'no' || U.J[h.id]?.c?.trim()).map(h => `- ${h.t}: ${U.J[h.id].v == 'no' ? '판정에 동의하지 않음. ' : ''}${(U.J[h.id].c || '').trim()}`).join('\n');
  return `[할 일]\n${go.map((p, i) => `${i + 1}. ${p.t}${p.ps ? `\n   재료: ${p.ps.join(', ')}\n   방법: 예측을 합치는 방식(다수결이나 평균)을 정하고, 재료 중 가장 좋은 실험과 비교` : p.how ? `\n   방법: ${p.how} (${[...new Set(Object.values(p.to).flat())].join(', ')})\n   이유: ${p.why}\n   근거: ${p.f ? FIND.find(f => f.id == p.f).t : p.ev.join(', ')}` : ''}${U.P[p.id].c?.trim() ? `\n   조건: ${U.P[p.id].c.trim()}` : ''}`).join('\n')}\n${say ? `\n[사용자 의견]\n${say}\n` : ''}\n[지지된 가설]\n${hs('ok')}\n\n[반박된 가설: 반복하지 말 것]\n${hs('no')}\n\n[규칙]\n- 한 번에 설정 하나만 변경, 같은 시드 20개로 비교\n- Macro F1 0.01, R² 0.02보다 작은 차이는 개선으로 보지 않음\n- 층 구조와 실패한 실행도 기록`;
}
const dlg = $('#dlg'), pop = $('#pop');
function open(k, id) {
  V.dlg = [k, id]; const [h, b, c] = DLG[k](id); pop.hidePopover?.();
  dlg.className = c || ''; dlg.innerHTML = `<div class="dh">${h}<button class="ib" id="cl" aria-label="닫기">${I('close')}</button></div>${b}`;
  dlg.setAttribute('aria-label', tr(dlg.querySelector('h2').textContent)); if (!dlg.open) dlg.showModal(); draw();
}
const shut = () => { dlg.close(); };
dlg.addEventListener('close', () => { V.dlg = null; });
function popup(el, html, dock) {
  const r = el.getBoundingClientRect(); pop.innerHTML = html; if (!pop.matches(':popover-open')) pop.showPopover();
  const h = pop.offsetHeight, w = pop.offsetWidth; pop.style.left = Math.max(8, r.right + 12 + w < innerWidth ? r.right + 12 : r.left - w - 12 > 8 ? r.left - w - 12 : Math.min(r.left, innerWidth - w - 8)) + 'px'; pop.style.top = Math.max(8, Math.min(r.top - 8, innerHeight - h - 8)) + 'px';
  if (dock) { pop.style.left = innerWidth - w - 16 + 'px'; pop.style.top = innerWidth < 700 ? innerHeight - h - 16 + 'px' : $('.tools').getBoundingClientRect().bottom + 12 + 'px'; }
}
function nodePop(id) {
  const n = N[id], g = {}; D.X.forEach(x => { if (x[0] == id) (g[RN[x[1]][0]] ??= []).push(x[2]); if (x[2] == id) (g[RN[x[1]][1]] ??= []).push(x[0]); });
  const t = n.k == 'hypothesis' ? H[id].t : n.k == 'experiment' ? nodeName(n) : n.k == 'lesson' ? n.t : nodeName(n);
  return `<h4 style="margin:0">${KN[n.k][0]}</h4><h3>${esc(t)}</h3>${n.k == 'experiment' ? `<button class="btn" data-x="${id}">상세 보기</button>` : n.k == 'hypothesis' ? `<button class="btn" data-h="${id}">상세 보기</button>` : ''}${Object.entries(g).map(([r, l]) => `<h4>${r} ${l.length}</h4><div class="rel">${l.map(i => `<button data-n="${i}" style="--c:var(--${KN[N[i].k][1]})"><i></i>${esc(nodeName(N[i]))}</button>`).join('')}</div>`).join('')}`;
}
function pick(id) {
  V.sel = id; V.onto = 'net'; const p = id.match(/(bc|db)-\d\d$/)?.[1]; if (p) V.ds = p; else if (!scope().has(id)) V.ds = V.ds == 'bc' ? 'db' : 'bc';
  if (!V.kinds.includes(N[id].k)) V.kinds.push(N[id].k); render();
  const el = $(`.g[data-n="${id}"]`); if (el) { see(el); popup(el, nodePop(id), true); }
}

/* 캔버스 이동과 확대 */
const cam = () => { const s = $('.stage'); return s && { s, w: s.firstElementChild, k: s.dataset.cam }; };
function place() { const c = cam(); if (!c) return; const v = V.cam[c.k]; c.w.style.transform = `translate(${v.x}px,${v.y}px) scale(${v.k})`; c.s.style.backgroundPosition = `${v.x}px ${v.y}px`; if ($('#zv')) $('#zv').textContent = Math.round(v.k * 100) + '%'; }
function fit(force) {
  const c = cam(); if (!c || !c.s.clientWidth) return; if (V.cam[c.k] && !force) return place();
  const W = c.s.clientWidth, H0 = c.s.clientHeight, w = +c.s.dataset.w, h = +c.s.dataset.h, small = W < 700, top = $('.dock') ? $('.dock').offsetHeight + 32 : 24, bot = small ? ($('.key') ? 160 : 72) : $('.key') ? 64 : 24, left = $('.leg') && !small ? 220 : 16;
  const k = Math.min(1.15, Math.max(small ? .62 : .5, Math.min((W - left - 16) / w, (H0 - top - bot) / h)));
  V.cam[c.k] = { k, x: small && w * k > W ? 12 : left + (W - left - 16 - w * k) / 2, y: Math.max(top, top + (H0 - top - bot - h * k) / 2) }; place();
}
function zoomBy(f, cx, cy) { const c = cam(), v = V.cam[c.k], k = Math.min(2.5, Math.max(.3, v.k * f)); cx ??= c.s.clientWidth / 2; cy ??= c.s.clientHeight / 2; v.x = cx - (cx - v.x) * k / v.k; v.y = cy - (cy - v.y) * k / v.k; v.k = k; place(); }
function see(el) { const c = cam(); if (!c) return; const r = el.getBoundingClientRect(), s = c.s.getBoundingClientRect(), v = V.cam[c.k], m = 20, R0 = V.sel && s.width > 700 ? 340 : m; if (r.left < s.left + m || r.right > s.right - R0 || r.top < s.top + m || r.bottom > s.bottom - (V.sel && s.width < 700 ? s.height * .55 : m)) { v.x += s.left + s.width / 2 - (r.left + r.right) / 2; v.y += s.top + s.height / (V.sel && s.width < 700 ? 4 : 2) - (r.top + r.bottom) / 2; place(); } }
const ptr = new Map(); let moved = 0, gap = 0;
document.addEventListener('pointerdown', ev => { const s = ev.target.closest('.stage'); if (!s || ev.button) return; if (ev.pointerType != 'touch') ptr.clear(); ptr.set(ev.pointerId, [ev.clientX, ev.clientY]); moved = 0; gap = 0; });
document.addEventListener('pointermove', ev => {
  if (ev.pointerType != 'touch' && !ev.buttons) { ptr.clear(); $('.stage')?.classList.remove('pan'); return; } // 놓친 pointerup이 있어도 두 손가락으로 세지 않는다
  const o = ptr.get(ev.pointerId), c = cam(); if (!o || !c) return; const dx = ev.clientX - o[0], dy = ev.clientY - o[1]; moved += Math.abs(dx) + Math.abs(dy); ptr.set(ev.pointerId, [ev.clientX, ev.clientY]);
  if (moved > 5 && !c.s.classList.contains('pan')) { c.s.classList.add('pan'); pop.hidePopover(); try { c.s.setPointerCapture(ev.pointerId); } catch { } } const v = V.cam[c.k];
  if (ptr.size == 2) { const [p, q] = [...ptr.values()], g = Math.hypot(p[0] - q[0], p[1] - q[1]), r = c.s.getBoundingClientRect(); if (gap) zoomBy(g / gap, (p[0] + q[0]) / 2 - r.left, (p[1] + q[1]) / 2 - r.top); gap = g; } else { v.x += dx; v.y += dy; place(); }
});
for (const t of ['pointerup', 'pointercancel']) document.addEventListener(t, ev => { ptr.delete(ev.pointerId); $('.stage')?.classList.remove('pan'); });
document.addEventListener('wheel', ev => { const s = ev.target.closest?.('.stage'); if (!s || dlg.open) return; ev.preventDefault(); pop.hidePopover(); const r = s.getBoundingClientRect(), v = V.cam[s.dataset.cam]; const u = ev.deltaMode == 1 ? 16 : 1, zoomed = ev.ctrlKey || ev.metaKey || U.wheel == 'zoom' && !ev.shiftKey; if (zoomed) zoomBy(Math.exp(-Math.max(-150, Math.min(150, ev.deltaY * u)) * (ev.ctrlKey && Math.abs(ev.deltaY) < 50 ? .01 : .0016)), ev.clientX - r.left, ev.clientY - r.top); else { v.x -= ev.deltaX; v.y -= ev.deltaY; place(); } }, { passive: false });
document.addEventListener('focusin', ev => { if (ev.target.matches?.('.stage :focus-visible')) see(ev.target); });

/* 노드에 올리면 거기까지 온 길만 남긴다 */
let lit = null;
const trail = k => { const w = $('.world'); if (!w || k === lit) return; lit = k; $$('.lit').forEach(e => e.classList.remove('lit')); w.classList.toggle('dim', !!k); if (!k) return; const es = $$('.world path[data-t]'), todo = [k], seen = new Set(todo); while (todo.length) { const t = todo.pop(); es.filter(e => e.dataset.t == t).forEach(e => { e.classList.add('lit'); if (!seen.has(e.dataset.f)) { seen.add(e.dataset.f); todo.push(e.dataset.f); } }); }
  if (view == 'data') for (const q = [k], s2 = new Set(q); q.length;) { const t = q.pop(); es.filter(e => e.dataset.f == t).forEach(e => { e.classList.add('lit'); seen.add(e.dataset.t); if (!s2.has(e.dataset.t)) { s2.add(e.dataset.t); q.push(e.dataset.t); } }); }
  $$('.world [data-key]').forEach(e => e.classList.toggle('lit', seen.has(e.dataset.key))); };
document.addEventListener('pointerover', ev => { if (ev.pointerType != 'touch' && !ptr.size) trail(ev.target.closest?.('[data-key]')?.dataset.key || view == 'data' && V.dsel || null); });

/* 이동 */
let view = 'summary';
const goto = h => { if (location.hash == '#' + h) route(); else location.hash = h; };
function route() {
  const h = location.hash.slice(1), v = h.split('-')[0], p = h.slice(v.length + 1); const was = view; view = VIEWS[v] ? v : v == 'graph' ? 'runs' : 'summary';
  if (dlg.open) shut();
  if (was != view) V.pg = false;
  if (E[p]) V.ds = pre(p);
  if (view == 'model' && E[p]) V.model = p;
  if (view == 'ontology' && N[p]) return pick(p);
  render(); if (view == 'know' && know().some(k => k.id == p)) open('k', p); if (view == 'runs' && E[p]) open('x', p); if (view == 'hypotheses' && H['h-' + p]) { if (!inDs(H['h-' + p]).length) { V.ds = V.ds == 'bc' ? 'db' : 'bc'; render(); } open('h', 'h-' + p); }
}
function render() {
  if (!DS[V.ds]) V.ds = 'bc'; document.documentElement.lang = U.lang;
  if (pre(V.model) != V.ds) V.model = V.ds == 'bc' ? 'bc-10' : 'db-06';
  if (pre(U.A) != V.ds) U.A = V.ds + '-02'; if (pre(U.B) != V.ds) U.B = V.ds == 'bc' ? 'bc-08' : 'db-06';
  const f = document.activeElement?.id; pop.hidePopover?.();
  $('#ds').innerHTML = prj().map(p => `<option value="${p.id}">${esc(p.n)}</option>`).join(''); $('#ds').value = V.ds; $('#set').innerHTML = I('gear') + '<span>설정</span>'; $('nav').innerHTML = Object.entries(VIEWS).map(([k, t]) => `<a href="#${k}" title="${t}" ${k == view ? 'aria-current="page"' : ''}>${I(NI[k])}<span>${t}</span></a>`).join('');
  if (innerWidth < 900) { const a = $('nav [aria-current]'), v = $('nav'); v.scrollLeft = a.offsetLeft - v.clientWidth / 2 + a.offsetWidth / 2; }
  lit = null; $('#app').innerHTML = R[view](); fit(); draw(); if (f && f != document.activeElement?.id) document.getElementById(f)?.focus({ preventScroll: true });
}
const root = document.documentElement;
function tone() { U.tone ? root.dataset.tone = U.tone : delete root.dataset.tone; }
/* 차트 위에 올리면 그 실험의 결과를 문장으로 */
const tip = $('#tip');
document.addEventListener('pointerover', ev => { const g = ev.pointerType != 'touch' && ev.target.closest?.('.pt'); if (!g) return tip.hidden = true; const e = E[g.dataset.x]; tip.innerHTML = `<b>${e.id} ${name(e)}</b><p>${READ[e.id][0]}</p>${e.d == null ? '' : `<p>앞 실험 ${e.p}보다 ${sg(e.d)}, ${OC[e.o][0]}</p>`}`; tip.hidden = false; const r = g.lastElementChild.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight; tip.style.left = Math.max(8, Math.min(ev.clientX + 16, innerWidth - w - 8)) + 'px'; tip.style.top = (r.bottom + 12 + h < innerHeight ? r.bottom + 12 : Math.max(8, r.top - h - 12)) + 'px'; });
let tt; const toast = t => { $('#toast').textContent = t; $('#toast').classList.add('on'); clearTimeout(tt); tt = setTimeout(() => $('#toast').classList.remove('on'), 1800); };
const again = () => { const t = $('.wa')?.scrollTop, d = V.dlg, f = document.activeElement?.id; keep(); render(); if (t && $('.wa')) $('.wa').scrollTop = t; if (d) { open(...d); if (f) document.getElementById(f)?.focus(); } };

document.addEventListener('click', ev => {
  const q = s => ev.target.closest(s); let b;
  if (moved > 5 && q('.stage')) { moved = 0; return; }
  if (ev.target == dlg || q('#cl')) return shut();
  if (b = q('[data-z]')) return +b.dataset.z ? zoomBy(+b.dataset.z > 0 ? 1.2 : 1 / 1.2) : fit(true);
  if (b = q('[data-b]')) { const [id, k] = b.dataset.b.split(':'), x = blocks(E[id]).find(z => z.k == k); return popup(b, `<h3>${x.t}</h3><dl class="kv">${x.kv.map(([p, v]) => `<dt>${p}</dt><dd>${v}</dd>`).join('')}</dl>${x.fail ? '<p>입력 열보다 많은 차원으로는 압축할 수 없어 실행이 멈췄습니다.</p>' : ''}`); }
  if (b = q('[data-cmp]')) { [U.A, U.B] = b.dataset.cmp.split(','); keep(); return goto('compare'); }
  if (b = q('[data-go]')) return goto(b.dataset.go);
  if (b = q('[data-n]')) return pick(b.dataset.n);
  if (b = q('[data-open]')) { const k = b.dataset.open; V.ds = doc(k).ds; V.data = 'list'; V.dsel = null; if (dlg.open) shut(); if (view != 'data') { location.hash = 'data'; view = 'data'; } return show(way(k)); }
  if (b = q('[data-tg]')) { const k = b.dataset.tg, t = $('.wl').scrollTop; V.dt[k] = !V.dt[k]; render(); $('.wl').scrollTop = t; $(`[data-tg="${k}"]`).focus({ preventScroll: true }); return; }
  if (q('[data-bk]')) { V.pg = false; return render(); }
  if (view == 'data' && V.data == 'list' && (b = q('.da [data-x]')) && FEAT.some(x => x.ex.includes(b.dataset.x))) return show(way('e' + b.dataset.x));
  if (b = q('[data-d]')) { const k = b.dataset.d; if (b.closest('.stage')) { V.dsel = k; lit = null; trail(k); const c = cam(), v = V.cam[c.k], big = c.s.clientWidth > 900; if (big) { v.x = Math.max(16, Math.min(v.x, c.s.clientWidth - 412 - c.s.dataset.w * v.k)); place(); } popup(b, peek(k), big); draw(); return; } return show(k.includes('/') ? k : way(k), b.id); }
  if (q('#dpro')) { V.dpro = !V.dpro; V.dsel = null; return render(); }
  if (view == 'data' && q('.stage') && V.dsel && !q('.n')) { V.dsel = null; return trail(null); }
  if (b = q('[data-x]')) return b.dataset.x && open('x', b.dataset.x);
  if (b = q('[data-h]:not(.stage)')) return open('h', b.dataset.h);
  if (b = q('[data-p]')) return open('p', b.dataset.p);
  if (b = q('[data-kind]')) { V.kinds = [...new Set([b.dataset.kind, 'experiment', 'hypothesis'])]; V.onto = 'net'; V.sel = null; return render(); }
  if (b = q('[data-set]')) { V[b.dataset.set] = b.dataset.v; return render(); }
  if (b = q('[data-sort]')) { V.sort = b.dataset.sort; return render(); }
  if (b = q('[data-k]')) { const k = b.dataset.k; V.kinds = V.kinds.includes(k) ? V.kinds.filter(x => x != k) : [...V.kinds, k]; if (!V.kinds.length) V.kinds = [k]; V.sel = null; return render(); }
  if (b = q('[data-j]')) { const j = U.J[b.dataset.j] ??= {}; j.v = j.v == b.dataset.v ? null : b.dataset.v; return again(); }
  if (q('#eff')) { V.eff = !V.eff; return again(); }
  if (b = q('[data-pr]')) { const p = U.P[b.dataset.pr] ??= {}; p.v = p.v == b.dataset.v ? null : b.dataset.v; return again(); }
  if (b = q('[data-rm]')) { U.own = U.own.filter(p => p.id != b.dataset.rm); delete U.P[b.dataset.rm]; keep(); shut(); return render(); }
  if (b = q('[data-w]')) { V.wp = b.dataset.w; V.wv = null; V.know = 'list'; if (dlg.open) shut(); if (view != 'know') return goto('know'); V.pg = true; const t = $('.wl')?.scrollTop; render(); if ($('.wl')) $('.wl').scrollTop = t || 0; return; }
  if (b = q('[data-ver]')) { V.wv = +b.dataset.ver || null; render(); $('#app').scrollTop = 0; return; }
  if (b = q('[data-back]')) { ((U.W ??= {})[V.wp] ??= []).push(+b.dataset.back); V.wv = null; keep(); render(); $('#app').scrollTop = 0; return toast('되돌렸습니다. 이전 판도 남아 있습니다'); }
  if (b = q('[data-kk]')) return open('k', b.dataset.kk);
  if (b = q('[data-kn]')) return U.noshare.includes(pre(b.dataset.kn)) ? toast('이 프로젝트는 Wiki에 쓰지 않도록 정해져 있습니다') : open('kn', b.dataset.kn);
  if (q('#knew')) return U.noshare.includes(V.ds) ? toast('이 프로젝트는 Wiki에 쓰지 않도록 정해져 있습니다') : open('kn');
  if (b = q('[data-try]')) { const k = know().find(k => k.id == b.dataset.try), id = 'o' + Date.now(); U.own.push({ id, ds: V.ds, k: k.id, t: k.t, why: `${k.id}이 여기서도 맞는지 확인` }); U.P[id] = { v: 'go' }; again(); return toast('다음 실험에 넣었습니다'); }
  if (b = q('[data-krm]')) { U.K = U.K.filter(k => k.id != b.dataset.krm); keep(); shut(); return render(); }
  if (b = q('[data-prj]')) { V.ds = b.dataset.prj; V.sel = null; if (dlg.open) shut(); return location.hash == '#summary' ? render() : goto('summary'); }
  if (q('#padd')) return open('np');
  if (q('#set')) return open('s');
  if (b = q('[data-opt]')) { const { opt, v } = b.dataset; if (opt == 'tone') U.tone = v == 'auto' ? null : v; else if (opt == 'share') U.noshare = v == 'off' ? [...new Set([...U.noshare, V.ds])] : U.noshare.filter(x => x != V.ds); else U[opt] = v; tone(); trAll(document.body); return again(); }
  if (b = q('[data-copy]')) { const p = $('#' + b.dataset.copy); return navigator.clipboard.writeText(p.textContent).then(() => toast('복사했습니다'), () => { getSelection().selectAllChildren(p); toast('글을 선택했습니다. Ctrl+C로 복사하세요'); }); }
  if (q('#slim')) { V.slim = !V.slim; document.body.classList.toggle('slim', V.slim); q('#slim').setAttribute('aria-expanded', !V.slim); V.cam = {}; fit(true); draw(); return; }
  if (b = q('[data-st]')) { const l = exps().filter(e => stg(e) == b.dataset.st && e.m != null); V.model = (l.find(e => e.cfg.encoder == 'autoencoder' || e.cfg.drop) || l[0]).id; V.ref = true; return render(); }
  if (q('#mix')) { const ps = [U.A, U.B]; if (!U.own.some(p => p.ps?.join() == ps.join())) { const id = 'o' + Date.now(); U.own.push({ id, ps, t: ps.join(' + ') + ' 합치기' }); U.P[id] = { v: 'go' }; keep(); } goto('runs'); return toast('실험 그래프에 합치기 제안을 넣었습니다'); }
  if (q('#pro')) { V.pro = !V.pro; return render(); }
  if (q('#ref')) { V.ref = !V.ref; return render(); }
  if (q('#swap')) { [U.A, U.B] = [U.B, U.A]; keep(); return render(); }
  if (q('#send')) return open('t');
  if (q('#copy')) return navigator.clipboard.writeText($('#pr').textContent).then(() => toast('복사했습니다'), () => { getSelection().selectAllChildren($('#pr')); toast('글을 선택했습니다. Ctrl+C로 복사하세요'); });
  if (q('.stage') && V.sel) { V.sel = null; render(); }
});
document.addEventListener('keydown', ev => { if ((ev.key == 'Enter' || ev.key == ' ') && ev.target.matches?.('g[data-n]')) { ev.preventDefault(); pick(ev.target.dataset.n); } });
document.addEventListener('change', ev => {
  const t = ev.target; if (t.id == 'ds') { V.ds = t.value; V.sel = null; if (/-/.test(location.hash)) history.replaceState(null, '', '#' + view); render(); }
  if (t.id == 'mod') { V.model = t.value; render(); } if (t.id == 'A' || t.id == 'B') { U[t.id] = t.value; keep(); render(); }
  if (t.id == 'nq') { const s = t.value.trim().toLowerCase(), id = s && [...scope()].find(i => nodeName(N[i]).toLowerCase().includes(s)); if (id) pick(id); else if (s) toast('맞는 항목이 없습니다'); }
});
document.addEventListener('input', ev => { const t = ev.target; if (t.id == 'kq') { V.kq = t.value; const p = t.selectionStart; render(); const n = $('#kq'); n.focus(); n.setSelectionRange(p, p); return; } if (t.dataset.jc) { (U.J[t.dataset.jc] ??= {}).c = t.value; keep(); } if (t.dataset.pc) { (U.P[t.dataset.pc] ??= {}).c = t.value; keep(); } });
document.addEventListener('submit', ev => {
  ev.preventDefault(); const g = i => $(i).value.trim();
  if (ev.target.id == 'fk') { const src = V.dlg[1]; if (!g('#k1') || !g('#k2') || !g('#k3')) return; const id = 'K-' + (Math.max(...know().map(k => +k.id.slice(2))) + 1); U.K.push({ id, k: g('#k0'), t: g('#k1'), b: g('#k2'), w: g('#k3'), from: src ? pre(src) : V.ds, ev: src ? [src] : [], ck: [] }); keep(); shut(); V.kq = ''; view == 'know' ? render() : goto('know'); return toast('근거로 저장했습니다'); }
  const v = $('#own').value.trim(); if (!v) return; const id = 'o' + Date.now(); U.own.push({ id, t: v, ds: V.ds }); U.P[id] = { v: 'go' }; keep(); render(); $('#own').focus(); });
addEventListener('hashchange', route);
let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { V.cam = {}; fit(true); draw(); }, 120); });
const start = s => {
  try { const o = JSON.parse(localStorage.getItem(KEY) || '{}'); for (const k of ['J', 'P', 'own', 'K', 'W', 'wk', 'noshare', 'lang', 'wheel', 'A', 'B', 'tone']) if (o[k]) U[k] = o[k]; } catch { }
  if (s?.U) Object.assign(U, s.U); if (s?.V) Object.assign(V, s.V, { cam: {}, dlg: null }); U.own = U.own.filter(p => !p.ps || p.ps.every(i => E[i])); if (!E[U.A]) U.A = 'bc-02'; if (!E[U.B]) U.B = 'bc-08'; document.body.classList.toggle('slim', !!V.slim); tone(); trAll(document.body); route(); document.fonts?.ready.then(draw);
};
const start0 = () => { const hot = window.claude?.hot; hot?.snapshot?.(() => ({ U, V })); hot?.ready ? hot.ready(start) : start(hot?.data); };
