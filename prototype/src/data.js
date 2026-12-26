
/* 데이터: EDA에서 알게 된 것(발견), 그것으로 만든 피처, 피처를 쓴 실험. 숫자는 run_eda.py가 계산한다 */
const ED = JSON.parse(document.getElementById('eda').textContent);
const CN = ['반지름', '질감', '둘레', '면적', '매끄러움', '조밀함', '오목함', '오목점', '대칭', '프랙털 차원'], cn = i => [CN[i % 10], ['평균', '편차', '최댓값'][i / 10 | 0]].reverse().join(' ');
const FIND = [
  { id: 'unit', ds: 'bc', t: '열마다 값의 크기가 크게 다름', cap: '값이 퍼진 정도(표준편차), 눈금 한 칸이 100배', say: `가장 넓게 퍼진 최댓값 면적은 가장 좁은 열보다 ${num(ED.unit.ratio)}배 넓습니다. 거리나 규제를 쓰는 모델은 값이 큰 열에 끌려갈 수 있습니다.`, cols: '30열 모두' },
  { id: 'same', ds: 'bc', t: '크기를 재는 열들은 거의 같은 정보임', cap: '크기를 재는 6열의 상관', say: `반지름, 둘레, 면적은 서로 상관이 ${ED.same.m.flat().reduce((a, b) => Math.min(a, b)).toFixed(2)} 이상입니다. 전체로 보면 상관이 0.9를 넘는 열 쌍이 ${ED.same.pairs}개입니다.`, cols: '반지름, 둘레, 면적' },
  { id: 'worst', ds: 'bc', t: '최댓값 열이 평균 열보다 악성을 잘 가려냄', cap: '열 하나로 악성을 가려내는 힘(AUC). 0.5는 못 가려냄, 1은 완벽', say: `10가지 중 ${ED.worst.win}가지에서 최댓값 쪽이 높습니다. 오목함과 조밀함에서는 평균이 조금 더 높습니다.`, cols: '평균 10열, 최댓값 10열' },
  { id: 'sizept', ds: 'bc', t: '크기와 오목점이 함께 크면 거의 다 악성임', cap: '악성 비율. 최댓값 반지름과 최댓값 오목점을 각각 셋으로 나눔', say: `둘 다 큰 ${ED.sizept.n[2][2]}행은 ${(ED.sizept.m[2][2] * 100).toFixed(0)}%가 악성입니다. 둘 다 작은 ${ED.sizept.n[0][0]}행에서는 ${(ED.sizept.m[0][0] * 100).toFixed(0)}%입니다.`, cols: '최댓값 반지름, 최댓값 오목점' },
  { id: 'ratio', ds: 'bc', t: '악성은 가장 큰 세포가 평균보다 훨씬 큼', cap: '최댓값 반지름을 평균 반지름으로 나눈 값의 분포', say: `나눈 값의 중앙값이 악성은 ${ED.ratio.md[0].toFixed(2)}, 양성은 ${ED.ratio.md[1].toFixed(2)}입니다. 이 값 하나로도 AUC가 ${ED.ratio.auc}입니다.`, cols: '평균 반지름, 최댓값 반지름' },
  { id: 'skew', ds: 'bc', t: '편차 열들은 큰 값 쪽으로 길게 치우침', cap: '면적 편차의 분포', say: `치우침이 2를 넘는 열이 ${ED.skew.many}개이고 모두 편차 열입니다. 가장 심한 면적 편차는 로그를 씌우면 ${ED.skew.a.sk}에서 ${ro(ED.skew.b.sk.toFixed(2))} 줄어듭니다.`, cols: '편차 10열' },
  { id: 'zero', ds: 'bc', t: '오목함이 0인 행은 모두 양성임', cap: '악성 비율', say: `평균 오목함이 정확히 0인 행이 ${ED.zero.n[0]}개 있고 악성은 하나도 없습니다. 행이 적어 우연일 수 있습니다.`, cols: '평균 오목함' },
  { id: 'flat', ds: 'db', t: '열 크기가 이미 똑같이 맞춰져 있음', cap: '값이 퍼진 정도(표준편차)', say: '10열의 표준편차가 모두 0.0476입니다. 단위를 맞추는 효과는 기대할 수 없는데도 표준화한 실험의 점수가 올랐습니다. 규제가 약해진 효과인지 확인이 필요합니다.', cols: '10열 모두' },
  { id: 'bmi', ds: 'db', t: 'BMI가 높을수록 진행이 큼', cap: '1년 뒤 진행 정도의 평균. BMI를 다섯 구간으로 나눔', say: `가장 낮은 구간은 평균 ${ED.bmi.v[0].toFixed(0)}, 가장 높은 구간은 ${ED.bmi.v[4].toFixed(0)}입니다. 상관은 ${ro(ED.bmi.r.toFixed(2))}, 10열 중 가장 높습니다.`, cols: 'BMI' },
  { id: 'bmibp', ds: 'db', t: 'BMI와 혈압이 함께 높으면 진행이 더 큼', cap: '1년 뒤 진행 정도의 평균. BMI와 혈압을 각각 셋으로 나눔', say: `혈압이 낮을 때 BMI가 오르면 ${(ED.bmibp.m[2][0] - ED.bmibp.m[0][0]).toFixed(0)} 커지지만, 혈압이 높을 때는 ${(ED.bmibp.m[2][2] - ED.bmibp.m[0][2]).toFixed(0)} 커집니다.`, cols: 'BMI, 혈압' },
  { id: 'agesex', ds: 'db', t: '나이의 영향이 성별에 따라 다름', cap: '1년 뒤 진행 정도의 평균. 나이를 셋으로 나눔', say: `나이와 진행 정도의 상관이 성별 1은 ${ED.agesex.r[0]}, 성별 2는 ${ED.agesex.r[1]}입니다. 데이터 설명에 1과 2가 어느 성별인지는 나와 있지 않습니다.`, cols: '나이, 성별' },
  { id: 's12', ds: 'db', t: 's1과 s2는 거의 함께 움직임', cap: '구간별 행 수. 진할수록 많음', say: `혈액 검사 값인 s1과 s2의 상관이 ${ro(ED.s12.r.toFixed(2))}, 10열 중 가장 높습니다. 하나를 빼도 잃는 정보가 적을 수 있습니다.`, cols: 's1, s2' },
];
const FEAT = [
  { id: 'scale', ds: 'bc', t: '표준화', how: '(값 − 평균) / 표준편차', col: '30열 그대로', from: ['unit'], ex: ['bc-02', 'bc-17', 'bc-22', 'bc-14'], say: '선형 모델과 kNN은 올랐고, 값의 순서만 쓰는 랜덤 포레스트는 그대로였습니다.' },
  { id: 'drop', ds: 'bc', t: '겹치는 열 제거', how: '상관이 0.9를 넘으면 뒤쪽 열을 뺌', col: `30열 → ${E['bc-23'].cols.join('~')}열`, from: ['same'], ex: ['bc-23'] },
  { id: 'pca', ds: 'bc', t: 'PCA 압축', how: '서로 겹치는 열을 적은 수의 새 열로 바꿈', col: '30열 → 2, 5, 10, 20열', from: ['same'], ex: ['bc-05', 'bc-06', 'bc-07', 'bc-08'], say: '2열로 줄이면 떨어졌습니다. 5열부터는 바로 앞 실험과의 차이가 불분명합니다.' },
  { id: 'worst', ds: 'bc', t: '최댓값 열만', how: '평균 10열과 편차 10열을 뺌', col: '30열 → 10열', from: ['worst'], ex: ['bc-26'] },
  { id: 'sizept', ds: 'bc', t: '크기 × 오목점', how: '최댓값 반지름 × 최댓값 오목점 (각각 표준화한 뒤)', col: '30열 → 31열', from: ['worst', 'sizept'], ex: ['bc-27'] },
  { id: 'ratio', ds: 'bc', t: '최댓값 / 평균', how: '열마다 최댓값 ÷ 평균', col: '30열 → 40열', from: ['ratio'], ex: ['bc-28'] },
  { id: 'log', ds: 'bc', t: '로그 변환', how: 'log(1 + 값 / 중앙값)', col: '30열 그대로', from: ['skew'], ex: ['bc-25'] },
  { id: 'scaled', ds: 'db', t: '표준화', how: '(값 − 평균) / 표준편차', col: '10열 그대로', from: ['flat'], ex: ['db-02'] },
  { id: 'square', ds: 'db', t: '제곱한 열', how: '모든 열의 제곱을 더함', col: '10열 → 20열', from: ['bmi'], ex: ['db-07'] },
  { id: 'bmibp', ds: 'db', t: 'BMI × 혈압', how: 'BMI × 혈압 (각각 표준화한 뒤)', col: '10열 → 11열', from: ['bmi', 'bmibp'], ex: ['db-10', 'db-12'] },
  { id: 'agesex', ds: 'db', t: '나이 × 성별', how: '나이 × 성별 (각각 표준화한 뒤)', col: '10열 → 11열', from: ['agesex'], ex: ['db-11', 'db-12'] },
  { id: 'nos1', ds: 'db', t: 's1 제거', how: 's1 열을 뺌', col: '10열 → 9열', from: ['s12'], ex: ['db-13'] },
];
const idea = (id, d, f, t, why, how) => ({ id, f, t, why, how, cost: '20회 실행', ev: [], from: { [d]: d + '-02' }, to: { [d]: [t] } });
PROP.push(idea('i0', 'bc', 'zero', '오목함이 0인지 표시한 열', '0인 행은 모두 양성이었음', '평균 오목함이 0이면 1, 아니면 0인 열을 더해 bc-02와 비교'),
  idea('i1', 'bc', 'same', '크기 열은 반지름만 남기기', '둘레와 면적은 반지름과 거의 같은 정보임', '둘레와 면적 6열을 빼고 bc-02와 비교'),
  idea('i2', 'bc', 'skew', '편차 열에만 로그 변환', '많이 치우친 열은 모두 편차 열임', '편차 10열에만 로그를 씌워 bc-02와 비교'),
  idea('i3', 'db', 'bmi', 'BMI를 다섯 구간으로 나눈 열', '구간이 오를수록 늘어나는 폭이 일정하지 않음', 'BMI를 구간 번호 열로 바꿔 db-02와 비교'),
  idea('i4', 'db', 's12', 's1과 s2를 평균 하나로 합치기', '둘을 따로 둘 이유가 적어 보임', '두 열을 표준화해 평균 낸 열로 바꿔 db-02와 비교'));
