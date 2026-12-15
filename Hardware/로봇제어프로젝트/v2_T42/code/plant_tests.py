"""A1 플랜트 테스트 PT1–PT7: "이 시뮬레이션을 실제 플랜트로 믿을 수 있나"를 확인한다.

실행: C:/ml_env/Scripts/python.exe Hardware/로봇제어프로젝트/v2_T42/code/plant_tests.py
결과: v2_T42/out/PT*.png, v2_T42/out/plant_tests.json
"""
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from params import val
from plant import FingerPlant, run

OUT = Path(__file__).resolve().parents[1] / "out"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "Malgun Gothic", "axes.unicode_minus": False, "font.size": 10})
SETTLE = 25.0   # 정적 시험 대기 [s]: 풀리 기준 시정수 B_e / k_eff ≈ 2.7 s 의 약 9배
C1, C2, CT, CU = "#1F77B4", "#D62728", "#2CA02C", "#7F7F7F"   # q1, q2, 장력, 입력
IDEAL = dict(gravity=False, friction=False, capstan=False, quant=False, noise=False, delay=False)
deg = np.degrees


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, dpi=130)
    plt.close(fig)


def pt1_static():
    """정적 평형: 마찰·중력 끄고 u 고정 → T = τ_stall·u / r_s, q_i = (r_i·T − pre_i)/k_i 와 비교."""
    us = [0.015, 0.02, 0.025, 0.03, 0.035, 0.04, 0.045, 0.05]
    rows = []
    for u in us:
        r = run(FingerPlant(IDEAL), lambda t: u, SETTLE)
        n = int(1.0 / val("Ts"))
        T_sim, q1, q2 = r["T"][-n:].mean(), r["q1"][-n:].mean(), r["q2"][-n:].mean()
        T_th = val("tau_stall") * u / val("rs")
        q_th = [np.clip((val(f"r{i}") * T_th - val(f"pre{i}")) / val(f"k{i}"), 0, val("q_max")) for i in (1, 2)]
        rows.append(dict(u=u, T_sim=T_sim, T_th=T_th, q1=q1, q2=q2, q1_th=q_th[0], q2_th=q_th[1]))
    err = max(max(abs(r_["q1"] - r_["q1_th"]), abs(r_["q2"] - r_["q2_th"])) for r_ in rows) / val("q_max") * 100
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.8))
    T = [r_["T_th"] for r_ in rows]
    ax[0].plot(T, [deg(r_["q1_th"]) for r_ in rows], "-", c=C1, label="q1 해석식")
    ax[0].plot(T, [deg(r_["q1"]) for r_ in rows], "o", c=C1, label="q1 시뮬")
    ax[0].plot(T, [deg(r_["q2_th"]) for r_ in rows], "-", c=C2, label="q2 해석식")
    ax[0].plot(T, [deg(r_["q2"]) for r_ in rows], "o", c=C2, label="q2 시뮬")
    ax[0].set(xlabel="텐던 장력 T [N]", ylabel="관절 각 [°]", title="PT1 정적 평형: k·q + pre = r·T")
    ax[0].legend(fontsize=8)
    ax[1].plot(us, T, "-", c=CT, label="T = τ_stall·u / r_s")
    ax[1].plot(us, [r_["T_sim"] for r_ in rows], "o", c=CT, label="시뮬")
    ax[1].set(xlabel="출력 지령 u", ylabel="T [N]", title="모터 정지 토크 → 장력")
    ax[1].legend(fontsize=8)
    save(fig, "PT1_static.png")
    return dict(max_err_pct_of_range=round(err, 3), passed=bool(err < 2.0))


