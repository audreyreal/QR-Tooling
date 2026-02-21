import os
import sys
import re
import glob


def normalize(name):
    """Normalize regex match or input string to lowercase with underscores."""
    return name.strip().lower().replace(" ", "_")


def main():
    # Read delegates from stdin
    # We expect a list of delegate nation names, one per line.
    if sys.stdin.isatty():
        print(
            "Detailed instruction: Please pipe the list of delegates to this script provided via stdin."
        )
        print(
            "Example: type delegate names and press Ctrl+Z (Windows) or Ctrl+D (Linux/Mac) to finish."
        )

    input_data = sys.stdin.read()
    if not input_data:
        # If run without input, we just exit or use empty list
        dropped_delegates = set()
    else:
        dropped_delegates = {
            normalize(line) for line in input_data.splitlines() if line.strip()
        }

    # Locate the wa resolutions folder
    # Assuming script is in python-tooling/, so ../wa resolutions
    base_dir = os.path.dirname(os.path.abspath(__file__))
    resolutions_dir = os.path.join(os.path.dirname(base_dir), "wa resolutions")

    if not os.path.exists(resolutions_dir):
        # Fallback to hardcoded path if relative path fails (e.g. symlinks/odd execution)
        resolutions_dir = (
            r"c:\Users\user\Documents\Coding Projects\QR-Tooling\wa resolutions"
        )
        if not os.path.exists(resolutions_dir):
            print(
                f"Error: Could not find 'wa resolutions' directory at {resolutions_dir}"
            )
            sys.exit(1)

    files = glob.glob(os.path.join(resolutions_dir, "*.htm"))
    if not files:
        print(f"No .htm files found in {resolutions_dir}")
        return

    # To avoid duplicates if a proposal appears in multiple files (unlikely but possible if pages overlap),
    # we can track seen titles.
    seen_titles = set()

    # Process files
    files.sort()  # Ensure consistent order
    for file_path in files:
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                content = f.read()
        except Exception as e:
            print(f"Error reading {file_path}: {e}", file=sys.stderr)
            continue

        # Split content by proposal blocks
        # Each proposal starts with <div class="WA_thing WA_proposal">
        chunks = content.split('<div class="WA_thing WA_proposal">')

        # Skip the first chunk (page header)
        if len(chunks) < 2:
            continue

        for chunk in chunks[1:]:
            # Clean up the chunk string

            # Extract Title
            # Pattern: <h2><a href="...">Title</a></h2>
            title_match = re.search(r'<h2><a href="[^"]*">([^<]+)</a></h2>', chunk)
            if not title_match:
                continue

            raw_title = title_match.group(1)
            # Simple unescape
            title = (
                raw_title.replace("&ldquo;", '"')
                .replace("&rdquo;", '"')
                .replace("&quot;", '"')
                .replace("&#39;", "'")
                .replace("&amp;", "&")
            )

            if title in seen_titles:
                continue
            seen_titles.add(title)

            # Extract Approvals
            # Pattern looks like: Approvals:</span> <span class="muchlarger">66</span> (<a href=...)<fieldset
            # or just until matching close paren if fieldset is missing (though we observed fieldset)

            # We look for the number first
            count_match = re.search(
                r'Approvals:</span>\s*<span class="muchlarger">(\d+)</span>', chunk
            )
            if not count_match:
                # If no approval count found, skip or treat as 0
                continue

            current_count = int(count_match.group(1))

            # Now extract the list of approvers. It is in parentheses following the count.
            # We search for the content inside (...) following the count
            # We use a pattern that expects (<a ...>...</a>, ...) structure

            # Find the start of the list
            start_idx = chunk.find(count_match.group(0)) + len(count_match.group(0))
            # Find the opening paren
            open_paren = chunk.find("(", start_idx)
            if open_paren == -1:
                # Should not happen if format matches
                continue

            # Find the end of the list section. It usually ends with )<fieldset or just )<
            # We can scan forward for ')' followed by tags
            # But the list itself contains HTML tags, so we can't just look for first ')'?
            # Actually, inside the list, ')' does not appear in nation names or HTML usually.
            # But let's be safe. All examples show `)<fieldset`.

            approvers_chunk = chunk[open_paren:]
            # Capture content until )<fieldset
            list_match = re.search(r"\((.*?)\)<fieldset", approvers_chunk, re.DOTALL)

            if list_match:
                approvers_html = list_match.group(1)
            else:
                # Fallback: maybe it ends with )<div or just )?
                # Let's just grab until the next <div or <p or something
                fallback_match = re.search(r"\((.*?)\)<", approvers_chunk, re.DOTALL)
                if fallback_match:
                    approvers_html = fallback_match.group(1)
                else:
                    approvers_html = ""

            # Extract nation IDs
            # <a href="nation=name" ...
            # We use the href value as it's the ID.
            approver_ids = set(re.findall(r"nation=([a-z0-9_]+)", approvers_html))

            # Check matches with dropped delegates
            dropped_count = 0
            for delegate in dropped_delegates:
                if delegate in approver_ids:
                    dropped_count += 1

            new_count = current_count - dropped_count
            print(f"{title}: {new_count}")


if __name__ == "__main__":
    main()
