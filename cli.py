"""CLI runner for Solopreneur OS."""

import argparse
from pathlib import Path
from bakery_os import format_plan_text, process_messages


def main() -> None:
    parser = argparse.ArgumentParser(description="Meera's Home Bakery — Daily Plan Generator")
    parser.add_argument(
        "--input",
        default="data/sample_messages.txt",
        help="Path to text file containing WhatsApp messages",
    )
    args = parser.parse_args()

    raw_text = Path(args.input).read_text(encoding="utf-8")
    plan = process_messages(raw_text)
    print(format_plan_text(plan))


if __name__ == "__main__":
    main()
