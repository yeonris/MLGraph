/* 기록. 서버가 주는 글은 받는 즉시 HTML로 안전하게 바꾼다. esc는 이미 바꾼 글을 다시 바꾸지 않는다 */
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/&(?!#\d+;)|[<>"']/g, c => '&#' + c.charCodeAt() + ';');
const raw = s => String(s ?? '').replace(/&#(\d+);/g, (_, n) => String.fromCharCode(n));
const safe = v => typeof v == 'string' ? esc(v) : Array.isArray(v) ? v.map(safe) : v && typeof v == 'object' ? Object.fromEntries(Object.entries(v).map(([k, x]) => [esc(k), safe(x)])) : v;
let D = { projects: [], E: [], H: [], L: [], P: [], F: [], T: [], N: [], X: [], DS: [], RL: [], G: {}, W: {}, tq: [], wiki: { know: [], docs: [], names: {} }, clients: [] }, E = {}, H = {}, N = {};
const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
const num = x => x.toLocaleString('ko-KR');
const dec = x => { const a = Math.abs(x); return a && a < .001 ? 6 : a >= 1000 ? 1 : a >= 100 ? 2 : 4; }; // 손실이나 오차처럼 큰 값도 읽을 수 있게
const fx = (x, like) => { const a = Math.abs(like ?? x); return a && a < 1e-5 ? x.toExponential(2) : x.toFixed(dec(a)); };
const sg = (x, like) => (x < 0 ? '−' : '+') + fx(Math.abs(x), like ?? x);
const cut = (s, px) => { const t = raw(s); let w = 0, i = 0; for (; i < t.length; i++) { w += t.charCodeAt(i) > 0x2e7f ? 13 : 7.2; if (w > px) return esc(t.slice(0, Math.max(1, i - 1)) + '…'); } return esc(t); };

/* 이름 */
const show = v => v == null || v === '' ? '없음' : v === true ? '켬' : v === false ? '끔' : Array.isArray(v) ? v.join(', ') : typeof v == 'number' ? String(+v.toPrecision(6)) : v;
const MODEL = /^(.*[._])?(model|model_name|algorithm|estimator|arch|architecture|backbone)$/i;
const part = c => MODEL.test(c.k) && c.b != null ? show(c.b) : `${c.k} ${show(c.b)}`;
const diff = (a, b) => a && b ? [...new Set([...Object.keys(a.cfg), ...Object.keys(b.cfg)])].filter(k => JSON.stringify(a.cfg[k] ?? null) !== JSON.stringify(b.cfg[k] ?? null)) : [];
function name(e) {
  if (e.t) return e.t;
  if (e.ps) return `${e.ps.length}개 실험 합치기`;
  if (!e.ch.length) return e.p ? '설정 그대로' : '기준 모델';
  const some = e.ch.some(c => c.b != null) ? e.ch.filter(c => c.b != null) : e.ch;
  return some.slice(0, 2).map(part).join(', ') + (e.ch.length > 2 ? ` 외 ${e.ch.length - 2}개` : '');
}
const no = id => id.replace(/^\D+0*/, '');

/* 결과 표시 */
const OC = { improved: ['개선', 'ok', 'up'], worsened: ['악화', 'no', 'down'], equivalent: ['차이 없음', 'un', 'eq'], unclear: ['불분명', 'un', 'q'], failed: ['실패', 'no', 'x'], unscored: ['점수 없음', 'un', 'base'], baseline: ['기준', 'trunk', 'dot'], rebase: ['새 기준', 'trunk', 'split'] };
const HS = { ok: ['지지', 'ok', 'ck'], no: ['반박', 'no', 'x'], un: ['판단 불가', 'un', 'q'], new: ['실험 전', 'un', 'dot'] };
const VC = { supports: 'ok', refutes: 'no', inconclusive: 'un' };
const status = es => { const v = new Set(es.map(e => VC[e.v])); return !v.size ? 'new' : v.size > 1 ? 'un' : [...v][0]; };
const nil = e => OC[e.o][0]; // 점수가 없는 까닭: 실패 또는 점수 없음
const inDs = h => h.e.filter(e => e.ds == V.dt);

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

/* 상태. U는 이 브라우저의 화면 설정이고, 판단과 제안은 저장소에 남는다 */
const KEY = 'mlgraph-ui-1';
let U = { lang: /^ko/i.test(navigator.language) ? 'ko' : 'en', wheel: 'zoom', tone: null, pj: null, dt: {} };
let V = { pj: null, dt: null, A: null, B: null, runs: 'graph', know: 'list', wp: null, wv: null, kq: '', slim: false, sort: 'id', model: null, ref: true, onto: 'net', data: 'list', dp: null, tx: {}, pg: false, kinds: ['assumption', 'hypothesis', 'experiment', 'lesson', 'proposal', 'finding', 'feature'], sel: null, cam: {}, dlg: null, open: new Set() };
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(U)); } catch { } };

/* 계산. 서버의 판정 규칙과 같다 */
const par = e => e.ps || (e.p ? [e.p] : []);
const good = e => e.hi ? e.m : -e.m;
function stat(a, b) { // b - a. 짝지을 수 없으면 why에 이유를 준다
  if (a.m == null || b.m == null) return { why: [a, b].some(e => e.o == 'failed') ? '실행에 실패한 실험이 있어 비교할 수 없습니다' : '점수가 없는 실험이 있어 비교할 수 없습니다' };
  if (a.ds != b.ds) return { why: '데이터가 다릅니다' };
  if (a.met != b.met) return { why: '지표가 다릅니다' };
  const m = b.m - a.m, stop = why => ({ m, why });
  if (!a.seeds || !b.seeds) return stop('시드 번호가 없어 같은 시드끼리 짝지을 수 없습니다');
  const at = new Map(a.seeds.map((s, i) => [s, a.s[i]])), both = b.seeds.map((s, i) => [s, b.s[i], at.get(s)]).filter(x => x[2] != null);
  if (both.length < 2) return stop('두 실험이 함께 쓴 시드가 2개보다 적습니다');
  if (a.split != b.split) return { ...stop('데이터를 나눈 방식이 다릅니다'), apart: 1 };
  if (a.split != 'fixed') { if (!a.ntr || !a.nte || !b.ntr || !b.nte) return stop('학습 행 수와 시험 행 수가 없습니다'); if (a.ntr != b.ntr || a.nte != b.nte) return { ...stop('학습 행 수나 시험 행 수가 다릅니다'), apart: 1 }; }
  const d = both.map(x => x[1] - x[2]), n = d.length, x = mean(d), v = d.reduce((s, y) => s + (y - x) ** 2, 0) / (n - 1), h = (D.tq[n - 2] ?? 1.96) * Math.sqrt((1 / n + (a.split == 'fixed' ? 0 : a.nte / a.ntr)) * v);
  return { d, both, m: x, lo: x - h, hi: x + h };
}
const verdict = (r, e) => { const [lo, hi] = e.hi ? [r.lo, r.hi] : [-r.hi, -r.lo], m = e.mg; return r.why ? 'unclear' : lo > -m && hi < m ? 'equivalent' : lo > 0 ? 'improved' : hi < 0 ? 'worsened' : 'unclear'; };
const exps = () => D.E.filter(e => e.ds == V.dt);
const track = e => [e.met, e.split, e.split == 'fixed' ? '' : e.ntr, e.nte].join('|');
function main() { // 같은 조건에서 점수를 낸 실험 가운데 가장 큰 묶음. 최고 점수는 이 안에서만 고른다
  const g = {}; for (const e of exps()) if (e.m != null) (g[track(e)] ??= []).push(e);
  return Object.values(g).sort((a, b) => b.length - a.length)[0] || [];
}
const top1 = l => l.reduce((a, b) => !a || good(b) > good(a) ? b : a, null);
function best() { // [고른 실험, 평균 1위, 고른 이유]
  const l = main(), t = top1(l), sure = top1(l.filter(e => e.o == 'improved')), base = top1(l.filter(e => ['baseline', 'rebase', 'improved'].includes(e.o)));
  if (!t) return [null, null, ''];
  if (!l.some(e => e.ci) || !base) return [t, t, l.length > 1 ? 'mean' : ''];
  return [base, t, t == base ? '' : sure == base ? 'sure' : 'base'];
}

/* 모델 단계. 학습 코드가 남긴 층 구조를 그대로 쓴다 */
const PAR = /Voting|Stacking|Union|ColumnTransformer|Parallel|Ensemble/i;
const ICON = [[/scal|norm/i, 'scale'], [/pca|svd|embed|encod|select|hash|vector/i, 'enc'], [/forest|extratree|bagging/i, 'random_forest'], [/boost|xgb|lgbm|catboost/i, 'gradient_boosting'], [/neighb|knn/i, 'knn'], [/^svm|^sv[cr]|^nusv/i, 'svm_rbf'], [/voting|stacking|union/i, 'merge'], [/imput|drop|filter/i, 'filter'], [/polynom|function/i, 'square'], [/linear|logistic|ridge|lasso|dense|elastic|sgd/i, 'linear']];
const size = v => v == null ? '' : Array.isArray(v) ? v.join('×') : typeof v == 'number' ? `값 ${num(v)}개` : v;
const bare = v => v == null ? '?' : Array.isArray(v) ? v.join('×') : typeof v == 'number' ? num(v) : v;
const outline = (l, d = 0) => l.flatMap(x => ['  '.repeat(d) + [x.name && x.name + ':', x.type, x.detail && `(${x.detail})`, x.repeat && `× ${x.repeat}`, (x.in ?? x.out) != null && `${bare(x.in)} → ${bare(x.out)}`].filter(Boolean).join(' '), ...outline(x.children || [], d + 1)]);
function layers(e) {
  let l = e.L || [], at = ''; while (l.length == 1 && l[0].children?.length > 1 && !PAR.test(l[0].type)) { l = l[0].children; at += '0.'; }
  const walk = (l, at) => l.flatMap((x, i) => { const k = at + i; return x.children?.length && V.open.has(k) ? walk(x.children, k + '.') : [{ k: 'L' + k, t: x.type + (x.repeat ? ` × ${x.repeat}` : ''), sub: x.detail || (x.name && x.name.toLowerCase() != x.type.toLowerCase() ? x.name : ''), i: x.in, icon: ICON.find(([r]) => r.test(x.type))?.[1] || 'layers', deep: x.children?.length ? k : null, inner: x.children || [],
    kv: [['이름', x.name], ['설정', x.detail], ['입력', size(x.in)], ['출력', size(x.out)], ['학습하는 값', typeof x.params == 'number' ? num(x.params) + '개' : x.params], ['같은 층', x.repeat && x.repeat + '개'], ['반복 계산', x.calls && x.calls + '번']] }]; });
  return walk(l, at);
}
const own = t => `<span data-ko>${t}</span>`; // 기록한 사람의 말이라 옮기지 않는다
const reps = e => e.s ? (e.seeds ? `시드 ${e.s.length}개` : `${e.s.length}회`) : '';
function blocks(e, ref) {
  const n = e.ntr && e.nte ? e.ntr + e.nte : 0, b = [{ k: 'data', t: own(D.DS.find(d => d.id == e.ds).n), sub: n && e.split != 'fixed' ? num(n) + '행' : '데이터', icon: 'data', kv: [['학습', e.ntr && num(e.ntr) + '행'], ['시험', e.nte && num(e.nte) + '행']] }];
  if (n) b.push({ k: 'split', t: '분할', sub: `학습 ${num(e.ntr)} / 시험 ${num(e.nte)}`, icon: 'split', kv: [['방식', e.split == 'fixed' ? '시험 데이터 고정' : '시드마다 다시 나눔'], ['학습', num(e.ntr) + '행'], ['시험', num(e.nte) + '행'], ['반복', reps(e)]] });
  const cfg = Object.entries(e.cfg), other = ref ? diff(e, ref) : [], kv = cfg.map(([k, v]) => [k, show(v)]);
  if (e.ps) return [...b, { k: 'vote', t: '합치기', sub: `실험 ${e.ps.length}개`, icon: 'merge', inner: e.L || [], kv: [['합친 실험', e.ps.join(', ')], ...kv] }];
  b.push(...layers(e));
  if (cfg.length) b.push({ k: 'cfg', t: e.L ? '설정' : '모델과 설정', sub: other.length ? other.slice(0, 3).map(k => `${k} ${show(e.cfg[k])}`).join(', ') + (other.length > 3 ? ` 외 ${other.length - 3}개` : '') : `${cfg.length}개 값`, icon: 'base', kv });
  return b;
}
const recipe = e => { if (e.ps) return e.ps.join(' + '); const l = layers(e); return l.length && l.length < 5 ? l.map(b => b.t).join(' + ') : e.L?.length == 1 ? e.L[0].type : Object.entries(e.cfg).filter(([k]) => MODEL.test(k)).map(([, v]) => show(v))[0] || name(e); };

/* 그림 조각 */
const box = o => `<${o.flat ? 'div' : 'button'} class="n c-${o.c} ${o.cls || ''} ${o.flat ? 'flat' : ''}" ${o.attr || ''} style="--c:var(--${o.c});left:${o.x}px;top:${o.y}px;width:${o.w}px;height:${o.h}px">${o.icon ? `<i>${I(o.icon)}</i>` : ''}<span><b>${o.t}</b>${o.s ? `<small>${o.s}</small>` : ''}${o.more || ''}</span></${o.flat ? 'div' : 'button'}>`;
const line = (d, c, cls = '', ft = '') => `<path class="e c-${c} ${cls}" ${ft} d="${d}" style="--c:var(--${c})"/>`;
const down = (x1, y1, x2, y2) => `M${x1} ${y1}C${x1} ${(y1 + y2) / 2} ${x2} ${(y1 + y2) / 2} ${x2} ${y2}`;
const side = (x1, y1, x2, y2) => `M${x1} ${y1}C${(x1 + x2) / 2} ${y1} ${(x1 + x2) / 2} ${y2} ${x2} ${y2}`;
const ft = (f, t) => `data-f="${f}" data-t="${t}"`;
const tag = (x, y, t, c) => `<span class="tag" style="left:${x}px;top:${y}px;${c ? `color:var(--${c})` : ''}">${t}</span>`;

