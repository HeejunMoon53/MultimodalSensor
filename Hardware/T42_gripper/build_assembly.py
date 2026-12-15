"""Yale OpenHand T42 Pivot-Pivot 조립 STEP 생성 (Fusion 360용).

원본 SolidWorks 조립 파일은 열 수 없어서, 부품 STEP의 구멍·면 위치로 배치했다.
  - 판 쌓기: a1_p 아래면(z=-3) = a2 윗면, 스탠드오프 1.5" (38.1 mm), a3, a4
  - c1: 플랜지 아래면이 a1_p 윗면(z=0), 텐던 구멍(a2, x=±40.2)이 c1 텐던 핀(37, h6.2, r3.25) 바깥 접선과 일치
  - 손가락: 근위 링크는 c1 관절(30, h20.9)에 끼우고 손바닥(패드 홈) 쪽이 가운데를 보게 둔다.
    PROX_DEG = 근위 링크 기울기 (0 = 핀-핀 선이 수직, + = 안쪽으로 굽힘)
    DIST_DEG = 원위 관절 굽힘 (충돌 검사로 찾은 펴짐 한계 약 16°, 기본 20°)
  - 모터 받침판은 Dynamixel RX/MX 버전. b2(서보 뒷판 겸 간격재)는 a2·a3 가운데 고정 탭(y ±25.5)에 맞춘다.
  - 모터 RX-24F(단순 형상): a3 홈(x 27–30)과 a2 벽(x 31–34)이 앞 플랜지(두께 2.75)를 잡는다. 뒤는 b2(x ±8.5).
    혼 Ø22는 RX-28 도면처럼 긴 변 끝에서 약 12 mm (y = ±10.5, 모터 끝은 a2 멈춤 y ±22.5), 풀리 b1 중심면 x ≈ 39.8 → 텐던이 a2 구멍(x 40.2, y 0)으로 올라간다.
    본체 단면(25 × 46)은 a2·a3 벽에 맞춘 근사다. 실물과 다르면 MOTOR_* 값을 고친다.
  - 텐던: 풀리 → c1 텐던 핀 바깥 → 베이스 관절 핀 손바닥 쪽 → 근위 경로 핀 2개 → 원위 관절 핀 → 원위 고정점 (중심선 근사).
  - 비틀림 스프링: 베이스 관절 핀에 감은 코일(바깥 8.6, 안 7.2, 길이 PRING_L)로 단순화. 원위 인장 스프링은 고정점이 불확실해 뺐다.
  - 볼트: M4 접시 볼트 8개 (a1·a4 → 스탠드오프).
실행: C:/ml_env/Scripts/python.exe Hardware/T42_gripper/build_assembly.py [PROX_DEG DIST_DEG]
결과: Hardware/T42_gripper/out/T42_PP_assembly.step
"""
import sys
from pathlib import Path

from build123d import Box, Color, Compound, Cone, Cylinder, Plane, Pos, Rot, Solid, Vector, export_step, import_step

HERE = Path(__file__).resolve().parent
S, SM = HERE / "step", HERE / "step_metric"   # 미터 구멍 부품(metric_holes.py 결과)이 있으면 그것을 쓴다
IN = 25.4
PROX_DEG = float(sys.argv[1]) if len(sys.argv) > 1 else -70.0   # 기본: 가이드 그림처럼 바깥으로 벌어진 휴지 자세 (멈춤 약 -78°)
DIST_DEG = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
MOTOR_FLANGE = (27.2, 30.0)      # 앞 플랜지 x 구간 (a3 홈)
MOTOR_CORE_Z = (-37.0, -13.2)    # 본체 높이 구간 (a2·a3 벽 사이)
MOTOR_YC = -2.8                  # 모터 긴 변 중심: a2 끝 멈춤(y 22.5)에 모터 끝(50.6/2)을 댄 위치
HORN_Y, HORN_D, HORN_X = 10.5, 22.0, (34.0, 36.75)   # 혼: 모터 끝에서 12 mm, 풀리 홈 반지름 10.5 → 텐던 y = 0
SPRING_L = 10.0

