---
title: "설정: 잠재 차원"
summary: "바꿔 본 실험 8개. 개선 2, 악화 2, 차이 불분명 3, 실행 실패 1"
sources: ["bc-05", "bc-06", "bc-07", "bc-08", "bc-09", "bc-11", "db-05", "db-06"]
source_hash: "9e3572a09ce8"
generator: "rule:v1"
content_hash: "08ff98719c05"
---
# 설정: 잠재 차원

## 바꿔 본 결과

- Breast Cancer(유방암 분류) · 잠재 차원: 압축 없음 → 2: Macro F1 0.9508 ± 0.0235 (20회 반복, 학습 점수 0.9496). bc-02보다 -0.0275 (95% 구간 -0.0536 ~ -0.0014). 악화. 판정: 반박함. [bc-05](../experiments/bc-05.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 2 → 5: Macro F1 0.9724 ± 0.0163 (20회 반복, 학습 점수 0.9736). bc-05보다 +0.0217 (95% 구간 -0.0020 ~ +0.0454). 차이 불분명. 판정: 판단 불가. [bc-06](../experiments/bc-06.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 5 → 10: Macro F1 0.9787 ± 0.0111 (20회 반복, 학습 점수 0.9862). bc-06보다 +0.0062 (95% 구간 -0.0078 ~ +0.0202). 차이 불분명. 판정: 판단 불가. [bc-07](../experiments/bc-07.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 10 → 20: Macro F1 0.9801 ± 0.0127 (20회 반복, 학습 점수 0.9870). bc-07보다 +0.0015 (95% 구간 -0.0087 ~ +0.0116). 차이 불분명. 판정: 판단 불가. [bc-08](../experiments/bc-08.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 20 → 40: 실행 실패. 점수가 없다. 오류: ValueError: n_components=40 must be between 0 and min(n_samples, n_features)=30 with svd_solver='covariance_eigh' 판정: 판단 불가. [bc-09](../experiments/bc-09.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 2 → 8: Macro F1 0.9686 ± 0.0183 (20회 반복, 학습 점수 0.9758). bc-10보다 +0.0272 (95% 구간 +0.0043 ~ +0.0501). 개선. 판정: 지지함. [bc-11](../experiments/bc-11.md)
- Diabetes(당뇨 진행도 회귀) · 잠재 차원: 압축 없음 → 2: R² 0.3203 ± 0.0767 (20회 반복, 학습 점수 0.3491). db-02보다 -0.1454 (95% 구간 -0.2087 ~ -0.0822). 악화. 판정: 반박함. [db-05](../experiments/db-05.md)
- Diabetes(당뇨 진행도 회귀) · 잠재 차원: 2 → 5: R² 0.4579 ± 0.0719 (20회 반복, 학습 점수 0.5058). db-05보다 +0.1376 (95% 구간 +0.0766 ~ +0.1986). 개선. 판정: 지지함. [db-06](../experiments/db-06.md)

관련: [입력을 잠재 차원 2개로 줄여도 점수가 유지된다](../hypotheses/h-latent-small.md), [잠재 차원을 늘리면 점수가 오른다](../hypotheses/h-latent-more.md)
