import requests
import gzip
import os
import xml.etree.ElementTree as ET
import csv
import time
from datetime import datetime

# Configuration
USER_AGENT = "Sweeze/DelegateChecker v1.0"  # CHANGE THIS
REGION_DUMP_URL = "https://www.nationstates.net/pages/regions.xml.gz"
API_BASE = "https://www.nationstates.net/cgi-bin/api.cgi"
OUTPUT_FILE = "delegate_report.csv"


def canonicalize(name):
    """Convert nation/region name to canonical format (lowercase, underscores)"""
    return name.lower().replace(" ", "_")


def timestamp_to_relative(timestamp, baseline):
    """Convert unix timestamp to relative HH:MM:SS format"""
    seconds_diff = timestamp - baseline
    hours = seconds_diff // 3600
    minutes = (seconds_diff % 3600) // 60
    seconds = seconds_diff % 60
    return f"{hours:02d}:{minutes:02d}:{seconds:02d}"


def make_api_request(url, params=None):
    """Make an API request with automatic rate limiting handling"""
    headers = {"User-Agent": USER_AGENT}

    while True:
        try:
            response = requests.get(url, params=params, headers=headers)
        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}")
            raise e

        if response.status_code == 429:
            # Too Many Requests
            retry_after = int(response.headers.get("Retry-After", 10))
            print(f"Rate limit exceeded (429). Waiting {retry_after} seconds...")
            time.sleep(retry_after)
            continue

        response.raise_for_status()

        # Check rate limit headers
        # Default to 50/30 if headers are missing (though they should be there)
        remaining = int(response.headers.get("RateLimit-Remaining", 50))
        reset_time = int(response.headers.get("RateLimit-Reset", 30))

        # If we're running low on requests in the current window, wait for reset
        if remaining < 5:
            # Add a small buffer to reset_time just in case
            sleep_time = reset_time + 1
            print(
                f"Rate limit nearing exhaustion (Remaining: {remaining}). Waiting {sleep_time} seconds..."
            )
            time.sleep(sleep_time)

        return response


