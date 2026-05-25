import json
from config import INVOICES_DIR
from agent.agent import run_extraction_agent


def main():
    pdfs = list(INVOICES_DIR.glob("*.pdf"))
    print(f"PDFs found: {len(pdfs)}")

    results = [run_extraction_agent(pdf) for pdf in pdfs]

    output = INVOICES_DIR / "extraction_results.json"
    with open(output, "w", encoding="utf-8") as f:
        json.dump(
            [r.model_dump() for r in results],
            f,
            ensure_ascii=False,
            indent=2,
            default=str,
        )

    print(f"\nDone: {len(results)} invoices processed -> {output}")


if __name__ == "__main__":
    main()