Z_A2, Z_A3, Z_A4 = -6.0, -47.1, -47.1          # 판 기준 높이 (a2 윗면 = a1_p 아래면 -3)
Z_MOT = (Z_A2 + (Z_A3 + 3.0)) / 2               # 모터 중심 높이 (a2 아래면 -6 ~ a3 윗면 -44.1)
C1_TO_HAND = Rot(X=-90)                         # c1·손가락 좌표 (위 = -y) → 손 좌표 (위 = +z)


def load(name, color, label):
    s = import_step((SM if (SM / f"{name}.STEP").exists() else S) / f"{name}.STEP")
    s.color, s.label = Color(color), label
    return s


def put(shape, loc, label, color=None):
    s = loc * shape
    s.label = label
    if color:
        s.color = Color(color)
    else:
        s.color = shape.color
    return s


def pin(d_mm, label, color="silver"):
    p = Cylinder(d_mm / 2, 32.0)                # 축 = z, 미터 다웰 핀 Ø6 / Ø3 × 32
    p.color, p.label = Color(color), label
    return p


def box(x0, x1, y0, y1, z0, z1):
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2) * Box(x1 - x0, y1 - y0, z1 - z0)


def motor():
    """RX-24F 단순 형상 (+x 쪽). 뒤판 제거 상태, 뒤 = b2 면 x 8.5."""
    m = box(8.5, HORN_X[0], MOTOR_YC - 23, MOTOR_YC + 23, *MOTOR_CORE_Z)
    m = m + box(*MOTOR_FLANGE, MOTOR_YC - 25.3, MOTOR_YC + 25.3, -42.8, -7.8)   # 35.0 높이: a2 턱(z -7)과 a3 홈 바닥(-43) 사이
    m = m + Pos((HORN_X[0] + HORN_X[1]) / 2, HORN_Y, Z_MOT) * Rot(Y=90) * Cylinder(HORN_D / 2, HORN_X[1] - HORN_X[0])
    return m


def tendon(pts, r=0.35):
    segs = []
    for p, q in zip(pts, pts[1:]):
        p, q = Vector(*p), Vector(*q)
        segs.append(Solid.make_cylinder(r, (q - p).length, Plane(origin=p, z_dir=q - p)))
    return Compound(segs)


