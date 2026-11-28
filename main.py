import argparse
import json
import logging
from collections import Counter
from pathlib import Path

from agent.agent import run_extraction
from tools.azure_di_tool import extract_with_azure_di
from tools.gemini_tool import extract_with_gemini


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract and validate supplier invoices (PDF).")
    parser.add_argument("input_dir", type=Path, help="Folder with PDF invoices")
    parser.add_argument("--out", type=Path, default=Path("output/extraction_results.json"))
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    pdfs = sorted(args.input_dir.glob("*.pdf"))
    if not pdfs:
        raise SystemExit(f"No PDFs found in {args.input_dir}")

    results = [run_extraction(p, extract_with_gemini, extract_with_azure_di) for p in pdfs]

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(
        json.dumps([r.model_dump() for r in results], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    summary = Counter(r.status for r in results)
    print(f"{len(results)} invoices -> {args.out} | " +
          ", ".join(f"{k}={v}" for k, v in sorted(summary.items())))


if __name__ == "__main__":
    main()