const ideas = f => PROP.filter(p => p.f && (f ? p.f == f : p.from[V.ds])), finds = () => FIND.filter(f => f.ds == V.ds), feats = f => FEAT.filter(x => x.ds == V.ds && (!f || x.from.includes(f)));
const joint = i => FEAT.filter(x => x.ex.includes(i)).length > 1; // 피처 여러 개를 함께 넣은 실험
const EFF = { ok: ['효과 있음', 'ok', 'up'], eq: ['차이 없음', 'un', 'eq'], no: ['악화', 'no', 'down'], un: ['불분명', 'un', 'q'], new: ['확인 전', 'b', 'next'] };
const eff = l => { const o = l.flatMap(x => x.ex).filter(i => !joint(i)).map(i => E[i].o); return EFF[!o.length ? 'new' : o.includes('improved') ? 'ok' : o.every(x => x == 'equivalent') ? 'eq' : o.every(x => x == 'worsened') ? 'no' : 'un']; };

const seen = f => { const l = feats(f), e = eff(l); return l.length ? [`피처 ${l.length}개, ${e[0]}`, e[1], e[2]] : e; }; // 발견 옆에는 그것으로 만든 피처의 결과를 적는다

/* 발견 → 피처 → 실험. fs와 xs에 있는 것만 그린다 */
function river(fs, xs, ps, z) {
  const W = z ? [300, 220, 220] : [234, 166, 200], G = z ? 110 : 44, X = [6, 6 + W[0] + G, 6 + W[0] + W[1] + G * 2], gap = 14, H0 = 60, L = [], B = [], at = {};
  const es = [...new Set(xs.flatMap(x => x.ex))], up = { e: i => xs.filter(x => x.ex.includes(i)).map(x => 'x' + x.id) };
  const cols = [fs.map(f => ({ k: 'f' + f.id, f })), [...xs.map(x => ({ k: 'x' + x.id, x, from: x.from.filter(i => fs.some(f => f.id == i)).map(i => 'f' + i) })), ...ps.map(p => ({ k: 'p' + p.id, p, from: ['f' + p.f] }))], es.map(i => ({ k: i, e: E[i], from: up.e(i) }))];
  const low = []; cols.forEach((c, n) => { // 앞 칸의 평균 높이에 가깝게, 겹치지 않게
    c.forEach((o, i) => o.y = o.from?.length ? mean(o.from.map(k => at[k])) : i * (H0 + gap)); if (n) c.sort((a, b) => a.y - b.y);
    const want = mean(c.map(o => o.y)); c.forEach((o, i) => { if (i) o.y = Math.max(o.y, c[i - 1].y + H0 + gap); }); const off = c.length ? mean(c.map(o => o.y)) - want : 0; c.forEach(o => at[o.k] = o.y -= off); low.push(...c.map(o => o.y)); });
  const top = 34 - Math.min(...low);
  cols.forEach((c, n) => c.forEach(o => {
    const y = o.y + top, s = { x: X[n], y, w: W[n], h: H0 };
    if (o.f) { B.push(box({ ...s, c: 'k2', icon: 'data', t: o.f.t, cls: 'wrap', attr: `data-d="${o.k}" data-key="${o.k}"` })); }
    if (o.x) { const e = eff([o.x]); B.push(box({ ...s, c: e[1], icon: e[2], t: o.x.t, s: e[0], cls: 'wrap', attr: `data-d="${o.k}" data-key="${o.k}"` })); }
    if (o.p) B.push(box({ ...s, c: 'b', icon: 'next', t: o.p.t, cls: 'dash wrap', attr: `data-p="${o.p.id}" data-key="${o.k}"` }));
    if (o.e) { const r = OC[o.e.o], t = joint(o.k) ? '함께 넣음' : MN[o.e.cfg.model]; B.push(box({ ...s, c: r[1], icon: r[2], t: `${o.k} <em style="font-style:normal;color:var(--${r[1] == 'un' ? 'mute' : r[1]})">${sg(o.e.d)}</em>`, s: `${r[0]}, ${o.e.cfg.encoder ? name(o.e) : o.e.cfg.test_size ? '60 / 40 분할' : t}`, attr: `data-x="${o.k}" data-key="${o.k}"` })); }
    (o.from || []).forEach(k => L.push(line(side(X[n - 1] + W[n - 1], at[k] + top + H0 / 2, X[n], y + H0 / 2), o.p ? 'b' : o.x ? 'trunk' : OC[o.e.o][1], o.p ? 'd' : '', ft(k, o.k))));
  }));
  const T = ['발견', '피처', '실험'].map((t, i) => cols[i].length ? `<b class="ct" style="left:${X[i]}px">${t}</b>` : '').join('');
  return { w: (cols[2].length ? X[2] + W[2] : X[1] + W[1]) + 6, h: Math.max(...low) + top + H0 + 6, html: `<svg width="1" height="1">${L.join('')}</svg>${B.join('')}${T}` };
}
/* 페이지 목록과 상세. 목록의 한 줄은 'f발견/x피처/e실험' 길이고, 오른쪽에는 길 끝의 페이지가 나온다 */
const KD = { f: ['발견', 'k2', 'data'], x: ['피처', 'b', 'plus'], e: ['실험', 'trunk', 'tree'], p: ['제안', 'b', 'next'] };
const leaf = q => q.split('/').at(-1), doc = k => k[0] == 'f' ? FIND.find(o => o.id == k.slice(1)) : k[0] == 'x' ? FEAT.find(o => o.id == k.slice(1)) : k[0] == 'p' ? PROP.find(o => o.id == k.slice(1)) : E[k.slice(1)];
const label = k => k[0] == 'e' ? `${k.slice(1)} ${name(E[k.slice(1)])}` : doc(k).t, mark = k => k[0] == 'f' ? seen(k.slice(1)) : k[0] == 'x' ? eff([doc(k)]) : k[0] == 'e' ? OC[doc(k).o] : EFF.new;
const subs = k => k[0] == 'f' ? [...feats(k.slice(1)).map(x => 'x' + x.id), ...ideas(k.slice(1)).map(p => 'p' + p.id)] : k[0] == 'x' ? doc(k).ex.map(i => 'e' + i) : [];
const way = k => { // 지금 보던 길을 지나갈 수 있으면 그 길로 연다
  const on = V.dp.split('/'), pre0 = (l, g) => l.find(o => on.includes(g + o.id)) || l[0]; if (k[0] == 'f') return k; if (k[0] == 'p') return `f${doc(k).f}/${k}`;
  const x = k[0] == 'x' ? doc(k) : pre0(FEAT.filter(x => x.ex.includes(k.slice(1))), 'x'), f = pre0(FIND.filter(f => x.from.includes(f.id)), 'f'); return `f${f.id}/x${x.id}${k[0] == 'e' ? '/' + k : ''}`;
};
const show = (q, stay) => { V.dp = q; q.split('/').reduce((a, k) => { V.dt[a] ??= true; return a + '/' + k; }); V.dt[q] ??= true; V.pg = true; const t = $('.wl')?.scrollTop; render(); if ($('.wl')) { $('.wl').scrollTop = t || 0; document.getElementById('t-' + q)?.scrollIntoView({ block: 'nearest' }); if (stay) document.getElementById('t-' + q)?.focus({ preventScroll: true }); } };
const branch = (k, up = '', d = 0) => { const q = up + k, l = subs(k), o = V.dt[q], m = mark(k), [kn, , ic] = KD[k[0]]; return `<li><div class="tr" style="--d:${d}" ${V.dp == q ? 'data-on' : ''}>${l.length ? `<button class="tg" data-tg="${q}" aria-expanded="${!!o}" aria-label="${o ? '접기' : '펼치기'}">${I('fold')}</button>` : '<span class="tg"></span>'}<button class="tp" id="t-${q}" data-d="${q}" ${V.dp == q ? 'aria-current="true"' : ''} title="${kn}">${I(ic)}<span>${label(k)}</span></button><span class="tm" style="--c:var(--${m[1]})" title="${m[0]}" role="img" aria-label="${m[0]}">${I(m[2])}</span></div>${o && l.length ? `<ul>${l.map(c => branch(c, q + '/', d + 1)).join('')}</ul>` : ''}</li>`; };
const crumbs = q => { const l = q.split('/'); return `<div class="cr"><button class="btn bk" data-bk>${I('prev')}목록</button><nav class="cn" aria-label="위치">${l.slice(0, -1).map((k, i) => `${i ? '<i>/</i>' : ''}<button data-d="${l.slice(0, i + 1).join('/')}">${label(k)}</button>`).join('')}</nav></div>`; };
const props = l => `<dl class="pp">${l.filter(Boolean).map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join('')}</dl>`, chips = l => l.map(k => `<button class="cp1" data-d="${way(k)}" style="--c:var(--${mark(k)[1]})">${I(mark(k)[2])}${label(k)}</button>`).join('');
const linked = (fs, xs) => { const g = river(fs, xs, [], false), es = [...new Set(xs.flatMap(x => x.ex))]; return `<div class="rv"><div class="fig" style="width:${g.w}px;height:${g.h}px;margin:0">${g.html}</div></div><div class="rl">${props([['발견', chips(fs.map(f => 'f' + f.id))], ['피처', chips(xs.map(x => 'x' + x.id))], ['실험', chips(es.map(i => 'e' + i))]])}</div>`; };
const nexts = l => l.length ? `<section><h3>아직 안 만든 피처</h3>${l.map(p => `<div class="td"><div><button class="tb" data-d="${way('p' + p.id)}">${p.t}</button><span class="m">${p.why}</span></div>${queue(p)}</div>`).join('')}</section>` : '';
const queue = p => { const on = U.P[p.id]?.v == 'go'; return `<button class="btn" id="e-${p.id}" data-pr="${p.id}" data-v="go" aria-pressed="${on}">${on ? '다음 실험에 넣음' : '다음 실험에 넣기'}</button>`; };
const together = xs => [...new Set(xs.flatMap(x => x.ex).filter(joint))].map(i => `${jo(i, '은', '는')} 피처 ${FEAT.filter(x => x.ex.includes(i)).length}개를 함께 넣어, 어느 쪽의 효과인지 알 수 없습니다.`).join(' ');
const PAGE = {
  f(f) {
    const xs = feats(f.id), fs = FIND.filter(o => o == f || xs.some(x => x.from.includes(o.id)));
    return `${props([['상태', pill(seen(f.id))], ['본 열', f.cols], ['계산한 행', `${num(DS[f.ds].rows)}행 전체`]])}<p class="wb">${f.say} ${ai}</p><p class="cp">${f.cap}</p><div class="ec" data-chart="eda" data-f="${f.id}"></div>
<section><h3>만든 피처와 결과</h3>${xs.length ? linked(fs, xs) + (together(xs) ? `<p class="m">${together(xs)}</p>` : '') : '<p class="m">아직 만든 피처가 없어 효과를 모릅니다.</p>'}</section>${nexts(ideas(f.id))}`;
  },
  x: x => `${props([['상태', pill(eff([x]))], ['만드는 방법', x.how], ['열', x.col]])}<p class="wb">${x.say || READ[x.ex[0]][1]} ${ai}</p><section><h3>이유와 결과</h3>${linked(FIND.filter(f => x.from.includes(f.id)), [x])}${x.ex.some(joint) ? `<p class="m">${together([x])}</p>` : ''}</section>`,
  e(e) {
    const p = E[e.p], g = flow(e, null);
    return `${props([['결과', pill(OC[e.o])], [ds(e).met, `<b>${e.m.toFixed(4)}</b> <span class="${OC[e.o][1]}">${sg(e.d)}</span>`], ['비교한 실험', `${p.id} ${name(p)} ${p.m.toFixed(4)}`]])}
<div class="xp"><div>${story(e)}<h3>시드별 ${ds(e).met}</h3><div class="strip" data-chart="strip" data-a="${e.id}" data-r="${p.id}"></div><div class="mark"><span><i style="background:var(--a)"></i>${e.id}</span><span><i style="background:var(--b)"></i>${p.id}</span></div><div class="acts2"><button class="btn" data-cmp="${e.id},${p.id}">비교 화면</button><button class="btn" data-go="runs">실험 그래프에서 보기</button></div></div><div class="fig" style="width:${g.w}px;height:${g.h}px">${g.html}</div></div>`;
  },
  p: p => `${props([['이유', p.why], ['방법', p.how], ['비용', p.cost]])}<div class="acts2" style="margin-top:22px">${queue(p)}</div><textarea id="pc" data-pc="${p.id}" aria-label="조건이나 의견" placeholder="조건이나 의견" style="margin-top:14px">${esc(U.P[p.id]?.c || '')}</textarea>`,
};
R.data = () => {
  const sg = seg('data', [['list', '목록'], ['graph', '그래프']]), fs = finds(), xs = feats();
  if (V.data == 'graph') return stage('data' + V.ds + !!V.dpro, river(fs, xs, V.dpro ? ideas() : [], true)) + `<div class="dock">${sg}<button class="btn" id="dpro" aria-pressed="${!!V.dpro}">안 만든 피처</button></div>` + zoom + key([['발견', 'k2'], ['효과 있음', 'ok'], ['악화', 'no'], ['불분명, 차이 없음', 'un']]);
  if (!fs.some(f => 'f' + f.id == V.dp.split('/')[0])) { V.dp = 'f' + fs[0].id; V.dt[V.dp] ??= true; }
  const k = leaf(V.dp);
  return `<div class="wk dk ${V.pg ? 'on' : ''}"><aside class="wl"><div class="wh"><h2>데이터</h2>${sg}</div><ul class="tree">${fs.map(f => branch('f' + f.id)).join('')}</ul></aside><article class="wa da">${crumbs(V.dp)}<h2>${label(k)}</h2>${PAGE[k[0]](doc(k))}</article></div>`;
};
const peek = k => { const f = k[0] == 'f' && FIND.find(o => 'f' + o.id == k), x = !f && FEAT.find(o => 'x' + o.id == k); return `<h4 style="margin:0">${f ? '발견' : '피처'}</h4><h3>${(f || x).t}</h3>${f ? `<div class="ec s" data-chart="eda" data-f="${f.id}"></div><p>${f.say}</p>` : `<dl class="kv"><dt>방법</dt><dd>${x.how}</dd><dt>열</dt><dd>${x.col}</dd></dl>`}<button class="btn" style="margin-top:12px" data-open="${k}">자세히 보기</button>`; };

