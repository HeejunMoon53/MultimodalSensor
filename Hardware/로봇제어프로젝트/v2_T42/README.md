# MEC799 v2 — T42 손가락 1개 A단계 (시뮬레이션)

- 스펙: `Docs/superpowers/specs/2026-12-05-robot-control-project-v2-t42-design.md`
- 진행 기록 페이지: https://claude.ai/artifact/NRdh1bPayu2AernPKQrWjy (slug `ad805f8d-6d83-4c30-916e-8fab1b25db28`)
- 과제 체크리스트 페이지: https://claude.ai/artifact/8gDDHf3f2isu78qkLbab38
- 모든 결과는 시뮬레이션이다.

## 구조

| 경로 | 내용 |
|---|---|
| `code/params.py` | 파라미터와 출처 (CAD / 카탈로그 / 가정) |
| `code/plant.py` | 손가락 1개 플랜트: MuJoCo 링크 2개 + 풀리 + SEA 텐던 + 센서. `FingerPlant(nonideal).step(u)` 가 제어 주기 2 ms |
| `code/plant_tests.py` | A1 플랜트 시험 PT1–PT7 → `out/PT*.png`, `out/plant_tests.json`, `out/derived.json` |
| `code/tests/` | pytest (`C:/ml_env/Scripts/python.exe -m pytest Hardware/로봇제어프로젝트/v2_T42/code/tests -q`) |
| `report/steps/*.html` | 진행 기록 원고 (단계마다 한 파일, 직접 고쳐도 된다) |
| `report/build_report.py` | 원고 + 그림 + 결과 수치 → `report/A_step.html` (이 파일을 게시) |

## 단계

| 단계 | 내용 | 상태 |
|---|---|---|
| A1 | 플랜트 구축·시험 | 완료 (PT1–PT7 통과) |
| A2 | 시스템 식별 | 다음 |
| A3–A8 | 해석, 결정론, 확률, 주파수, DOB, 통합 | 예정 |

## 실행

```
C:/ml_env/Scripts/python.exe Hardware/로봇제어프로젝트/v2_T42/code/plant_tests.py
C:/ml_env/Scripts/python.exe Hardware/로봇제어프로젝트/v2_T42/report/build_report.py
```
