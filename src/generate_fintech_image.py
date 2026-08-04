"""Explain and run one fintech image-generation tool call."""

from pathlib import Path

from fintech_image_archive import generate_and_archive


PROMPT = (
    "A crisp editorial illustration of a mobile banking dashboard showing "
    "cash-flow charts, card controls, and transaction categories, navy and "
    "emerald palette, accessible contrast, no logos, no account numbers"
)


def main() -> None:
    image_path = generate_and_archive(PROMPT, Path("generated"))
    print(f"Archived image: {image_path}")
    print(f"Manifest: {image_path}.json")


if __name__ == "__main__":
    main()
