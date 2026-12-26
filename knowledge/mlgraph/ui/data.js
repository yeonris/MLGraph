/* 데이터: 데이터에서 알게 된 것(발견), 그것으로 만든 피처, 피처를 넣거나 뺀 실험. 효과는 서버가 실험 결과에서 계산한다 */
const EFF = { helped: ['효과 있음', 'ok', 'up'], hurt: ['악화', 'no', 'down'], mixed: ['조건에 따라 다름', 'un', 'swap'], same: ['차이 없음', 'un', 'eq'], unclear: ['불분명', 'un', 'q'], new: ['확인 전', 'b', 'next'] };
const finds = () => D.F.filter(f => f.ds == V.dt), feats = f => D.T.filter(x => x.ds == V.dt && (!f || x.from.includes(f))), ideas = f => feats(f).filter(x => !x.ex.length), made = f => feats(f).filter(x => x.ex.length);
const F = id => D.F.find(f => f.id == id), T = id => D.T.find(x => x.id == id), usedBy = id => D.T.filter(x => x.ex.some(e => e.id == id)), noted = o => o.src == 'code' ? '<small class="by">분석 코드로 기록</small>' : ai(o);
const kindOf = k => k.startsWith('find-') ? 'f' : k.startsWith('feat-') ? 'x' : 'e';
const seen = f => { // 발견 옆에는 그것으로 만든 피처의 결과를 적는다
  const l = made(f), o = new Set(l.map(x => x.o)); if (!l.length) return ideas(f).length ? EFF.new : ['피처 없음', 'un', 'minus'];
  const e = EFF[o.has('helped') && (o.has('hurt') || o.has('mixed')) || o.has('mixed') ? 'mixed' : o.has('helped') ? 'helped' : o.size == 1 ? l[0].o : o.has('hurt') && o.size == 1 ? 'hurt' : 'unclear']; return [`피처 ${l.length}개, ${e[0]}`, e[1], e[2]];
};
const mark = k => ({ f: () => seen(k), x: () => EFF[T(k).o], e: () => OC[E[k].o] })[kindOf(k)](), label = k => kindOf(k) == 'e' ? `${k} ${name(E[k])}` : own((F(k) || T(k)).t);

/* 발견 → 피처 → 실험. fs와 xs에 있는 것만 그린다 */
function river(fs, xs, z) {
  const W = z ? [300, 230, 230] : [234, 170, 200], G = z ? 110 : 44, gapY = 14, H0 = 62, L = [], B = [], at = {}, xsE = i => xs.filter(x => x.ex.some(e => e.id == i));
  const es = [...new Set(xs.flatMap(x => x.ex.map(e => e.id)))].sort((a, b) => D.E.indexOf(E[a]) - D.E.indexOf(E[b]));
  const all = [fs.map(f => ({ k: f.id, f })), xs.map(x => ({ k: x.id, x, from: x.from.filter(i => fs.some(f => f.id == i)) })), es.map(i => ({ k: i, e: E[i], from: xsE(i).map(x => x.id) }))], X = [6, 6 + W[0] + G, 6 + W[0] + W[1] + G * 2];
  const shift = fs.length ? 0 : X[1] - 6, low = [];
  all.forEach((c, n) => { // 앞 칸의 평균 높이에 가깝게, 겹치지 않게
    c.forEach((o, i) => o.y = o.from?.length ? mean(o.from.map(k => at[k])) : n && c.length ? 1e6 + i : i * (H0 + gapY)); if (n) c.sort((a, b) => a.y - b.y); let last = -1e9; const tied = c.filter(o => o.y < 1e6), want = tied.length ? mean(tied.map(o => o.y)) : 0;
    c.forEach(o => { o.y = last = o.y >= 1e6 ? Math.max(0, last + H0 + gapY) : Math.max(o.y, last + H0 + gapY); }); const off = tied.length ? mean(tied.map(o => o.y)) - want : 0; c.forEach(o => { at[o.k] = o.y -= off; low.push(o.y); });
  });
  const top = 34 - Math.min(0, ...low);
  all.forEach((c, n) => c.forEach(o => {
    const y = o.y + top, s = { x: X[n] - shift, y, w: W[n], h: H0, cls: 'wrap', attr: `data-d="${o.k}" data-key="${o.k}"` };
    if (o.f) B.push(box({ ...s, c: 'k8', icon: 'data', t: own(o.f.t), attr: s.attr + ` title="${o.f.t}"` }));
    if (o.x) { const e = EFF[o.x.o]; B.push(box({ ...s, c: e[1], icon: e[2], t: own(o.x.t), s: e[0], cls: 'wrap' + (o.x.ex.length ? '' : ' dash'), attr: s.attr + ` title="${o.x.t}"` })); }
    if (o.e) { const r = OC[o.e.o], m = usedBy(o.k).flatMap(x => x.ex.filter(e => e.id == o.k)); B.push(box({ ...s, c: r[1], icon: r[2], t: o.k + (o.e.d == null ? '' : ` <em class="${r[1]}">${sg(o.e.d, o.e.m)}</em>`), s: r[0] + (!m[0].alone ? ', 다른 것도 바꿈' : m[0].off ? ', 피처를 뺌' : ''), attr: s.attr + ` title="${o.k} ${name(o.e)}"` })); }
    (o.from || []).forEach(k => L.push(line(side(X[n - 1] + W[n - 1] - shift, at[k] + top + H0 / 2, X[n] - shift, y + H0 / 2), o.x ? 'trunk' : OC[o.e.o][1], o.x && !o.x.ex.length ? 'd' : '', ft(k, o.k))));
  }));
  const head = ['발견', '피처', '실험'].map((t, i) => all[i].length ? `<b class="ct" style="left:${X[i] - shift}px">${t}</b>` : '').join(''), end = es.length ? 2 : xs.length ? 1 : 0;
  return { w: X[end] + W[end] + 6 - shift, h: Math.max(0, ...low) + top + H0 + 6, html: `<svg width="1" height="1">${L.join('')}</svg>${B.join('')}${head}` };
}