def pt2_step():
    """닫힘·열림: u 계단 +0.10 (1.5 s) → −0.10 (2.5 s, 모터로 풀기) → 0."""
    u_fn = lambda t: 0.10 if t < 1.5 else (-0.10 if t < 4.0 else 0.0)
    r = run(FingerPlant(), u_fn, 5.0)
    fig, ax = plt.subplots(3, 1, figsize=(9, 7), sharex=True)
    ax[0].plot(r["t"], r["u"], c=CU)
    ax[0].set(ylabel="u (실제 들어간 값)", title="PT2 계단 응답: 닫힘 → 모터로 풀어 열림")
    ax[1].plot(r["t"], deg(r["q1"]), c=C1, label="q1 근위")
    ax[1].plot(r["t"], deg(r["q2"]), c=C2, label="q2 원위")
    ax[1].axhline(deg(val("q_max")), ls=":", c="k", lw=0.8)
    ax[1].set(ylabel="관절 각 [°]")
    ax[1].legend(fontsize=8)
    ax[2].plot(r["t"], r["T"], c=CT, label="T 풀리 쪽")
    ax[2].plot(r["t"], r["Tf"], c=CT, ls="--", label="T_f 손가락 쪽 (캡스턴 후)")
    ax[2].set(xlabel="t [s]", ylabel="장력 [N]")
    ax[2].legend(fontsize=8)
    save(fig, "PT2_step.png")
    tol = np.radians(1.0)                                            # MuJoCo 관절 한계는 부드러운 구속이라 1° 허용
    ok = (r["q1"].min() >= -tol) and (r["q1"].max() <= val("q_max") + tol) and (r["T"].min() >= 0) and (deg(r["q1"][-1]) < 2) and (deg(r["q2"][-1]) < 2)
    return dict(q1_max_deg=round(float(deg(r["q1"].max())), 1), q2_max_deg=round(float(deg(r["q2"].max())), 1),
                q_end_deg=[round(float(deg(r["q1"][-1])), 2), round(float(deg(r["q2"][-1])), 2)],
                T_min=round(float(r["T"].min()), 3), passed=bool(ok)), r


def pt3_underactuation():
    """근위 링크 중간 손바닥 쪽에 장애물: 근위가 막혀도 원위는 계속 감긴다."""
    u_fn = lambda t: min(0.12, 0.06 * t)
    free = run(FingerPlant(), u_fn, 2.5)
    blk = run(FingerPlant(obstacle=(0.022, 0.035, 0.005, 0.012)), u_fn, 2.5)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    for r, ls, lab in ((free, "-", "자유"), (blk, "--", "근위 막힘")):
        ax[0].plot(r["t"], deg(r["q1"]), ls, c=C1, label=f"q1 {lab}")
        ax[0].plot(r["t"], deg(r["q2"]), ls, c=C2, label=f"q2 {lab}")
    ax[0].set(xlabel="t [s]", ylabel="관절 각 [°]", title="PT3 저족동 형상 적응")
    ax[0].legend(fontsize=8)
    ax[1].plot(blk["t"], blk["contact"], c="k")
    ax[1].set(xlabel="t [s]", ylabel="장애물 접촉력 [N]", title="근위 링크 접촉력")
    save(fig, "PT3_underactuation.png")
    q1b, q2b, q2f = deg(blk["q1"][-1]), deg(blk["q2"][-1]), deg(free["q2"][-1])
    return dict(q1_blocked_deg=round(float(q1b), 1), q2_blocked_deg=round(float(q2b), 1), q2_free_deg=round(float(q2f), 1),
                q1_free_deg=round(float(deg(free["q1"][-1])), 1), contact_N=round(float(blk["contact"][-1]), 2),
                passed=bool(q1b < 25 and q2b > q2f)), blk


def pt4_hysteresis():
    """텐던 마찰 히스테리시스: 풀리를 위치 제어(시험용 PD)로 천천히 감았다 풀며 장력–닫힘 곡선.
    기어 마찰은 꺼서 캡스턴 마찰만 본다. 당길 때는 T 가 크고 풀 때는 작다 (폭 ∝ μ)."""
    PER = 20.0
    ref = lambda t: np.radians(55) * (1 - abs((t % PER) - PER / 2) / (PER / 2))
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    widths = {}
    from params import P
    for mu, c in ((0.0, "k"), (0.15, CT), (0.30, "#9467BD")):
        old = P["mu"]
        P["mu"] = (mu, *old[1:])
        pl = FingerPlant(dict(gravity=False, friction=False, quant=False, noise=False, delay=False))
        r = run(pl, lambda t: 4.0 * (ref(t) - pl.data.qpos[pl.j["spool"]]) - 0.3 * pl.data.qvel[pl.d["spool"]], PER)
        P["mu"] = old
        s = (val("r1") * r["q1"] + val("r2") * r["q2"]) * 1000
        ax[0].plot(s, r["T"], c=c, label=f"μ = {mu}")
        mid = (s > 0.3 * s.max()) & (s < 0.7 * s.max())
        up, dn = mid & (r["t"] < PER / 2), mid & (r["t"] >= PER / 2)
        widths[mu] = round(float(r["T"][up].mean() - r["T"][dn].mean()), 2) if up.any() and dn.any() else None
        ax[1].plot(r["t"], deg(r["theta"]), c=c, lw=1)
    ax[0].set(xlabel="텐던 감긴 길이 r1·q1 + r2·q2 [mm]", ylabel="풀리 쪽 장력 T [N]", title="PT4 텐던 마찰 히스테리시스")
    ax[0].legend(fontsize=8)
    ax[1].set(xlabel="t [s]", ylabel="풀리 각 θ [°]", title="시험 입력: 풀리 각 삼각파 (시험용 PD)")
    save(fig, "PT4_hysteresis.png")
    w = [widths[m] or 0 for m in (0.0, 0.15, 0.3)]
    return dict(loop_width_N=widths, passed=bool(w[2] > w[1] > w[0] + 0.05))


