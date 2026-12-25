---
title: "규제를 강하게 하면 선형 모델의 점수가 오른다"
summary: "반박함 1, 판단 불가 1"
sources: ["bc-03", "db-03"]
source_hash: "f5dcd12848e4"
generator: "rule:v1"
content_hash: "1844edf420cb"
---
# 규제를 강하게 하면 선형 모델의 점수가 오른다

## 교훈

- (규칙 기반 해석) 규제를 강하게 하면 선형 모델의 점수가 오른다: 지지하는 실험이 없고 일부는 반박한다. bc-03(Breast Cancer, 규제 강도: alpha=1 → alpha=100) 반박함, -0.0336; db-03(Diabetes, 규제 강도: alpha=1 → alpha=100) 판단 불가, +0.0010. [bc-03](../experiments/bc-03.md) [db-03](../experiments/db-03.md)

## 실험별 결과

- Breast Cancer(유방암 분류) · 규제 강도: alpha=1 → alpha=100: Macro F1 0.9446 ± 0.0193 (20회 반복, 학습 점수 0.9489). bc-02보다 -0.0336 (95% 구간 -0.0548 ~ -0.0125). 악화. 판정: 반박함. [bc-03](../experiments/bc-03.md)
- Diabetes(당뇨 진행도 회귀) · 규제 강도: alpha=1 → alpha=100: R² 0.4667 ± 0.0568 (20회 반복, 학습 점수 0.5084). db-02보다 +0.0010 (95% 구간 -0.0217 ~ +0.0236). 차이 불분명. 판정: 판단 불가. [db-03](../experiments/db-03.md)

## 다음 제안

- (규칙 기반 해석) 더 큰 데이터나 따로 떼어 둔 시험 집합으로 다시 확인한다: 규제를 강하게 하면 선형 모델의 점수가 오른다. 같은 데이터를 다시 나누는 횟수만 늘려서는 구간이 일정 폭 아래로 줄지 않는다. [db-03](../experiments/db-03.md)

## 전제

> 행이 적어 과적합이 있다고 보았다.

> 바꾸지 않은 설정은 scikit-learn 기본값으로 두어도 비교가 공정하다


관련: [규제 강도](../settings/regularization.md)
