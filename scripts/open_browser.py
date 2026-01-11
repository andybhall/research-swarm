#!/usr/bin/env python3
"""Open the most recent research swarm browser.

Usage:
    python3 scripts/open_browser.py          # Opens latest from swarm_output/
    python3 scripts/open_browser.py --test   # Opens latest from swarm_test/
"""

import sys
import webbrowser
from pathlib import Path


def find_latest_browser(directory: Path) -> Path | None:
    """Find the most recent browser HTML file."""
    if not directory.exists():
        return None

    browsers = list(directory.glob("browser_*.html"))
    if not browsers:
        return None

    return max(browsers, key=lambda p: p.stat().st_mtime)


def main():
    test_mode = "--test" in sys.argv

    output_dir = Path("./swarm_test" if test_mode else "./swarm_output")

    browser_path = find_latest_browser(output_dir)

    if browser_path is None:
        print(f"No browser files found in {output_dir}/")
        print("Run the swarm first: python3 -m src.swarm")
        sys.exit(1)

    print(f"Opening: {browser_path}")
    webbrowser.open(f"file://{browser_path.resolve()}")


if __name__ == "__main__":
    main()
