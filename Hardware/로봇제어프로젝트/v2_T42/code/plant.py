"""T42 손가락 1개 플랜트: MuJoCo 강체 2개(근위·원위) + 풀리(모터 출력축) + SEA 텐던 + 센서.

좌표: 손가락은 +z(위)로 서 있고 관절 축은 y. q > 0 이면 손바닥 쪽(+x)으로 굽는다(닫힘).
모터:  J θ̈ = τ_stall·u − (τ_stall/ω_0)·θ̇ − τ_c·sgn(θ̇) − r_s·T          (u ∈ [−1, 1], 바퀴 모드)
텐던:  δ = r_s·θ − r1·q1 − r2·q2,   T = max(0, k_t·δ + c_t·δ̇)              (밀지 못함)
캡스턴: T_f = T·exp(−μ·φ·tanh(v_f / v_ε)),  v_f = r1·q̇1 + r2·q̇2           (손가락 쪽 장력)
관절:  τ_i = r_i·T_f − k_i·q_i − pre_i − b_i·q̇_i + 중력 + 접촉,  0 ≤ q_i ≤ q_max
MuJoCo 가 관성·중력·관절 한계·접촉·스프링·감쇠·기어 마찰을 적분하고, 텐던 힘과 모터 토크는 매 스텝 qfrc_applied 로 넣는다.
"""
from dataclasses import dataclass, field

import mujoco
import numpy as np

from params import val

ALL_ON = dict(gravity=True, friction=True, capstan=True, slack=True, quant=True, noise=True, delay=True, sea=True)


def mjcf(obstacle=None):
    """MJCF 문자열. obstacle = (x, z, 반폭 x, 반높이 z): 손바닥 쪽 고정 상자 (PT3 용)."""
    L1, L2, m1, m2, w = (val(k) for k in ("L1", "L2", "m1", "m2", "w"))
    k1, k2 = val("k1"), val("k2")
    ref1, ref2 = -val("pre1") / k1, -val("pre2") / k2      # τ = −k(q − ref) = −k·q − pre
    qmax = val("q_max")
    obs = ""
    if obstacle:
        x, z, hx, hz = obstacle
        obs = f'<geom name="obstacle" type="box" pos="{x} 0 {z}" size="{hx} 0.03 {hz}" rgba=".8 .3 .3 1"/>'
    return f"""
<mujoco model="t42_finger">
  <compiler angle="radian"/>
  <option timestep="{val('dt')}" gravity="0 0 {-val('g')}" integrator="implicitfast"/>
  <default>
    <geom contype="1" conaffinity="1" friction="0.8 0.005 0.0001"/>
    <joint solreflimit="0.004 1"/>
  </default>
  <worldbody>
    {obs}
    <body name="spool" pos="0 -0.06 -0.03">
      <joint name="spool" type="hinge" axis="0 1 0" armature="{val('Jm')}" frictionloss="{val('tau_c')}"/>
      <geom type="cylinder" size="{val('rs')} 0.003" euler="1.5708 0 0" mass="0.002" contype="0" conaffinity="0"/>
    </body>
    <body name="prox">
      <joint name="q1" type="hinge" axis="0 1 0" range="0 {qmax}" limited="true"
             stiffness="{k1}" springref="{ref1}" damping="{val('b1')}"/>
      <inertial pos="0 0 {L1/2}" mass="{m1}" diaginertia="{m1*L1**2/12} {m1*L1**2/12} {m1*w**2/12}"/>
      <geom name="prox_geom" type="capsule" fromto="0 0 0.006 0 0 {L1-0.006}" size="0.008" mass="0"/>
      <body name="dist" pos="0 0 {L1}">
        <joint name="q2" type="hinge" axis="0 1 0" range="0 {qmax}" limited="true"
               stiffness="{k2}" springref="{ref2}" damping="{val('b2')}"/>
        <inertial pos="0 0 {L2/2}" mass="{m2}" diaginertia="{m2*L2**2/12} {m2*L2**2/12} {m2*w**2/12}"/>
        <geom name="dist_geom" type="capsule" fromto="0 0 0.006 0 0 {L2-0.008}" size="0.008" mass="0"/>
        <site name="tip" pos="0 0 {L2}"/>
      </body>
    </body>
  </worldbody>
  <contact><exclude body1="prox" body2="dist"/></contact>
</mujoco>"""


@dataclass
class Obs:
    """제어기가 보는 측정 (제어 주기마다)."""
    theta: float            # 풀리 각 (퍼텐쇼미터, 0.29° 양자화, 300° 범위)
    eps: np.ndarray         # 관절 센서 변형률 [ε1, ε2] (추후 실물 센서 자리)
    load: float             # RX-24F Present Load: 내부 출력값 추정 (≈ 지령, 전류 측정 아님)


@dataclass
class Truth:
    t: float
    q: np.ndarray
    qd: np.ndarray
    theta: float
    omega: float
    T: float                # 풀리 쪽 텐던 장력
    Tf: float               # 손가락 쪽 텐던 장력 (캡스턴 마찰 후)
    u: float                # 실제로 들어간 지령 (지연·양자화 후)
    contact: float          # 장애물 접촉력 합 [N]


