---
title: "RBF SVM이 표준화한 선형 모델보다 낫다"
summary: "반박함 1"
sources: ["bc-18"]
source_hash: "df9514f03eee"
generator: "rule:v1"
content_hash: "70995363e041"
---
# RBF SVM이 표준화한 선형 모델보다 낫다

## 교훈

- (규칙 기반 해석) RBF SVM이 표준화한 선형 모델보다 낫다: 지금까지의 실험은 이 가설을 반박한다. bc-18(Breast Cancer, 모델 종류: 선형 모델 → RBF SVM) 반박함, -0.0057. [bc-18](../experiments/bc-18.md)

## 실험별 결과

- Breast Cancer(유방암 분류) · 모델 종류: 선형 모델 → RBF SVM: Macro F1 0.9725 ± 0.0137 (20회 반복, 학습 점수 0.9858). bc-02보다 -0.0057 (95% 구간 -0.0208 ~ +0.0094). 차이 불분명. 판정: 반박함. [bc-18](../experiments/bc-18.md)

## 전제

> 부드러운 비선형 경계가 필요하다고 보았다.

> 입력과 정답 사이에 선형으로 잡히지 않는 관계가 있다

> 바꾸지 않은 설정은 scikit-learn 기본값으로 두어도 비교가 공정하다


관련: [모델 종류](../settings/model.md)