def side(k):
    """한쪽 손가락 세트 (k=0: +x 쪽, k=1: 180° 돌린 -x 쪽)."""
    turn = Rot(Z=180 * k)
    c1 = load("c1_t42", "orange", "")
    A = load("finger_pp_torsion_A_t42", "lightgray", "")
    B = load("finger_pp_B_t42", "lightgray", "")
    # 근위: native 핀-핀 방향 각 -131.8° → 수직(-90°)이 되려면 +41.8°, 안쪽 굽힘은 -방향
    prox = Pos(30, -20.9, 0) * Rot(Z=41.8 - PROX_DEG)
    # 원위: 패드가 손바닥 쪽이 되도록 뒤집고(Rot Y 180), 핀-끝 방향을 근위와 맞춘 뒤(-57.6°) 굽힘
    dist = prox * Pos(-41.6, -46.6, 0) * Rot(Z=-57.6 - DIST_DEG) * Rot(Y=180)
    H = turn * C1_TO_HAND
    n = "R" if k == 0 else "L"
    parts = [
        put(c1, H, f"c1_base_{n}"),
        put(A, H * prox, f"finger_proximal_{n}"),
        put(B, H * dist, f"finger_distal_{n}"),
        put(pin(6, ""), H * Pos(30, -20.9, 0), f"pin_D6_base_joint_{n}"),
        put(pin(6, ""), H * Pos(37, -6.2, 0), f"pin_D6_tendon_c1_{n}"),
        put(pin(3, ""), H * Pos(24.1, -10.5, 0), f"pin_D3_spring_stop_c1_{n}"),
        put(pin(6, ""), H * prox * Pos(-41.6, -46.6, 0), f"pin_D6_distal_joint_{n}"),
        put(pin(3, ""), H * prox * Pos(-9.7, -7.6, 0), f"pin_D3_route_a_{n}"),
        put(pin(3, ""), H * prox * Pos(-33.0, -33.6, 0), f"pin_D3_route_b_{n}"),
    ]
    # 텐던 경로 (c1 좌표, z = 0 평면). 손바닥 법선(근위 native) = (-0.746, 0.666)
    nx, ny = -0.746, 0.666
    def on(loc, x, y):
        v = (loc * Pos(x, y, 0)).position
        return (v.X, v.Y, 0.0)
    path = [(40.2, -Z_MOT, 0.0), (40.0, -6.2, 0.0), (37.0, -9.2, 0.0), (27.0, -20.9, 0.0),
            on(prox, -9.7 + 1.8 * nx, -7.6 + 1.8 * ny), on(prox, -33.0 + 1.8 * nx, -33.6 + 1.8 * ny),
            on(prox, -41.6 + 3.3 * nx, -46.6 + 3.3 * ny), on(dist, 4.3, -15.8)]
    tn = tendon(path)
    tn.color = Color("red")
    coil = Cylinder(4.3, SPRING_L) - Cylinder(3.6, SPRING_L)
    coil.color = Color("black")
    b1 = load("b1_dynamixel_t42", "royalblue", "")
    mo = motor()
    mo.color = Color("dimgray")
    parts += [
        put(tn, H, f"tendon_{n}"),
        put(coil, H * Pos(30, -20.9, 0), f"torsion_spring_base_{n}"),
        put(mo, turn, f"motor_RX24F_{n}"),
        put(b1, turn * Pos((HORN_X[1] + HORN_X[1] + 6) / 2, HORN_Y, Z_MOT) * Rot(Y=90), f"pulley_b1_{n}"),
    ]
    return parts


def build(out=HERE / "out" / "T42_PP_assembly.step"):
    parts = [
        put(load("a1_p_t42", "steelblue", ""), Pos(), "a1_top_plate"),
        put(load("a2_dynamixel_t42", "steelblue", ""), Pos(0, 0, Z_A2) * Rot(X=90), "a2_actuator_top"),
        put(load("a3_dynamixel_t42", "steelblue", ""), Pos(0, 0, Z_A3) * Rot(X=90), "a3_actuator_bottom"),
        put(load("a4_blank_t42", "slategray", ""), Pos(0, 0, Z_A4), "a4_bottom_plate"),
        put(load("b2_dynamixel_t42", "royalblue", ""), Pos(0, 0, Z_MOT) * Rot(Y=90), "b2_servo_back_spacer"),
    ]
    # M4 접시 볼트 (머리 Ø8, 길이 20): 위 = a1 윗면(z 3)에서 아래로, 아래 = a4 아랫면(z -50.1)에서 위로
    head_down = Pos(0, 0, -1.15) * Cone(2.0, 4.0, 2.3) + Pos(0, 0, -10) * Cylinder(2.0, 20)   # 머리 넓은 쪽이 z=0
    for sx in (-23, 23):
        for sy in (-35, 35):
            so = Cylinder(0.125 * IN, 1.5 * IN) - Cylinder(2.0, 1.5 * IN)   # M4 암나사 스탠드오프
            so.color = Color("gold")
            parts.append(put(so, Pos(sx, sy, Z_A2 - 0.75 * IN), f"standoff_{sx:+d}_{sy:+d}"))
            for loc, tag in ((Pos(sx, sy, 3.0), "top"), (Pos(sx, sy, Z_A4 - 3.0) * Rot(X=180), "bot")):
                bolt = Compound([head_down])
                bolt.color = Color("black")
                parts.append(put(bolt, loc, f"bolt_M4_{tag}_{sx:+d}_{sy:+d}"))
    parts += side(0) + side(1)
    asm = Compound(label="T42_pivot_pivot", children=parts)
    out.parent.mkdir(exist_ok=True)
    export_step(asm, str(out))
    return asm, out


if __name__ == "__main__":
    asm, out = build()
    print(out, len(asm.children), "parts")