class FingerPlant:
    """step(u) 한 번 = 제어 주기 Ts. 안에서 dt 로 Ts/dt 번 적분하고 u 는 영차 유지(ZOH)."""

    def __init__(self, nonideal=None, obstacle=None, seed=0, dt=None):
        self.ni = dict(ALL_ON, **(nonideal or {}))
        xml = mjcf(obstacle)
        self.model = mujoco.MjModel.from_xml_string(xml)
        if dt:
            self.model.opt.timestep = dt
        if not self.ni["gravity"]:
            self.model.opt.gravity[:] = 0
        if not self.ni["friction"]:
            self.model.dof_frictionloss[:] = 0
        self.data = mujoco.MjData(self.model)
        self.j = {n: self.model.joint(n).qposadr[0] for n in ("spool", "q1", "q2")}
        self.d = {n: self.model.joint(n).dofadr[0] for n in ("spool", "q1", "q2")}
        self.rng = np.random.default_rng(seed)
        self.n_sub = max(1, round(val("Ts") / self.model.opt.timestep))
        self.u_queue = [0.0] * (val("delay") if self.ni["delay"] else 0)
        self.T = self.Tf = 0.0
        self.u_applied = 0.0
        mujoco.mj_forward(self.model, self.data)

    # ── 내부 물리 ──
    def _tendon(self):
        d, j, dd = self.data, self.j, self.d
        th, q1, q2 = d.qpos[j["spool"]], d.qpos[j["q1"]], d.qpos[j["q2"]]
        om, q1d, q2d = d.qvel[dd["spool"]], d.qvel[dd["q1"]], d.qvel[dd["q2"]]
        r1, r2, rs = val("r1"), val("r2"), val("rs")
        kt = val("kt") if self.ni["sea"] else 1e5                 # SEA 끄면 거의 강체 텐던
        ct = val("ct") if self.ni["sea"] else 2 * np.sqrt(kt * 0.05)
        delta = rs * th - r1 * q1 - r2 * q2
        ddelta = rs * om - r1 * q1d - r2 * q2d
        T = kt * delta + ct * ddelta
        if self.ni["slack"]:
            T = max(0.0, T) if delta > 0 else 0.0                  # 늘어진 텐던은 힘 0, 밀지 못함
        vf = r1 * q1d + r2 * q2d
        Tf = T * np.exp(-val("mu") * val("wrap") * np.tanh(vf / val("v_eps"))) if self.ni["capstan"] else T
        return T, Tf

    def _apply(self, u):
        T, Tf = self._tendon()
        om = self.data.qvel[self.d["spool"]]
        tau_m = val("tau_stall") * u - val("tau_stall") / val("w_noload") * om
        f = self.data.qfrc_applied
        f[:] = 0
        f[self.d["spool"]] = tau_m - val("rs") * T
        f[self.d["q1"]] = val("r1") * Tf
        f[self.d["q2"]] = val("r2") * Tf
        self.T, self.Tf = T, Tf

    def step(self, u_cmd):
        u = float(np.clip(u_cmd, -1, 1))
        if self.ni["quant"]:
            u = round(u * val("u_steps")) / val("u_steps")
        if self.ni["delay"]:
            self.u_queue.append(u)
            u = self.u_queue.pop(0)
        self.u_applied = u
        for _ in range(self.n_sub):
            self._apply(u)
            mujoco.mj_step(self.model, self.data)
        return self.measure()

    # ── 측정 ──
    def measure(self):
        th = self.data.qpos[self.j["spool"]]
        q = self.q()
        if self.ni["quant"]:                                       # 작동 범위를 300° 측정 범위 가운데(오프셋)에 둔다
            off = val("pos_offset")
            th = np.clip(round((th + off) / val("pos_lsb")) * val("pos_lsb"), 0.0, val("pos_range")) - off
        eps = np.maximum(0.0, val("eps_pre") - val("h") * q / val("L_free"))   # 다 줄어들면 센서가 늘어져 0
        if self.ni["noise"]:
            eps = eps + self.rng.normal(0, val("eps_noise"), 2)
        return Obs(theta=float(th), eps=eps, load=self.u_applied)

    def q(self):
        return np.array([self.data.qpos[self.j["q1"]], self.data.qpos[self.j["q2"]]])

    def truth(self):
        d = self.data
        contact = 0.0
        for i in range(d.ncon):
            fc = np.zeros(6)
            mujoco.mj_contactForce(self.model, d, i, fc)
            contact += abs(fc[0])
        return Truth(t=d.time, q=self.q(), qd=np.array([d.qvel[self.d["q1"]], d.qvel[self.d["q2"]]]),
                     theta=float(d.qpos[self.j["spool"]]), omega=float(d.qvel[self.d["spool"]]),
                     T=self.T, Tf=self.Tf, u=self.u_applied, contact=contact)

    def tip(self):
        return self.data.site("tip").xpos.copy()


def run(plant, u_fn, t_end):
    """u_fn(t) 를 t_end 동안 넣고 (시간, 측정, 정답) 배열을 돌려준다."""
    n = int(round(t_end / val("Ts")))
    rec = {k: [] for k in ("t", "u", "theta_m", "eps1", "eps2", "q1", "q2", "theta", "omega", "T", "Tf", "contact", "tipx", "tipz")}
    for k in range(n):
        t = k * val("Ts")
        o = plant.step(u_fn(t))
        tr = plant.truth()
        tip = plant.tip()
        for key, v in (("t", tr.t), ("u", tr.u), ("theta_m", o.theta), ("eps1", o.eps[0]), ("eps2", o.eps[1]),
                       ("q1", tr.q[0]), ("q2", tr.q[1]), ("theta", tr.theta), ("omega", tr.omega), ("T", tr.T),
                       ("Tf", tr.Tf), ("contact", tr.contact), ("tipx", tip[0]), ("tipz", tip[2])):
            rec[key].append(v)
    return {k: np.array(v) for k, v in rec.items()}
