import argparse
import json
from pathlib import Path

from report import render
from settlement import settle_with_rows


def main():
    parser = argparse.ArgumentParser(description="Generate the card settlement report")
    parser.add_argument("feed", type=Path)
    parser.add_argument("outdir", type=Path)
    args = parser.parse_args()
    feed = json.loads(args.feed.read_text(encoding="utf-8"))
    result, applied_rows, rejected_rows = settle_with_rows(feed)
    args.outdir.mkdir(parents=True, exist_ok=True)
    (args.outdir / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    (args.outdir / "index.html").write_text(
        render(result, applied_rows, rejected_rows), encoding="utf-8"
    )


if __name__ == "__main__":
    main()
