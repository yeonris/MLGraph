---
title: "잠재 차원을 늘리면 점수가 오른다"
summary: "지지함 2, 판단 불가 4"
sources: ["bc-06", "bc-07", "bc-08", "bc-09", "bc-11", "db-06"]
source_hash: "28c0b9b8feb1"
generator: "rule:v1"
content_hash: "effb729e536e"
---
# 잠재 차원을 늘리면 점수가 오른다

## 교훈

- (규칙 기반 해석) 잠재 차원을 늘리면 점수가 오른다: 일부 조건에서만 확인됐다. bc-06(Breast Cancer, 잠재 차원: 2 → 5) 판단 불가, +0.0217; bc-07(Breast Cancer, 잠재 차원: 5 → 10) 판단 불가, +0.0062; bc-08(Breast Cancer, 잠재 차원: 10 → 20) 판단 불가, +0.0015; bc-09(Breast Cancer, 잠재 차원: 20 → 40) 판단 불가, 점수 없음; bc-11(Breast Cancer, 잠재 차원: 2 → 8) 지지함, +0.0272; db-06(Diabetes, 잠재 차원: 2 → 5) 지지함, +0.1376. [bc-06](../experiments/bc-06.md) [bc-07](../experiments/bc-07.md) [bc-08](../experiments/bc-08.md) [bc-09](../experiments/bc-09.md) [bc-11](../experiments/bc-11.md) [db-06](../experiments/db-06.md)

## 실험별 결과

- Breast Cancer(유방암 분류) · 잠재 차원: 2 → 5: Macro F1 0.9724 ± 0.0163 (20회 반복, 학습 점수 0.9736). bc-05보다 +0.0217 (95% 구간 -0.0020 ~ +0.0454). 차이 불분명. 판정: 판단 불가. [bc-06](../experiments/bc-06.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 5 → 10: Macro F1 0.9787 ± 0.0111 (20회 반복, 학습 점수 0.9862). bc-06보다 +0.0062 (95% 구간 -0.0078 ~ +0.0202). 차이 불분명. 판정: 판단 불가. [bc-07](../experiments/bc-07.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 10 → 20: Macro F1 0.9801 ± 0.0127 (20회 반복, 학습 점수 0.9870). bc-07보다 +0.0015 (95% 구간 -0.0087 ~ +0.0116). 차이 불분명. 판정: 판단 불가. [bc-08](../experiments/bc-08.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 20 → 40: 실행 실패. 점수가 없다. 오류: ValueError: n_components=40 must be between 0 and min(n_samples, n_features)=30 with svd_solver='covariance_eigh' 판정: 판단 불가. [bc-09](../experiments/bc-09.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 2 → 8: Macro F1 0.9686 ± 0.0183 (20회 반복, 학습 점수 0.9758). bc-10보다 +0.0272 (95% 구간 +0.0043 ~ +0.0501). 개선. 판정: 지지함. [bc-11](../experiments/bc-11.md)
- Diabetes(당뇨 진행도 회귀) · 잠재 차원: 2 → 5: R² 0.4579 ± 0.0719 (20회 반복, 학습 점수 0.5058). db-05보다 +0.1376 (95% 구간 +0.0766 ~ +0.1986). 개선. 판정: 지지함. [db-06](../experiments/db-06.md)

## 다음 제안

- (규칙 기반 해석) 잠재 차원 값을 가능한 범위로 고쳐 다시 실행한다. 실행이 멈춘 이유: ValueError: n_components=40 must be between 0 and min(n_samples, n_features)=30 with svd_solver='covariance_eigh' [bc-09](../experiments/bc-09.md)
- (규칙 기반 해석) 잠재 차원 값을 더 바꿔 좋아지는 흐름이 멈추는 지점을 찾는다. 마지막으로 바꾼 값에서도 점수가 올랐고, 그다음 값은 아직 시험하지 않았다. [bc-11](../experiments/bc-11.md) [db-06](../experiments/db-06.md)

## 전제

> 차원을 줄이면서 버린 정보가 예측에 필요하다고 보았다.

> 입력 열끼리 상관이 높아 적은 차원에 정보가 모여 있다


관련: [잠재 차원](../settings/latent_dim.md)