def load_daily_dump():
    """Load and parse the locally stored regions dump, downloading if needed"""
    today = datetime.now().strftime("%Y-%m-%d")
    filename = f"regions_{today}.xml.gz"

    if not os.path.exists(filename):
        print(f"Daily dump {filename} not found. Downloading from NationStates...")
        try:
            # Add a specific user agent for the dump download as well
            response = requests.get(
                REGION_DUMP_URL, headers={"User-Agent": USER_AGENT}, stream=True
            )
            response.raise_for_status()

            with open(filename, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            print(f"Download complete: {filename}")
        except Exception as e:
            print(f"Error downloading daily dump: {e}")
            exit(1)

    print(f"Reading local dump from {filename}...")
    try:
        with gzip.open(filename, "rb") as f:
            xml_content = f.read()
    except FileNotFoundError:
        # This shouldn't happen if the download logic works, but good safety
        print(f"Error: Could not find {filename}")
        exit(1)

    print("Parsing dump...")
    root = ET.fromstring(xml_content)

    # Find the first region's lastmajorupdate timestamp (the baseline)
    first_region = root.find("REGION")
    first_lastmajorupdate = None
    if first_region is not None:
        first_lastupdate_elem = first_region.find("LASTMAJORUPDATE")
        if first_lastupdate_elem is not None:
            first_lastmajorupdate = int(first_lastupdate_elem.text)
            first_region_name = first_region.find("NAME").text
            print(
                f"First updating region: {first_region_name} (baseline timestamp: {first_lastmajorupdate})"
            )

    # Build a map of nation -> (region, delegate_name) (canonicalized nation key)
    nation_to_region = {}
    for region in root.findall("REGION"):
        region_name = region.find("NAME").text
        delegate_elem = region.find("DELEGATE")

        if delegate_elem is not None and delegate_elem.text:
            delegate = delegate_elem.text
            # Store with canonicalized keys, keep original delegate name
            nation_to_region[canonicalize(delegate)] = (region_name, delegate)

    print(f"Found {len(nation_to_region)} delegates in daily dump")
    return nation_to_region, first_lastmajorupdate


def get_wa_members():
    """Get the set of all World Assembly member nations"""
    params = {"wa": "1", "q": "members"}

    print("Fetching WA member list...")
    # Use make_api_request for rate limiting
    response = make_api_request(API_BASE, params=params)

    root = ET.fromstring(response.content)
    members_elem = root.find("MEMBERS")

    if members_elem is None or not members_elem.text:
        return set()

    # Members are comma-separated
    members = members_elem.text.split(",")
    # Canonicalize all member names
    wa_members = {canonicalize(member) for member in members}

    print(f"Found {len(wa_members)} WA members")
    return wa_members


def get_second_highest_endorsement(region_name, delegate_name, wa_members):
    """Get the nation with second highest endorsements in a region"""
    # Canonicalize region name for query
    region_query = canonicalize(region_name)
    delegate_canon = canonicalize(delegate_name)

    params = {
        "region": region_query,
        "q": "lastmajorupdate+censusranks+tags",
        "scale": "66",  # Endorsement scale
    }

    print(f"Querying region: {region_name}")
    # Use make_api_request for rate limiting
    response = make_api_request(API_BASE, params=params)

    root = ET.fromstring(response.content)

    # Get lastmajorupdate timestamp
    lastupdate_elem = root.find("LASTMAJORUPDATE")
    lastupdate = int(lastupdate_elem.text) if lastupdate_elem is not None else 0

    # Check for Password tag
    tags_elem = root.find("TAGS")
    if tags_elem is not None:
        for tag in tags_elem.findall("TAG"):
            if tag.text == "Password":
                print(f"  Skipping {region_name} (Tagged 'Password')")
                return None, lastupdate, None

    # Get census ranks (endorsements) - note the nested NATIONS element
    censusranks = root.find("CENSUSRANKS")
    if censusranks is None:
        return None, lastupdate, None

    nations = censusranks.find("NATIONS")
    if nations is None or len(nations) < 2:
        return None, lastupdate, None

    # Sort by score (endorsement count) descending
    nation_list = []
    for nation in nations.findall("NATION"):
        name = nation.find("NAME").text
        score = float(nation.find("SCORE").text)
        nation_list.append((name, score))

    nation_list.sort(key=lambda x: x[1], reverse=True)

    if len(nation_list) < 2:
        return None, lastupdate, None

    # Get the highest score and find second-highest
    highest_score = nation_list[0][1]

    # Find the first nation that's not the delegate (handles ties at top)
    second_nation = None
    for name, score in nation_list:
        if canonicalize(name) != delegate_canon:
            # Edge case: if this nation has 0 endorsements, verify they're in WA
            if score == 0:
                if canonicalize(name) not in wa_members:
                    print(f"  Skipping {name} (not in WA)")
                    continue

            second_nation = name
            gap = int(highest_score - score)
            return second_nation, lastupdate, gap

    return None, lastupdate, None


def main():
    input_file = "approving_delegates.csv"
    delegate_weights = {}

    if not os.path.exists(input_file):
        print(f"Error: {input_file} not found.")
        return

    print(f"Reading delegates and weights from {input_file}...")
    with open(input_file, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            canon_name = canonicalize(row["Delegate"])
            delegate_weights[canon_name] = row["Weight"]

    delegate_list = list(delegate_weights.keys())

    print(f"\nProcessing {len(delegate_list)} delegates...")

    # Load and parse daily dump
    nation_to_region, first_lastmajorupdate = load_daily_dump()

    # Get WA members (no rate limiter needed as argument)
    wa_members = get_wa_members()

    # Collect results
    results = []

    for delegate in delegate_list:
        if delegate not in nation_to_region:
            print(f"Warning: {delegate} not found as a delegate in daily dump")
            continue

        region, delegate_name = nation_to_region[delegate]

        second_nation, lastupdate, gap = get_second_highest_endorsement(
            region, delegate_name, wa_members
        )

        if second_nation:
            # Convert timestamp to relative time
            rel_time = timestamp_to_relative(lastupdate, first_lastmajorupdate)
            results.append(
                {
                    "region": region,
                    "nation": second_nation,
                    "gap": gap,
                    "lastupdate": rel_time,
                    "weight": delegate_weights.get(delegate, "0"),
                }
            )
            print(
                f"  {region}: {second_nation} (gap: {gap}, lastmajorupdate: {rel_time}, weight: {delegate_weights.get(delegate, '0')})"
            )
        else:
            print(f"  {region}: Could not find second-highest endorsement")

    # Sort by lastupdate (earliest first) - need to convert back to compare
    results.sort(
        key=lambda x: sum(
            int(part) * mult
            for part, mult in zip(x["lastupdate"].split(":"), [3600, 60, 1])
        )
    )

    # Write to CSV
    print(f"\nWriting results to {OUTPUT_FILE}...")
    with open(OUTPUT_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f, fieldnames=["region", "nation", "gap", "lastupdate", "weight"]
        )
        writer.writeheader()
        writer.writerows(results)

    print(f"Done! Processed {len(results)} regions.")


if __name__ == "__main__":
    main()
