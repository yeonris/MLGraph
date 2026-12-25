---
title: "설정: 규제 강도"
summary: "바꿔 본 실험 3개. 악화 1, 차이 불분명 2"
sources: ["bc-03", "bc-04", "db-03"]
source_hash: "eb183f64e914"
generator: "rule:v1"
content_hash: "1d180e109a3b"
---
# 설정: 규제 강도

## 바꿔 본 결과

- Breast Cancer(유방암 분류) · 규제 강도: alpha=1 → alpha=100: Macro F1 0.9446 ± 0.0193 (20회 반복, 학습 점수 0.9489). bc-02보다 -0.0336 (95% 구간 -0.0548 ~ -0.0125). 악화. 판정: 반박함. [bc-03](../experiments/bc-03.md)
- Breast Cancer(유방암 분류) · 규제 강도: alpha=1 → alpha=0.01: Macro F1 0.9670 ± 0.0120 (20회 반복, 학습 점수 0.9908). bc-02보다 -0.0113 (95% 구간 -0.0245 ~ +0.0020). 차이 불분명. 판정: 판단 불가. [bc-04](../experiments/bc-04.md)
- Diabetes(당뇨 진행도 회귀) · 규제 강도: alpha=1 → alpha=100: R² 0.4667 ± 0.0568 (20회 반복, 학습 점수 0.5084). db-02보다 +0.0010 (95% 구간 -0.0217 ~ +0.0236). 차이 불분명. 판정: 판단 불가. [db-03](../experiments/db-03.md)

관련: [규제를 강하게 하면 선형 모델의 점수가 오른다](../hypotheses/h-reg-strong.md), [규제를 약하게 하면 선형 모델의 점수가 떨어진다](../hypotheses/h-reg-weak.md)