/* 왼쪽은 펼치는 목록, 오른쪽은 고른 페이지. 목록의 한 줄은 '발견/피처/실험' 길이고 길의 끝이 페이지다 */
const KD = { f: ['발견', 'data'], x: ['피처', 'plus'], e: ['실험', 'tree'] }, leaf = q => q.split('/').at(-1);
const subs = k => kindOf(k) == 'f' ? [...made(k), ...ideas(k)].map(x => x.id) : kindOf(k) == 'x' ? T(k).ex.map(e => e.id) : [], tops = () => [...finds().map(f => f.id), ...feats().filter(x => !x.from.length).map(x => x.id)];
function way(k) { // 지금 보던 길을 지나갈 수 있으면 그 길로 연다
  const on = (V.dp || '').split('/'), near = l => l.find(i => on.includes(i)) || l[0]; if (kindOf(k) == 'f') return k;
  const x = kindOf(k) == 'x' ? k : near(usedBy(k).map(x => x.id)), f = near(T(x).from); return [f, x, k != x && k].filter(Boolean).join('/');
}
function show2(q) {
  V.dp = q; const l = q.split('/'); l.forEach((_, i) => V.tx[V.dt + l.slice(0, i + 1).join('/')] ??= true); V.pg = true; const t = $('.wl')?.scrollTop, f = document.activeElement?.id; render();
  const at = document.getElementById('t-' + q); if (!at) return; $('.wl').scrollTop = t || 0; at.scrollIntoView({ block: 'nearest' }); if (f?.startsWith('t-')) at.focus({ preventScroll: true });
}
const branch = (k, up = '', d = 0) => { const q = up + k, l = subs(k), o = V.tx[V.dt + q], m = mark(k), [kn, ic] = KD[kindOf(k)], on = V.dp == q; return `<li><div class="tr" style="--d:${d}" ${on ? 'data-on' : ''}>${l.length ? `<button class="tg" id="g-${q}" data-tg="${q}" aria-expanded="${!!o}" aria-label="${o ? '접기' : '펼치기'}">${I('fold')}</button>` : '<span class="tg"></span>'}<button class="tp" id="t-${q}" data-d="${q}" ${on ? 'aria-current="true"' : ''} title="${kn}">${I(ic)}<span>${label(k)}</span></button><span class="tm" style="--c:var(--${m[1]})" title="${m[0]}" role="img" aria-label="${m[0]}">${I(m[2])}</span></div>${o && l.length ? `<ul>${l.map(c => branch(c, q + '/', d + 1)).join('')}</ul>` : ''}</li>`; };
const crumbs = q => { const l = q.split('/'); return `<div class="cr"><button class="btn bk" data-bk>${I('prev')}목록</button><nav class="cn" aria-label="위치">${l.slice(0, -1).map((k, i) => `${i ? '<i>/</i>' : ''}<button data-d="${l.slice(0, i + 1).join('/')}">${label(k)}</button>`).join('')}</nav></div>`; };
const props = l => `<dl class="pp">${l.filter(x => x && x[1]).map(([k, v, mine]) => `<dt>${k}</dt><dd ${mine ? 'data-ko' : ''}>${v}</dd>`).join('')}</dl>`, chips = l => l.map(k => `<button class="cp1" data-d="${k}" style="--c:var(--${mark(k)[1]})">${I(mark(k)[2])}${label(k)}</button>`).join('');
const linked = (fs, xs) => { const g = river(fs, xs), es = [...new Set(xs.flatMap(x => x.ex.map(e => e.id)))]; return `<div class="rv"><div class="fig" style="width:${g.w}px;height:${g.h}px;margin:0">${g.html}</div></div><div class="rl">${props([['발견', chips(fs.map(f => f.id))], ['피처', chips(xs.map(x => x.id))], ['실험', chips(es)]])}</div>`; };
const queue = x => `<button class="btn" id="e-${x.id}" data-pr="${x.id}" data-v="go" aria-pressed="${x.v == 'go'}">${x.v == 'go' ? '다음 실험에 넣음' : '다음 실험에 넣기'}</button>`;
const joint = xs => [...new Set(xs.flatMap(x => x.ex).filter(e => !e.alone).map(e => e.id))].map(i => `<p class="m">${jo(i, '은', '는')} 다른 것도 함께 바꿔, 이 피처의 효과인지 알 수 없습니다.</p>`).join('');
const PAGE = {
  f(k) {
    const f = F(k), xs = made(k), no = ideas(k), fs = D.F.filter(o => o == f || xs.some(x => x.from.includes(o.id)));
    return `${props([['상태', pill(seen(k))], ['본 열', f.cols.length > 12 ? `${f.cols.slice(0, 12).join(', ')} <span class="m">+${f.cols.length - 12}</span>` : f.cols.join(', '), 1], ['본 행', `${f.rows == 'all' ? '시험용까지 모든 행' : '학습용 행만'}${f.n ? ` <span class="m">${num(f.n)}행</span>` : ''}`], ['나온 실험', f.e && `<button class="id" data-x="${f.e}">${f.e}</button>`]])}
<p class="wb"><span data-ko style="white-space:pre-line">${idl(f.b)}</span> ${noted(f)}</p>${f.c ? plot(f) : ''}
<section><h3>만든 피처와 결과</h3>${xs.length ? linked(fs, xs) + joint(xs) : '<p class="m">아직 실험한 피처가 없어 효과를 모릅니다.</p>'}</section>
${no.length ? `<section><h3>아직 실험하지 않은 피처</h3>${no.map(x => `<div class="td"><div><button class="tb" data-d="${k}/${x.id}">${own(x.t)}</button><span class="m" data-ko>${x.how}</span></div>${queue(x)}</div>`).join('')}</section>` : ''}
${f.rows == 'all' ? '<p class="nt">시험용 행까지 보고 알게 된 것입니다. 이것으로 고른 피처의 점수는 실제보다 좋게 나올 수 있습니다.</p>' : ''}`;
  },
  x(k) {
    const x = T(k), fs = D.F.filter(f => x.from.includes(f.id)), one = x.ex.map(e => E[e.id]).filter(e => e.rd).at(-1);
    return `${props([['상태', pill(EFF[x.o])], ['만드는 방법', x.how, 1], ['열', x.cols, 1], ['이유', x.why, 1]])}
${x.ex.length ? `${one ? `<p class="wb"><b>${one.id}</b> <span data-ko>${one.rd.b}</span> ${ai(one.rd)}</p>` : ''}<section><h3>이유와 결과</h3>${linked(fs, [x])}${joint([x])}</section>`
      : `<section>${fs.length ? `<h3>이유가 된 발견</h3><div class="acts2" style="margin:0">${chips(fs.map(f => f.id))}</div>` : ''}<form id="fp" data-pid="${k}" class="form" style="margin-top:20px"><textarea id="pc" maxlength="1000" aria-label="조건이나 의견" placeholder="AI에게 전할 조건이나 의견">${x.c}</textarea><div class="acts2" style="margin:0"><button class="btn" name="v" value="go" aria-pressed="${x.v == 'go'}">다음 실험에 넣기</button><button class="btn" name="v" value="drop" aria-pressed="${x.v == 'drop'}">보류</button>${x.v ? '<button class="btn" name="v" value="">고르지 않음</button>' : ''}</div></form></section>`}`;
  },
  e(k) {
    const e = E[k], p = E[e.p], r = p && stat(p, e), g = flow(e, null);
    return `${props([['결과', pill(OC[e.o])], e.m != null && [e.met, `<b>${fx(e.m)}</b> ${e.d == null ? '' : `<span class="${OC[e.o][1]}">${sg(e.d, e.m)}</span>`}`], p && ['비교한 실험', `${p.id} ${name(p)} ${p.m == null ? '' : fx(p.m)}`]])}
<div class="xp"><div>${story(e)}${r && !r.why ? `<h3>시드별 ${e.met}</h3><div class="strip" data-chart="strip" data-a="${e.id}" data-r="${p.id}"></div><div class="mark"><span><i style="background:var(--a)"></i>${e.id}</span><span><i style="background:var(--b)"></i>${p.id}</span></div>` : ''}<div class="acts2">${p ? `<button class="btn" data-cmp="${e.id},${p.id}">비교 화면</button>` : ''}<button class="btn" data-big="${e.id}">크게 보기</button></div></div><div class="fig" style="width:${g.w}px;height:${g.h}px">${g.html}</div></div>`;
  },
};
R.data = () => {
  const l = tops(), sw = seg('data', [['list', '목록'], ['graph', '그래프']]);
  if (!l.length) return none('아직 데이터에서 알게 된 것이 없습니다', `<p>데이터를 분석해 알게 된 것과, 그것으로 만든 피처가 점수를 올렸는지 한곳에서 봅니다.</p>${ask('이 데이터를 분석해서 알게 된 것과 만들어 볼 피처를 MLGraph에 남겨 줘', 'c0')}`);
  if (V.data == 'graph') { const xs = V.dno ? feats() : made(), fs = finds().filter(f => V.dno || xs.some(x => x.from.includes(f.id))); return stage('data' + V.pj + V.dt + !!V.dno, river(fs.length || xs.length ? fs : finds(), xs, true)) + `<div class="dock">${sw}${ideas().length || finds().some(f => !feats(f.id).length) ? `<button class="btn" id="dno" aria-pressed="${!!V.dno}">실험하지 않은 것도 보기</button>` : ''}</div>` + zoom + key([['발견', 'k8'], ['효과 있음, 개선', 'ok'], ['악화', 'no'], ['불분명, 차이 없음', 'un'], ...(V.dno && ideas().length ? [['확인 전', 'b']] : [])]); }
  const ks = (V.dp || '').split('/'), ok = l.includes(ks[0]) && ks.every((k, i) => !i || subs(ks[i - 1]).includes(k)); if (!ok) { V.dp = l[0]; V.tx[V.dt + l[0]] ??= true; }
  const k = leaf(V.dp), bare1 = feats().filter(x => !x.from.length);
  return `<div class="wk dk ${V.pg ? 'on' : ''}"><aside class="wl"><div class="wh"><h2>데이터</h2>${sw}</div><ul class="tree">${finds().map(f => branch(f.id)).join('')}</ul>${bare1.length ? `<h3>발견 없이 만든 피처</h3><ul class="tree">${bare1.map(x => branch(x.id)).join('')}</ul>` : ''}</aside><article class="wa da">${crumbs(V.dp)}<h2>${label(k)}</h2>${PAGE[kindOf(k)](k)}</article></div>`;
};
const peek = k => { const f = F(k), x = T(k); return `<h4 style="margin:0">${f ? '발견' : '피처'}</h4><h3>${label(k)}</h3>${f ? `${f.c ? `<div class="ec s" data-chart="eda" data-f="${k}" style="height:${Math.min(190, tall(f.c))}px"></div>` : ''}<p data-ko>${f.b}</p>` : `<dl class="kv"><dt>상태</dt><dd>${EFF[x.o][0]}</dd><dt>방법</dt><dd data-ko>${x.how}</dd>${x.cols ? `<dt>열</dt><dd data-ko>${x.cols}</dd>` : ''}</dl>`}<button class="btn" style="margin-top:12px" data-open="${k}">자세히 보기</button>`; };

