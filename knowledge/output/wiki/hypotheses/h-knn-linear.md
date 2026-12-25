---
title: "표준화하지 않은 상태에서 kNN이 선형 모델보다 낫다"
summary: "반박함 1"
sources: ["bc-16"]
source_hash: "c0cc7574e441"
generator: "rule:v1"
content_hash: "b5011ded8cc6"
---
# 표준화하지 않은 상태에서 kNN이 선형 모델보다 낫다

## 교훈

- (규칙 기반 해석) 표준화하지 않은 상태에서 kNN이 선형 모델보다 낫다: 지금까지의 실험은 이 가설을 반박한다. bc-16(Breast Cancer, 모델 종류: 선형 모델 → kNN) 반박함, -0.0161. [bc-16](../experiments/bc-16.md)

## 실험별 결과

- Breast Cancer(유방암 분류) · 모델 종류: 선형 모델 → kNN: Macro F1 0.9351 ± 0.0190 (20회 반복, 학습 점수 0.9405). bc-01보다 -0.0161 (95% 구간 -0.0364 ~ +0.0042). 차이 불분명. 판정: 반박함. [bc-16](../experiments/bc-16.md)

## 전제

> 가까운 표본끼리 정답이 비슷하다고 보았다.

> 입력과 정답 사이에 선형으로 잡히지 않는 관계가 있다


관련: [모델 종류](../settings/model.md)
