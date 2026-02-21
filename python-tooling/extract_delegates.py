# /// script
# dependencies = [
#   "beautifulsoup4",
# ]
# ///

import os
from bs4 import BeautifulSoup


def main():
    # Use the directory where this script is located as the base
    base_dir = os.path.dirname(os.path.abspath(__file__))

    # The 'wa resolutions' directory is a sibling of 'python-tooling'
    resolutions_dir = os.path.join(base_dir, "..", "wa resolutions")

    files_to_process = ["1.htm", "2.htm", "3.htm", "4.htm"]
    # properties: name -> count
    delegate_counts = {}

    print(f"Scanning for resolutions in: {resolutions_dir}")

    for filename in files_to_process:
        filepath = os.path.join(resolutions_dir, filename)

        if not os.path.exists(filepath):
            print(f"Skipping {filename} (not found)")
            continue

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                soup = BeautifulSoup(f, "html.parser")

            # Each proposal is contained in a div with these classes
            proposals = soup.find_all("div", class_="WA_thing WA_proposal")

            for proposal in proposals:
                # Check text for "Status: Quorum Reached"
                if "Status: Quorum Reached" in proposal.get_text():
                    # The approvals are in the 'WApresbottom' div
                    wa_pres_bottom = proposal.find("div", class_="WApresbottom")
                    if wa_pres_bottom:
                        # Find all nation links within this section
                        # The structure is typically Approvals: N (Link, Link, ...)
                        links = wa_pres_bottom.find_all("a", class_="nlink")
                        for link in links:
                            # The delegate name is inside a span with class 'nnameblock'
                            name_span = link.find("span", class_="nnameblock")
                            if name_span:
                                name = name_span.get_text().strip()
                                delegate_counts[name] = delegate_counts.get(name, 0) + 1

        except Exception as e:
            print(f"Error processing {filename}: {e}")

    # output file path
    output_csv = "approving_delegates.csv"

    # Sort by weight (descending), then name (ascending)
    sorted_delegates = sorted(
        delegate_counts.items(), key=lambda item: (-item[1], item[0].lower())
    )

    import csv

    with open(output_csv, "w", newline="", encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Delegate", "Weight"])
        for delegate, weight in sorted_delegates:
            writer.writerow([delegate, weight])

    print(f"Successfully wrote {len(sorted_delegates)} delegates to {output_csv}")


if __name__ == "__main__":
    main()