/* 차트. 저장된 요약 숫자로 그린다. 색은 차례가 정해져 있고 이름표와 함께 쓴다 */
const CC = ['b', 'a', 'k2', 'k4'], nf = v => v == null ? '' : Number.isInteger(v) && Math.abs(v) < 1e6 ? num(v) : Math.abs(v) >= 1e6 || Math.abs(v) < .001 ? v.toExponential(1) : Math.abs(v) >= 1000 ? num(+v.toPrecision(4)) : String(+v.toPrecision(Math.abs(v) >= 100 ? 4 : 3));
const wide = s => [...raw(s)].reduce((w, c) => w + (c.charCodeAt() > 0x2e7f ? 13 : 7.4), 0), tipa = t => `data-tip="${esc(raw(t))}"`, txt = (x, y, t, a = 'start', c = 'm') => `<text class="${c}" x="${x}" y="${y}" text-anchor="${a}">${t}</text>`;
const nice = (lo, hi, n = 5) => { const s = hi - lo || Math.abs(hi) || 1, e = 10 ** Math.floor(Math.log10(s / n)), t = [1, 2, 5, 10].map(x => x * e).find(x => s / x <= n), l = []; for (let i = Math.ceil(lo / t - 1e-9); i * t <= hi + t * 1e-9; i++) l.push(+(i * t).toPrecision(12)); return l; };
const scale = (v, a, b, log, zero) => { // 값의 자리. 막대는 0에서 시작한다
  let lo = Math.min(...v), hi = Math.max(...v); if (zero) { lo = Math.min(0, lo); hi = Math.max(0, hi); }
  if (log) { const l = Math.log10(lo), h = Math.log10(hi), s = h - l || 1, f = x => a + (Math.log10(x) - l + s * .04) / (s * 1.08) * (b - a), e = []; for (let i = Math.floor(l); i <= Math.ceil(h); i++) if (f(10 ** i) >= Math.min(a, b) - 1 && f(10 ** i) <= Math.max(a, b) + 1) e.push(10 ** i); const step = Math.ceil(e.length / 6); f.ticks = e.filter((_, i) => i % step == 0); return f; }
  const p = zero ? 0 : (hi - lo || Math.abs(hi) || 1) * .05; lo -= lo < 0 && zero ? (hi - lo) * .03 : p; hi += p; const f = x => a + (x - lo) / (hi - lo || 1) * (b - a); f.ticks = nice(lo, hi); return f;
};
const legend = (s, w) => { let x = 0, y = 12, out = ''; if (s.length > 1) s.forEach((q, i) => { const l = wide(q.name) + 34; if (x && x + l > w) { x = 0; y += 20; } out += `<circle cx="${x + 6}" cy="${y - 4.5}" r="5.5" fill="var(--${CC[i]})"/><text x="${x + 17}" y="${y}">${q.name}</text>`; x += l; }); return [out, s.length > 1 ? y + 12 : 0]; };
const flat1 = c => c.type == 'bar' && c.series.length == 1 && c.x.length <= 8 && c.series[0].y.every(v => v >= 0) && Math.max(...c.x.map(wide)) < 104; // 이름이 짧으면 세워서 그린다
const tall = c => c.type == 'heatmap' ? Math.min(620, Math.max(150, c.y.length * (c.counts ? 58 : c.y.length > 12 ? 26 : 40) + 50)) : c.type == 'dots' || c.type == 'bar' && !flat1(c) ? Math.max(120, c.x.length * (c.type == 'bar' ? 8 + 15 * c.series.length : 25) + 64) : c.type == 'hist' ? 90 + 110 * c.series.length : 270;
const plot = f => `<p class="cp" data-ko>${f.c.caption}</p><div class="ec" data-chart="eda" data-f="${f.id}" data-ko style="height:${tall(f.c)}px"></div>${sheet(f.c)}`;
function sheet(c) { // 같은 숫자를 표로도 본다
  const rows = c.type == 'heatmap' ? c.y.map((y, i) => [y, ...c.values[i].map(nf)]) : c.type == 'scatter' ? [] : (c.type == 'hist' ? c.x.slice(1).map((b, i) => `${nf(c.x[i])}~${nf(b)}`) : c.x.map(x => typeof x == 'number' ? nf(x) : x)).map((x, i) => [x, ...c.series.map(s => nf(s.y[i]))]);
  const head = c.type == 'heatmap' ? c.x : c.series.map(s => s.name || c.y_label || ''); return rows.length ? `<details><summary>숫자로 보기</summary><div class="wrapx" data-ko><table><thead><tr><th>${c.x_label && c.type != 'heatmap' ? c.x_label : ''}</th>${head.map(h => `<th class="r">${h}</th>`).join('')}</tr></thead><tbody>${rows.map(r => `<tr>${r.map((v, i) => `<td class="${i ? 'r' : ''}">${v}</td>`).join('')}</tr>`).join('')}</tbody></table></div></details>` : '';
}
const CT = {
  bar(w, h, c) {
    if (flat1(c)) { const v = c.series[0].y, B = c.x_label ? 46 : 26, st = w / v.length, bw = Math.min(64, st * .62), y = scale(v, h - B, 24, 0, 1); return `<path d="M0 ${y(0)}H${w}" stroke="var(--edge)"/>` + v.map((a, i) => { const x = i * st + st / 2, r = Math.min(4, y(0) - y(a)); return `<g ${tipa(`${c.x[i]}: ${nf(a)}`)}><rect x="${i * st}" y="0" width="${st}" height="${h}" fill="transparent"/>${a ? `<path d="M${x - bw / 2} ${y(0)}V${y(a) + r}q0 ${-r} ${r} ${-r}h${bw - 2 * r}q${r} 0 ${r} ${r}V${y(0)}z" fill="var(--b)"/>` : ''}${txt(x, y(a) - 7, nf(a), 'middle', 't')}${txt(x, h - B + 18, cut(c.x[i], st - 4), 'middle', '')}</g>`; }).join('') + (c.x_label ? txt(w / 2, h - 6, c.x_label, 'middle') : ''); }
    const [lg, T] = legend(c.series, w), n = c.series.length, all = c.series.flatMap(s => s.y), L = Math.min(w * .36, Math.max(...c.x.map(wide)) + 14), end = Math.max(...all.map(v => wide(nf(v)))) + 10, neg = Math.min(...all) < 0, x = scale(all, L + (neg ? end : 0), w - end, 0, 1), rh = (h - T - 24) / c.x.length, bh = Math.min(16, (rh - 6) / n);
    return lg + `<path d="M${x(0)} ${T}V${h - 24}" stroke="var(--edge)"/>` + c.x.map((t, i) => { const y = T + (i + .5) * rh; return `<g ${tipa(`${t}: ${c.series.map(s => (s.name ? s.name + ' ' : '') + nf(s.y[i])).join(', ')}`)}><rect x="0" y="${y - rh / 2}" width="${w}" height="${rh}" fill="transparent"/>${txt(L - 10, y + 4.5, cut(t, L - 12), 'end', '')}${c.series.map((s, j) => { const v = s.y[i], yy = y + (j - n / 2) * bh; return `<rect x="${Math.min(x(0), x(v))}" y="${yy + 1}" width="${Math.abs(x(v) - x(0))}" height="${Math.max(2, bh - 2)}" rx="2" fill="var(--${CC[j]})"/>${txt(x(v) + (v < 0 ? -6 : 6), yy + bh / 2 + 4.5, nf(v), v < 0 ? 'end' : 'start', 't')}`; }).join('')}</g>`; }).join('') + (c.y_label ? txt(x(0), h - 6, c.y_label, neg ? 'middle' : 'start') : '');
  },
  dots(w, h, c) {
    const [lg, T] = legend(c.series, w), n = c.series.length, L = Math.min(w * .36, Math.max(...c.x.map(wide)) + 14), x = scale(c.series.flatMap(s => s.y), L + 8, w - (n > 1 ? 14 : 58), c.log), B = c.y_label ? 40 : 22, rh = (h - T - B) / c.x.length;
    return lg + x.ticks.map(v => `<path d="M${x(v)} ${T}V${h - B}" stroke="var(--line)"/>${txt(x(v), h - B + 16, nf(v), 'middle')}`).join('') + c.x.map((t, i) => { const y = T + (i + .5) * rh, p = c.series.map(s => x(s.y[i])); return `<g ${tipa(`${t}: ${c.series.map(s => (s.name ? s.name + ' ' : '') + nf(s.y[i])).join(', ')}`)}><rect x="0" y="${y - rh / 2}" width="${w}" height="${rh}" fill="transparent"/>${txt(L - 8, y + 4.5, cut(t, L - 10), 'end', '')}${n > 1 ? `<path d="M${Math.min(...p)} ${y}H${Math.max(...p)}" stroke="var(--edge)" stroke-width="2"/>` : ''}${p.map((q, j) => `<circle cx="${q}" cy="${y}" r="6" fill="var(--${CC[j]})" stroke="var(--bg)" stroke-width="2"/>`).join('')}${n > 1 ? '' : txt(p[0] + 12, y + 4.5, nf(c.series[0].y[i]), 'start', 't')}</g>`; }).join('') + (c.y_label ? txt((L + w) / 2, h - 4, c.y_label, 'middle') : '');
  },
  line(w, h, c) {
    const [lg, T] = legend(c.series, w), number = c.x.every(v => typeof v == 'number'), all = c.series.flatMap(s => s.y).filter(v => v != null), B = c.x_label ? 44 : 24, y = scale(all, h - B, T + 10, c.log), L = Math.max(...y.ticks.map(v => wide(nf(v)))) + 14, n = c.x.length, pad = number ? 0 : Math.max(wide(c.x[0]), wide(c.x.at(-1))) / 2 + 2, x = number ? scale(c.x, L, w - 8) : i => L + pad + i * (w - L - pad * 2) / Math.max(1, n - 1), X = i => x(number ? c.x[i] : i), every = Math.ceil(n / Math.max(2, Math.floor((w - L) / (Math.max(...c.x.map(v => wide(typeof v == 'number' ? nf(v) : v))) + 16))));
    return lg + y.ticks.map(v => `<path d="M${L} ${y(v)}H${w}" stroke="var(--line)"/>${txt(L - 8, y(v) + 4, nf(v), 'end')}`).join('') + (number ? x.ticks.map(v => txt(x(v), h - B + 18, nf(v), 'middle')) : c.x.map((t, i) => i % every ? '' : txt(X(i), h - B + 18, t, 'middle'))).join('')
      + c.series.map((s, j) => { let d = '', up = false; s.y.forEach((v, i) => { if (v == null) { up = false; return; } d += `${up ? 'L' : 'M'}${X(i)} ${y(v)}`; up = true; }); return `<path d="${d}" fill="none" stroke="var(--${CC[j]})" stroke-width="2.200" stroke-linejoin="round"/>` + s.y.map((v, i) => v == null || n > 40 ? '' : `<circle cx="${X(i)}" cy="${y(v)}" r="4.500" fill="var(--${CC[j]})" stroke="var(--bg)" stroke-width="1.500"/>`).join(''); }).join('')
      + c.x.map((t, i) => { const a = i ? (X(i - 1) + X(i)) / 2 : L, b = i < n - 1 ? (X(i) + X(i + 1)) / 2 : w; return `<rect ${tipa(`${typeof t == 'number' ? nf(t) : t}: ${c.series.map(s => (s.name ? s.name + ' ' : '') + (nf(s.y[i]) || '-')).join(', ')}`)} x="${a}" y="${T}" width="${Math.max(1, b - a)}" height="${h - B - T}" fill="transparent"/>`; }).join('') + (c.x_label ? txt((L + w) / 2, h - 4, c.x_label, 'middle') : '');
  },
  hist(w, h, c) { // 여럿이면 같은 가로축으로 위아래에 놓는다
    const n = c.series.length, B = c.x_label ? 42 : 22, lo = c.x[0], hi = c.x.at(-1), x = v => (v - lo) / (hi - lo) * w, H1 = (h - B) / n;
    return c.series.map((s, j) => { const T = j * H1 + (n > 1 ? 24 : 18), y0 = (j + 1) * H1 - 4, M = Math.max(...s.y) || 1; return (n > 1 ? `<circle cx="6" cy="${j * H1 + 9.5}" r="5.5" fill="var(--${CC[j]})"/>${txt(17, j * H1 + 14, s.name, 'start', '')}` : '') + txt(w, j * H1 + 12, `max ${nf(M)}`, 'end') + s.y.map((v, i) => { const a = x(c.x[i]), b = x(c.x[i + 1]), k = v / M * (y0 - T); return `<g ${tipa(`${nf(c.x[i])}~${nf(c.x[i + 1])}: ${s.name ? s.name + ' ' : ''}${nf(v)}`)}><rect x="${a}" y="${T}" width="${b - a}" height="${y0 - T}" fill="transparent"/><rect x="${a + .75}" y="${y0 - k}" width="${Math.max(.8, b - a - 1.5)}" height="${k}" rx="${Math.min(2, (b - a) / 4)}" fill="var(--${CC[j]})"/></g>`; }).join('') + `<path d="M0 ${y0}H${w}" stroke="var(--edge)"/>`; }).join('') + nice(lo, hi, Math.max(3, w / 90)).map(v => txt(Math.min(w - wide(nf(v)) / 2, Math.max(wide(nf(v)) / 2, x(v))), h - B + 14, nf(v), 'middle')).join('') + (c.x_label ? txt(w / 2, h - 4, c.x_label, 'middle') : '');
  },
  heatmap(w, h, c) { // 0을 사이에 두면 두 색, 아니면 한 색. 행이 적은 칸은 흐리게 한다
    const v = c.values.flat().filter(x => x != null), lo = Math.min(...v), hi = Math.max(...v), two = lo < 0 && hi > 0, M = Math.max(-lo, hi), L = Math.min(w * .45, Math.max(...c.y.map(wide)) + 14), B = c.x_label ? 44 : 24, n = c.x.length, cw = Math.min((w - L) / n, 150), ch = (h - B - 2) / c.y.length, room = cw > Math.max(...v.map(a => wide(nf(a)))) + 6 && ch > 17;
    const fill = a => { const p = two ? Math.abs(a) / M : hi == lo ? .5 : (a - lo) / (hi - lo); return `color-mix(in srgb,var(--${two && a < 0 ? 'a' : 'b'}) ${Math.round(5 + p * 45)}%,var(--panel))`; }, every = Math.ceil((Math.max(...c.x.map(wide)) + 6) / cw);
    return c.values.map((r, i) => r.map((a, j) => { if (a == null) return ''; const x = L + j * cw, y = i * ch, k = c.counts?.[i][j], few = k != null && k < 10, both = k != null && ch > 38; return `<g ${tipa(`${c.y[i]}, ${c.x[j]}: ${nf(a)}${k == null ? '' : ` (${num(k)}${U.lang == 'en' ? ' rows' : '행'})`}`)}><rect x="${x + 1}" y="${y + 1}" width="${Math.max(1, cw - 2)}" height="${Math.max(1, ch - 2)}" rx="${Math.min(4, cw / 6)}" style="fill:${few ? 'var(--soft)' : fill(a)}"/>${room ? txt(x + cw / 2, y + ch / 2 + (both ? -1 : 4.5), nf(a), 'middle', few ? 'm' : 't') : ''}${room && both ? txt(x + cw / 2, y + ch / 2 + 16, num(k) + (U.lang == 'en' ? '' : '행'), 'middle') : ''}</g>`; }).join('') + txt(L - 8, (i + .5) * ch + 4.5, cut(c.y[i], L - 10), 'end')).join('') + c.x.map((t, j) => every > 3 && j % every ? '' : txt(every > 3 ? Math.min(w - wide(t) / 2, L + (j + .5) * cw) : L + (j + .5) * cw, h - B + 14, cut(t, cw * every - 2), 'middle')).join('') + (c.x_label ? txt(L + n * cw / 2, h - 4, c.x_label, 'middle') : '');
  },
  scatter(w, h, c) {
    const [lg, T] = legend(c.series, w), B = c.x_label ? 44 : 24, y = scale(c.series.flatMap(s => s.y), h - B, T + 8), L = Math.max(...y.ticks.map(v => wide(nf(v)))) + 14, x = scale(c.series.flatMap(s => s.x), L, w - 8);
    return lg + y.ticks.map(v => `<path d="M${L} ${y(v)}H${w}" stroke="var(--line)"/>${txt(L - 8, y(v) + 4, nf(v), 'end')}`).join('') + x.ticks.map(v => txt(x(v), h - B + 18, nf(v), 'middle')).join('') + c.series.map((s, j) => s.x.map((a, i) => `<circle ${tipa(`${s.name ? s.name + ': ' : ''}${nf(a)}, ${nf(s.y[i])}`)} cx="${x(a)}" cy="${y(s.y[i])}" r="4" fill="var(--${CC[j]})" opacity=".6"/>`).join('')).join('') + (c.x_label ? txt((L + w) / 2, h - 4, c.x_label, 'middle') : '');
  },
};
CH.eda = (w, h, a, b, el) => { const c = F(el.dataset.f).c; return CT[c.type](w, h, c); };
document.addEventListener('pointerover', ev => { const g = ev.pointerType != 'touch' && ev.target.closest?.('[data-tip]'); if (!g) return; (g.closest('#pop') || document.body).append(tip); tip.textContent = g.dataset.tip; tip.hidden = false; const w = tip.offsetWidth, h = tip.offsetHeight; tip.style.left = Math.max(8, Math.min(ev.clientX + 14, innerWidth - w - 8)) + 'px'; tip.style.top = (ev.clientY + 18 + h < innerHeight ? ev.clientY + 18 : ev.clientY - h - 12) + 'px'; });
