# 실험 위키 색인

## 종합

- [실패한 시도와 이유](synthesis/failures.md): 실행 실패, 점수가 나빠진 실험, 반박된 가설 (근거 13개)
- [효과가 확인된 변경](synthesis/improvements.md): 기준보다 점수가 오른 실험 (근거 5개)
- [다음에 해볼 실험](synthesis/next.md): 교훈에서 나온 다음 제안 (근거 11개)
- [아직 판단하지 못한 것](synthesis/unclear.md): 신뢰구간이 넓어 결론을 내지 못한 실험 (근거 8개)

## 가설

- [같은 잠재 차원이면 오토인코더가 PCA보다 낫다](hypotheses/h-ae-pca.md): 반박함 1 (근거 1개)
- [클래스 가중치를 맞추면 선형 모델의 Macro F1이 오른다](hypotheses/h-balance.md): 반박함 1 (근거 1개)
- [랜덤 포레스트의 최대 깊이를 3으로 제한하면 점수가 오른다](hypotheses/h-depth.md): 반박함 1, 판단 불가 1 (근거 2개)
- [표준화하지 않은 상태에서 kNN이 선형 모델보다 낫다](hypotheses/h-knn-linear.md): 반박함 1 (근거 1개)
- [잠재 차원을 늘리면 점수가 오른다](hypotheses/h-latent-more.md): 지지함 2, 판단 불가 4 (근거 6개)
- [입력을 잠재 차원 2개로 줄여도 점수가 유지된다](hypotheses/h-latent-small.md): 반박함 2 (근거 2개)
- [RBF SVM이 표준화한 선형 모델보다 낫다](hypotheses/h-rbf.md): 반박함 1 (근거 1개)
- [규제를 강하게 하면 선형 모델의 점수가 오른다](hypotheses/h-reg-strong.md): 반박함 1, 판단 불가 1 (근거 2개)
- [규제를 약하게 하면 선형 모델의 점수가 떨어진다](hypotheses/h-reg-weak.md): 판단 불가 1 (근거 1개)
- [표준화하면 kNN의 점수가 오른다](hypotheses/h-scale-knn.md): 지지함 1 (근거 1개)
- [표준화하면 선형 모델의 점수가 오른다](hypotheses/h-scale-linear.md): 지지함 2 (근거 2개)
- [표준화해도 랜덤 포레스트의 점수는 그대로다](hypotheses/h-scale-tree.md): 지지함 1 (근거 1개)
- [제곱한 열을 추가하면 선형 모델의 점수가 오른다](hypotheses/h-square.md): 판단 불가 2 (근거 2개)
- [트리 앙상블이 표준화한 선형 모델보다 낫다](hypotheses/h-tree-linear.md): 반박함 4 (근거 4개)

## 설정

- [설정: 클래스 가중치](settings/class_weight.md): 바꿔 본 실험 1개. 차이 불분명 1 (근거 1개)
- [설정: 인코더 종류](settings/encoder.md): 바꿔 본 실험 1개. 차이 불분명 1 (근거 1개)
- [설정: 잠재 차원](settings/latent_dim.md): 바꿔 본 실험 8개. 개선 2, 악화 2, 차이 불분명 3, 실행 실패 1 (근거 8개)
- [설정: 최대 깊이](settings/max_depth.md): 바꿔 본 실험 2개. 차이 불분명 2 (근거 2개)
- [설정: 모델 종류](settings/model.md): 바꿔 본 실험 6개. 악화 1, 차이 불분명 5 (근거 6개)
- [설정: 규제 강도](settings/regularization.md): 바꿔 본 실험 3개. 악화 1, 차이 불분명 2 (근거 3개)
- [설정: 표준화](settings/scale.md): 바꿔 본 실험 4개. 개선 3, 차이 없음 1 (근거 4개)
- [설정: 제곱한 열 추가](settings/square.md): 바꿔 본 실험 2개. 차이 불분명 2 (근거 2개)

## 데이터셋

- [데이터셋: Breast Cancer(유방암 분류)](datasets/breast_cancer.md): 실험 20개, 최고 점수 0.9801, 최저 점수 0.9351 (근거 7개)
- [데이터셋: Diabetes(당뇨 진행도 회귀)](datasets/diabetes.md): 실험 9개, 최고 점수 0.4667, 최저 점수 0.3203 (근거 7개)

## 실험