/* EDA 차트. 마우스를 올리면 값이 나온다 */
const mix = p => `color-mix(in srgb,var(--b) ${Math.round(6 + p * 42)}%,var(--panel))`, tipa = t => `data-tip="${esc(t)}"`;
const heat = (w, h, o) => { // 칸에 값을 직접 쓴다. 행이 적은 칸은 흐리게 하고 행 수를 적는다
  const L = o.L, T = o.top ? 22 : 4, B = o.top ? 4 : 42, n = o.m.length, cw = Math.min((w - L) / n, o.max || 150), ch = (h - T - B) / n;
  return o.m.map((r, i) => r.map((v, j) => { if (o.tri && j > i) return ''; const c = o.n?.[i][j], few = c != null && c < 10, x = L + j * cw, y = T + (o.up ? n - 1 - i : i) * ch; return `<g ${tipa(`${o.rows[i]}, ${o.cols[j]}: ${o.f(v)}${c != null ? ` (${c}행)` : ''}`)}><rect x="${x + 1}" y="${y + 1}" width="${cw - 2}" height="${ch - 2}" rx="4" style="fill:${few ? 'var(--soft)' : mix((v - o.lo) / (o.hi - o.lo))}"/><text class="${few ? 'm' : 't'}" x="${x + cw / 2}" y="${y + ch / 2 + (c != null ? -1 : 5)}" text-anchor="middle" ${o.top ? '' : 'style="font-size:15px"'}>${o.f(v)}</text>${c != null ? `<text class="m" x="${x + cw / 2}" y="${y + ch / 2 + 16}" text-anchor="middle">${c}행</text>` : ''}</g>`; }).join('')).join('')
    + o.rows.map((t, i) => `<text class="m" x="${L - 8}" y="${T + ((o.up ? n - 1 - i : i) + .5) * ch + 4}" text-anchor="end">${t}</text>`).join('') + o.cols.map((t, j) => `<text class="m" x="${L + (j + .5) * cw}" y="${o.top ? 14 : h - 24}" text-anchor="middle">${t}</text>`).join('') + (o.xt ? `<text class="t" x="${L + n * cw / 2}" y="${h - 5}" text-anchor="middle">${o.xt}</text>` : '');
};
const cols = (w, h, v, lab, sub, f, max) => { const T = 22, B = 42, st = w / v.length, bw = Math.min(64, st * .62), y = a => T + (1 - a / max) * (h - T - B); return `<path d="M0 ${y(0)}H${w}" stroke="var(--edge)"/>` + v.map((a, i) => { const x = i * st + st / 2; return `<g ${tipa(`${lab[i]}: ${f(a)}, ${sub[i]}`)}><rect x="${i * st}" y="0" width="${st}" height="${h}" fill="transparent"/><path d="M${x - bw / 2} ${y(0)}V${y(a) + Math.min(4, y(0) - y(a))}q0 -4 4 -4h${bw - 8}q4 0 4 4V${y(0)}z" fill="var(--b)" ${a ? '' : 'opacity="0"'}/><text class="t" x="${x}" y="${y(a) - 7}" text-anchor="middle">${f(a)}</text><text x="${x}" y="${h - 24}" text-anchor="middle">${lab[i]}</text><text class="m" x="${x}" y="${h - 7}" text-anchor="middle">${sub[i]}</text></g>`; }).join(''); };
const EC = {
  unit(w, h) { const o = ED.unit, r = o.k.map((k, i) => [cn(k), o.v[i]]).sort((a, b) => b[1] - a[1]), L = 112, x = v => L + (Math.log10(v) + 3) / 6 * (w - L - 56), rh = (h - 26) / r.length; return [-3, -1, 1, 3].map(p => `<path d="M${x(10 ** p)} 0V${h - 24}" stroke="var(--line)"/><text class="m" x="${x(10 ** p)}" y="${h - 6}" text-anchor="middle">${num(10 ** p)}</text>`).join('') + r.map(([t, v], i) => { const y = (i + .5) * rh; return `<g ${tipa(`${t}: ${v.toPrecision(3)}`)}><rect x="0" y="${y - rh / 2}" width="${w}" height="${rh}" fill="transparent"/><text x="${L - 14}" y="${y + 4.5}" text-anchor="end">${t}</text><circle cx="${x(v)}" cy="${y}" r="6" fill="var(--b)"/><text class="t" x="${x(v) + 12}" y="${y + 4.5}">${v >= 100 ? v.toFixed(0) : v.toPrecision(2)}</text></g>`; }).join(''); },
  same: (w, h) => heat(w, h, { m: ED.same.m, rows: ED.same.k.map(cn), cols: ED.same.k.map(k => w < 520 ? CN[k % 10] : cn(k)), L: 96, lo: .9, hi: 1, f: v => v.toFixed(2), tri: 1, top: 1, max: 104 }),
  worst(w, h) { const o = ED.worst, L = 90, T = 26, x = v => L + (v - .4) / .6 * (w - L - 14), r = CN.map((t, i) => [t, o.mean[i], o.worst[i]]).sort((a, b) => b[2] - a[2]), rh = (h - T - 24) / 10; return `<circle cx="${L + 6}" cy="9" r="6" fill="var(--b)"/><text x="${L + 18}" y="14">평균</text><circle cx="${L + 66}" cy="9" r="6" fill="var(--a)"/><text x="${L + 78}" y="14">최댓값</text>` + [.5, .75, 1].map(v => `<path d="M${x(v)} ${T}V${h - 22}" stroke="var(--line)"/><text class="m" x="${x(v)}" y="${h - 5}" text-anchor="middle">${v}</text>`).join('') + r.map(([t, a, b], i) => { const y = T + (i + .5) * rh; return `<g ${tipa(`${t}: 평균 ${a}, 최댓값 ${b}`)}><rect x="0" y="${y - rh / 2}" width="${w}" height="${rh}" fill="transparent"/><text x="${L - 14}" y="${y + 4.5}" text-anchor="end">${t}</text><path d="M${x(a)} ${y}H${x(b)}" stroke="var(--edge)" stroke-width="2"/>${[[a, 'b'], [b, 'a']].map(([v, c]) => `<circle cx="${x(v)}" cy="${y}" r="6" fill="var(--${c})" stroke="var(--bg)" stroke-width="2"/>`).join('')}</g>`; }).join(''); },
  sizept: (w, h) => heat(w, h, { ...ED.sizept, rows: ['반지름 작음', '중간', '큼'], cols: ['작음', '중간', '큼'], xt: '최댓값 오목점', L: 88, lo: 0, hi: 1, up: 1, f: v => (v * 100).toFixed(0) + '%' }),
  bmibp: (w, h) => heat(w, h, { ...ED.bmibp, rows: ['BMI 낮음', '중간', '높음'], cols: ['낮음', '중간', '높음'], xt: '혈압', L: 74, lo: 90, hi: 240, up: 1, f: v => v.toFixed(0) }),
  ratio(w, h) { const o = ED.ratio, n = 24, bw = w / n, mid = (h - 24) / 2, M = Math.max(...o.mal, ...o.ben), s = v => v / M * (mid - 24), md = (v, y, t, c, a) => { const x = (v - o.e[0]) / (o.e[1] - o.e[0]) * w; return `<path d="M${x} ${y}V${mid}" stroke="var(--ink)" stroke-dasharray="3 3"/><text class="t" x="${x + 8}" y="${a}">${t} 중앙값 ${v.toFixed(2)}</text>`; }; return o.mal.map((v, i) => { const l = o.e[0] + i * (o.e[1] - o.e[0]) / n, r = `${l.toFixed(3)}~${i == n - 1 ? '' : (l + (o.e[1] - o.e[0]) / n).toFixed(3)}`; return `<g ${tipa(`${r}: 악성 ${v}행, 양성 ${o.ben[i]}행`)}><rect x="${i * bw}" y="0" width="${bw}" height="${h - 24}" fill="transparent"/><rect x="${i * bw + 1}" y="${mid - s(v)}" width="${bw - 2}" height="${s(v)}" fill="var(--a)"/><rect x="${i * bw + 1}" y="${mid + 1}" width="${bw - 2}" height="${s(o.ben[i])}" fill="var(--b)"/></g>`; }).join('') + `<path d="M0 ${mid}H${w}" stroke="var(--edge)"/>` + md(o.md[0], 4, '악성', 'a', 14) + md(o.md[1], h - 28, '양성', 'b', h - 30) + [1, 1.2, 1.4].map(v => `<text class="m" x="${(v - 1) / .6 * w + (v == 1 ? 0 : 0)}" y="${h - 5}" text-anchor="${v == 1 ? 'start' : 'middle'}">${v == 1 ? '1.0' : v}</text>`).join('') + `<text class="m" x="${w}" y="${h - 5}" text-anchor="end">1.6 이상</text>`; },
  skew(w, h) { const g = 28, W = (w - g) / 2, one = (o, x0, t) => { const n = o.n.length, bw = W / n, M = Math.max(...o.n), T = 26, H1 = h - T - 24, st = (o.hi - o.lo) / n; return `<text class="t" x="${x0}" y="14">${t}</text><text class="m" x="${x0 + W}" y="14" text-anchor="end">치우침 ${o.sk}</text>` + o.n.map((v, i) => `<g ${tipa(`${(o.lo + i * st).toFixed(st > 1 ? 0 : 2)}~${(o.lo + (i + 1) * st).toFixed(st > 1 ? 0 : 2)}: ${v}행`)}><rect x="${x0 + i * bw}" y="${T}" width="${bw}" height="${H1}" fill="transparent"/><rect x="${x0 + i * bw + .75}" y="${T + H1 - v / M * H1}" width="${bw - 1.5}" height="${v / M * H1}" fill="var(--b)"/></g>`).join('') + `<path d="M${x0} ${T + H1}h${W}" stroke="var(--edge)"/><text class="m" x="${x0}" y="${h - 5}">${o.lo}</text><text class="m" x="${x0 + W}" y="${h - 5}" text-anchor="end">${o.hi}</text>`; }; return one(ED.skew.a, 0, '원래 값') + one(ED.skew.b, W + g, '로그를 씌운 값'); },
  zero: (w, h) => cols(Math.min(w, 420), h, ED.zero.v, ['오목함 0', '0보다 큼'], ED.zero.n.map(n => n + '행'), v => (v * 100).toFixed(0) + '%', .5),
  bmi: (w, h) => cols(w, h, ED.bmi.v, [`~${ED.bmi.q[0]}`, ...ED.bmi.q.slice(1).map((q, i) => `${ED.bmi.q[i]}~${q}`), `${ED.bmi.q[3]}~`], ED.bmi.n.map(n => n + '행'), v => v.toFixed(0), 240),
  flat: (w, h) => cols(w, h, ED.flat.v, ['나이', '성별', 'BMI', '혈압', 's1', 's2', 's3', 's4', 's5', 's6'], Array(10).fill(''), v => v.toFixed(w < 520 ? 2 : 4).replace(/^0/, w < 520 ? '' : '0'), .055),
  agesex(w, h) { const o = ED.agesex, L = 44, Rr = 70, T = 14, B = 42, x = i => L + 40 + i * (w - L - Rr - 60) / 2, y = v => T + (180 - v) / 60 * (h - T - B); return [120, 140, 160, 180].map(v => `<path d="M${L} ${y(v)}H${w - Rr}" stroke="var(--line)"/><text class="m" x="${L - 8}" y="${y(v) + 4}" text-anchor="end">${v}</text>`).join('') + o.v.map((l, k) => { const c = `var(--${'ba'[k]})`, up = y(o.v[0][2]) > y(o.v[1][2]) ? [14, -6] : [-6, 14]; return `<path d="M${l.map((v, i) => `${x(i)} ${y(v)}`).join('L')}" fill="none" stroke="${c}" stroke-width="2.5"/>` + l.map((v, i) => `<g ${tipa(`성별 ${k + 1}, 나이 ${['낮음', '중간', '높음'][i]}: ${v}`)}><circle cx="${x(i)}" cy="${y(v)}" r="14" fill="transparent"/><circle cx="${x(i)}" cy="${y(v)}" r="6" fill="${c}" stroke="var(--bg)" stroke-width="2"/></g>`).join('') + `<text class="t" x="${x(2) + 14}" y="${y(l[2]) + up[k]}">성별 ${k + 1}</text>`; }).join('') + [`~${o.q[0]}세`, `${o.q[0]}~${o.q[1]}세`, `${o.q[1]}세~`].map((t, i) => `<text x="${x(i)}" y="${h - 14}" text-anchor="middle">${t}</text>`).join(''); },
  s12(w, h) { const o = ED.s12, n = 14, L = 44, B = 42, s = Math.min((w - L) / n, (h - B - 4) / n * 1.9), sy = (h - B - 4) / n, M = Math.max(...o.n.flat()), st = k => (o[k][1] - o[k][0]) / n; return o.n.map((r, i) => r.map((v, j) => v ? `<rect ${tipa(`s1 ${(o.x[0] + i * st('x')).toFixed(0)}~${(o.x[0] + (i + 1) * st('x')).toFixed(0)}, s2 ${(o.y[0] + j * st('y')).toFixed(0)}~${(o.y[0] + (j + 1) * st('y')).toFixed(0)}: ${v}행`)} x="${L + i * s + 1}" y="${4 + (n - 1 - j) * sy + 1}" width="${s - 2}" height="${sy - 2}" rx="2" style="fill:color-mix(in srgb,var(--b) ${Math.round(16 + v / M * 84)}%,var(--panel))"/>` : '').join('')).join('') + `<path d="M${L} 4V${h - B}H${L + s * n}" fill="none" stroke="var(--edge)"/><text class="m" x="${L - 8}" y="16" text-anchor="end">${o.y[1]}</text><text class="m" x="${L - 8}" y="${h - B}" text-anchor="end">${o.y[0]}</text><text class="t" x="${L - 8}" y="${(h - B) / 2 + 4}" text-anchor="end">s2</text><text class="m" x="${L}" y="${h - 24}">${o.x[0]}</text><text class="m" x="${L + s * n}" y="${h - 24}" text-anchor="end">${o.x[1]}</text><text class="t" x="${L + s * n / 2}" y="${h - 24}" text-anchor="middle">s1</text>`; },
};
CH.eda = (w, h, a, b, el) => EC[el.dataset.f](w, h);
document.addEventListener('pointerover', ev => { const g = ev.pointerType != 'touch' && ev.target.closest?.('[data-tip]'); if (!g) return; tip.textContent = g.dataset.tip; tip.hidden = false; const w = tip.offsetWidth; tip.style.left = Math.max(8, Math.min(ev.clientX + 14, innerWidth - w - 8)) + 'px'; tip.style.top = ev.clientY + 18 + tip.offsetHeight < innerHeight ? ev.clientY + 18 + 'px' : ev.clientY - tip.offsetHeight - 12 + 'px'; });