def pt5_sensors(r):
    """센서 체인: 풀리 각 양자화, 관절 센서 ε_i = ε_pre − h·q_i / L_free + 잡음."""
    fig, ax = plt.subplots(1, 3, figsize=(13, 3.6))
    ax[0].plot(r["t"], deg(r["theta"]), c="k", lw=1, label="정답 θ")
    ax[0].step(r["t"], deg(r["theta_m"]), c=C1, lw=0.8, where="post", label="측정 (0.29°)")
    ax[0].set(xlabel="t [s]", ylabel="풀리 각 [°]", title="퍼텐쇼미터")
    ax[0].legend(fontsize=8)
    ax[0].set_xlim(0.2, 0.4)
    ax[1].plot(deg(r["q1"]), r["eps1"] * 100, ".", ms=2, c=C1, label="ε1 (근위 관절)")
    ax[1].plot(deg(r["q2"]), r["eps2"] * 100, ".", ms=2, c=C2, label="ε2 (원위 관절)")
    ax[1].set(xlabel="관절 각 [°]", ylabel="센서 변형률 [%]", title="관절 센서 (자리 모델)")
    ax[1].legend(fontsize=8)
    qerr = deg(r["theta_m"] - r["theta"])
    ax[2].hist(qerr, bins=40, color=CU)
    ax[2].set(xlabel="θ 측정 − 정답 [°]", ylabel="개수", title="양자화 오차 (±0.145° 균일)")
    save(fig, "PT5_sensors.png")
    q_hat = (val("eps_pre") - r["eps1"]) * val("L_free") / val("h")
    return dict(theta_err_max_deg=round(float(abs(qerr).max()), 3), q1_from_eps_rms_deg=round(float(deg(np.sqrt(np.mean((q_hat - r["q1"]) ** 2)))), 3),
                passed=bool(abs(qerr).max() <= deg(val("pos_lsb")) / 2 + 1e-6))


def pt6_toggles():
    """비이상성 하나씩 켜기: 모두 끈 기준과 같은 입력에서 차이. noise 는 측정(ε)에만 나타난다."""
    u_fn = lambda t: 0.07 if t < 1.2 else (-0.12 if t < 2.4 else 0.0)   # 세게 풀어 텐던이 늘어지게 (slack 확인)
    base = run(FingerPlant(dict(gravity=False, friction=False, capstan=False, slack=False, quant=False, noise=False, delay=False)), u_fn, 3.0)
    names = ["gravity", "friction", "capstan", "slack", "quant", "noise", "delay"]
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    ax[0].plot(base["t"], deg(base["q1"]), c="k", lw=2, label="모두 끔")
    res = {}
    for n in names:
        ni = dict(gravity=False, friction=False, capstan=False, slack=False, quant=False, noise=False, delay=False)
        ni[n] = True
        r = run(FingerPlant(ni), u_fn, 3.0)
        d = float(deg(np.sqrt(np.mean((r["q1"] - base["q1"]) ** 2))))
        de = float(np.sqrt(np.mean((r["eps1"] - base["eps1"]) ** 2)) * 100)
        res[n] = dict(q1_rms_diff_deg=round(d, 3), eps1_rms_diff_pct=round(de, 4))
        ax[0].plot(r["t"], deg(r["q1"]), lw=1, label=n)
    ax[0].set(xlabel="t [s]", ylabel="q1 [°]", title="PT6 비이상성 하나씩 켰을 때 q1")
    ax[0].legend(fontsize=7, ncol=2)
    ax[1].barh(names, [res[n]["q1_rms_diff_deg"] for n in names], color=C1)
    ax[1].set(xlabel="q1 RMS 차이 [°] (모두 끈 기준 대비)", title="효과 크기")
    save(fig, "PT6_toggles.png")
    seen = [n for n in names if n != "noise" and res[n]["q1_rms_diff_deg"] > 0.01] + (["noise"] if res["noise"]["eps1_rms_diff_pct"] > 0.01 else [])
    return dict(effects=res, all_visible=bool(len(seen) == len(names)), passed=bool(len(seen) == len(names)))


