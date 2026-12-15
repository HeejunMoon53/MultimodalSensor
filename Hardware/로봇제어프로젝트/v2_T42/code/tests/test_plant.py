"""A1 플랜트 기본 성질 (빠른 검사). 전체 시험·그림은 plant_tests.py."""
import numpy as np

from params import val
from plant import FingerPlant, run

IDEAL = dict(gravity=False, friction=False, capstan=False, quant=False, noise=False, delay=False)


def test_static_equilibrium_matches_closed_form():
    u = 0.03
    r = run(FingerPlant(IDEAL), lambda t: u, 25.0)
    T = val("tau_stall") * u / val("rs")
    for i in (1, 2):
        q_th = np.clip((val(f"r{i}") * T - val(f"pre{i}")) / val(f"k{i}"), 0, val("q_max"))
        assert abs(r[f"q{i}"][-1] - q_th) < 0.02 * val("q_max")


def test_tendon_never_pushes():
    r = run(FingerPlant(), lambda t: 0.08 if t < 1.0 else -0.3, 2.5)
    assert r["T"].min() >= 0.0


def test_preload_holds_finger_open_below_threshold():
    # 예압 토크보다 작은 장력이면 손가락이 열림 멈춤(q = 0)에 그대로 있다
    u = 0.5 * val("pre2") / val("r2") * val("rs") / val("tau_stall")
    r = run(FingerPlant(IDEAL), lambda t: u, 3.0)
    assert abs(r["q1"][-1]) < 1e-3 and abs(r["q2"][-1]) < 1e-3


def test_capstan_makes_finger_side_tension_lower_when_pulling():
    r = run(FingerPlant(dict(IDEAL, capstan=True)), lambda t: 0.1, 0.6)
    closing = np.gradient(val("r1") * r["q1"] + val("r2") * r["q2"]) > 1e-6
    assert np.all(r["Tf"][closing] <= r["T"][closing] + 1e-9)


def test_measurement_quantization_and_delay():
    p = FingerPlant(dict(noise=False))
    o0 = p.step(0.5)
    assert p.u_applied == 0.0                       # 1 샘플 지연
    p.step(0.5)
    assert abs(p.u_applied - 0.5) < 1e-3
    q = (o0.theta + val("pos_offset")) / val("pos_lsb")   # 측정값은 (오프셋 포함) 0.29° 격자 위에 있다
    assert abs(q - round(q)) < 1e-6
