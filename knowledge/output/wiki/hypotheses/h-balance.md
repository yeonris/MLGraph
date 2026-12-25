---
title: "클래스 가중치를 맞추면 선형 모델의 Macro F1이 오른다"
summary: "반박함 1"
sources: ["bc-19"]
source_hash: "124d369cf783"
generator: "rule:v1"
content_hash: "3ae006ad4bfb"
---
# 클래스 가중치를 맞추면 선형 모델의 Macro F1이 오른다

## 교훈

- (규칙 기반 해석) 클래스 가중치를 맞추면 선형 모델의 Macro F1이 오른다: 지금까지의 실험은 이 가설을 반박한다. bc-19(Breast Cancer, 클래스 가중치: 없음 → 균형) 반박함, -0.0037. [bc-19](../experiments/bc-19.md)

## 실험별 결과

- Breast Cancer(유방암 분류) · 클래스 가중치: 없음 → 균형: Macro F1 0.9746 ± 0.0126 (20회 반복, 학습 점수 0.9845). bc-02보다 -0.0037 (95% 구간 -0.0144 ~ +0.0070). 차이 불분명. 판정: 반박함. [bc-19](../experiments/bc-19.md)

## 전제

> 악성이 37%로 적어 손해를 본다고 보았다.

> 바꾸지 않은 설정은 scikit-learn 기본값으로 두어도 비교가 공정하다


관련: [클래스 가중치](../settings/class_weight.md)