def pt7_numerics():
    """적분 간격 절반: 응답 차이 1 % 이내, 실시간 배수."""
    u_fn = lambda t: 0.08 if t < 1.5 else -0.04
    t0 = time.time()
    a = run(FingerPlant(dict(noise=False)), u_fn, 3.0)
    rtf = 3.0 / (time.time() - t0)
    b = run(FingerPlant(dict(noise=False), dt=val("dt") / 2), u_fn, 3.0)
    d = float(np.sqrt(np.mean((a["q1"] - b["q1"]) ** 2)) / val("q_max") * 100)
    fig, ax = plt.subplots(figsize=(7, 3.4))
    ax.plot(a["t"], deg(a["q1"]), c=C1, label=f"dt = {val('dt')*1e3:.2f} ms")
    ax.plot(b["t"], deg(b["q1"]), "--", c="k", label=f"dt = {val('dt')*0.5e3:.2f} ms")
    ax.set(xlabel="t [s]", ylabel="q1 [°]", title=f"PT7 수치 수렴: 차이 {d:.3f} % (관절 범위 대비)")
    ax.legend(fontsize=8)
    save(fig, "PT7_numerics.png")
    return dict(rms_diff_pct=round(d, 4), realtime_factor=round(rtf, 1), passed=bool(d < 1.0))


def snapshots(r):
    """PT2 동작 중 손가락 자세 그림 (측면, x–z)."""
    fig, ax = plt.subplots(figsize=(4.2, 4.6))
    L1, L2 = val("L1"), val("L2")
    for t, a in ((0.0, 0.25), (0.4, 0.45), (0.8, 0.65), (1.4, 1.0)):
        i = int(t / val("Ts"))
        q1, q2 = r["q1"][i], r["q2"][i]
        p1 = np.array([L1 * np.sin(q1), L1 * np.cos(q1)])
        p2 = p1 + [L2 * np.sin(q1 + q2), L2 * np.cos(q1 + q2)]
        ax.plot([0, p1[0] * 1e3, p2[0] * 1e3], [0, p1[1] * 1e3, p2[1] * 1e3], "-o", c=C1, alpha=a, lw=4, ms=5, label=f"t = {t} s")
    ax.plot([-15, 15], [0, 0], c="k", lw=3)
    ax.set(xlabel="x [mm] (+ = 손바닥 쪽)", ylabel="z [mm]", title="PT2 자세 변화")
    ax.set_aspect("equal")
    ax.legend(fontsize=8)
    save(fig, "PT2_poses.png")


def main():
    res = {}
    res["PT1"] = pt1_static()
    res["PT2"], r2 = pt2_step()
    snapshots(r2)
    res["PT3"], _ = pt3_underactuation()
    res["PT4"] = pt4_hysteresis()
    res["PT5"] = pt5_sensors(r2)
    res["PT6"] = pt6_toggles()
    res["PT7"] = pt7_numerics()
    (OUT / "plant_tests.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    Be = val("tau_stall") / val("w_noload")                                   # 역기전력 감쇠 (출력축)
    keff = val("rs") ** 2 / (val("r1") ** 2 / val("k1") + val("r2") ** 2 / val("k2"))   # 풀리에서 본 손가락 강성
    derived = dict(Be=round(Be, 3), keff=round(keff, 4), tau_slow=round(Be / keff, 2),
                   T_start_dist=round(val("pre2") / val("r2"), 2), T_start_prox=round(val("pre1") / val("r1"), 2),
                   T_max=round(val("tau_stall") / val("rs"), 1), sensor_slope_pct_per_deg=round(val("h") / val("L_free") * 100 * np.pi / 180, 3))
    (OUT / "derived.json").write_text(json.dumps(derived, indent=1), encoding="utf-8")
    for k, v in res.items():
        print(k, "통과" if v["passed"] else "실패", {kk: vv for kk, vv in v.items() if kk not in ("passed", "effects")})
    return res


if __name__ == "__main__":
    main()
