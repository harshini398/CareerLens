import json
from pathlib import Path

def run_evaluation_summary():
    personas_dir = Path("tests/personas")
    golden_file = Path("tests/golden/expected.json")

    if not golden_file.exists():
        print(f"Golden file not found at {golden_file}")
        return

    with open(golden_file, "r") as f:
        golden = json.load(f)

    print("=" * 80)
    print(f"{'PERSONA':<14} | {'SCORE RANGE':<14} | {'STATUS / CHECKS':<40}")
    print("=" * 80)

    for persona_id, criteria in golden.items():
        folder = personas_dir / persona_id
        if not folder.exists():
            print(f"{persona_id:<14} | {criteria['min_score']}-{criteria['max_score']:<12} | ?? FOLDER MISSING")
            continue

        has_resume = (folder / "resume.pdf").exists() or (folder / "resume.docx").exists()
        has_links = (folder / "links.json").exists()
        has_notes = (folder / "notes.md").exists()

        status = "? READY FOR INGESTION" if (has_resume and has_links and has_notes) else "? MISSING ASSETS"
        print(f"{persona_id:<14} | {criteria['min_score']}-{criteria['max_score']:<12} | {status:<40}")

    print("=" * 80)
    print("Master tracking sheet: tests/personas/personas_sheet.csv")

if __name__ == "__main__":
    run_evaluation_summary()
