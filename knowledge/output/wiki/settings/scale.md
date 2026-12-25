---
title: "설정: 표준화"
summary: "바꿔 본 실험 4개. 개선 3, 차이 없음 1"
sources: ["bc-02", "bc-14", "bc-17", "db-02"]
source_hash: "94ac40d1a823"
generator: "rule:v1"
content_hash: "934b52932f06"
---
# 설정: 표준화

## 바꿔 본 결과

- Breast Cancer(유방암 분류) · 표준화: 끔 → 켬: Macro F1 0.9782 ± 0.0127 (20회 반복, 학습 점수 0.9872). bc-01보다 +0.0270 (95% 구간 +0.0092 ~ +0.0448). 개선. 판정: 지지함. [bc-02](../experiments/bc-02.md)
- Breast Cancer(유방암 분류) · 표준화: 켬 → 끔: Macro F1 0.9607 ± 0.0175 (20회 반복, 학습 점수 1.0000). bc-12보다 +0.0005 (95% 구간 -0.0019 ~ +0.0028). 차이 없음. 판정: 지지함. [bc-14](../experiments/bc-14.md)
- Breast Cancer(유방암 분류) · 표준화: 끔 → 켬: Macro F1 0.9704 ± 0.0163 (20회 반복, 학습 점수 0.9743). bc-16보다 +0.0353 (95% 구간 +0.0145 ~ +0.0561). 개선. 판정: 지지함. [bc-17](../experiments/bc-17.md)
- Diabetes(당뇨 진행도 회귀) · 표준화: 끔 → 켬: R² 0.4657 ± 0.0660 (20회 반복, 학습 점수 0.5242). db-01보다 +0.0537 (95% 구간 +0.0078 ~ +0.0996). 개선. 판정: 지지함. [db-02](../experiments/db-02.md)

관련: [표준화하면 선형 모델의 점수가 오른다](../hypotheses/h-scale-linear.md), [표준화해도 랜덤 포레스트의 점수는 그대로다](../hypotheses/h-scale-tree.md), [표준화하면 kNN의 점수가 오른다](../hypotheses/h-scale-knn.md)
