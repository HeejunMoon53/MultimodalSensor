"""Yale OpenHand T42 Pivot-Pivot 조립 STEP 생성 (Fusion 360용).

원본 SolidWorks 조립 파일은 열 수 없어서, 부품 STEP의 구멍·면 위치로 배치했다.
  - 판 쌓기: a1_p 아래면(z=-3) = a2 윗면, 스탠드오프 1.5" (38.1 mm), a3, a4
  - c1: 플랜지 아래면이 a1_p 윗면(z=0), 텐던 구멍(a2, x=±40.2)이 c1 텐던 핀(37, h6.2, r3.25) 바깥 접선과 일치
  - 손가락: 근위 링크는 c1 관절(30, h20.9)에 끼우고 손바닥(패드 홈) 쪽이 가운데를 보게 둔다.
    PROX_DEG = 근위 링크 기울기 (0 = 핀-핀 선이 수직, + = 안쪽으로 굽힘)
    DIST_DEG = 원위 관절 굽힘 (충돌 검사로 찾은 펴짐 한계 약 16°, 기본 20°)
  - 모터 받침판은 Dynamixel RX/MX 버전(STEP 있음). 모터 본체와 풀리 b1은 위치를 확정하지 못해 넣지 않았다.
    b2(서보 뒷판 겸 간격재)는 a2·a3 가운데 고정 탭(y ±25.5)에 맞춰 넣었다.
실행: C:/ml_env/Scripts/python.exe Hardware/T42_gripper/build_assembly.py [PROX_DEG DIST_DEG]
결과: Hardware/T42_gripper/out/T42_PP_assembly.step
"""
import sys
from pathlib import Path

from build123d import Color, Compound, Cylinder, Pos, Rot, export_step, import_step

HERE = Path(__file__).resolve().parent
S, SM = HERE / "step", HERE / "step_metric"   # 미터 구멍 부품(metric_holes.py 결과)이 있으면 그것을 쓴다
IN = 25.4
PROX_DEG = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0
DIST_DEG = float(sys.argv[2]) if len(sys.argv) > 2 else 20.0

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
    # 모터·풀리(b1)는 넣지 않았다: a2·a3 클램프 돌기(x 22–34)와 겹치지 않는 배치를 CAD만으로 확정하지 못함
    return parts


def build(out=HERE / "out" / "T42_PP_assembly.step"):
    parts = [
        put(load("a1_p_t42", "steelblue", ""), Pos(), "a1_top_plate"),
        put(load("a2_dynamixel_t42", "steelblue", ""), Pos(0, 0, Z_A2) * Rot(X=90), "a2_actuator_top"),
        put(load("a3_dynamixel_t42", "steelblue", ""), Pos(0, 0, Z_A3) * Rot(X=90), "a3_actuator_bottom"),
        put(load("a4_blank_t42", "slategray", ""), Pos(0, 0, Z_A4), "a4_bottom_plate"),
        put(load("b2_dynamixel_t42", "royalblue", ""), Pos(0, 0, Z_MOT) * Rot(Y=90), "b2_servo_back_spacer"),
    ]
    for sx in (-23, 23):
        for sy in (-35, 35):
            so = Cylinder(0.125 * IN, 1.5 * IN)
            so.color = Color("gold")
            parts.append(put(so, Pos(sx, sy, Z_A2 - 0.75 * IN), f"standoff_{sx:+d}_{sy:+d}"))
    parts += side(0) + side(1)
    asm = Compound(label="T42_pivot_pivot", children=parts)
    out.parent.mkdir(exist_ok=True)
    export_step(asm, str(out))
    return asm, out


if __name__ == "__main__":
    asm, out = build()
    print(out, len(asm.children), "parts")
