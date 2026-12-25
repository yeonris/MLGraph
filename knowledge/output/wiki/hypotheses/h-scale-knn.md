---
title: "표준화하면 kNN의 점수가 오른다"
summary: "지지함 1"
sources: ["bc-17"]
source_hash: "dbd26203bb2f"
generator: "rule:v1"
content_hash: "bdec08dce015"
---
# 표준화하면 kNN의 점수가 오른다

## 교훈

- (규칙 기반 해석) 표준화하면 kNN의 점수가 오른다: 지금까지의 실험은 이 가설을 지지한다. bc-17(Breast Cancer, 표준화: 끔 → 켬) 지지함, +0.0353. [bc-17](../experiments/bc-17.md)

## 실험별 결과

- Breast Cancer(유방암 분류) · 표준화: 끔 → 켬: Macro F1 0.9704 ± 0.0163 (20회 반복, 학습 점수 0.9743). bc-16보다 +0.0353 (95% 구간 +0.0145 ~ +0.0561). 개선. 판정: 지지함. [bc-17](../experiments/bc-17.md)

## 다음 제안

- (규칙 기반 해석) 확인된 설정을 다음 실험의 기준으로 삼는다: 표준화하면 kNN의 점수가 오른다. 시험한 데이터에서 모두 점수가 올랐다. [bc-17](../experiments/bc-17.md)

## 전제

> 거리 계산이 단위가 큰 열에 끌려간다고 보았다.

> 입력 열의 단위가 서로 달라 큰 값이 학습을 좌우한다


관련: [표준화](../settings/scale.md)