/* 위에서 아래로 흐르는 모델 그림. 처음 달라지는 단계에서 갈라지고, 합친 실험은 마지막에 다시 모인다 */
const HUES = ['b', 'a', 'k2', 'k4', 'k1'];
function flow(e, ref) {
  const G = 42, fan = x => par(x).length > 1 && x.ps.length <= 5, grp = [e, ref].filter(Boolean).map((x, i) => ({ x, rs: fan(x) ? x.ps.map((id, j) => ({ id, bl: blocks(E[id]), c: ref ? 'ab'[i] : HUES[j] })) : [{ id: x.id, bl: blocks(x, i ? e : ref), c: ref ? 'ab'[i] : 'trunk' }] }));
  const rs = grp.flatMap(g => g.rs), n = rs.length, W = 236, w = n > 2 ? 178 : W, step = n > 2 ? 190 : 256, tot = Math.max(n * step, W + 20), cx = tot / 2, out = [], L = [], T = [];
  const same = (p, q) => q && p.t == q.t && p.sub == q.sub && String(p.i) == String(q.i);
  let cutAt = n > 1 ? 0 : rs[0].bl.length; if (n > 1) while (rs.every(z => z.bl[cutAt] && same(rs[0].bl[cutAt], z.bl[cutAt]))) cutAt++;
  let y = 4;
  const put = (b, x, top, c, id, wd) => { out.push(box({ x: x - wd / 2, y: top, w: wd, h: 62, c, icon: b.icon, t: b.t, s: b.sub, attr: `data-b="${id}|${b.k}"` })); return { x, y0: top, y1: top + 62 }; };
  const link = (p, q, c, label) => { L.push(line(down(p.x, p.y1, q.x, q.y0), c)); if (label) T.push(tag((p.x + q.x) / 2, (p.y1 + q.y0) / 2, label)); };
  const run = (list, x, top, c, id, wd, from, named) => { let p = from; list.forEach((b, i) => { const q = put(b, x, top, c, id, wd); if (p) link(p, q, c, i || !named ? size(b.i) : ''); if (!i && named) T.push(tag((p.x + q.x * 2) / 3, q.y0 - 13, id, c)); p = q; top = q.y1 + G; }); return { ...p }; };
  const c0 = 'trunk', stem = run(rs[0].bl.slice(0, cutAt), cx, y, c0, rs[0].id, W, null); y = stem.y1 + G;
  let ends = [{ p: stem, c: c0 }];
  if (n > 1 && rs.some(z => z.bl.length > cutAt)) {
    y += 14; let i = 0; const tips = grp.map(g => ({ g, t: g.rs.map(z => ({ p: run(z.bl.slice(cutAt), step * (i++ + .5), y, z.c, z.id, w, stem, true), c: z.c })) }));
    const low = Math.max(...tips.flatMap(t => t.t.map(v => v.p.y1)));
    ends = tips.flatMap(({ g, t }) => { if (t.length == 1) return t; const q = put(blocks(g.x).at(-1), mean(t.map(z => z.p.x)), low + G + 10, ref ? t[0].c : c0, g.x.id, W); t.forEach(z => link(z.p, q, z.c)); return [{ p: q, c: ref ? t[0].c : c0 }]; });
    y = Math.max(...ends.map(z => z.p.y1)) + G + 6;
  }
  const W2 = ref ? 330 : W; let t = e.m == null ? (e.o == 'failed' ? '실행 실패' : '점수 없음') : `${e.met} ${fx(e.m)}`, sub = e.m != null ? `${reps(e)} 평균` : e.o == 'failed' ? '점수 없음' : '', c = e.m == null ? OC[e.o][1] : c0;
  if (ref && e.m != null && ref.m != null) { const v = stat(ref, e); t = `<span style="color:var(--a)">${fx(e.m)}</span>  /  <span style="color:var(--b)">${fx(ref.m)}</span>`; sub = v.why ? (v.m == null ? '직접 비교 불가' : v.apart ? '시험 데이터가 달라 직접 비교 불가' : `차이 ${sg(v.m, e.m)}, 우연인지 확인 못 함`) : `차이 ${sg(v.m, e.m)}, ${OC[verdict(v, e)][0]}`; }
  const f = { x: cx, y0: y }; ends.forEach(z => link(z.p, f, z.c));
  out.push(box({ x: cx - W2 / 2, y, w: W2, h: 62, c, icon: e.m == null ? OC[e.o][2] : 'score', t, s: sub, flat: 1 }));
  return { w: Math.max(tot, W2), h: y + 70, html: `<svg width="1" height="1">${L.join('')}</svg>${out.join('')}${T.join('')}` };
}

/* 왼쪽에서 오른쪽으로 놓는다. 앞이 여럿이면 가장 깊은 앞의 가지에 붙이고 나머지는 선으로만 잇는다 */
function lay(ids, from) {
  const d = {}, kids = {}, roots = [], pos = {}; let row = 0;
  for (const id of ids) { const ps = from(id).filter(p => p in d), a = ps.reduce((x, p) => x == null || d[p] > d[x] ? p : x, null); if (a == null) { d[id] = 0; roots.push(id); } else { d[id] = d[a] + 1; (kids[a] ??= []).push(id); } }
  const walk = id => { const k = kids[id] || []; if (!k.length) pos[id] = [d[id], row++]; else { k.forEach(walk); pos[id] = [d[id], (pos[k[0]][1] + pos[k.at(-1)][1]) / 2]; } };
  roots.forEach(walk); return { pos, rows: row, cols: Math.max(0, ...Object.values(d)) + 1 };
}
const todo = () => D.P.filter(p => !p.run.length && (!p.ev.length || p.ev.some(i => E[i]?.ds == V.dt)));
const roots = p => (p.ps || p.ev.slice(0, 1)).filter(i => E[i]?.ds == V.dt);
const bent = (a, b, x, y, W, H0, PX) => `M${a + W} ${b + H0 / 2}H${x - PX + W}` + side(x - PX + W, b + H0 / 2, x, y + H0 / 2).replace(/^M[^C]*/, '');
const kin = e => (e.ln || []).filter(l => l[0] == 'builds_on' && E[l[1]]?.ds == e.ds).map(l => l[1]); // 점수를 비교하지 않고 이어받은 앞 실험
function tree() {
  const W = 188, H0 = 54, PX = 216, PY = 69, B = [], L = [], pr = (V.pro ? todo() : todo().filter(p => p.ps && p.human)).filter(p => roots(p).length && p.v != 'drop').map(p => ({ id: 'zz' + p.id, q: p }));
  const all = [...exps(), ...pr], by = Object.fromEntries(all.map(e => [e.id, e])), from = e => e.q ? roots(e.q) : par(e).length ? par(e) : kin(e), g = lay(all.map(e => e.id), id => from(by[id]));
  const road = new Set(); for (let e = best()[0]; e && !road.has(e.id); e = E[e.p]) road.add(e.id);
  const xy = id => [g.pos[id][0] * PX + 6, g.pos[id][1] * PY + 6];
  for (const e of all) {
    const [x, y] = xy(e.id), o = e.q ? ['제안', 'b', 'next'] : OC[e.o], many = (e.q ? from(e) : par(e)).length > 1;
    if (!e.q) for (const [k, p] of e.ln || []) if (g.pos[p] && !par(e).includes(p) && (k == 'builds_on' || V.ln)) { const [a, b] = xy(p); L.push(line(side(a + W, b + H0 / 2, x, y + H0 / 2), k == 'builds_on' ? 'un' : 'k4', 'd', ft(p, e.id))); }
    for (const p of e.q ? from(e) : par(e)) if (g.pos[p]) { const [a, b] = xy(p); L.push(line(bent(a, b, x, y, W, H0, PX), many && !e.q ? 'k2' : o[1], e.q ? 'd' : road.has(e.id) && road.has(p) ? 'w' : '', ft(p, e.id))); }
    B.push(e.q ? box({ x, y, w: W, h: H0, c: 'b', icon: many ? 'merge' : 'next', t: own(e.q.t), cls: 'dash two', attr: `data-p="${e.q.id}" data-key="${e.id}"` })
      : box({ x, y, w: W, h: H0, c: many ? 'k2' : o[1], icon: many ? 'merge' : o[2], t: name(e), s: e.m == null ? nil(e) : `${fx(e.m)} ${e.d == null ? (e.o == 'rebase' ? o[0] : '') : `<em>${sg(e.d, e.m)}</em>`}`, cls: e.o == 'failed' ? 'dash' : '', attr: `data-x="${e.id}" data-key="${e.id}" title="${e.id} ${name(e)}" aria-label="${e.id} ${name(e)} ${o[0]}"` }));
  }
  return { w: (g.cols - 1) * PX + W + 12, h: g.rows * PY, html: `<svg width="1" height="1">${L.join('')}</svg>${B.join('')}` };
}

/* 가설 지도: 어떤 실험에서 다음 가설이 나왔는지. 여러 실험에서 나온 가설로는 선이 모인다 */
const starts = h => { const first = inDs(h)[0], at = e => D.E.indexOf(e); return first ? [...new Set(inDs(h).flatMap(par))].filter(p => E[p].h != h.id && at(E[p]) < at(first)) : []; };
function hypMap() {
  const W = 230, H0 = 80, PX = 292, PY = 96, L = [], T = [], at = h => inDs(h)[0] ? D.E.indexOf(inDs(h)[0]) : 1e9;
  const hs = D.H.filter(h => inDs(h).length || !h.e.length).sort((a, b) => at(a) - at(b)), src = p => E[p].h && at(H[E[p].h]) < 1e9 ? E[p].h : p;
  const links = Object.fromEntries(hs.map(h => [h.id, starts(h).filter(p => src(p) == p || at(H[src(p)]) < at(h))])), bases = [...new Set(Object.values(links).flat().filter(p => src(p) == p))];
  const g = lay([...bases, ...hs.map(h => h.id)], id => H[id] ? links[id].map(src) : []), xy = id => [g.pos[id][0] * PX + 6, g.pos[id][1] * PY + 6];
  for (const h of hs) for (const p of links[h.id]) {
    const s = src(p), [a, b] = xy(s), [x, y] = xy(h.id), many = links[h.id].length > 1;
    L.push(line(bent(a, b, x, y, W, H0, PX), many ? 'k2' : H[s] ? OC[E[p].o][1] : 'trunk', '', ft(s, h.id)));
    if (H[s] && inDs(H[s]).length > 1) T.push(tag(x - (PX - W) / 2, y + H0 / 2 - 14, p));
  }
  const B = hs.map(h => { const [x, y] = xy(h.id), es = inDs(h), s = HS[status(es)]; return box({ x, y, w: W, h: H0, c: s[1], icon: s[2], t: own(h.t), s: !es.length ? s[0] : es.length > 1 ? `실험 ${es.length}개, ${s[0]}` : `${es[0].id} <em>${es[0].d == null ? OC[es[0].o][0] : sg(es[0].d, es[0].m)}</em>`, cls: 'two' + (es.length ? '' : ' dash'), attr: `data-h="${h.id}" data-key="${h.id}" title="${h.t}"` }); });
  for (const p of bases) { const [x, y] = xy(p); B.push(box({ x, y, w: W, h: H0, c: 'trunk', icon: 'base', t: name(E[p]), s: `${p} ${E[p].m == null ? nil(E[p]) : fx(E[p].m)}`, attr: `data-x="${p}" data-key="${p}"` })); }
  return { w: (g.cols - 1) * PX + W + 12, h: g.rows * PY, html: `<svg width="1" height="1">${L.join('')}</svg>${B.join('')}${T.join('')}` };
}

/* 문장. 한 일과 결과는 기록에서 만들고 해석만 AI나 사람이 쓴 글이다 */
const bat = s => { const c = raw(s).at(-1); if (!c) return 0; if (/\d/.test(c)) return '1780'.includes(c) && c != '0' ? 2 : '036'.includes(c) ? 1 : 0; if (/[MNmn]/.test(c)) return 1; if (/[LRl]/.test(c)) return 2; const k = c.charCodeAt() - 44032; return k >= 0 && k < 11172 && k % 28 ? (k % 28 == 8 ? 2 : 1) : 0; };
const jo = (s, a, b) => s + (bat(s) ? a : b), ro = s => s + (bat(s) == 1 ? '으로' : '로');
function repeat(e) {
  if (!e.s) return '';
  const n = e.s.length, rows = e.ntr && e.nte ? `학습 ${num(e.ntr)}행, 시험 ${num(e.nte)}행` : '';
  if (e.split == 'fixed') return `${rows ? rows + '은 그대로 두고 ' : '시험 데이터는 그대로 두고 '}${n > 1 ? `${n}번 학습했습니다.` : '한 번 학습했습니다.'}`;
  return n > 1 ? (rows ? `${rows}으로 나누는 일을 ${n}번 반복했습니다.` : `${n}번 반복했습니다.`) : (rows ? `${rows}으로 한 번 나눠 학습했습니다.` : '한 번 학습했습니다.');
}
function did(e) {
  if (U.lang == 'en') return didEn(e);
  if (e.o == 'unscored' && !e.p) return '';
  if (e.ps) return `${e.ps.join(', ')}의 결과를 합쳤습니다. ${repeat(e)}`;
  if (!e.p) return `${recipe(e)} 모델을 학습했습니다. ${repeat(e)}`;
  const one = c => c.a === false && c.b === true ? `${jo(c.k, '을', '를')} 켰습니다` : c.a === true && c.b === false ? `${jo(c.k, '을', '를')} 껐습니다` : c.b == null ? `${jo(`${c.k}(${show(c.a)})`, '을', '를')} 뺐습니다` : c.a == null ? `${jo(c.k, '을', '를')} ${ro(show(c.b))} 정했습니다` : `${jo(c.k, '을', '를')} ${show(c.a)}에서 ${ro(show(c.b))} 바꿨습니다`;
  const t = !e.ch.length ? '설정을 그대로 두고 다시 돌렸습니다.' : e.ch.length == 1 ? `${one(e.ch[0])}. 다른 설정은 그대로입니다.` : `설정 ${e.ch.length}개를 함께 바꿨습니다: ${e.ch.slice(0, 6).map(c => `${c.k} ${show(c.a)} → ${show(c.b)}`).join(', ')}${e.ch.length > 6 ? ' 외' : ''}.`;
  return `${e.p}(${name(E[e.p])})에서 ${t} ${repeat(e)}`;
}
const found = (e, t) => `${t}<br><span data-ko style="white-space:pre-line">${e.fd}</span>`;
function got(e) {
  if (U.lang == 'en') return gotEn(e);
  const p = E[e.p];
  if (e.o == 'unscored') return found(e, '점수를 내지 않은 실험입니다.');
  if (e.m == null) return '실행이 멈춰 점수가 없습니다.';
  const at = `${e.met} 평균은 ${fx(e.m)}입니다.${e.hi ? '' : ' 작을수록 좋은 점수입니다.'}`;
  if (!p) return at; if (p.m == null) return p.o == 'failed' ? `${at} 앞 실험 ${jo(p.id, '이', '가')} 실패해서 비교할 점수가 없습니다.` : `${at} 앞 실험 ${p.id}에 점수가 없어 비교하지 못했습니다.`;
  if (e.o == 'rebase') return `${at} ${e.why.replace('다릅니다', '달라')} ${jo(p.id, '과', '와')} 바로 비교할 수 없습니다. 여기서부터 새 기준으로 씁니다.`;
  const r = stat(p, e), move = `${e.met} 평균이 ${fx(p.m)}에서 ${ro(fx(e.m))} ${e.d ? `${fx(Math.abs(e.d), e.m)} ${e.d > 0 ? '올랐습니다' : '내렸습니다'}` : '같습니다'}.${e.hi ? '' : ' 작을수록 좋은 점수입니다.'} `, lead = e.ps ? `재료 중 평균이 가장 좋은 ${jo(p.id, '과', '와')} 비교했습니다. ` : '';
  if (r.why) return `${lead}${move}${r.why}. 그래서 우연인지 가릴 수 없습니다.`;
  const n = r.d.length, up = r.d.filter(x => x > 0).length, dn = r.d.filter(x => x < 0).length, tie = n - up - dn, plus = e.hi == (e.o == 'improved');
  return `${lead}${move}같은 시드끼리 비교하면 ${up == n ? `${n}번 모두 올랐습니다` : dn == n ? `${n}번 모두 내렸습니다` : `${n}번 중 ${up}번 오르고 ${dn}번 내렸습니다`}${tie ? `(${tie}번은 같음)` : ''}. `
    + ({ improved: `차이의 95% 구간이 모두 0보다 ${plus ? '커서 개선으로' : '작아 개선으로'} 봅니다.`, worsened: `차이의 95% 구간이 모두 0보다 ${plus ? '커서 악화로' : '작아 악화로'} 봅니다.`, equivalent: `차이의 95% 구간이 ±${show(e.mg)} 안에 들어 차이가 없다고 봅니다.`, unclear: `차이의 95% 구간이 ${sg(r.lo, e.m)}부터 ${sg(r.hi, e.m)}까지라 우연인지 실제 차이인지 가릴 수 없습니다.` }[e.o] || '');
}
const idl = s => s.replace(/\bexp-\d+\b/g, i => E[i] ? `<button class="id" data-x="${i}">${i}</button>` : i);
const say = l => `<dl class="say">${l.filter(x => x[1]).map(([t, b, own]) => `<dt>${t}</dt><dd ${own ? 'data-ko' : ''}>${idl(b)}</dd>`).join('')}</dl>`;
const ai = o => `<small class="by">${o?.human ? '사용자' : 'AI 해석'}</small>`;
const ask = (t, id) => `<div class="ask"><span class="m">AI 앱에 이렇게 말하세요</span>${cmd(t, id)}</div>`;
const ties = e => Object.keys(LN).flatMap(k => [[RN[k][0], (e.ln || []).filter(l => l[0] == k).map(l => [l[1], l[2]])], [RN[k][1], D.E.flatMap(x => (x.ln || []).filter(l => l[0] == k && l[1] == e.id).map(l => [x.id, l[2]]))]]).filter(x => x[1].length).map(([t, l]) => [t, l.map(([i, n]) => i + (n ? ` <span class="m" data-ko>${n}</span>` : '')).join(', ')]);
/* 사용자가 정한 것: 실험 하나를 보고 정한 것은 그 실험에, 전체에 정한 것은 요약 맨 위에 둔다 */
const after = p => { const r = E[p.run[0]]; return `<button class="nx1" ${r ? `data-x="${r.id}"` : `data-p="${p.id}"`}>${I('next')}<span>${r ? '이어서 한 실험' : '다음에 할 실험'}</span> ${r ? `<b>${r.id} ${name(r)}</b>${r.d == null ? '' : ` <span class="${OC[r.o][1]}">${sg(r.d, r.m)}</span>`}` : `<b data-ko>${p.t}</b> <span class="m">${p.v == 'drop' ? '보류함' : '실험 전'}</span>`}</button>`; };
const decided = e => `<section class="mine"><h3>내 결정</h3>${D.L.filter(l => l.human && (l.x ? l.x == e.id : !l.h && l.ev.includes(e.id))).map(l => { const p = l.nx && D.P.find(p => p.id == l.nx); return `<div class="dc"><p>${l.x ? '' : '<small class="by">의견</small> '}<b data-ko>${l.t}</b></p><button class="btn" data-del="${l.id}">삭제</button>${p ? after(p) : ''}</div>`; }).join('')}
<details><summary>결정 적기</summary><form id="fd" data-xid="${e.id}" class="form"><textarea id="d1" maxlength="300" required aria-label="이 실험을 보고 정한 것" placeholder="이 실험을 보고 정한 것"></textarea><label>다음에 할 실험<input class="c" id="d2" maxlength="200" placeholder="없으면 비워 두세요"></label><div class="acts2"><button class="btn p">저장</button></div></form></details></section>`;
const ruling = () => D.RL.filter(r => !r.end);
const wrote = r => /화면/.test(r.by) ? '직접 적음' : (r.by.match(/\((.+가 적음)\)/) || [])[1] || '';
function ruled() {
  const l = ruling(), old = D.RL.filter(r => r.end).reverse(), n = V.allr ? l.length : 5;
  return `<section class="wide ru"><div class="rh"><h2>프로젝트 규칙</h2><button class="btn" data-rule="">${I('plus')}규칙 추가</button></div>${l.length ? `<ul>${l.slice(0, n).map(r => `<li><button data-rule="${r.id}"><span class="rt"><b data-ko>${r.t}</b>${r.why ? `<span class="m" data-ko>${r.why}</span>` : ''}</span><span class="m">${wrote(r)}</span></button></li>`).join('')}</ul>` : '<p class="m">앞으로 계속 지킬 것을 적어 두면 AI가 먼저 읽습니다. 예: 비상업용 모델은 쓰지 않는다</p>'}${l.length > 5 ? `<button class="btn" id="allr" aria-expanded="${!!V.allr}">${V.allr ? '접기' : `나머지 ${l.length - 5}개 보기`}</button>` : ''}${old.length ? `<details><summary>지난 규칙 ${old.length}개</summary><ul class="gone">${old.map(r => `<li><span data-ko>${r.t}</span> <span class="m">${day(r.end)}에 ${r.to ? '바꿈' : '내림'}</span></li>`).join('')}</ul></details>` : ''}</section>`;
}
/* 해 본 방향. 한곳에만 머물면 요약과 다음 실험에서 알린다 */
function ways(full) {
  const w = D.W[V.dt], s = w?.stuck, sum = w ? w.tried.reduce((a, x) => a + x[1], 0) : 0;
  if (!s && (!full || sum < 5)) return '';
  const left = w.left.length ? `<div class="wy"><h3>안 해 본 방향</h3><ul>${w.left.map(([t, h]) => `<li class="new"><b>${t}</b> <span class="m">${h}</span></li>`).join('')}</ul></div>` : '';
  const done = `<div class="wy"><h3>해 본 방향</h3><ul>${w.tried.map(([t, n, k]) => `<li><b>${t}</b> <span class="m">${n}번</span>${k ? ` <span class="ok">개선 ${k}</span>` : ''}</li>`).join('')}</ul></div>`;
  return `<section class="wide ways">${s ? `<h2>한 방향에 머물러 있습니다</h2><p><span>${s.same == s.n ? `최근 실험 ${s.n}개가 모두 ${s.t}만 바꿨습니다.` : `최근 실험 ${s.n}개 중 ${s.same}개가 ${s.t}만 바꿨습니다.`}</span> <span>최고 기록을 확실히 넘은 실험은 없습니다.</span></p>${s.ps.length ? `<p class="m" data-ko>${s.ps.map(([k, n]) => `${k} ×${n}`).join(', ')}</p>` : ''}` : ''}${full || !left ? done : ''}${left}${w.unk.length ? `<p class="m"><span>이름으로 방향을 알 수 없는 설정</span>: <span data-ko>${w.unk.join(', ')}</span></p>` : ''}${!s ? '' : w.other.length ? (full ? '' : `<button class="btn" data-go="next">다른 방향 제안 ${w.other.length}개 보기</button>`) : ask('MLGraph 기록을 보고 이 데이터에 맞는 다른 방향을 찾아서 다음 실험으로 제안해 줘', 'c-way')}</section>`;
}
const story = e => { const k = D.E.filter(x => par(x).includes(e.id)).map(x => x.id); return say([['한 일', did(e)], ['가설', e.h && `<button class="hy" data-h="${e.h}" data-ko>${H[e.h].t}</button> ${e.v ? pill(HS[VC[e.v]]) : ''}${H[e.h].why ? `<br><span data-ko>${H[e.h].why}</span>` : ''}`], ['결과', got(e)], ['해석' + (e.rd ? ai(e.rd) : ''), e.rd ? `<span data-ko>${e.rd.b}</span>` : e.o == 'unscored' ? '' : '<span class="m">아직 없습니다. AI가 다음에 기록을 볼 때 채웁니다.</span>'], ['메모', e.note, 1], ['이어진 실험', k.join(', ')], ...ties(e)]).replaceAll(`<button class="id" data-x="${e.id}">${e.id}</button>`, e.id); };
const one = e => e.rd?.t || '';