- [bc-01 Breast Cancer 기준: 선형 모델, 표준화 없음](experiments/bc-01.md): 0.9512, 기준 실험 (근거 1개)
- [bc-02 Breast Cancer: 표준화 끔 → 켬](experiments/bc-02.md): 0.9782, 개선 (근거 2개)
- [bc-03 Breast Cancer: 규제 강도 alpha=1 → alpha=100](experiments/bc-03.md): 0.9446, 악화 (근거 2개)
- [bc-04 Breast Cancer: 규제 강도 alpha=1 → alpha=0.01](experiments/bc-04.md): 0.9670, 차이 불분명 (근거 2개)
- [bc-05 Breast Cancer: 잠재 차원 압축 없음 → 2](experiments/bc-05.md): 0.9508, 악화 (근거 2개)
- [bc-06 Breast Cancer: 잠재 차원 2 → 5](experiments/bc-06.md): 0.9724, 차이 불분명 (근거 2개)
- [bc-07 Breast Cancer: 잠재 차원 5 → 10](experiments/bc-07.md): 0.9787, 차이 불분명 (근거 2개)
- [bc-08 Breast Cancer: 잠재 차원 10 → 20](experiments/bc-08.md): 0.9801, 차이 불분명 (근거 2개)
- [bc-09 Breast Cancer: 잠재 차원 20 → 40](experiments/bc-09.md): 실행 실패 (근거 2개)
- [bc-10 Breast Cancer: 인코더 종류 PCA → 오토인코더](experiments/bc-10.md): 0.9414, 차이 불분명 (근거 2개)
- [bc-11 Breast Cancer: 잠재 차원 2 → 8](experiments/bc-11.md): 0.9686, 개선 (근거 2개)
- [bc-12 Breast Cancer: 모델 종류 선형 모델 → 랜덤 포레스트](experiments/bc-12.md): 0.9603, 차이 불분명 (근거 2개)
- [bc-13 Breast Cancer: 최대 깊이 제한 없음 → 3](experiments/bc-13.md): 0.9549, 차이 불분명 (근거 2개)
- [bc-14 Breast Cancer: 표준화 켬 → 끔](experiments/bc-14.md): 0.9607, 차이 없음 (근거 2개)
- [bc-15 Breast Cancer: 모델 종류 선형 모델 → 그래디언트 부스팅](experiments/bc-15.md): 0.9649, 차이 불분명 (근거 2개)
- [bc-16 Breast Cancer: 모델 종류 선형 모델 → kNN](experiments/bc-16.md): 0.9351, 차이 불분명 (근거 2개)
- [bc-17 Breast Cancer: 표준화 끔 → 켬](experiments/bc-17.md): 0.9704, 개선 (근거 2개)
- [bc-18 Breast Cancer: 모델 종류 선형 모델 → RBF SVM](experiments/bc-18.md): 0.9725, 차이 불분명 (근거 2개)
- [bc-19 Breast Cancer: 클래스 가중치 없음 → 균형](experiments/bc-19.md): 0.9746, 차이 불분명 (근거 2개)
- [bc-20 Breast Cancer: 제곱한 열 추가 끔 → 켬](experiments/bc-20.md): 0.9715, 차이 불분명 (근거 2개)
- [db-01 Diabetes 기준: 선형 모델, 표준화 없음](experiments/db-01.md): 0.4120, 기준 실험 (근거 1개)
- [db-02 Diabetes: 표준화 끔 → 켬](experiments/db-02.md): 0.4657, 개선 (근거 2개)
- [db-03 Diabetes: 규제 강도 alpha=1 → alpha=100](experiments/db-03.md): 0.4667, 차이 불분명 (근거 2개)
- [db-04 Diabetes: 모델 종류 선형 모델 → 랜덤 포레스트](experiments/db-04.md): 0.4034, 차이 불분명 (근거 2개)
- [db-05 Diabetes: 잠재 차원 압축 없음 → 2](experiments/db-05.md): 0.3203, 악화 (근거 2개)
- [db-06 Diabetes: 잠재 차원 2 → 5](experiments/db-06.md): 0.4579, 개선 (근거 2개)
- [db-07 Diabetes: 제곱한 열 추가 끔 → 켬](experiments/db-07.md): 0.4659, 차이 불분명 (근거 2개)
- [db-08 Diabetes: 모델 종류 선형 모델 → 그래디언트 부스팅](experiments/db-08.md): 0.3667, 악화 (근거 2개)
- [db-09 Diabetes: 최대 깊이 제한 없음 → 3](experiments/db-09.md): 0.4244, 차이 불분명 (근거 2개)
