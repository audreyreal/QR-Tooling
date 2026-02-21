import gzip
import xml.etree.ElementTree as ET
import sys
import os
from datetime import datetime


def canonicalize(name):
    """Convert region/nation name to canonical format (lowercase, underscores)."""
    return name.lower().replace(" ", "_")


def get_dump_file():
    """Find the most relevant dump file."""
    # Try today's dated file first
    today = datetime.now().strftime("%Y-%m-%d")
    dated_file = f"regions_{today}.xml.gz"
    if os.path.exists(dated_file):
        return dated_file

    # Fallback to generic
    if os.path.exists("regions.xml.gz"):
        return "regions.xml.gz"

    return None


def main():
    # 1. Get input regions
    regions_to_find = set()
    original_names = []  # Keep order if possible

    # Read from file argument (if provided) or stdin
    if len(sys.argv) > 1:
        if os.path.exists(sys.argv[1]):
            with open(sys.argv[1], "r", encoding="utf-8") as f:
                for line in f:
                    name = line.strip()
                    if name:
                        regions_to_find.add(canonicalize(name))
                        original_names.append(name)
        else:
            print(f"Error: File {sys.argv[1]} not found.")
            return
    elif not sys.stdin.isatty():
        # Read from pipe
        for line in sys.stdin:
            name = line.strip()
            if name:
                regions_to_find.add(canonicalize(name))
                original_names.append(name)
    else:
        print("Usage: python get_region_delegates.py <regions_list.txt>")
        print("   Or: cat regions.txt | python get_region_delegates.py")
        print("   Or enter regions, one per line (Ctrl+Z/D to finish):")
        try:
            for line in sys.stdin:
                name = line.strip()
                if name:
                    regions_to_find.add(canonicalize(name))
                    original_names.append(name)
        except KeyboardInterrupt:
            return

    if not regions_to_find:
        print("No regions provided.", file=sys.stderr)
        return

    # 2. Parse Dump
    dump_file = get_dump_file()
    if not dump_file:
        print(
            "Error: Could not find regions.xml.gz or regions_YYYY-MM-DD.xml.gz",
            file=sys.stderr,
        )
        return

    print(f"Reading {dump_file}...", file=sys.stderr)

    found_delegates = {}  # canon_region -> delegate_name

    try:
        with gzip.open(dump_file, "rb") as f:
            # parsing iteratively to handle large files efficiently
            context = ET.iterparse(f, events=("end",))
            for event, elem in context:
                if elem.tag == "REGION":
                    r_name_elem = elem.find("NAME")
                    if r_name_elem is not None:
                        r_name = r_name_elem.text
                        r_canon = canonicalize(r_name)

                        if r_canon in regions_to_find:
                            delegate_elem = elem.find("DELEGATE")
                            # "0" means no delegate in NS dumps
                            if delegate_elem is not None and delegate_elem.text != "0":
                                found_delegates[r_canon] = delegate_elem.text
                            else:
                                found_delegates[r_canon] = "None"

                    # Clear element to save memory
                    elem.clear()
    except Exception as e:
        print(f"Error parsing dump file: {e}", file=sys.stderr)
        return

    # 3. Output results
    # Using CSV format for easy processing
    print("Region,Delegate")
    for original_name in original_names:
        r_canon = canonicalize(original_name)
        delegate = found_delegates.get(r_canon, "Region Not Found")
        print(f"{original_name},{delegate}")


if __name__ == "__main__":
    main()
