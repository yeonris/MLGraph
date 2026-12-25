---
title: "실패한 시도와 이유"
summary: "실행 실패, 점수가 나빠진 실험, 반박된 가설"
sources: ["bc-03", "bc-05", "bc-09", "bc-10", "bc-12", "bc-13", "bc-15", "bc-16", "bc-18", "bc-19", "db-04", "db-05", "db-08"]
source_hash: "b45e0cf8412a"
generator: "rule:v1"
content_hash: "e1acabcbb96a"
---
# 실패한 시도와 이유

## 실행 실패

- Breast Cancer(유방암 분류) · 잠재 차원: 20 → 40: 실행 실패. 점수가 없다. 오류: ValueError: n_components=40 must be between 0 and min(n_samples, n_features)=30 with svd_solver='covariance_eigh' 판정: 판단 불가. [bc-09](../experiments/bc-09.md)

## 기준보다 나빠진 실험

- Breast Cancer(유방암 분류) · 규제 강도: alpha=1 → alpha=100: Macro F1 0.9446 ± 0.0193 (20회 반복, 학습 점수 0.9489). bc-02보다 -0.0336 (95% 구간 -0.0548 ~ -0.0125). 악화. 판정: 반박함. [bc-03](../experiments/bc-03.md)
- Breast Cancer(유방암 분류) · 잠재 차원: 압축 없음 → 2: Macro F1 0.9508 ± 0.0235 (20회 반복, 학습 점수 0.9496). bc-02보다 -0.0275 (95% 구간 -0.0536 ~ -0.0014). 악화. 판정: 반박함. [bc-05](../experiments/bc-05.md)
- Diabetes(당뇨 진행도 회귀) · 잠재 차원: 압축 없음 → 2: R² 0.3203 ± 0.0767 (20회 반복, 학습 점수 0.3491). db-02보다 -0.1454 (95% 구간 -0.2087 ~ -0.0822). 악화. 판정: 반박함. [db-05](../experiments/db-05.md)
- Diabetes(당뇨 진행도 회귀) · 모델 종류: 선형 모델 → 그래디언트 부스팅: R² 0.3667 ± 0.0937 (20회 반복, 학습 점수 0.8445). db-02보다 -0.0990 (95% 구간 -0.1600 ~ -0.0381). 악화. 판정: 반박함. [db-08](../experiments/db-08.md)

## 가설이 반박된 실험

- Breast Cancer(유방암 분류) · 인코더 종류: PCA → 오토인코더: Macro F1 0.9414 ± 0.0210 (20회 반복, 학습 점수 0.9430). bc-05보다 -0.0093 (95% 구간 -0.0279 ~ +0.0093). 차이 불분명. 판정: 반박함. [bc-10](../experiments/bc-10.md)
- Breast Cancer(유방암 분류) · 모델 종류: 선형 모델 → 랜덤 포레스트: Macro F1 0.9603 ± 0.0176 (20회 반복, 학습 점수 1.0000). bc-02보다 -0.0180 (95% 구간 -0.0437 ~ +0.0077). 차이 불분명. 판정: 반박함. [bc-12](../experiments/bc-12.md)
- Breast Cancer(유방암 분류) · 최대 깊이: 제한 없음 → 3: Macro F1 0.9549 ± 0.0186 (20회 반복, 학습 점수 0.9777). bc-12보다 -0.0054 (95% 구간 -0.0121 ~ +0.0012). 차이 불분명. 판정: 반박함. [bc-13](../experiments/bc-13.md)
- Breast Cancer(유방암 분류) · 모델 종류: 선형 모델 → 그래디언트 부스팅: Macro F1 0.9649 ± 0.0176 (20회 반복, 학습 점수 1.0000). bc-02보다 -0.0134 (95% 구간 -0.0347 ~ +0.0080). 차이 불분명. 판정: 반박함. [bc-15](../experiments/bc-15.md)
- Breast Cancer(유방암 분류) · 모델 종류: 선형 모델 → kNN: Macro F1 0.9351 ± 0.0190 (20회 반복, 학습 점수 0.9405). bc-01보다 -0.0161 (95% 구간 -0.0364 ~ +0.0042). 차이 불분명. 판정: 반박함. [bc-16](../experiments/bc-16.md)
- Breast Cancer(유방암 분류) · 모델 종류: 선형 모델 → RBF SVM: Macro F1 0.9725 ± 0.0137 (20회 반복, 학습 점수 0.9858). bc-02보다 -0.0057 (95% 구간 -0.0208 ~ +0.0094). 차이 불분명. 판정: 반박함. [bc-18](../experiments/bc-18.md)
- Breast Cancer(유방암 분류) · 클래스 가중치: 없음 → 균형: Macro F1 0.9746 ± 0.0126 (20회 반복, 학습 점수 0.9845). bc-02보다 -0.0037 (95% 구간 -0.0144 ~ +0.0070). 차이 불분명. 판정: 반박함. [bc-19](../experiments/bc-19.md)
- Diabetes(당뇨 진행도 회귀) · 모델 종류: 선형 모델 → 랜덤 포레스트: R² 0.4034 ± 0.0849 (20회 반복, 학습 점수 0.9231). db-02보다 -0.0623 (95% 구간 -0.1255 ~ +0.0010). 차이 불분명. 판정: 반박함. [db-04](../experiments/db-04.md)

관련: [잠재 차원을 늘리면 점수가 오른다](../hypotheses/h-latent-more.md), [규제를 강하게 하면 선형 모델의 점수가 오른다](../hypotheses/h-reg-strong.md), [입력을 잠재 차원 2개로 줄여도 점수가 유지된다](../hypotheses/h-latent-small.md), [트리 앙상블이 표준화한 선형 모델보다 낫다](../hypotheses/h-tree-linear.md), [같은 잠재 차원이면 오토인코더가 PCA보다 낫다](../hypotheses/h-ae-pca.md), [랜덤 포레스트의 최대 깊이를 3으로 제한하면 점수가 오른다](../hypotheses/h-depth.md), [표준화하지 않은 상태에서 kNN이 선형 모델보다 낫다](../hypotheses/h-knn-linear.md), [RBF SVM이 표준화한 선형 모델보다 낫다](../hypotheses/h-rbf.md), [클래스 가중치를 맞추면 선형 모델의 Macro F1이 오른다](../hypotheses/h-balance.md)
