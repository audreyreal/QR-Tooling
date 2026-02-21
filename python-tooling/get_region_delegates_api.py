import requests
import sys
import time
import xml.etree.ElementTree as ET
import os

# Configuration
USER_AGENT = "Sweeze/RegionDelegateFetcher v1.0 (contact: skipped)"
API_URL = "https://www.nationstates.net/cgi-bin/api.cgi"


def canonicalize(name):
    """Convert region/nation name to canonical format (lowercase, underscores)."""
    return name.lower().replace(" ", "_")


def make_request(url, params):
    """Make an API request with robust rate limiting."""
    # Add explicit version to prevent future breakage, though optional
    headers = {"User-Agent": USER_AGENT}

    while True:
        try:
            response = requests.get(url, params=params, headers=headers)
        except requests.exceptions.RequestException as e:
            print(f"Request failed: {e}", file=sys.stderr)
            time.sleep(5)
            continue

        # Handle Rate Limits
        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", 10))
            print(
                f"Rate limit exceeded (429). Waiting {retry_after} seconds...",
                file=sys.stderr,
            )
            time.sleep(retry_after)
            continue

        # Check remaining bucket
        # Default to 50 if header missing (safe fallback)
        remaining = int(response.headers.get("RateLimit-Remaining", 50))
        reset_time = int(response.headers.get("RateLimit-Reset", 30))

        # If running low, wait for reset
        # Using < 5 as recommended by docs to be safe
        if remaining < 5:
            sleep_time = reset_time
            print(
                f"Rate limit nearing exhaustion (Remaining: {remaining}). Waiting {sleep_time} seconds...",
                file=sys.stderr,
            )
            time.sleep(sleep_time)

        return response


def get_region_delegate(region_name):
    """Fetch the delegate for a specific region."""
    params = {"region": canonicalize(region_name), "q": "delegate"}

    response = make_request(API_URL, params)

    if response is None:
        return "Error"

    if response.status_code == 404:
        # Region not found
        return "Region Not Found"

    if response.status_code != 200:
        print(f"API Error {response.status_code}: {response.text}", file=sys.stderr)
        return f"Error {response.status_code}"

    try:
        root = ET.fromstring(response.content)
        # Use XPath .//DELEGATE to find it regardless of nesting structure
        delegate_elem = root.find(".//DELEGATE")
        if delegate_elem is not None:
            # "0" returned by API means no delegate
            if delegate_elem.text == "0":
                return "None"
            return delegate_elem.text
        return "None"
    except ET.ParseError:
        print(f"Error parsing XML for {region_name}", file=sys.stderr)
        return "Error"


def main():
    regions = []

    # Read regions from file or stderr
    if len(sys.argv) > 1:
        input_source = sys.argv[1]
        if os.path.exists(input_source):
            with open(input_source, "r", encoding="utf-8") as f:
                regions = [line.strip() for line in f if line.strip()]
        else:
            print(f"Error: File {input_source} not found.", file=sys.stderr)
            return
    elif not sys.stdin.isatty():
        regions = [line.strip() for line in sys.stdin if line.strip()]
    else:
        print(
            "Usage: python get_region_delegates_api.py <regions_list.txt>",
            file=sys.stderr,
        )
        print(
            "   Or: cat regions.txt | python get_region_delegates_api.py",
            file=sys.stderr,
        )
        return

    if not regions:
        print("No regions provided.", file=sys.stderr)
        return

    # Print Header (Removed as per request)
    # print("Region,Delegate")

    # total = len(regions)
    for i, region in enumerate(regions, 1):
        # Progress indicator removed
        # print(f"[{i}/{total}] Fetching delegate for: {region}", file=sys.stderr)

        delegate = get_region_delegate(region)
        print(delegate)

        # Flush stdout to ensure real-time piping works
        sys.stdout.flush()


if __name__ == "__main__":
    main()
