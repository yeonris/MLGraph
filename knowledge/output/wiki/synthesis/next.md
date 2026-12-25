---
title: "다음에 해볼 실험"
summary: "교훈에서 나온 다음 제안"
sources: ["bc-02", "bc-04", "bc-09", "bc-11", "bc-17", "bc-20", "db-02", "db-03", "db-06", "db-07", "db-09"]
source_hash: "651d116218ee"
generator: "rule:v1"
content_hash: "bd2763393061"
---
# 다음에 해볼 실험

## 먼저 할 순서

- (규칙 기반 해석) 잠재 차원 값을 가능한 범위로 고쳐 다시 실행한다. 실행이 멈춘 이유: ValueError: n_components=40 must be between 0 and min(n_samples, n_features)=30 with svd_solver='covariance_eigh' [bc-09](../experiments/bc-09.md)
- (규칙 기반 해석) 잠재 차원 값을 더 바꿔 좋아지는 흐름이 멈추는 지점을 찾는다. 마지막으로 바꾼 값에서도 점수가 올랐고, 그다음 값은 아직 시험하지 않았다. [bc-11](../experiments/bc-11.md) [db-06](../experiments/db-06.md)
- (규칙 기반 해석) 더 큰 데이터나 따로 떼어 둔 시험 집합으로 다시 확인한다: 랜덤 포레스트의 최대 깊이를 3으로 제한하면 점수가 오른다. 같은 데이터를 다시 나누는 횟수만 늘려서는 구간이 일정 폭 아래로 줄지 않는다. [db-09](../experiments/db-09.md)
- (규칙 기반 해석) 더 큰 데이터나 따로 떼어 둔 시험 집합으로 다시 확인한다: 규제를 강하게 하면 선형 모델의 점수가 오른다. 같은 데이터를 다시 나누는 횟수만 늘려서는 구간이 일정 폭 아래로 줄지 않는다. [db-03](../experiments/db-03.md)
- (규칙 기반 해석) 더 큰 데이터나 따로 떼어 둔 시험 집합으로 다시 확인한다: 규제를 약하게 하면 선형 모델의 점수가 떨어진다. 같은 데이터를 다시 나누는 횟수만 늘려서는 구간이 일정 폭 아래로 줄지 않는다. [bc-04](../experiments/bc-04.md)
- (규칙 기반 해석) 더 큰 데이터나 따로 떼어 둔 시험 집합으로 다시 확인한다: 제곱한 열을 추가하면 선형 모델의 점수가 오른다. 같은 데이터를 다시 나누는 횟수만 늘려서는 구간이 일정 폭 아래로 줄지 않는다. [bc-20](../experiments/bc-20.md) [db-07](../experiments/db-07.md)
- (규칙 기반 해석) 확인된 설정을 다음 실험의 기준으로 삼는다: 표준화하면 kNN의 점수가 오른다. 시험한 데이터에서 모두 점수가 올랐다. [bc-17](../experiments/bc-17.md)
- (규칙 기반 해석) 확인된 설정을 다음 실험의 기준으로 삼는다: 표준화하면 선형 모델의 점수가 오른다. 시험한 데이터에서 모두 점수가 올랐다. [bc-02](../experiments/bc-02.md) [db-02](../experiments/db-02.md)

관련: [잠재 차원을 늘리면 점수가 오른다](../hypotheses/h-latent-more.md), [랜덤 포레스트의 최대 깊이를 3으로 제한하면 점수가 오른다](../hypotheses/h-depth.md), [규제를 강하게 하면 선형 모델의 점수가 오른다](../hypotheses/h-reg-strong.md), [규제를 약하게 하면 선형 모델의 점수가 떨어진다](../hypotheses/h-reg-weak.md), [제곱한 열을 추가하면 선형 모델의 점수가 오른다](../hypotheses/h-square.md), [표준화하면 kNN의 점수가 오른다](../hypotheses/h-scale-knn.md), [표준화하면 선형 모델의 점수가 오른다](../hypotheses/h-scale-linear.md)
