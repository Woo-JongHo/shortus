import sys
import tempfile
from pathlib import Path
import subscription
sys.path.insert(0, str(Path(__file__).resolve().parent / "v3"))
from score import BASE, load, loads, aggregate, request
from render import page

def main():
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, nargs="?", default=BASE/"cases/F2X.json")
    args = parser.parse_args()
    data = load(args.input)
    q = request(data)
    folder = BASE.parent / "output"
    folder.mkdir(exist_ok=True)
    print("Codex 구독으로 원문과 대본을 평가합니다.", flush=True)
    raw = subscription.evaluate(q)
    dest = Path(tempfile.mkdtemp(prefix="subscription-", dir=folder))
    print(dest)
    (dest/"answer.json").write_text(raw, encoding="utf8")
    out = aggregate(data, [loads(raw)])
    if out["invalid"]:
        sys.exit(str(out["invalid"]))
    (dest/"report.html").write_text(page([(args.input.stem, data, out)]),encoding="utf8")
    print("충실도",out["fidelity"]["median"],"매력도",out["appeal"]["median"])
    for item in out["reviews"][0]["facts"]:
        print(item["scene"],item["code"],item["reason"])

if __name__ == "__main__":
    try:
        main()
    except FileNotFoundError:
        sys.exit("Codex CLI 설치 및 입력 파일 경로를 확인하세요.")
    except (RuntimeError,ValueError,subscription.subprocess.TimeoutExpired) as e:
        sys.exit(str(e))
