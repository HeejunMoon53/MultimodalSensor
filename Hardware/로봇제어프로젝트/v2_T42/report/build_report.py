"""A단계(시뮬레이션) 진행 기록 HTML 만들기.

원고: report/steps/*.html (단계마다 한 파일, 파일 이름 순서로 붙는다. 직접 고쳐도 된다)
  - <img src="out/파일.png"> 는 v2_T42/out 의 그림을 페이지 안에 넣는다.
  - {{PT1.passed}} 처럼 쓰면 out/*.json 결과 값으로 바뀐다 (파일 이름.키.키 …).
  - {{PARAM_TABLE}} 은 code/params.py 파라미터 표.
실행: C:/ml_env/Scripts/python.exe Hardware/로봇제어프로젝트/v2_T42/report/build_report.py
결과: report/A_step.html
"""
import base64
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "code"))
from params import table  # noqa: E402

SRC_LABEL = {"CAD": "cad", "카탈로그": "cat", "가정": "asm"}


def results():
    """out/*.json → {파일이름(확장자 뺀 것): 내용}. plant_tests.json 은 PT1… 을 바로 꺼낼 수 있게 펼친다."""
    res = {}
    for f in (ROOT / "out").glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        res[f.stem] = d
        if isinstance(d, dict):
            res.update(d)
    return res


def fill(text, res):
    def rep(m):
        cur, rest = res, m.group(1)
        while rest:                                   # 키에 점이 들어 있어도 된다 (예: loop_width_N.0.15)
            if isinstance(cur, dict):
                k = max((k for k in cur if rest == k or rest.startswith(k + ".")), key=len)
            else:
                k = rest.split(".")[0]
                cur[int(k)]
            cur = cur[k] if isinstance(cur, dict) else cur[int(k)]
            rest = rest[len(k) + 1:]
        if isinstance(cur, bool):
            return '<span class="ok">통과</span>' if cur else '<span class="ng">실패</span>'
        return str(cur)
    return re.sub(r"\{\{([A-Za-z0-9_.]+)\}\}", rep, text)


def param_table():
    rows = "".join(
        f'<tr><td><code>{k}</code></td><td>{v:.4g}</td><td><span class="src {SRC_LABEL[s]}">{s}</span></td><td>{d}</td></tr>'
        for k, v, s, d in table())
    return f'<div class="scroll"><table class="stack"><thead><tr><th>이름</th><th>값 (SI)</th><th>출처</th><th>뜻</th></tr></thead><tbody>{rows}</tbody></table></div>'


def embed(text):
    def rep(m):
        p = ROOT / m.group(1)
        b64 = base64.b64encode(p.read_bytes()).decode()
        return f'src="data:image/png;base64,{b64}"'
    return re.sub(r'src="(out/[^"]+\.png)"', rep, text)


def build(out=HERE / "A_step.html"):
    res = results()
    steps = sorted((HERE / "steps").glob("*.html"))
    body = "\n".join(s.read_text(encoding="utf-8") for s in steps)
    body = body.replace("{{PARAM_TABLE}}", param_table())
    body = embed(fill(body, res))
    page = (HERE / "template.html").read_text(encoding="utf-8").replace("<!--STEPS-->", body)
    out.write_text(page, encoding="utf-8")
    return out


if __name__ == "__main__":
    print(build())