/* 점수 차이 목록. 기본은 확실한 차이만, 많으면 양쪽 끝 6개씩. 하나도 없으면 모두 */
const ends = l => l.length > 14 ? [...l.slice(0, 6), ...l.slice(-6)] : l;
const effects = all => { const l = exps().filter(e => e.d != null), sure = l.filter(e => ['improved', 'worsened'].includes(e.o)); const o = (all || !sure.length ? l : sure).sort((a, b) => (b.hi ? b.d : -b.d) - (a.hi ? a.d : -a.d)); return all ? o : ends(o); };
/* 평균이 그때까지의 최고를 넘은 실험마다 계단 하나 */
function stairs() {
  const st = []; for (const e of main()) { const p = st.at(-1)?.r; if (!p || good(e) > good(p)) { const r = p && stat(p, e); st.push({ r: e, rest: [], v: p ? verdict(r, e) : 'baseline', d: p ? r.m : null }); } else st.at(-1).rest.push(e); }
  return st;
}

/* Wiki */
const KK = { insight: ['인사이트', 'k2', 'idea'], method: ['방법론', 'k4', 'layers'], info: ['정보', 'k1', 'base'] };
const know = () => D.wiki.know, docs = () => D.wiki.docs, pn = id => D.projects.find(p => p.id == id)?.n || D.wiki.names[id] || '지운 프로젝트', cur = () => D.projects.find(p => p.id == V.pj);
const seenK = k => k.from == V.pj ? '여기서 나옴' : (c => c ? (c.ok ? '여기서도 맞음' : c.ok === null ? '여기서는 판단 불가' : '여기서는 맞지 않음') : '여기서는 아직 확인 전')(k.ck.find(c => c.p == V.pj));
/* 문서의 판은 오래된 것부터, s는 요약, b는 본문, n은 바꾼 내용, p는 고친 프로젝트 */
const citesOf = b => [...new Set([...b.matchAll(/\[(K-\d+)\]/g)].map(m => m[1]))], linksOf = b => [...new Set([...b.matchAll(/\[\[([^\[\]]+)\]\]/g)].map(m => m[1].trim().toLowerCase()))];
const live = d => d.v.at(-1), byT = t => docs().find(d => d.t.toLowerCase() == t.trim().toLowerCase()), using = k => docs().filter(d => citesOf(live(d).b).includes(k)), loose = () => know().filter(k => !using(k.id).length), to = (d, o) => linksOf(live(d).b).includes(o.t.toLowerCase());
const has = (...t) => { const s = raw(t.join(' ')).toLowerCase(); return V.kq.toLowerCase().split(/\s+/).filter(Boolean).every(w => s.includes(w)); };
const dfind = () => docs().filter(d => has(d.t, live(d).s, live(d).b));
function md(b, nos) { // 문서에 쓰는 만큼의 마크다운
  const thin = x => x.replace(/((?:\s*\[K-\d+\])+)([.!?])(?=[^\n]*?((?:\s*\[K-\d+\])+)[.!?])/g, (m, c, e, n) => c.trim() == n.trim() ? e : m); // 바로 다음 문장과 근거가 같으면 번호는 마지막에 한 번만
  const inl = x => esc(thin(x)).replace(/((?:\s*\[K-\d+\])+)([.!?]?)/g, (_, c, e) => e + citesOf(c).map(k => `<button class="ref" data-kk="${k}" title="${know().find(x => x.id == k)?.t || k}" aria-label="근거 ${nos.indexOf(k) + 1}">${nos.indexOf(k) + 1}</button>`).join('')).replace(/\[\[([^\[\]]+)\]\]/g, (_, t) => byT(t) ? `<button class="lnk" data-w="${byT(t).id}">${t}</button>` : t).replace(/\*\*([^*]+)\*\*/g, '<b>$1</b>').replace(/([^\s<>]+)((?:<button class="ref"[^>]*>\d+<\/button>)+)/g, '<span class="nb">$1$2</span>').replace(/^제안: /, `<b class="sug">${tr('제안')}</b>`);
  const out = []; let tag = '';
  for (const l of raw(b).split('\n')) {
    if (/^관련 문서:/.test(l)) continue; // 아래 '이어진 문서'에 나온다
    const m = /^\s*(#{2,4} |> ?|[-*+] |\d+[.)] )?(.*)$/.exec(l), h = (m[1] || '')[0], t = h == '#' ? 'h3' : h == '>' ? 'aside' : '-*+'.includes(h) && h ? 'ul' : h ? 'ol' : m[2] ? 'p' : '', li = t == 'ul' || t == 'ol';
    if (tag != t) { if (['ul', 'ol', 'aside'].includes(tag)) out.push(`</${tag}>`); if (['ul', 'ol', 'aside'].includes(t)) out.push(`<${t}>${t == 'aside' ? `<b>${tr('확인 전')}</b>` : ''}`); tag = t; }
    if (t) out.push(li ? `<li>${inl(m[2])}</li>` : t == 'aside' ? `<p>${inl(m[2])}</p>` : `<${t}>${inl(m[2])}</${t}>`);
  }
  if (['ul', 'ol', 'aside'].includes(tag)) out.push(`</${tag}>`); return out.join('');
}
const srcs = ks => ks.map((id, i) => { const k = know().find(k => k.id == id); if (!k) return `<li><span class="src"><i>${i + 1}</i><span class="m">지웠거나 새 근거로 바뀐 근거입니다 (${id})</span></span></li>`; const say = (l, c, i, t) => l.map(x => `<span class="${c}">${I(i)}${pn(x.p)}${t}</span>`).join(''); return `<li><button class="src" data-kk="${id}"><i>${i + 1}</i><span><b data-ko>${k.t}</b><span class="kf"><span>${pn(k.from)}에서 나옴</span>${say(k.ck.filter(c => c.ok), 'ok', 'ck', '에서도 맞음')}${say(k.ck.filter(c => c.ok === false), 'no', 'x', '에서는 맞지 않음')}${say(k.ck.filter(c => c.ok === null), 'un', 'q', '에서는 판단 불가')}${k.ck.length ? '' : '<span class="m">다른 곳에서 확인 전</span>'}</span></span></button></li>`; }).join('');
function article(d) {
  const all = d.v, n = V.wv && V.wv < all.length ? V.wv : all.length, v = all[n - 1], ks = citesOf(v.b), rel = docs().filter(o => o != d && (linksOf(v.b).includes(o.t.toLowerCase()) || to(o, d)));
  return `<article class="wa"><button class="btn bk" data-bk>${I('prev')}목록</button>${n < all.length ? `<div class="old"><span>${n}판을 보고 있습니다. 지금은 ${all.length}판입니다.</span><button class="btn" data-ver="">지금 판 보기</button><button class="btn p" data-back="${n}">이 판으로 되돌리기</button></div>` : ''}
<h2 data-ko>${d.t}</h2><p class="wm"><small class="by">AI가 정리함</small><span>${n}판</span><span>근거 ${ks.length}개</span></p><p class="ws" data-ko>${v.s}</p>
<div class="wb" data-ko>${md(v.b, ks)}</div>
<section><h3>근거와 확인 결과</h3><ol class="srcs">${srcs(ks)}</ol></section>
${rel.length ? `<section><h3>이어진 문서</h3><div class="acts2">${rel.map(o => `<button class="btn" data-w="${o.id}" data-ko>${o.t}</button>`).join('')}</div></section>` : ''}
<section><h3>변경 기록</h3><ul class="hist">${all.map((x, i) => `<li><button data-ver="${i + 1 == all.length ? '' : i + 1}" aria-pressed="${i + 1 == n}"><b>${i + 1}판</b><span ${x.me ? '' : 'data-ko'}>${x.n}</span><span class="m">${x.me ? '내가 고침' : `${pn(x.p)}에서 ${i ? '고침' : '씀'}`}</span></button></li>`).reverse().join('')}</ul></section></article>`;
}
function kmap() { // 왼쪽은 프로젝트, 오른쪽은 문서. 문서끼리는 오른쪽 바깥으로 잇는다
  const ds = dfind(), H0 = 62, PY = 88, X = 440, W = 330, mid = i => i * PY + 6 + H0 / 2, L = [], B = [], kn = d => citesOf(live(d).b).map(id => know().find(k => k.id == id)).filter(Boolean);
  const ps = [...new Set(ds.flatMap(kn).flatMap(k => [k.from, ...k.ck.map(c => c.p)]))], h = Math.max(ds.length, ps.length * 1.2, 1) * PY, py = i => (i + .5) * h / ps.length - H0 / 2; let out = 0;
  ds.forEach((d, i) => {
    ps.forEach((p, j) => { const ks = kn(d), ck = ok => ks.some(k => k.ck.some(c => c.p == p && c.ok === ok)), l = [ks.some(k => k.from == p) && 'trunk', ck(true) && 'ok', ck(false) && 'no', ck(null) && 'un'].filter(Boolean); l.forEach((c, n) => { const o = (n - (l.length - 1) / 2) * 9; L.push(line(side(206, py(j) + H0 / 2 + o, X, mid(i) + o), c, c == 'no' || c == 'un' ? 'd' : '', ft('p' + p, d.id))); }); });
    ds.forEach((o, j) => { if (j > i && (to(d, o) || to(o, d))) { const w = Math.min(40 + (j - i) * 26, 260); out = Math.max(out, w); L.push(line(`M${X + W} ${mid(i)}C${X + W + w} ${mid(i)} ${X + W + w} ${mid(j)} ${X + W} ${mid(j)}`, 'k2', '', ft(d.id, o.id))); } });
    B.push(box({ x: X, y: i * PY + 6, w: W, h: H0, c: 'trunk', icon: 'book', t: `<span data-ko>${d.t}</span>`, s: `근거 ${kn(d).length}개`, attr: `data-w="${d.id}" data-key="${d.id}"` }));
  });
  ps.forEach((p, i) => { const on = D.projects.some(q => q.id == p); B.push(box({ x: 6, y: py(i), w: 200, h: H0, c: 'trunk', icon: 'data', t: pn(p), s: '프로젝트', flat: !on, attr: `${on ? `data-prj="${p}"` : ''} data-key="p${p}"` })); });
  return { w: X + W + out * .75 + 12, h: h + 12, html: `<svg width="1" height="1">${L.join('')}</svg>${B.join('')}` };
}

const cmd = (t, id) => `<div class="cmd"><pre id="${id}" tabindex="0">${esc(t)}</pre><button class="btn" data-copy="${id}">복사</button></div>`;

/* 온톨로지 */
const KN = { assumption: ['전제', 'k1'], hypothesis: ['가설', 'k2'], experiment: ['실험', 'k3'], change: ['변경', 'k4'], result: ['결과', 'k5'], lesson: ['결론', 'k7'], proposal: ['제안', 'k6'], finding: ['발견', 'k8'], feature: ['피처', 'k9'] };
const RN = { tests: ['검증하는 가설', '검증한 실험'], assumes: ['전제', '이 전제를 쓰는 가설'], applies: ['바꾼 설정', '적용한 실험'], compared_to: ['앞 실험', '이어진 실험'], produced: ['결과', '실험'], supports: ['지지하는 가설', '지지하는 결과'], refutes: ['반박하는 가설', '반박하는 결과'], inconclusive: ['판단 불가 가설', '판단 불가 결과'], evidence: ['근거 실험', '근거로 쓴 글'], about: ['대상 가설', '결론'], leads_to: ['다음', '나온 곳'], supersedes: ['대체한 이전 기록', '새로 쓴 기록'], adds: ['넣은 피처', '이 피처를 넣은 실험'], removes: ['뺀 피처', '이 피처를 뺀 실험'], derived_from: ['이유가 된 발견', '이 발견으로 만든 피처'], observed_in: ['나온 실험', '이 실험에서 나온 발견'], builds_on: ['이어받은 실험', '이 실험을 이어받은 실험'], motivated_by: ['동기가 된 실험', '이 실험이 동기가 된 실험'], borrows_from: ['기법을 가져온 실험', '이 기법을 쓴 실험'], audits: ['점검한 실험', '이 실험을 점검한 실험'], refers_to: ['참고한 실험', '이 실험을 참고한 실험'] };
const LN = { builds_on: 1, motivated_by: 1, borrows_from: 1, audits: 1, refers_to: 1 }; // 점수 비교가 아닌 연결
const nodeName = n => tr(raw(nodeKo(n))), nodeKo = n => { const e = E[n.k == 'result' ? n.id.slice(2) : n.id]; return n.k == 'experiment' ? `${n.id} ${name(e)}` : n.k == 'result' ? `${e.id} ${e.m == null ? nil(e) : fx(e.m)}` : n.k == 'lesson' ? (D.L.find(l => l.id == n.id)?.x ? '결정: ' : '결론: ') + n.t + (D.L.find(l => l.id == n.id)?.cur === false ? ' (이전 판)' : '') : n.t; };
function scope() { // 고른 데이터와 이어진 항목만
  const on = new Set(exps().map(e => e.id)), hop = (r, i, j) => { for (const x of D.X) if (x[1] == r && on.has(x[i])) on.add(x[j]); };
  hop('produced', 0, 2); hop('applies', 0, 2); hop('tests', 0, 2); hop('assumes', 0, 2); hop('evidence', 2, 0);
  for (const h of D.H) if (!h.e.length) { on.add(h.id); h.a.forEach(a => on.add(a)); }
  for (const o of [...D.F, ...D.T]) if (o.ds == V.dt && N[o.id]) on.add(o.id);
  return on;
}
let layouts = {};
function force(ids, links, key) {
  if (layouts[key]) return layouts[key];
  const wide = ids.length < 60 ? 1.6 : 1; let seed = 7; const rnd = () => (seed = seed * 16807 % 2147483647) / 2147483647, P = ids.map((id, i) => ({ id, x: Math.cos(i * 2.4) * 26 * Math.sqrt(i + 1), y: Math.sin(i * 2.4) * 26 * Math.sqrt(i + 1) + rnd(), vx: 0, vy: 0 }));
  const at = Object.fromEntries(P.map(p => [p.id, p])), S = links.map(x => [at[x[0]], at[x[2]]]);
  const T = Math.round(Math.min(420, Math.max(40, 8e7 / ids.length ** 2))); // 항목이 많으면 덜 다듬는다
  for (let t = 0; t < T; t++) {
    const a = 1 - t / T;
    for (let i = 0; i < P.length; i++) for (let j = 0; j < i; j++) { const p = P[i], q = P[j], dx = p.x - q.x, dy = p.y - q.y, r = Math.max(dx * dx + dy * dy, 60), f = (N[p.id].k == 'hypothesis' || N[q.id].k == 'hypothesis' ? 11000 : 6500) * wide * wide / r * a / Math.sqrt(r); p.vx += dx * f; p.vy += dy * f; q.vx -= dx * f; q.vy -= dy * f; }
    for (const [p, q] of S) { const dx = q.x - p.x, dy = q.y - p.y, r = Math.hypot(dx, dy) || 1, f = (r - 92 * wide) * .06 * a / r; p.vx += dx * f; p.vy += dy * f; q.vx -= dx * f; q.vy -= dy * f; }
    for (const p of P) { p.vx -= p.x * .006 * a; p.vy -= p.y * .014 * a; p.x += p.vx *= .82; p.y += p.vy *= .82; }
  }
  if (!P.length) return { at, w: 1, h: 1 };
  const x0 = Math.min(...P.map(p => p.x)) - 60, y0 = Math.min(...P.map(p => p.y)) - 40; P.forEach(p => { p.x -= x0; p.y -= y0; });
  return layouts[key] = { at, w: Math.max(...P.map(p => p.x)) + 60, h: Math.max(...P.map(p => p.y)) + 50 };
}
function net() {
  const sc = scope(), ids = D.N.filter(n => sc.has(n[0]) && V.kinds.includes(n[1])).map(n => n[0]), on = new Set(ids);
  const links = D.X.filter(x => on.has(x[0]) && on.has(x[2]));
  // 결과를 숨기면 가설과 실험은 검증 관계로 이어져 있다
  const g = force(ids, links, V.pj + V.dt + V.kinds.join()), near = V.sel && on.has(V.sel) ? new Set([V.sel, ...links.filter(x => x[0] == V.sel || x[2] == V.sel).flatMap(x => [x[0], x[2]])]) : null;
  const deg = {}; links.forEach(x => { deg[x[0]] = (deg[x[0]] || 0) + 1; deg[x[2]] = (deg[x[2]] || 0) + 1; });
  const L = links.map(x => { const p = g.at[x[0]], q = g.at[x[2]], hot = near && (x[0] == V.sel || x[2] == V.sel); return `<path d="M${p.x} ${p.y}L${q.x} ${q.y}" stroke="var(--${hot ? 'ink' : 'un'})" stroke-width="${hot ? 2.5 : 1.3}" opacity="${near && !hot ? .12 : hot ? 1 : .5}"/>`; });
  const B = ids.map(id => { const n = N[id], p = g.at[id], ex = n.k == 'experiment', r = ex ? 19 : n.k == 'hypothesis' ? 15 : 8 + Math.min(4, deg[id] || 0), show = n.k == 'hypothesis' || near?.has(id) && !ex; const t = nodeName(n); return `<g class="g ${V.sel == id ? 'on' : ''}" data-n="${id}" role="button" tabindex="0" aria-label="${n.k == 'lesson' ? '' : KN[n.k][0] + ' '}${esc(t)}" transform="translate(${p.x} ${p.y})" style="--c:var(--${KN[n.k][1]})" opacity="${near && !near.has(id) ? .18 : 1}"><title>${n.k == 'lesson' ? '' : KN[n.k][0] + ': '}${esc(t)}</title><circle r="${r}"/>${ex ? `<text class="in" y="4">${no(id)}</text>` : ''}${show ? `<text y="${r + 16}">${esc(t.length > 18 ? t.slice(0, 17) + '…' : t)}</text>` : ''}</g>`; });
  return { w: g.w, h: g.h, html: `<svg class="net" width="${g.w}" height="${g.h}">${L.join('')}${B.join('')}</svg>` };
}
function schema() {
  const P = { assumption: [40, 0], hypothesis: [330, 0], experiment: [330, 190], change: [40, 190], result: [620, 95], lesson: [330, 380], proposal: [620, 380], feature: [40, 380], finding: [40, 540] }, W = 170, H0 = 62;
  const sc = scope(), cnt = (k) => D.N.filter(n => n[1] == k && sc.has(n[0])).length, c = k => { const [x, y] = P[k]; return { l: [x, y + H0 / 2], r: [x + W, y + H0 / 2], t: [x + W / 2, y], b: [x + W / 2, y + H0] }; };
  const R = [['hypothesis', 'l', 'assumption', 'r', '전제', 'assumes'], ['experiment', 't', 'hypothesis', 'b', '검증', 'tests'], ['experiment', 'l', 'change', 'r', '바꾼 설정', 'applies'], ['experiment', 'r', 'result', 'b', '측정', 'produced'], ['result', 't', 'hypothesis', 'r', '판정', 'supports refutes inconclusive'], ['lesson', 't', 'experiment', 'b', '근거', 'evidence'], ['lesson', 'r', 'proposal', 'l', '다음 제안', 'leads_to'], ['proposal', 't', 'experiment', 'r', '근거', 'evidence'], ['experiment', 'l', 'feature', 't', '넣음, 뺌', 'adds removes'], ['feature', 'b', 'finding', 't', '이유', 'derived_from']];
  const L = [], T = [];
  for (const [a, i, b, j, t, r] of R) { const [x1, y1] = c(a)[i], [x2, y2] = c(b)[j], v = i == 't' || i == 'b', w = j == 't' || j == 'b', n = D.X.filter(x => r.split(' ').includes(x[1]) && N[x[0]].k == a && N[x[2]].k == b && sc.has(x[0]) && sc.has(x[2])).length; const k = 55; L.push(`<path class="e" marker-end="url(#ar)" d="M${x1} ${y1}C${v ? x1 : x1 + (i == 'l' ? -k : k)} ${v ? y1 + (i == 't' ? -k : k) : y1} ${w ? x2 : x2 + (j == 'l' ? -k : k)} ${w ? y2 + (j == 't' ? -k : k) : y2} ${x2} ${y2}" style="--c:var(--un)"/>`); T.push(tag((x1 + x2) / 2 - (b == 'feature' ? 20 : 0) + (v && !w ? (i == 't' && x1 > 500 ? 40 : 0) : 0), (y1 + y2) / 2 + (v != w ? (a == 'result' ? -10 : b == 'feature' ? -20 : 14) : 0), `${t} ${n}`)); }
  return { w: 830, h: 610, html: `<svg width="1" height="1"><marker id="ar" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="4" markerHeight="4" orient="auto"><path d="M0 0L8 4L0 8z" fill="var(--un)"/></marker>${L.join('')}</svg>${Object.entries(P).map(([k, [x, y]]) => box({ x, y, w: W, h: H0, c: KN[k][1], icon: { assumption: 'base', hypothesis: 'idea', experiment: 'split', change: 'scale', result: 'score', lesson: 'ck', proposal: 'next', feature: 'plus', finding: 'data' }[k], t: KN[k][0], s: cnt(k) + '개', attr: `data-kind="${k}"` })).join('')}${T.join('')}` };
}

/* 화면 */
const stage = (id, g) => `<div class="stage" data-cam="${id}" data-w="${g.w}" data-h="${g.h}"><div class="world" style="width:${g.w}px;height:${g.h}px">${g.html}</div></div>`;
const zoom = `<div class="tools" role="group" aria-label="확대와 축소"><button data-z="-1" aria-label="축소">${I('minus')}</button><button data-z="0" id="zv" aria-label="전체 보기">100%</button><button data-z="1" aria-label="확대">${I('plus')}</button></div>`;
const seg = (k, o) => `<div class="seg" role="group">${o.map(([v, t]) => `<button id="sg-${k}-${v}" data-set="${k}" data-v="${v}" aria-pressed="${V[k] == v}">${t}</button>`).join('')}</div>`;
const key = l => `<div class="key">${l.map(([t, c]) => `<span><i style="--c:var(--${c})"></i>${t}</span>`).join('')}</div>`;
const lead = e => e.ps ? '합치기' : e.ch[0]?.k || (e.o == 'unscored' ? '점수 없음' : '기준'); // 바꾼 설정
const leads = () => { const c = {}; for (const e of exps()) c[lead(e)] = (c[lead(e)] || 0) + 1; return Object.keys(c).sort((a, b) => (b == '기준') - (a == '기준') || c[b] - c[a]); };
const opts = sel => leads().map(k => `<optgroup label="${k}">${exps().filter(e => lead(e) == k).map(e => `<option value="${e.id}" ${e.id == sel ? 'selected' : ''}>${e.id}  ${name(e)}</option>`).join('')}</optgroup>`).join('');
const none = (t, more = '') => `<div class="page none"><h2>${t}</h2>${more}</div>`;
const first = () => `<p>AI 앱에서 프로젝트 폴더를 열고 실험을 기록하면 여기에 나타납니다.</p>${ask('이 프로젝트의 실험을 MLGraph에 기록해 줘', 'c0')}`;

const R = {
  summary() {
    const [b, t, why] = best(), l = exps(), m = main(), g = D.G[V.dt], out = l.filter(e => e.m != null).length - m.length, bad = l.filter(e => e.o == 'failed').length, bare0 = l.filter(e => e.o == 'unscored').length, sure = effects(), rest = effects(true).length - sure.length, st = stairs();
    const facts = D.L.filter(x => x.cur && !x.human && x.ev.some(i => E[i]?.ds == V.dt));
    const gist = g ? say([['오른 것', g.helped, 1], ['떨어진 것', g.hurt, 1], ['효과 없던 것', g.no_effect, 1], ['아직 모르는 것', g.unknown, 1]]) + (g.new.length ? `<p class="m">이 글을 쓴 뒤의 실험 ${g.new.length}개는 들어 있지 않습니다.</p>` : '')
      : (facts.length ? `<ul class="facts" data-ko>${facts.slice(-6).reverse().map(x => `<li>${idl(x.t)}</li>`).join('')}</ul>` : '<p class="m">아직 요약이 없습니다.</p>') + ask('MLGraph 기록을 보고 이 데이터의 요약을 써 줘', 'c1');
    const bl = b ? blocks(b).filter(x => x.k != 'cfg' || !b.L) : [], pipe = bl.length < 6 ? bl : [bl[0], ...(bl[1]?.k == 'split' ? [bl[1]] : []), { k: 'all', t: recipe(b), sub: `단계 ${layers(b).length}개`, icon: 'layers' }];
    return `<div class="sum">${ruled()}${ways()}${b ? `<section class="hero"><div><h2>최고 모델</h2><button data-x="${b.id}"><span class="big">${fx(b.m)}</span><br><span class="m">${b.met}, ${reps(b)} 평균</span>${b.hi ? '' : ' <span class="by">작을수록 좋음</span>'}<br><b>${recipe(b)}</b> <span class="m">${b.id}</span></button></div>
<div class="pipe">${pipe.map((x, i) => (i ? `<span class="ar">${size(x.i)}</span>` : '') + box({ x: 0, y: 0, w: 0, h: 0, c: 'trunk', icon: x.icon, t: x.t, s: x.sub, attr: x.k == 'all' ? `data-go="model-${b.id}"` : `data-b="${b.id}|${x.k}"` })).join('')}</div>
${why ? `<div class="why"><p>${why == 'mean' ? '평균이 가장 좋은 실험입니다. 같은 시드로 반복한 비교가 없어 우연인지는 확인하지 못했습니다.' : `평균은 ${t.id} ${name(t)}(${fx(t.m)})이 더 좋습니다. 하지만 ${why == 'sure' ? `개선이 확인된 ${jo(b.id, '을', '를')}` : `확실히 나아진 실험이 없어 기준인 ${jo(b.id, '을', '를')}`} 골랐습니다.`}</p>${t != b ? `<button class="btn" data-cmp="${b.id},${t.id}">두 모델 비교</button>` : ''}</div>` : ''}</section>` : ''}
<section class="${V.eff ? 'top' : ''}"><h2>요약 ${g ? ai(g) : ''}</h2>${gist}</section>
<section><h2>변경별 점수 차이<small>바로 앞 실험과 비교</small></h2>${sure.length ? `<div data-chart="effect" style="height:${effects(V.eff).length * 27 + 24}px;flex:none"></div>${rest ? `<button class="btn" id="eff" aria-expanded="${!!V.eff}">${V.eff ? '접기' : `나머지 ${rest}개 보기`}</button>` : ''}` : '<p class="m">앞 실험을 정해 기록한 실험이 생기면 나옵니다.</p>'}</section>
${m.length > 1 ? `<section class="wide"><h2>최고 점수가 바뀐 과정</h2><div data-chart="stairs" class="stairs"></div><ol class="steps">${st.map(x => `<li><button data-x="${x.r.id}"><b>${name(x.r)}</b> ${fx(x.r.m)}${x.d == null ? '' : ` <span class="m">${sg(x.d, x.r.m)} ${OC[x.v][0]}</span>`}</button></li>`).join('')}</ol>
<div class="mark"><span><i class="big1 ok"></i>확실한 개선</span><span><i class="big1"></i>평균만 최고</span><span><i></i>최고를 넘지 못함</span>${out + bad + bare0 ? `<span class="m">${[out && `조건이 다른 ${out}개`, bad && `실패한 ${bad}개`, bare0 && `점수 없는 ${bare0}개`].filter(Boolean).join(', ')}는 뺐습니다</span>` : ''}</div></section>` : ''}</div>`;
  },
  runs() {
    const sw = `<div class="dock">${seg('runs', [['graph', '그래프'], ['table', '표']])}${V.runs == 'graph' && todo().length ? `<button class="btn" id="pro" aria-pressed="${!!V.pro}">다음 제안</button>` : ''}${V.runs == 'graph' && exps().some(e => (e.ln || []).some(l => l[0] != 'builds_on' && E[l[1]]?.ds == e.ds)) ? `<button class="btn" id="lns" aria-pressed="${!!V.ln}">동기와 기법 연결</button>` : ''}</div>`;
    if (V.runs == 'graph') return stage('runs' + V.pj + V.dt + !!V.pro, tree()) + sw + zoom + key([['개선', 'ok'], ['악화, 실패', 'no'], [exps().some(e => e.o == 'unscored') ? '불분명, 차이 없음, 점수 없음' : '불분명, 차이 없음', 'un'], ['기준', 'trunk'], ...(V.ln ? [['동기, 기법, 점검', 'k4']] : []), ...(exps().some(e => e.ps) ? [['합친 실험', 'k2']] : [])]);
    const l = exps(), v = e => V.sort == 'm' ? (e.m == null ? -1e99 : good(e)) : e.d == null ? -1e99 : e.hi ? e.d : -e.d, th = (k, t) => `<th class="r" ${V.sort == k ? 'aria-sort="descending"' : ''}><button data-sort="${k}">${t}</button></th>`; if (V.sort != 'id') l.sort((a, b) => v(b) - v(a));
    return `<div class="page" style="padding-top:72px"><div class="wrapx"><table><thead><tr><th><button data-sort="id">실험</button></th><th>변경</th><th>앞 실험</th>${th('m', main()[0]?.met || '점수')}${th('d', '차이')}<th>결과</th><th>한 줄 설명</th></tr></thead><tbody>${l.map(e => `<tr data-x="${e.id}"><td><button><b>${e.id}</b></button></td><td>${name(e)}</td><td>${par(e).join(', ')}</td><td class="r">${e.m == null ? '' : fx(e.m)}</td><td class="r ${OC[e.o][1]}">${e.d == null ? '' : sg(e.d, e.m)}</td><td>${pill(OC[e.o])}</td><td data-ko>${one(e)}</td></tr>`).join('')}</tbody></table></div></div>${sw}`;
  },
  model() {
    const e = E[V.model], ref = V.ref && e.p && !e.ps ? E[e.p] : null, l = leads();
    return stage('model' + V.pj + e.id + !!ref + [...V.open], flow(e, ref)) + `<div class="dock"><select class="c" id="mod" aria-label="실험">${opts(e.id)}</select>${l.length < 8 ? `<div class="seg" role="group" aria-label="바꾼 설정">${l.map((k, i) => `<button id="st-${i}" data-st="${i}" aria-pressed="${lead(e) == k}">${k}</button>`).join('')}</div>` : ''}${e.p && !e.ps ? `<button class="btn" id="ref" aria-pressed="${V.ref}">앞 실험 ${e.p} 겹쳐 보기</button>` : ''}${e.L ? '' : '<span class="note">이 실험에는 층 구조가 기록되지 않았습니다</span>'}</div>` + zoom + (ref ? key([[`${e.id} ${name(e)}`, 'a'], [`${ref.id} ${name(ref)}`, 'b'], ['공통', 'trunk']]) : e.ps && e.ps.length < 6 ? key(e.ps.map((p, i) => [`${p} ${name(E[p])}`, HUES[i]])) : '');
  },
  compare() {
    const a = E[V.A], b = E[V.B]; if (a == b) return none('비교할 실험이 아직 하나뿐입니다');
    const r = stat(b, a), v = !r.why && OC[verdict(r, a)];
    return `<div class="cmp"><div class="pick"><label style="--c:var(--a)"><i>A</i><select class="c" id="A">${opts(a.id)}</select></label><button class="ib" id="swap" aria-label="A와 B 바꾸기">${I('swap')}</button><label style="--c:var(--b)"><i>B</i><select class="c" id="B">${opts(b.id)}</select></label></div>
<div class="box">${stage('cmp' + V.pj + a.id + b.id + [...V.open], flow(a, b)) + zoom}</div><div class="res">${vs(a, b, v ? pill([v[0] == '개선' ? 'A 우세' : v[0] == '악화' ? 'B 우세' : v[0], v[1], v[2]]) : `<b>${r.apart || r.m == null ? '직접 비교 불가' : '우연인지 확인 못 함'}</b>`)}${r.why ? `<p class="note">${r.why}.${r.apart ? ' 점수 차이를 모델 차이로 볼 수 없습니다.' : ''}</p>` : charts(a, b)}${cfgTable(a, b)}${a.m != null && b.m != null ? `<div><button class="btn" id="mix">${I('merge')}두 실험 합치기 제안</button></div>` : ''}</div></div>`;
  },
  hypotheses: () => D.H.length ? stage('hyp' + V.pj + V.dt, hypMap()) + zoom + key([['지지', 'ok'], ['반박', 'no'], ['판단 불가, 실험 전', 'un']]) : none('아직 가설이 없습니다', `<p>실험 전에 확인할 생각을 남기면, 결과가 나왔을 때 점수로 판정합니다.</p>${ask('다음 실험으로 확인할 가설을 MLGraph에 남겨 줘', 'c0')}`),
  ontology() {
    const sc = scope();
    return stage('onto' + V.pj + V.onto + V.dt + V.kinds.join(), V.onto == 'net' ? net() : schema()) + `<div class="dock">${seg('onto', [['net', '연결망'], ['schema', '구조']])}${V.onto == 'net' ? `<input class="c" id="nq" type="search" list="nl" placeholder="항목 찾기" aria-label="항목 찾기"><datalist id="nl">${[...sc].map(i => `<option value="${esc(nodeName(N[i]))}">`).join('')}</datalist>` : ''}</div>` + zoom
      + (V.onto == 'net' ? `<div class="leg" role="group" aria-label="보이는 종류">${Object.entries(KN).map(([k, [t, c]]) => `<button data-k="${k}" id="k-${k}" aria-pressed="${V.kinds.includes(k)}" style="--c:var(--${c})"><i></i>${t}<b>${D.N.filter(n => n[1] == k && sc.has(n[0])).length}</b></button>`).join('')}</div>` : '');
  },
  know() {
    if (!know().length && !docs().length) return none('Wiki가 비어 있습니다', `<p>여러 프로젝트에서 함께 쓸 만한 것을 AI가 주제별 문서로 정리합니다. 문장마다 근거 실험이 달립니다.</p>${ask('이 프로젝트에서 배운 것 중 다른 프로젝트에서도 쓸 만한 것을 MLGraph Wiki에 정리해 줘', 'c0')}${E && exps().length ? `<div><button class="btn" id="knew">${I('plus')}근거 추가</button></div>` : ''}`);
    const l = dfind(), un = loose().filter(k => has(k.t, k.b, k.w)), find = `<input class="c" id="kq" type="search" placeholder="Wiki에서 찾기" aria-label="Wiki에서 찾기" value="${esc(V.kq)}">`, add = V.pj ? `<button class="btn" id="knew">${I('plus')}근거 추가</button>` : '', sg = seg('know', [['list', '문서'], ['map', '연결']]);
    if (V.know == 'map' && docs().length) return stage('know' + V.kq, kmap()) + `<div class="dock">${sg}${find}${add}</div>` + zoom + key([['근거가 나온 프로젝트', 'trunk'], ['여기서도 맞음', 'ok'], ['맞지 않음', 'no'], ['판단 불가', 'un'], ['이어진 문서', 'k2']]);
    const d = docs().find(d => d.id == V.wp) || docs()[0];
    return `<div class="wk ${V.pg ? 'on' : ''}"><aside class="wl"><div class="wh"><h2>Wiki</h2>${docs().length ? sg : ''}</div>${find}<ul>${l.map(o => `<li><button data-w="${o.id}" ${o == d ? 'aria-current="true"' : ''}><span data-ko>${o.t}</span></button></li>`).join('') || `<li class="m">${docs().length ? '맞는 문서가 없습니다.' : '아직 문서가 없습니다.'}</li>`}</ul>${un.length ? `<div class="wu"><h3>정리 전 근거</h3><p class="m">다음에 AI가 알맞은 문서에 합칩니다.</p><ul>${un.map(k => `<li><button data-kk="${k.id}"><span data-ko>${k.t}</span></button></li>`).join('')}</ul></div>` : ''}${add}</aside>${d ? article(d) : ''}</div>`;
  },
  next() {
    const fs0 = D.T.filter(x => x.ds == V.dt && !x.ex.length).sort((a, b) => (b.v == 'go') - (a.v == 'go') || (a.v == 'drop') - (b.v == 'drop')), l = todo().sort((a, b) => (b.v == 'go') - (a.v == 'go') || (a.v == 'drop') - (b.v == 'drop') || a.pr - b.pr), go = [...l, ...fs0].filter(p => p.v == 'go').length, b = best()[0] || exps()[0];
    return `<div class="page"><div class="hd"><h2>다음 실험</h2><button class="btn p" id="send" ${go ? '' : 'disabled'}>AI 지시문 ${go ? go + '건' : ''}</button></div>${ways(true)}<div class="nx">${l.map(p => { const fs = (p.ps || p.ev).filter(i => E[i]).slice(0, 4);
      return `<article class="row ${p.v}"><div><h3><button data-p="${p.id}" data-ko>${p.t}</button></h3><span class="m" data-ko>${p.why}</span>${p.dir ? `<span class="by">${p.dir}</span>` : ''}${p.human ? '<span class="m">직접 추가함</span>' : ''}${p.c ? `<p data-ko>“${p.c}”</p>` : ''}</div><div class="fs2">${fs.map(i => E[i]).map(f => `<button class="btn" data-x="${f.id}">${f.id}<span>${name(f)}</span></button>`).join('')}</div>
<div class="acts"><button class="btn" id="g-${p.id}" data-pr="${p.id}" data-v="go" aria-pressed="${p.v == 'go'}">실행</button><button class="btn" id="d-${p.id}" data-pr="${p.id}" data-v="drop" aria-pressed="${p.v == 'drop'}">보류</button></div></article>`;
    }).join('') || (fs0.length ? '' : '<p class="m">남은 제안이 없습니다.</p>')}${fs0.map(x => `<article class="row ${x.v}"><div><h3><button data-open="${x.id}" data-ko>${x.t}</button></h3><span class="m" data-ko>${x.how}</span>${x.c ? `<p data-ko>“${x.c}”</p>` : ''}</div><div class="fs2"><span class="m">실험 전인 피처</span></div>
<div class="acts"><button class="btn" id="g-${x.id}" data-pr="${x.id}" data-v="go" aria-pressed="${x.v == 'go'}">실행</button><button class="btn" id="d-${x.id}" data-pr="${x.id}" data-v="drop" aria-pressed="${x.v == 'drop'}">보류</button></div></article>`).join('')}${b ? `<form id="add" class="add"><input class="c" id="own" maxlength="300" required placeholder="직접 추가" aria-label="직접 추가할 실험"><label><span class="m">근거 실험</span><select class="c" id="ownb">${opts(b.id)}</select></label><button class="btn">추가</button></form>` : ''}</div></div>`;
  },
};
const NI = { data: 'data', know: 'book', summary: 'home', runs: 'tree', model: 'layers', compare: 'swap', hypotheses: 'idea', ontology: 'net', next: 'next' };
const VIEWS = { summary: '요약', data: '데이터', runs: '실험', model: '모델 구조', compare: '비교', hypotheses: '가설', ontology: '온톨로지', next: '다음 실험', know: 'Wiki' };
const vs = (a, b, mid) => `<div class="vs"><div style="--c:var(--a)"><b>${a.id}</b><strong>${a.m == null ? nil(a) : fx(a.m)}</strong></div>${mid}<div style="--c:var(--b)"><b>${b.id}</b><strong>${b.m == null ? nil(b) : fx(b.m)}</strong></div></div>`;
const charts = (a, b, note = '') => `<div><h3>시드별 ${a.met}${note}</h3><div class="strip" data-chart="strip" data-a="${a.id}" data-r="${b.id}"></div></div><div><h3>차이 (A − B)의 95% 구간</h3>${a.mg ? `<span class="m">회색 띠 ±${show(a.mg)}: 의미 없는 차이</span>` : ''}<div class="ci" data-chart="ci" data-a="${a.id}" data-r="${b.id}"></div></div>`;
const cfgTable = (a, b) => { const l = diff(a, b); return `<div><h3>다른 설정</h3>${l.length ? `<table><thead><tr><th></th><th style="color:var(--a)">${a.id}</th><th style="color:var(--b)">${b.id}</th></tr></thead><tbody>${l.map(k => `<tr><td class="m">${k}</td><td><b>${show(a.cfg[k])}</b></td><td><b>${show(b.cfg[k])}</b></td></tr>`).join('')}</tbody></table>` : '<p class="m">설정이 같습니다.</p>'}</div>`; };

/* 차트: 놓인 크기에 맞춰 그린다 */
const CH = {
  stairs(w, h) {
    const st = stairs(), all = st.flatMap(x => [x.r, ...x.rest]), lo = Math.min(...all.map(e => e.m)), hi = Math.max(...all.map(e => e.m)), like = hi, L = 58, slim = w < 600 || L + 134 * st.length > w, T = slim ? 24 : 68, B = 28, n0 = all.length - st.length, min = Math.min(slim ? 30 : 134, (w - L) / st.length), gap = n0 ? (w - L - min * st.length) / n0 : 0;
    $('.steps')?.classList.toggle('on', slim);
    const span = hi - lo || Math.abs(hi) || 1, y = v => hi == lo ? h / 2 : T + (hi - v) / span * (h - T - B - 8), e10 = 10 ** Math.floor(Math.log10(span / 4)), tk = [1, 2, 5, 10].map(x => x * e10).find(x => span / x <= 6), ticks = []; if (hi > lo) for (let i = Math.ceil(lo / tk); i * tk <= hi; i++) ticks.push(i * tk);
    const dp = Math.max(0, -Math.floor(Math.log10(tk)));
    let x = L, d = '', out = '';
    st.forEach((s, i) => {
      const n = s.rest.length, W = n0 ? min + n * gap : (w - L) / st.length, yy = y(s.r.m), c = `var(--${OC[s.v][1]})`, step = (W - 26) / Math.max(n, 1), up = yy > T || slim ? yy : T; d += (i ? 'V' : `M${x} `) + yy + `H${x + W}`;
      out += s.rest.map((e, k) => `<g class="pt" data-x="${e.id}"><rect class="hit" x="${x + 26 + k * step - 1}" y="${T}" width="${Math.max(step, 1)}" height="${h - T - B}"/><circle cx="${x + 26 + (k + .5) * step}" cy="${y(e.m)}" r="4.5" fill="var(--un)" stroke="var(--panel)" stroke-width="1.500"/></g>`).join('')
        + `<g class="pt" data-x="${s.r.id}"><rect class="hit" x="${x}" y="${yy - (slim ? 22 : 62)}" width="${slim ? 26 : min - 6}" height="${slim ? 34 : 74}"/>${slim ? `<text class="t" x="${x + 11}" y="${yy - 13}" text-anchor="middle">${i + 1}</text>` : `<text class="t" x="${x + 4}" y="${up - 47}" style="font-size:14px">${cut(name(s.r), min - 14)}</text><text x="${x + 4}" y="${up - 30}">${fx(s.r.m)}</text><text class="m" x="${x + 4}" y="${up - 14}">${s.d == null ? '출발점' : sg(s.d, like) + ' ' + OC[s.v][0]}</text>`}<circle cx="${x + 11}" cy="${yy}" r="7" fill="${c}" stroke="var(--panel)" stroke-width="2"/></g>`
        + (slim ? '' : `<text class="m" x="${x + 4}" y="${h - 6}">${s.r.id}</text>`) + (i ? `<path d="M${x} ${T}V${h - B}" stroke="var(--line)" stroke-dasharray="2 4"/>` : '');
      x += W;
    });
    return ticks.map(v => `<path d="M${L} ${y(v)}H${w}" stroke="var(--line)"/><text class="m" x="${L - 8}" y="${y(v) + 4}" text-anchor="end">${v.toFixed(dp)}</text>`).join('') + `<path d="${d}" fill="none" stroke="var(--ink)" stroke-width="2.500" stroke-linejoin="round"/>` + out;
  },
  effect(w, h) {
    const l = effects(V.eff), every = effects(true), M = Math.max(...every.flatMap(e => (e.ci || [e.d]).map(Math.abs))) || 1, L = Math.min(190, w * .42), Rr = 70, rh = (h - 22) / l.length, x = v => L + (v / M + 1) / 2 * (w - L - Rr), m = l[0].mg, twin = e => every.filter(q => name(q) == name(e)).length > 1;
    const which = e => { const k = Object.keys(e.cfg).find(k => MODEL.test(k) && !e.ch.some(c => c.k == k)), same = every.filter(q => name(q) == name(e) && k && q.cfg[k] == e.cfg[k]).length; return k && same == 1 ? show(e.cfg[k]) : e.id; };
    return (m ? `<rect x="${x(-m)}" y="0" width="${x(m) - x(-m)}" height="${h - 22}" fill="var(--soft)"/><text class="m" x="${x(0)}" y="${h - 5}" text-anchor="middle">±${show(m)} 안은 의미 없는 차이</text>` : '') + `<path d="M${x(0)} 0V${h - 22}" stroke="var(--un)"/>`
      + l.map((e, i) => { const y = i * rh + rh / 2, c = `var(--${OC[e.o][1]})`, bh = Math.min(13, rh * .56), two = twin(e) ? which(e) : ''; return `<g class="pt" data-x="${e.id}"><rect class="hit" x="0" y="${y - rh / 2}" width="${w}" height="${rh}" opacity=".6"/><text x="0" y="${y + 4.5}">${cut(name(e), two ? L * .55 : L - 12)}${two ? ` <tspan fill="var(--mute)">${cut(two, L * .4)}</tspan>` : ''}</text><rect x="${Math.min(x(0), x(e.d))}" y="${y - bh / 2}" width="${Math.abs(x(e.d) - x(0))}" height="${bh}" fill="${c}" rx="2"/>${e.ci ? `<path d="M${x(e.ci[0])} ${y}H${x(e.ci[1])}" stroke="var(--ink)" stroke-width="1.300" opacity=".65"/>` : ''}<text class="t" x="${w}" y="${y + 4.5}" text-anchor="end" style="fill:${c}">${sg(e.d, e.m)}</text></g>`; }).join('');
  },
  strip(w, h, a, b) {
    const p = stat(b, a).both, v = p.flatMap(x => [x[1], x[2]]), lo = Math.min(...v), hi = Math.max(...v), x = s => 10 + (s - lo) / (hi - lo || 1) * (w - 20), ya = 30, yb = h - 52;
    const dots = (i, y, c) => p.map(s => `<circle cx="${x(s[i])}" cy="${y}" r="5" fill="var(--${c})" opacity=".62"/>`).join('') + `<path d="M${x(mean(p.map(s => s[i])))} ${y - 15}v30" stroke="var(--${c})" stroke-width="4" stroke-linecap="round"/>`;
    return p.map(s => `<path d="M${x(s[1])} ${ya}L${x(s[2])} ${yb}" stroke="var(--un)" opacity=".4"/>`).join('') + dots(1, ya, 'a') + dots(2, yb, 'b')
      + `<text class="m" x="10" y="${h - 6}">${fx(lo, hi)}</text><text class="m" x="${w - 10}" y="${h - 6}" text-anchor="end">${fx(hi)}</text><text class="m" x="${w / 2}" y="${h - 6}" text-anchor="middle">굵은 선은 평균</text>`;
  },
  ci(w, h, a, b) {
    const r = stat(b, a), m = a.mg, M = Math.max(Math.abs(r.lo), Math.abs(r.hi), m * 2) * 1.12 || 1, x = v => w / 2 + v / M * w / 2, c = `var(--${OC[verdict(r, a)][1]})`, q = v => Math.min(Math.max(v, 30), w - 30);
    return `${m ? `<rect x="${x(-m)}" y="6" width="${x(m) - x(-m)}" height="${h - 34}" fill="var(--soft)"/>` : ''}<path d="M${w / 2} 6V${h - 28}" stroke="var(--un)"/><path d="M${x(r.lo)} 42H${x(r.hi)}" stroke="${c}" stroke-width="4" stroke-linecap="round"/><circle cx="${x(r.m)}" cy="42" r="8" fill="${c}"/><text class="t" x="${q(x(r.m))}" y="24" text-anchor="middle">${sg(r.m, a.m)}</text><text class="m" x="${q(x(r.lo))}" y="${h - 8}" text-anchor="middle">${sg(r.lo, a.m)}</text><text class="m" x="${q(x(r.hi))}" y="${h - 8}" text-anchor="middle">${x(r.hi) - x(r.lo) < 70 ? '' : sg(r.hi, a.m)}</text>`;
  },
};
const draw = () => $$('[data-chart]').forEach(el => { const w = el.clientWidth, h = el.clientHeight; if (w > 60 && h > 40) el.innerHTML = `<svg width="${w}" height="${h}" role="img" aria-label="${esc(el.previousElementSibling?.firstChild?.textContent)}">${CH[el.dataset.chart](w, h, E[el.dataset.a], E[el.dataset.r], el)}</svg>`; });

/* 팝업 */
const far = (p, l) => l.map(x => p == V.pj && E[x.id] ? `<button class="btn" data-x="${x.id}">${x.id} ${name(E[x.id])}</button>` : D.projects.some(q => q.id == p) ? `<button class="btn" data-px="${p} ${x.id}">${x.id} ${x.title.split(': ').slice(1).join(': ') || x.title}</button>` : `<span class="m">${x.id} ${x.title}</span>`).join('');
const DLG = {
  x(id) {
    const e = E[id], p = E[e.p], r = p && stat(p, e), g = flow(e, innerWidth < 640 || e.ps ? null : p), l = D.E.filter(x => x.ds == e.ds), i = l.indexOf(e), om = Object.entries(e.om || {});
    const head = `<div><span class="big">${e.m == null ? '' : fx(e.m)}</span><br><span class="m">${e.met}${e.tr == null ? '' : `, 학습 점수 ${fx(e.tr)}`}</span></div>`;
    return [`<button class="ib" data-x="${l[i - 1]?.id || ''}" ${i ? '' : 'disabled'} aria-label="이전 실험">${I('prev')}</button><button class="ib" data-x="${l[i + 1]?.id || ''}" ${i < l.length - 1 ? '' : 'disabled'} aria-label="다음 실험">${I('next')}</button><h2>${e.id} ${name(e)}</h2>${pill(OC[e.o])}`,
    `<div class="db"><div class="l"><div class="fig" style="width:${g.w}px;height:${g.h}px">${g.html}</div></div><div class="d">
${e.o == 'unscored' ? '' : e.m == null ? `<div><h3>오류</h3><pre style="white-space:pre-wrap" data-ko>${e.err}</pre></div>` : e.ps ? `<div><span class="big">${fx(e.m)}</span><table><thead><tr><th>합친 실험</th><th class="r">${e.met}</th><th class="r">합친 뒤 차이</th><th></th></tr></thead><tbody>${e.ps.map(i => { const r = stat(E[i], e); return `<tr data-x="${i}"><td><button><b>${i}</b> ${name(E[i])}</button></td><td class="r">${E[i].m == null ? nil(E[i]) : fx(E[i].m)}</td><td class="r">${r.m == null ? '' : sg(r.m, e.m)}</td><td>${r.why ? '' : pill(OC[verdict(r, e)])}</td></tr>`; }).join('')}</tbody></table></div>` : p && p.m != null ? vs(e, p, r.apart || r.m == null ? '<b>직접 비교 불가</b>' : `<b class="${OC[e.o][1]}" style="font-size:20px">${sg(r.m, e.m)}</b>`) : head}${story(e)}${decided(e)}${r && !r.why ? charts(e, p, e.ps ? `, 가장 좋은 ${jo(p.id, '과', '와')} 비교` : '') : ''}
${om.length ? `<div><h3>다른 지표</h3><dl class="kv">${om.map(([k, v]) => `<dt>${k}</dt><dd>${fx(v)}</dd>`).join('')}</dl></div>` : ''}
<div class="acts2">${p ? `<button class="btn" data-cmp="${e.id},${p.id}">비교 화면</button>` : ''}${usedBy(e.id).map((x, _, l) => `<button class="btn" data-open="${x.id}">${l.length > 1 ? `피처: ${own(x.t)}` : '데이터에서 보기'}</button>`).join('')}<button class="btn" data-go="ontology-${e.id}">온톨로지에서 보기</button><button class="btn" data-kn="${e.id}">Wiki에 저장</button></div>
<details><summary>설정과 코드</summary><dl class="kv">${Object.entries(e.cfg).map(([k, v]) => `<dt>${k}</dt><dd>${show(v)}</dd>`).join('')}${e.code?.script ? `<dt>파일</dt><dd>${e.code.script}</dd>` : ''}${e.code?.commit ? `<dt>커밋</dt><dd>${e.code.commit.slice(0, 10)}${e.code.uncommitted ? ' (커밋 안 된 변경 있음)' : ''}</dd>` : ''}<dt>기록</dt><dd>${e.src == 'reported' ? 'AI가 옮겨 적음' : '학습 코드가 직접 기록'}, ${day(e.at)}</dd></dl></details></div></div>`];
  },
  h(id) {
    const h = H[id], es = inDs(h).length ? inDs(h) : h.e, from = starts(h), st = HS[status(es)], ls = D.L.filter(l => l.h == id), note = ls.filter(l => l.cur && !l.human).at(-1), mine = ls.filter(l => l.human);
    const nextH = [...new Set(D.E.filter(e => e.h && e.h != id && par(e).some(p => es.some(x => x.id == p))).map(e => e.h))], pr = todo().filter(p => p.ev.some(i => es.some(e => e.id == i))).slice(0, 4);
    const n = (cls, c, icon, t, s, attr) => box({ x: 0, y: 0, w: 0, h: 0, c, icon, t, s, attr, cls: cls + ' wrap', flat: !attr }).replace(/left:.*?px;height:0px/, '');
    const ex = e => n('w3', OC[e.o][1], OC[e.o][2], name(e), `${e.id} <em>${e.d == null ? OC[e.o][0] : sg(e.d, e.m)}</em>`, `data-x="${e.id}"`);
    const fan = (n, out) => { n = innerWidth < 640 ? 1 : Math.min(n, 3); const w = n * 188 - 10, X = i => i * 188 + 89; return `<svg class="fan" width="${w}" height="36">${[...Array(n).keys()].map(i => line(out ? down(w / 2, 0, X(i), 36) : down(X(i), 0, w / 2, 36), 'trunk')).join('')}</svg>`; };
    const row = (l, b, last) => `<div class="ch"><div class="lb">${l}</div><div class="bd">${b}</div>${last ? `<div></div>${last}` : ''}</div>`, more = nextH.length + pr.length;
    return [`<h2 data-ko>${h.t}</h2>${pill(st)}`, `<div class="db one">
${from.length ? row('출발점', from.map(p => n('w3', E[p].ps ? 'k2' : OC[E[p].o][1], E[p].ps ? 'merge' : OC[E[p].o][2], name(E[p]), `${p} ${E[p].m == null ? nil(E[p]) : fx(E[p].m)}`, `data-x="${p}"`)).join(''), fan(from.length)) : ''}
${row('가설', n('w1', 'k2', 'idea', own(h.t), h.why && own(h.why)) + `<div class="pre">${h.a.map(a => `<button data-go="ontology-${a}"><span>전제</span><b data-ko style="font-weight:400">${N[a].t}</b></button>`).join('')}</div>`, es.length ? fan(1) : '')}
${es.length ? row('실험', es.map(ex).join(''), fan(1)) + row('판정', n('w1', st[1], st[2], st[0], note ? own(note.t) : ''), more ? fan(more, more < 4) : '') : '<p class="m">아직 확인한 실험이 없습니다.</p>'}
${more ? row('다음', nextH.map(k => n('w3', HS[status(inDs(H[k]))][1], 'idea', own(H[k].t), '이어진 가설', `data-h="${k}"`)).join('') + pr.map(p => n('w3 dash', 'b', 'next', own(p.t), '제안', `data-p="${p.id}"`)).join(''), '') : ''}
${es.length ? `<section><h3>내 의견</h3>${mine.map(l => `<div class="op"><div>${l.stance ? `<b>${l.stance == 'agree' ? '동의' : '동의 안 함'}</b> ` : ''}<span data-ko>${l.t}</span></div><button class="btn" data-del="${l.id}">삭제</button></div>`).join('')}<form id="fo" data-hid="${id}" class="form"><div class="seg fit" role="radiogroup" aria-label="판정에 동의하는지">${[['agree', '동의'], ['disagree', '동의 안 함']].map(([v, t]) => `<label class="ra"><input type="radio" name="st" value="${v}">${t}</label>`).join('')}</div><textarea id="jc" maxlength="2000" aria-label="의견" placeholder="의견. AI가 다음 실험을 고를 때 먼저 봅니다"></textarea><div class="acts2"><button class="btn p">의견 저장</button></div></form></section>` : ''}</div>`, 's'];
  },
  p(id) {
    const p = D.P.find(q => q.id == id);
    return [`<h2 data-ko>${p.t}</h2>`, `<div class="db one">${p.why ? `<dl class="say"><dt>이유</dt><dd data-ko>${idl(p.why)}</dd></dl>` : ''}<div><h3 style="margin-bottom:8px">${p.ps ? '합칠 실험' : '근거 실험'}</h3><div class="acts2">${far(V.pj, (p.ps || p.ev).map(i => ({ id: i, title: '' })))}</div></div><form id="fp" data-pid="${id}" class="form"><textarea id="pc" maxlength="1000" aria-label="조건이나 의견" placeholder="AI에게 전할 조건이나 의견">${p.c}</textarea><div class="acts2"><button class="btn" name="v" value="go" aria-pressed="${p.v == 'go'}">실행</button><button class="btn" name="v" value="drop" aria-pressed="${p.v == 'drop'}">보류</button>${p.v ? '<button class="btn" name="v" value="">고르지 않음</button>' : ''}${p.human ? `<button type="button" class="btn" data-del="${id}">삭제</button>` : ''}</div></form></div>`, 's'];
  },
  k(id) {
    const k = know().find(k => k.id == id), here = k.from == V.pj || k.ck.some(c => c.p == V.pj), on = D.P.some(p => p.t.startsWith(id + ' ') && !p.run.length);
    return [`<h2 data-ko>${k.t}</h2>${pill(KK[k.k])}`, `<div class="db one"><dl class="say"><dt>내용</dt><dd data-ko style="white-space:pre-line">${k.b}</dd><dt>맞는 조건</dt><dd data-ko>${k.w}</dd><dt>나온 곳</dt><dd><b>${pn(k.from)}</b><div class="acts2 ev">${far(k.from, k.ev) || '<span class="m">직접 적음</span>'}</div></dd><dt>쓰인 문서</dt><dd>${using(id).length ? `<div class="acts2" style="margin:0">${using(id).map(d => `<button class="btn" data-w="${d.id}" data-ko>${d.t}</button>`).join('')}</div>` : '<span class="m">아직 없습니다. 다음에 AI가 알맞은 문서에 합칩니다.</span>'}</dd><dt>다른 프로젝트에서 확인</dt><dd>${k.ck.map(c => `<div class="ckd"><b>${pn(c.p)}</b> ${pill(c.ok ? ['맞음', 'ok', 'ck'] : c.ok === null ? ['판단 불가', 'un', 'q'] : ['맞지 않음', 'no', 'x'])}${c.n ? `<br><span class="m" data-ko>${c.n}</span>` : ''}<div class="acts2 ev">${far(c.p, c.ev)}</div></div>`).join('') || '<span class="m">아직 없습니다.</span>'}</dd></dl>
<div class="acts2">${here || !cur() ? `<span class="m">${pn(V.pj)}: ${seenK(k)}</span>` : exps().length ? `<button class="btn p" id="ktry" data-try="${id}" ${on ? 'disabled' : ''}>${on ? '다음 실험에 넣음' : `${pn(V.pj)}에서 확인해 보기`}</button>` : ''}${k.human ? `<button class="btn" data-krm="${id}">삭제</button>` : ''}</div></div>`, 's'];
  },
  kn(id) {
    const e = E[id];
    return ['<h2>Wiki에 근거 추가</h2>', `<form class="db one form" id="fk"><p class="m">근거로 저장됩니다. 문서는 다음에 AI가 고칩니다.</p><label>종류<select class="c" id="k0">${Object.entries(KK).map(([k, [t]]) => `<option value="${k}">${t}</option>`).join('')}</select></label><label>제목<input class="c" id="k1" maxlength="100" required value="${e?.rd?.t || ''}"></label><label>내용<textarea id="k2" maxlength="2000" required>${e?.rd?.b || ''}</textarea></label><label>맞는 조건<input class="c" id="k3" maxlength="300" required placeholder="예: 행이 수백 개인 정형 데이터"></label>${e ? `<div><b>근거 실험</b><div class="acts2 ev"><button type="button" class="btn" data-x="${id}">${id} ${name(e)}</button></div></div>` : ''}<div class="acts2"><button class="btn p">저장</button></div></form>`, 's'];
  },
  r(id) {
    const r = ruling().find(r => r.id == id);
    return [`<h2>${r ? '규칙 고치기' : '규칙 추가'}</h2>`, `<form class="db one form" id="fr" data-rid="${id}"><label>규칙<input class="c" id="r1" maxlength="200" required value="${r?.t || ''}" placeholder="예: 비상업용 모델은 쓰지 않는다"></label><label>이유<input class="c" id="r2" maxlength="300" value="${r?.why || ''}" placeholder="없으면 비워 두세요"></label>${r ? `<p class="m">고치거나 내려도 지난 규칙에 남습니다.</p>` : '<p class="m">새 대화를 시작한 AI도 가장 먼저 읽습니다.</p>'}<div class="acts2"><button class="btn p">저장</button>${r ? '<button type="button" class="btn" id="rend">규칙 내리기</button>' : ''}</div></form>`, 's'];
  },
  np: () => ['<h2>새 프로젝트</h2>', `<div class="db one"><p>따로 추가하지 않아도 됩니다. AI 앱에서 폴더를 열고 실험을 기록하면 이 목록에 나타납니다.</p><ol class="how"><li><b>AI 앱에서 프로젝트 폴더를 엽니다</b><span class="m">Claude Desktop의 Code 탭, Claude Code, Codex</span></li><li><b>이렇게 말합니다</b>${cmd('이 프로젝트의 실험을 MLGraph에 기록해 줘', 'c2')}</li><li><b>첫 실험이 기록되면 끝입니다</b><span class="m">폴더 이름이 프로젝트 이름이 됩니다</span></li></ol></div>`, 's'],
  s() {
    const sg = (k, now, o) => `<div class="seg" role="group">${o.map(([v, t]) => `<button id="s-${k}-${v}" data-opt="${k}" data-v="${v}" aria-pressed="${now == v}">${t}</button>`).join('')}</div>`, row = (t, m, c) => `<div class="st"><div><b>${t}</b>${m ? `<span class="m">${m}</span>` : ''}</div>${c}</div>`, on = { ready: ['연결됨', 'ok', 'ck'], broken: ['고장', 'no', 'x'], none: ['연결 안 함', 'un', 'minus'] }, p = cur(), py = raw(D.python), run = c => /\s/.test(py) ? `& "${py}" -m mlgraph ${c}` : `${py} -m mlgraph ${c}`;
    return ['<h2>설정</h2>', `<div class="db one"><section><h3>화면</h3>${row('색', '', sg('tone', U.tone || 'auto', [['light', '화이트'], ['dark', '블랙'], ['auto', '시스템']]))}${row('언어', '이미 기록된 글은 쓴 언어 그대로 보입니다', sg('lang', U.lang, [['ko', '한국어'], ['en', 'English']]))}${row('마우스 휠', '끌면 언제나 이동합니다', sg('wheel', U.wheel, [['zoom', '확대, 축소'], ['pan', '이동']]))}</section>
<section><h3>AI 앱 연결</h3>${D.clients.map(c => row(c.n, c.state == 'broken' ? c.why : c.n == 'Claude Code' ? 'Claude Desktop의 Code 탭도 함께 연결됩니다' : '', pill(on[c.state]))).join('')}${row('AI 모델', '연결한 앱에서 고른 모델을 그대로 씁니다. MLGraph에는 모델 키를 넣지 않습니다', '')}<p class="m" style="margin:10px 0 0">연결은 터미널에서 합니다. 이 화면은 상태만 보여 줍니다.</p><div class="two"><div><b>연결하기</b>${cmd(run('connect'), 'c4')}</div><div><b>확인하기</b>${cmd(run('check'), 'c5')}</div></div></section>
${p ? `<section><h3>Wiki</h3>${row('이 프로젝트에서 Wiki에 쓰기', '끄면 AI가 새 근거나 문서를 저장하지 않습니다. 읽을 수는 있습니다', sg('share', p.share ? 'on' : 'off', [['on', '켬'], ['off', '끔']]))}</section>` : ''}
${D.projects.length ? `<section><h3>프로젝트</h3>${D.projects.map(p => row(p.n, `<span data-ko>${p.path}</span>`, p.id == V.pj ? '<span class="m">보는 중</span>' : `<button class="btn" data-prj="${p.id}">열기</button>`)).join('')}</section>` : ''}</div>`, 's'];
  },
  t: () => ['<h2>AI 지시문</h2><button class="btn p" id="copy">복사</button>', `<div class="db one"><p class="m">고른 제안은 이미 저장되어 AI도 볼 수 있습니다. 바로 시키고 싶을 때 붙여 넣으세요.</p><pre class="t" id="pr" tabindex="0">${esc(brief())}</pre></div>`, 's'],
};
const day = t => new Date(t).toLocaleDateString(U.lang == 'en' ? 'en' : 'ko-KR');
const brief = () => `${tr('MLGraph에 기록된 아래 제안을 실행하고 결과를 기록해 줘.')}\n\n${todo().filter(p => p.v == 'go').map((p, i) => raw([`${i + 1}. ${p.id} ${p.t}`, p.why && `   ${tr('이유')}: ${p.why}`, p.ps && `   ${tr('합칠 실험')}: ${p.ps.join(', ')}`, p.c && `   ${tr('조건')}: ${p.c}`].filter(Boolean).join('\n'))).concat(D.T.filter(x => x.v == 'go' && !x.ex.length).map(x => raw([`- ${x.id} ${x.t}`, `   ${tr('만드는 방법')}: ${x.how}`, x.from.length && `   ${tr('이유가 된 발견')}: ${x.from.join(', ')}`, x.why && `   ${tr('이유')}: ${x.why}`, x.c && `   ${tr('조건')}: ${x.c}`].filter(Boolean).join('\n')))).join('\n')}\n\n${tr('한 번에 설정 하나만 바꾸고, 앞 실험과 같은 시드로 비교해 줘.')}`;
const dlg = $('#dlg'), pop = $('#pop');
function open(k, id) {
  V.dlg = [k, id]; const [h, b, c] = DLG[k](id); pop.hidePopover?.();
  dlg.className = c || ''; dlg.innerHTML = `<div class="dh">${h}<button class="ib" id="cl" aria-label="닫기">${I('close')}</button></div>${b}`;
  dlg.setAttribute('aria-label', tr(dlg.querySelector('h2').textContent)); if (!dlg.open) dlg.showModal(); draw();
}
const shut = () => { document.body.append(bread); dlg.close(); };
dlg.addEventListener('close', () => { V.dlg = null; });
function popup(el, html, dock) {
  const r = el.getBoundingClientRect(); (dlg.open ? dlg : document.body).append(pop); pop.innerHTML = html; if (!pop.matches(':popover-open')) pop.showPopover(); // 창이 떠 있으면 그 안에 있어야 눌린다
  const h = pop.offsetHeight, w = pop.offsetWidth; pop.style.left = Math.max(8, r.right + 12 + w < innerWidth ? r.right + 12 : r.left - w - 12 > 8 ? r.left - w - 12 : Math.min(r.left, innerWidth - w - 8)) + 'px'; pop.style.top = Math.max(8, Math.min(r.top - 8, innerHeight - h - 8)) + 'px';
  if (dock) { pop.style.left = innerWidth - w - 16 + 'px'; pop.style.top = innerWidth < 700 ? innerHeight - h - 16 + 'px' : $('.tools').getBoundingClientRect().bottom + 12 + 'px'; }
}
function blockPop(el) {
  const [id, k] = el.dataset.b.split('|'), x = blocks(E[id], E[E[id].p]).find(z => z.k == k); if (!x) return;
  const up = k.startsWith('L') && [...V.open].filter(o => k.slice(1).startsWith(o + '.')).sort((a, b) => b.length - a.length)[0], inner = x.inner?.length ? outline(x.inner) : [];
  popup(el, `<h3>${x.t}</h3><dl class="kv">${x.kv.filter(([, v]) => v || v === 0).map(([p, v]) => `<dt>${p}</dt><dd>${v}</dd>`).join('')}</dl>${inner.length ? `<h4>${k == 'vote' ? '구조' : '안쪽 층'}</h4><pre>${inner.slice(0, 60).join('\n')}${inner.length > 60 ? `\n… ${inner.length - 60}` : ''}</pre>` : ''}<div class="acts2 ev">${x.deep ? `<button class="btn" data-fold="${x.deep}">안쪽 층 펼치기</button>` : ''}${up ? `<button class="btn" data-fold="${up}">접기</button>` : ''}</div>`);
}
function nodePop(id) {
  const n = N[id], g = {}; D.X.forEach(x => { if (x[0] == id) (g[RN[x[1]][0]] ??= []).push(x[2]); if (x[2] == id) (g[RN[x[1]][1]] ??= []).push(x[0]); });
  const a = { experiment: 'x', hypothesis: 'h' }[n.k] || (n.k == 'proposal' && D.P.some(p => p.id == id) ? 'p' : ''), body = n.k == 'lesson' ? D.L.find(l => l.id == id)?.b : F(id)?.b || T(id)?.how;
  return `<h4 style="margin:0">${D.L.some(l => l.id == id && l.x) ? '결정' : KN[n.k][0]}</h4><h3>${n.k == 'lesson' ? n.t : esc(nodeName(n))}</h3>${body ? `<p data-ko>${body}</p>` : ''}${a || F(id) || T(id) ? `<button class="btn" data-${a || 'open'}="${id}">상세 보기</button>` : ''}${Object.entries(g).map(([r, l]) => `<h4>${r} ${l.length}</h4><div class="rel">${l.map(i => `<button data-n="${i}" style="--c:var(--${KN[N[i].k][1]})"><i></i>${esc(nodeName(N[i]))}</button>`).join('')}</div>`).join('')}`;
}
function pick(id) {
  V.sel = id; V.onto = 'net'; if (view != 'ontology') { view = 'ontology'; history.replaceState(null, '', '#ontology'); } if (dlg.open) shut();
  if (!scope().has(id)) for (const d of D.DS) { V.dt = d.id; if (scope().has(id)) break; }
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
  V.cam[c.k] = { k, x: w * k > W - left - 16 ? left + (small ? 0 : 8) : left + (W - left - 16 - w * k) / 2, y: Math.max(top, top + (H0 - top - bot - h * k) / 2) }; place();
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
  if (view == 'data') for (const q = [k], on = new Set(q); q.length;) { const t = q.pop(); es.filter(e => e.dataset.f == t).forEach(e => { e.classList.add('lit'); seen.add(e.dataset.t); if (!on.has(e.dataset.t)) { on.add(e.dataset.t); q.push(e.dataset.t); } }); } // 데이터에서는 뒤로 이어진 것도 본다
  $$('.world [data-key]').forEach(e => e.classList.toggle('lit', seen.has(e.dataset.key))); };
document.addEventListener('pointerover', ev => { if (ev.pointerType != 'touch' && !ptr.size) trail(ev.target.closest?.('[data-key]')?.dataset.key || view == 'data' && V.dsel || null); });

/* 이동 */
let view = 'summary';
const goto = h => { if (location.hash == '#' + h) route(); else location.hash = h; };
function route() {
  const h = location.hash.slice(1), v = h.split('-')[0], p = h.slice(v.length + 1), was = view; view = VIEWS[v] ? v : 'summary';
  if (dlg.open) shut(); V.sel = V.dsel = null; if (was != view) V.pg = false;
  if (view == 'data' && (F(p) || T(p))) { V.dt = (F(p) || T(p)).ds; V.data = 'list'; return show2(way(p)); }
  if (E[p]) V.dt = E[p].ds; else if (H[p]?.e.length && !inDs(H[p]).length) V.dt = H[p].e[0].ds;
  if (view == 'model' && E[p]) V.model = p;
  if (view == 'ontology' && N[p]) return pick(p);
  render(); if (view == 'know' && know().some(k => k.id == p)) open('k', p); if (view == 'runs' && E[p]) open('x', p); if (view == 'hypotheses' && H[p]) open('h', p);
}
const FREE = { know: 1, hypotheses: 1, data: 1, get next() { return D.T.some(x => !x.ex.length); } }; // 실험이 없어도 볼 것이 있는 화면
function render() {
  document.documentElement.lang = U.lang; if (!D.DS.some(d => d.id == V.dt)) V.dt = D.DS.some(d => d.id == U.dt[V.pj]) ? U.dt[V.pj] : D.E.at(-1)?.ds ?? D.DS[0]?.id ?? null;
  const l = exps(), is = i => E[i]?.ds == V.dt, b = l.length ? best()[0] || l[0] : null;
  if (!is(V.model)) V.model = b?.id; if (!is(V.A)) V.A = b?.id; if (!is(V.B)) V.B = (l.find(e => e.id == b?.p && e.id != V.A) || l.find(e => e.id != V.A) || b)?.id;
  const f = document.activeElement?.id, y = $('#app').scrollTop, same = V.at == view + V.pj + V.dt, wl = $('.wl')?.scrollTop, wa = $('.wa')?.scrollTop, page = V.page; V.at = view + V.pj + V.dt; pop.hidePopover?.();
  const dsel = $('#ds'), dt = $('#dt'); dsel.innerHTML = D.projects.map(p => `<option value="${p.id}">${p.n}</option>`).join('') || '<option>프로젝트 없음</option>'; if (V.pj) dsel.value = V.pj; dsel.disabled = !D.projects.length;
  dt.hidden = D.DS.length < 2; dt.innerHTML = D.DS.map(d => `<option value="${d.id}">${d.n}</option>`).join(''); dt.value = V.dt; document.title = V.pj ? `${raw(cur().n)} - MLGraph` : 'MLGraph';
  $('#set').innerHTML = I('gear') + '<span>설정</span>'; $('nav').innerHTML = Object.entries(VIEWS).map(([k, t]) => `<a href="#${k}" title="${t}" ${k == view ? 'aria-current="page"' : ''}>${I(NI[k])}<span>${t}</span></a>`).join('');
  if (innerWidth < 900) { const a = $('nav [aria-current]'), v = $('nav'); v.scrollLeft = a.offsetLeft - v.clientWidth / 2 + a.offsetWidth / 2; }
  lit = null; $('#app').innerHTML = !D.projects.length && view != 'know' ? none('아직 프로젝트가 없습니다', first()) : !l.length && !FREE[view] ? (view == 'summary' ? `<div class="sum">${ruled()}</div>` : '') + none('아직 실험이 없습니다', first()) : R[view]();
  V.page = V.at + (view == 'data' ? V.dp : V.wp + V.wv); if (same && $('.wl')) { $('.wl').scrollTop = wl || 0; if (page == V.page && $('.wa')) $('.wa').scrollTop = wa || 0; }
  fit(); draw(); if (same) $('#app').scrollTop = y; if (f && f != document.activeElement?.id) document.getElementById(f)?.focus({ preventScroll: true });
}
const root = document.documentElement;
function tone() { U.tone ? root.dataset.tone = U.tone : delete root.dataset.tone; }
/* 차트 위에 올리면 그 실험의 결과를 문장으로 */
const tip = $('#tip');
document.addEventListener('pointerover', ev => { const g = ev.pointerType != 'touch' && ev.target.closest?.('.pt'); if (!g) return tip.hidden = true; const e = E[g.dataset.x]; tip.innerHTML = `<b>${e.id} ${name(e)}</b>${one(e) ? `<p data-ko>${one(e)}</p>` : ''}${e.d == null ? '' : `<p>앞 실험 ${e.p}보다 ${sg(e.d, e.m)}, ${OC[e.o][0]}</p>`}`; tip.hidden = false; const r = g.lastElementChild.getBoundingClientRect(), w = tip.offsetWidth, h = tip.offsetHeight; tip.style.left = Math.max(8, Math.min(ev.clientX + 16, innerWidth - w - 8)) + 'px'; tip.style.top = (r.bottom + 12 + h < innerHeight ? r.bottom + 12 : Math.max(8, r.top - h - 12)) + 'px'; });
const bread = $('#toast'); let tt; const toast = (t, ms = 1800) => { bread.textContent = t; (dlg.open ? dlg : document.body).append(bread); bread.classList.add('on'); clearTimeout(tt); tt = setTimeout(() => bread.classList.remove('on'), ms); }; // 창이 떠 있으면 그 안에 있어야 보인다
const again = () => { const d = V.dlg, f = document.activeElement?.id, y = dlg.querySelector('.db')?.scrollTop; document.body.append(bread); keep(); render(); if (d) { if (d[0] == 'x' && !E[d[1]] || d[0] == 'h' && !H[d[1]] || d[0] == 'p' && !D.P.some(p => p.id == d[1]) || d[0] == 'k' && !know().some(k => k.id == d[1]) || d[0] == 'r' && d[1] && !ruling().some(r => r.id == d[1])) return shut(); open(...d); dlg.querySelector('.db').scrollTop = y || 0; if (f) document.getElementById(f)?.focus(); } };

/* 서버 */
async function api(path, body) {
  let r; try { r = await fetch(path, { method: body ? 'POST' : 'GET', headers: { 'X-MLGraph': TOKEN, ...(body ? { 'Content-Type': 'application/json' } : {}) }, body: body && JSON.stringify(body) }); } catch { throw Error('화면 서버가 꺼져 있습니다. 터미널에서 다시 켜 주세요'); }
  const j = await r.json(); if (!r.ok) throw Error(j.error); return j;
}
async function load(pj = V.pj) {
  const d = safe(await api('/api/board' + (pj ? '?project=' + pj : '')));
  if (d.stamp != D.stamp) layouts = {}; D = d; V.pj = d.cur; U.pj = d.cur;
  E = Object.fromEntries(D.E.map(e => [e.id, e])); H = Object.fromEntries(D.H.map(h => [h.id, { ...h, e: D.E.filter(e => e.h == h.id) }])); D.H = Object.values(H); N = Object.fromEntries(D.N.map(([id, k, t]) => [id, { id, k, t }]));
}
async function post(what, d, done) { // 저장하고 다시 읽는다. 됐으면 참
  try { await api('/api/do', { project: V.pj, do: what, ...d }); await load(); } catch (e) { toast(e.message, 5000); return false; }
  if (done) done(); else again(); return true;
}
async function swap(pj, then) { try { await load(pj); } catch (e) { return toast(e.message, 5000); } V.dt = V.wp = V.dp = null; V.tx = {}; V.sel = V.dsel = null; V.cam = {}; if (dlg.open) shut(); keep(); then ? then() : goto('summary'); }
let lost = false;
const typing = () => { const t = document.activeElement; return !!dlg.querySelector('form') && [...dlg.querySelectorAll('textarea,input:not([type=radio])')].some(i => i.value != i.defaultValue) || [...$$('#app textarea')].some(i => i.value != i.defaultValue) || t?.matches?.('input,textarea') && t.value; };
async function watch() { // 다른 곳에서 기록이 늘면 화면도 따라간다. 글을 쓰는 중이면 기다린다
  if (!document.hidden && !typing() && !ptr.size) try { const s = await api('/api/stamp' + (V.pj ? '?project=' + V.pj : '')); lost = false; if (s.stamp != D.stamp && !typing()) { await load(); const p = pop.matches(':popover-open'); if (!p) again(); else render(); } } catch (e) { if (!lost) toast(e.message, 6000); lost = true; }
  setTimeout(watch, 4000);
}
const copy = p => navigator.clipboard.writeText(p.textContent).then(() => toast('복사했습니다'), () => { getSelection().selectAllChildren(p); toast('글을 선택했습니다. Ctrl+C로 복사하세요'); });
const sure = () => confirm(tr('지울까요? 되돌릴 수 없습니다.'));
const CLOSED = '이 프로젝트는 Wiki에 쓰지 않도록 정해져 있습니다';

document.addEventListener('click', ev => {
  const q = s => ev.target.closest(s); let b;
  if (moved > 5 && q('.stage')) { moved = 0; return; }
  if (ev.target == dlg || q('#cl')) return shut();
  if (b = q('[data-z]')) return +b.dataset.z ? zoomBy(+b.dataset.z > 0 ? 1.2 : 1 / 1.2) : fit(true);
  if (b = q('[data-fold]')) { const k = b.dataset.fold; V.open.has(k) ? V.open.delete(k) : V.open.add(k); return again(); }
  if (b = q('[data-b]')) return blockPop(b);
  if (b = q('[data-cmp]')) { [V.A, V.B] = b.dataset.cmp.split(','); return goto('compare'); }
  if (b = q('[data-go]')) return goto(b.dataset.go);
  if (b = q('[data-open]')) return goto('data-' + b.dataset.open);
  if (b = q('[data-tg]')) { const k = V.dt + b.dataset.tg; V.tx[k] = !V.tx[k]; return render(); }
  if (q('[data-bk]')) { V.pg = false; return render(); }
  if (b = q('[data-big]')) return open('x', b.dataset.big);
  if (view == 'data' && V.data == 'list' && !dlg.open && (b = q('.da [data-x]')) && usedBy(b.dataset.x).length) return show2(way(b.dataset.x));
  if (b = q('[data-d]')) {
    const k = b.dataset.d; if (!b.closest('.stage')) return show2(k.includes('/') || kindOf(k) == 'f' ? k : way(k));
    if (kindOf(k) == 'e') return open('x', k); V.dsel = k; lit = null; trail(k); const c = cam(), v = V.cam[c.k], big = c.s.clientWidth > 900; if (big) { v.x = Math.max(16, Math.min(v.x, c.s.clientWidth - 412 - c.s.dataset.w * v.k)); place(); } popup(b, peek(k), big); return draw();
  }
  if (q('#dno')) { V.dno = !V.dno; V.dsel = null; return render(); }
  if (view == 'data' && q('.stage') && V.dsel) { V.dsel = null; return trail(null); }
  if (b = q('[data-n]')) return pick(b.dataset.n);
  if (b = q('[data-px]')) { const [p, x] = b.dataset.px.split(' '); return swap(p, () => { view = 'runs'; history.pushState(null, '', '#runs'); if (E[x]) V.dt = E[x].ds; render(); E[x] ? open('x', x) : toast('지운 실험입니다'); }); }
  if (b = q('[data-x]')) return b.dataset.x && open('x', b.dataset.x);
  if (b = q('[data-h]:not(.stage)')) return open('h', b.dataset.h);
  if (b = q('[data-p]')) return open('p', b.dataset.p);
  if (b = q('[data-kind]')) { V.kinds = [...new Set([b.dataset.kind, 'experiment', 'hypothesis'])]; V.onto = 'net'; V.sel = null; return render(); }
  if (b = q('[data-set]')) { V[b.dataset.set] = b.dataset.v; return render(); }
  if (b = q('[data-sort]')) { V.sort = b.dataset.sort; return render(); }
  if (b = q('[data-k]')) { const k = b.dataset.k; V.kinds = V.kinds.includes(k) ? V.kinds.filter(x => x != k) : [...V.kinds, k]; if (!V.kinds.length) V.kinds = [k]; V.sel = null; return render(); }
  if (b = q('[data-rule]')) return open('r', b.dataset.rule);
  if (q('#rend')) return post('end_rule', { id: V.dlg[1] }, () => { shut(); render(); toast('규칙을 내렸습니다'); });
  if (q('#allr')) { V.allr = !V.allr; return again(); }
  if (q('#eff')) { V.eff = !V.eff; return again(); }
  if (b = q('[data-pr]')) { const p = D.P.find(p => p.id == b.dataset.pr) || T(b.dataset.pr); return post('choose', { id: p.id, value: p.v == b.dataset.v ? '' : b.dataset.v, note: raw(p.c) }); }
  if (b = q('[data-del]')) return sure() && post('remove', { id: b.dataset.del });
  if (b = q('[data-w]:not(.stage)')) { V.wp = b.dataset.w; V.wv = null; V.know = 'list'; if (dlg.open) shut(); if (view != 'know') { goto('know'); V.pg = true; } else V.pg = true; return render(); }
  if (b = q('[data-ver]')) { V.wv = +b.dataset.ver || null; render(); $('#app').scrollTop = 0; return; }
  if (b = q('[data-back]')) return post('restore', { id: V.wp || docs()[0].id, version: +b.dataset.back }, () => { V.wv = null; render(); $('#app').scrollTop = 0; toast('되돌렸습니다. 이전 판도 남아 있습니다'); });
  if (b = q('[data-kk]')) return open('k', b.dataset.kk);
  if (b = q('[data-kn]')) return cur().share ? open('kn', b.dataset.kn) : toast(CLOSED);
  if (q('#knew')) return cur().share ? open('kn') : toast(CLOSED);
  if (b = q('[data-try]')) { const k = know().find(k => k.id == b.dataset.try); return post('propose', { title: `${k.id} ${raw(k.t)}`, why: `Wiki의 ${k.id} 근거가 이 프로젝트에서도 맞는지 확인`, ev: [(best()[0] || exps().at(-1)).id] }, () => { again(); toast('다음 실험에 넣었습니다'); }); }
  if (b = q('[data-krm]')) return sure() && post('drop_evidence', { id: b.dataset.krm });
  if (b = q('[data-prj]')) return swap(b.dataset.prj);
  if (q('#padd')) return open('np');
  if (q('#set')) return open('s');
  if (b = q('[data-opt]')) { const { opt, v } = b.dataset; if (opt == 'share') return post('share', { on: v == 'on' }); if (opt == 'tone') U.tone = v == 'auto' ? null : v; else U[opt] = v; tone(); trAll(document.body); return again(); }
  if (b = q('[data-copy]')) return copy($('#' + b.dataset.copy));
  if (q('#slim')) { V.slim = !V.slim; document.body.classList.toggle('slim', V.slim); q('#slim').setAttribute('aria-expanded', !V.slim); V.cam = {}; fit(true); draw(); return; }
  if (b = q('[data-st]')) { const k = leads()[b.dataset.st], l = exps().filter(e => lead(e) == k); V.model = (l.find(e => e.m != null) || l[0]).id; return render(); }
  if (q('#mix')) { const ps = [V.A, V.B], go = () => { V.runs = 'graph'; goto('runs'); toast('실험 그래프에 합치기 제안을 넣었습니다'); }; return D.P.some(p => p.ps && !p.run.length && [...p.ps].sort().join() == [...ps].sort().join()) ? go() : post('propose', { title: ps.join(' + ') + ' 합치기', why: '', ev: ps, ps }, go); }
  if (q('#pro')) { V.pro = !V.pro; return render(); }
  if (q('#lns')) { V.ln = !V.ln; return render(); }
  if (q('#ref')) { V.ref = !V.ref; return render(); }
  if (q('#swap')) { [V.A, V.B] = [V.B, V.A]; return render(); }
  if (q('#send')) return open('t');
  if (q('#copy')) return copy($('#pr'));
  if (q('.stage') && V.sel) { V.sel = null; render(); }
});
document.addEventListener('keydown', ev => { if ((ev.key == 'Enter' || ev.key == ' ') && ev.target.matches?.('g[data-n]')) { ev.preventDefault(); pick(ev.target.dataset.n); } });
document.addEventListener('change', ev => {
  const t = ev.target; if (t.id == 'ds') return swap(t.value, () => { if (/-/.test(location.hash)) history.replaceState(null, '', '#' + view); render(); });
  if (t.id == 'dt') { V.dt = U.dt[V.pj] = t.value; V.sel = null; keep(); if (/-/.test(location.hash)) history.replaceState(null, '', '#' + view); render(); }
  if (t.id == 'mod') { V.model = t.value; render(); } if (t.id == 'A' || t.id == 'B') { V[t.id] = t.value; render(); }
  if (t.id == 'nq') { const s = t.value.trim().toLowerCase(), id = s && [...scope()].find(i => nodeName(N[i]).toLowerCase().includes(s)); if (id) pick(id); else if (s) toast('맞는 항목이 없습니다'); }
});
document.addEventListener('input', ev => { const t = ev.target; if (t.id == 'kq') { V.kq = t.value; const p = t.selectionStart; render(); const n = $('#kq'); n.focus(); n.setSelectionRange(p, p); } });
document.addEventListener('submit', ev => {
  ev.preventDefault(); const f = ev.target, g = i => $(i).value.trim();
  if (f.id == 'fk') { const src = V.dlg[1]; post('evidence', { kind: g('#k0'), title: g('#k1'), body: g('#k2'), applies: g('#k3'), ev: src ? [src] : [] }, () => { shut(); V.kq = ''; view == 'know' ? render() : goto('know'); toast('근거로 저장했습니다'); }); }
  if (f.id == 'fo') { const st = f.st.value; if (!st && !g('#jc')) return toast('동의 여부나 의견을 넣어 주세요'); post('opinion', { h: f.dataset.hid, stance: st, text: g('#jc') }, () => { again(); toast('저장했습니다. AI도 볼 수 있습니다'); }); }
  if (f.id == 'fd') post('decide', { x: f.dataset.xid, text: g('#d1'), next: g('#d2') }, () => { again(); toast('저장했습니다. AI도 볼 수 있습니다'); });
  if (f.id == 'fr') post('rule', { id: f.dataset.rid, text: g('#r1'), why: g('#r2') }, () => { shut(); render(); toast('저장했습니다. AI도 볼 수 있습니다'); });
  if (f.id == 'fp') post('choose', { id: f.dataset.pid, value: ev.submitter?.value ?? '', note: g('#pc') }, () => { shut(); render(); toast('저장했습니다. AI도 볼 수 있습니다'); });
  if (f.id == 'add') post('propose', { title: g('#own'), why: '', ev: [g('#ownb')] }, () => { $('#own').value = ''; render(); });
});
addEventListener('hashchange', route);
let rz; addEventListener('resize', () => { clearTimeout(rz); rz = setTimeout(() => { V.cam = {}; fit(true); draw(); }, 120); });
async function start() {
  try { const o = JSON.parse(localStorage.getItem(KEY) || '{}'); for (const k of ['lang', 'wheel', 'tone', 'pj', 'dt']) if (o[k]) U[k] = o[k]; } catch { }
  tone(); try { await load(new URLSearchParams(location.search).get('project')); } catch (e) { $('#app').innerHTML = none(esc(e.message)); trAll(document.body); return; }
  trAll(document.body); route(); document.fonts?.ready.then(draw); setTimeout(watch, 4000);
}
