"""Run the frozen tests and compare saved observations with reported results."""
import tempfile
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "v3"


def run(*args):
    return subprocess.run([sys.executable, *args], cwd=ENGINE,
                          stdout=subprocess.PIPE, encoding="utf-8", check=True).stdout


def main():
    run("-m", "unittest", "-q", "test_score")
    run("replay.py")
    sys.path.insert(0, str(ENGINE))
    from replay import gather, tests
    groups = [gather(range(6)), gather(range(6, 9))]
    inputs = set().union(*(set(g) for g in groups))
    reviews = sum(len(result["reviews"]) for g in groups for _, result in g.values())
    if (len(inputs), reviews) != (29, 36):
        raise ValueError("입력 또는 응답 수 불일치")
    report = tests(groups[0])
    print("검증 완료 • 고유 입력 29개 / 저장 응답 36건")
    for key, value in report.items():
        print(key, value)
    print("후속 합성 대조", tests(groups[1], True))
    (ROOT / "output").mkdir(exist_ok=True)
    output = Path(tempfile.mkdtemp(prefix="run-", dir=ROOT / "output"))
    for case, expected in [("F2O", (80, 81)), ("F2W", (100, 51)), ("F2X", (49, 48))]:
        path = output / (case + ".html")
        result = json.loads(run("score.py", "cases/" + case + ".json", "--demo",
                                "--html", str(path)))
        actual = tuple(result[key]["median"] for key in ("fidelity", "appeal"))
        if actual != expected or not path.stat().st_size:
            raise ValueError(case)
        print(case, actual, path.relative_to(ROOT))
    print("저장 응답 재현 성공. 의역 기준은 2/3으로 목표 미달.")


if __name__ == "__main__":
    main()
