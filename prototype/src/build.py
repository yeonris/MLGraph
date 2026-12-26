from pathlib import Path
import sys
S = Path(__file__).parent
html = f'''<!DOCTYPE html>
<html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MLGraph 실험 판단 시안</title>
<meta name="claude:search" content="머신러닝 실험 기록을 그래프로 보는 화면 시안. 실험이 서로 어떻게 이어졌는지 나무 모양 캔버스로 보고, 실험을 누르면 위에서 아래로 흐르는 모델 구조와 점수가 팝업으로 뜬다. 점수 추이, 두 실험 비교, 가설 지도, 온톨로지 연결망, 다음 실험 고르기가 있다. 분할, 전처리, 피처, 압축, 모델 중 어디를 바꿨는지에 따라 그림이 갈라지고 여러 실험을 합치면 다시 한 노드로 모인다. 왼쪽 메뉴가 있고 노드 편집기나 실험 추적 도구와 비슷하다.">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap">
<style>
{(S/'style.css').read_text(encoding='utf-8')}</style></head><body>
<header><div class="br"><h1>MLGraph</h1><button id="slim" aria-label="메뉴 접기" aria-expanded="true"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5h16v14H4zM9 5v14"/></svg></button></div><div class="pj"><select id="ds" aria-label="프로젝트"></select><button id="padd" title="새 프로젝트" aria-label="새 프로젝트"><svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12h12M12 6v12"/></svg></button></div><nav aria-label="화면"></nav><button id="set" title="설정" aria-label="설정"></button></header>
<main id="app"></main><dialog id="dlg"></dialog><div id="pop" popover></div><div id="tip" hidden></div><div id="toast" role="status"></div>
<script type="application/json" id="rec">{(S/'records.json').read_text(encoding='utf-8')}</script>
<script type="application/json" id="eda">{(S/'eda.json').read_text(encoding='utf-8')}</script>
<script type="application/json" id="wiki">{(S/'wiki.json').read_text(encoding='utf-8').replace('<', chr(92)+'u003c')}</script>
<script>{{
{(S/'app.js').read_text(encoding='utf-8')}{(S/'data.js').read_text(encoding='utf-8')}{(S/'en.js').read_text(encoding='utf-8')}start0();}}</script></body></html>
'''
out = S.parent / 'app.html'
out.write_text(html, encoding='utf-8', newline='\n'); print(len(html))
