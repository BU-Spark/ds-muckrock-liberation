"""Download annual reports (all 32 tables, with components) from the foia.gov API.

The key (free from api.data.gov) comes from the FOIA_API_KEY environment variable (GitHub Actions) or
~/.foia_api_key (a local run); it is never written to a file.
One gzip JSON per report: <out dir>/<year>/<agency>_<year>_<first 8 characters of the id>.json.gz, and the list of
all reports in <out dir>/_index.json. Reports already downloaded are skipped, so the script can be stopped and run again.

Usage: python download_api_annual.py <report_data_map.json> <out dir> [year ...]   (no year: FY2008-FY2025)
"""
import gzip
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import urllib.parse
import urllib.request

BASE = "https://api.foia.gov/api"
PAUSE = 3.7  # seconds between request starts: about 970 an hour, under the limit of 1,000
WORKERS = 3  # a request takes a few seconds, so a few run at once to use the limit
_lock = threading.Lock()
_next = [0.0]
_key = []


def key():
    if not _key:
        path = os.path.expanduser("~/.foia_api_key")
        k = os.environ.get("FOIA_API_KEY") or (open(path).read() if os.path.exists(path) else "")
        if not k.strip():
            sys.exit("No foia.gov API key: set FOIA_API_KEY (on GitHub, a repository secret) or write it to ~/.foia_api_key")
        _key.append(k.strip())
    return _key[0]


def pace():
    """One rate limit for all threads: wait for the shared next start time."""
    with _lock:
        now = time.time()
        wait = max(0.0, _next[0] - now)
        _next[0] = max(now, _next[0]) + PAUSE
    time.sleep(wait)


def get(url):
    for attempt in range(5):
        pace()
        try:
            req = urllib.request.Request(url, headers={"X-API-Key": key()})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.loads(r.read())
        except Exception as e:  # network error or rate limit: wait and try again
            print("  retry", attempt + 1, type(e).__name__, e, flush=True)
            time.sleep(60 * (attempt + 1))
    raise RuntimeError(f"failed: {url}")


def fetch_index(outdir):
    """The list of every report on foia.gov (all years): id, title, year, agency name and abbreviation."""
    os.makedirs(outdir, exist_ok=True)
    index_path = os.path.join(outdir, "_index.json")
    if os.path.exists(index_path):
        return json.load(open(index_path))
    index = []
    url = BASE + "/annual_foia_report?" + urllib.parse.urlencode({
        "include": "field_agency", "fields[annual_foia_report_data]": "title,field_foia_annual_report_yr,field_agency",
        "fields[agency]": "name,abbreviation", "page[limit]": 50})
    while url:
        d = get(url)
        ag = {x["id"]: x["attributes"] for x in d.get("included", []) if x["type"] == "agency"}
        for r in d["data"]:
            a = (r["relationships"].get("field_agency") or {}).get("data") or {}
            info = ag.get(a.get("id"), {})
            index.append({"id": r["id"], "title": r["attributes"].get("title"),
                          "year": str(r["attributes"].get("field_foia_annual_report_yr")),
                          "agency": info.get("name"), "abbr": info.get("abbreviation")})
        url = (d.get("links", {}).get("next") or {}).get("href")
        print("index", len(index), flush=True)
    json.dump(index, open(index_path, "w"), indent=1)
    return index


def download(map_path, outdir, index, years):
    """Download every report of the given years (strings, e.g. "2025")."""
    inc = []
    for g in json.load(open(map_path)):
        for x in g.get("includes", []):
            if x not in inc:
                inc.append(x)
    include = ",".join(["field_agency"] + inc)
    todo = [r for r in index if r["year"] in set(years)]

    def fetch(item):
        i, r = item
        safe = "".join(ch if ch.isalnum() else "-" for ch in (r["abbr"] or "NA"))
        path = os.path.join(outdir, r["year"], f"{safe}_{r['year']}_{r['id'][:8]}.json.gz")
        if os.path.exists(path):
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        d = get(f"{BASE}/annual_foia_report/{r['id']}?include={include}")
        with gzip.open(path + ".part", "wt", encoding="utf-8") as h:
            json.dump(d, h)
        os.replace(path + ".part", path)
        print(f"{i}/{len(todo)} {r['abbr']} {r['year']}", flush=True)

    with ThreadPoolExecutor(WORKERS) as ex:
        list(ex.map(fetch, enumerate(todo, 1)))
    print("downloaded", len(todo), "reports for", " ".join(sorted(set(years))), flush=True)


if __name__ == "__main__":
    map_path, outdir, *years = sys.argv[1:]
    download(map_path, outdir, fetch_index(outdir), years or [str(y) for y in range(2008, 2026)])
