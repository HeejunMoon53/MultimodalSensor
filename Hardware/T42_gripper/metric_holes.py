"""T42 Pivot-Pivot 부품의 인치 구멍을 미터 규격으로 바꾼다 → step_metric/, stl_metric/

원본 여유(구멍 − 핀 지름)를 그대로 유지한다.
  1/4" 핀 6.35 → Ø6 핀 : 압입 Ø6.50 → Ø6.15, 회전 Ø7.04 → Ø6.70
  1/8" 핀 3.175 → Ø3 핀 : 압입 Ø3.32 → Ø3.15
  4-40 인서트 구멍 Ø4.5 는 그대로 둔다: 바깥지름 약 5 mm M3 열압입 인서트(권장 구멍 Ø4.5 안팎)를 쓴다.
  8-32 볼트 구멍 Ø4.5 는 M4 에 그대로 맞으므로 바꾸지 않는다 (a1·a2·a3·a4).
방법: 구멍 원통 면마다 옛 반지름으로 메운 뒤 새 반지름으로 다시 뚫는다. 동축 카운터보어 등 다른 반지름 면은 그대로 둔다.
실행: C:/ml_env/Scripts/python.exe Hardware/T42_gripper/metric_holes.py
"""
from pathlib import Path

from build123d import Cylinder, GeomType, Location, Vector, export_step, export_stl, import_step

HERE = Path(__file__).resolve().parent
PIN6_PRESS, PIN6_ROT, PIN3_PRESS = 6.15, 6.70, 3.15

# 부품별 (옛 반지름, 구멍 중심 (x, y) — 부품 좌표, 축 = z) → 새 지름
CHANGES = {
    "finger_pp_torsion_A_t42": [(3.52, (0, 0), PIN6_ROT), (3.25, (-41.6, -46.6), PIN6_PRESS),
                                (1.66, (-33.0, -33.6), PIN3_PRESS), (1.66, (-9.7, -7.6), PIN3_PRESS)],
    "finger_pp_B_t42": [(3.52, (0, 0), PIN6_ROT)],
    "c1_t42": [(3.25, (30.0, -20.9), PIN6_PRESS), (3.25, (37.0, -6.2), PIN6_PRESS), (1.66, (24.1, -10.5), PIN3_PRESS)],
}
CHANGES["finger_pp_ext_A_t42"] = CHANGES["finger_pp_torsion_A_t42"]


def holes(shape, r, xy, tol=0.15):
    """반지름 r, 중심 xy, 축 z 인 원통 면들의 z 구간 목록."""
    out = []
    for f in shape.faces():
        if f.geom_type != GeomType.CYLINDER or f.radius is None or abs(f.radius - r) > 0.02:
            continue
        ax = f.axis_of_rotation
        if abs(abs(ax.direction.Z) - 1) > 1e-3:
            continue
        if abs(ax.position.X - xy[0]) > tol or abs(ax.position.Y - xy[1]) > tol:
            continue
        bb = f.bounding_box()
        if bb.max.Z - bb.min.Z < 0.05:                          # 불리언 후 남는 높이 0 면은 구멍이 아니다
            continue
        out.append((ax.position.X, ax.position.Y, round(bb.min.Z, 4), round(bb.max.Z, 4)))
    return sorted(set(out))


def rebore(shape, r_old, xy, d_new):
    spans = holes(shape, r_old, xy)
    assert spans, f"구멍 없음: r={r_old} at {xy}"
    for x, y, z0, z1 in spans:                                  # 실제 축 위치를 쓴다 (표의 xy 는 0.1 mm 반올림)
        h = z1 - z0
        at = Location(Vector(x, y, (z0 + z1) / 2))
        shape = shape + at * Cylinder(r_old + 0.05, h)          # 메우기
        shape = shape - at * Cylinder(d_new / 2, h + 0.02)      # 새로 뚫기
    return shape, len(spans)


def main():
    (HERE / "step_metric").mkdir(exist_ok=True)
    (HERE / "stl_metric").mkdir(exist_ok=True)
    for name, chg in CHANGES.items():
        s = import_step(HERE / "step" / f"{name}.STEP")
        v0 = s.volume
        for r_old, xy, d_new in chg:
            s, n = rebore(s, r_old, xy, d_new)
            assert holes(s, d_new / 2, xy), f"새 구멍 확인 실패: {name} {xy}"
            assert not holes(s, r_old, xy), f"옛 구멍 남음: {name} {xy}"
            print(f"{name:26s} r{r_old:.2f} at {xy} → Ø{d_new:.2f} ({n} 면)")
        assert len(s.solids()) == 1, f"{name}: 고체가 {len(s.solids())}개"
        print(f"{name:26s} 부피 {v0:.0f} → {s.volume:.0f} mm³")
        export_step(s, str(HERE / "step_metric" / f"{name}.STEP"))
        export_stl(s, str(HERE / "stl_metric" / f"{name}.stl"), tolerance=0.01, angular_tolerance=0.1)


if __name__ == "__main__":
    main()
