"""Follow five public routes and compare their evidence with the published boards (#530), and ask the query service
the five searches it once missed (#618)."""

import json
import re
import time
from functools import cache
from html import unescape
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qsl, urljoin, urlsplit
from urllib.request import Request, urlopen

SITE = "https://risingrepos.com"
DAYS = Path(__file__).resolve().parents[1] / "site-data/boards/days"
PDFS = {820927427: "opendatalab/PDF-Extract-Kit", 579590292: "benjamin-awd/monopoly", 1258646291: "datalab-to/lift"}


@cache
def read(path):
    time.sleep(1)
    request = Request(SITE + path, headers={"User-Agent": "RisingReposBenchmark/1.0"})
    with urlopen(request, timeout=15) as response:
        return response.read().decode()


def address(url):
    parts = urlsplit(url)
    return parts.scheme, parts.netloc, parts.path, sorted(parse_qsl(parts.query, keep_blank_values=True))


def follow(get, *route):
    path = "/"
    body = get(path)
    for target in route:
        links = re.findall(r'<a\b[^>]*\bhref="([^"]+)"', body)
        if not any(address(urljoin(SITE + path, unescape(link))) == address(SITE + target) for link in links):
            raise ValueError(f"missing link from {path} to {target}")
        path = target
        body = get(path)
    return body


def check_rust(get, board):
    page = follow(get, "/for-agents/", "/latest.md")
    if f"Published {board['published_at']}." not in page:
        raise ValueError(f"expected the {board['board_day']} board, check the checkout and live publication")
    expected = [(r["rank"], r["full_name"], r["stars"]) for r in board["rows"] if r.get("language") == "Rust"][:5]
    found = []
    part = 1
    while True:
        found.extend(re.findall(r"^(\d+)\. (\S+) \| Rust \| [^|]*\| stars ([\d,]+) \|", page, re.M))
        part += 1
        path = f"/days/{board['board_day']}/board-{part}.md"
        if len(found) >= len(expected) or f"Next: {SITE}{path}" not in page:
            break
        page = get(path)
    actual = [(int(rank), name, int(stars.replace(",", ""))) for rank, name, stars in found[:5]]
    if not expected or actual != expected:
        raise ValueError(f"expected {expected}, found {actual}")


def profile_names(results):
    """The repositories a page of results links a profile for, in its order."""
    return re.findall(rf'<a href="{re.escape(SITE)}/api/profile/\d+\?format=html">([^<]+)</a>', results)


def matches(results):
    """How many repositories a page of results says matched."""
    found = re.search(r"([\d,]+) repositor(?:y|ies) · page", results)
    if not found:
        raise ValueError("missing the count of matches")
    return int(found.group(1).replace(",", ""))


def check_ahead(results, first, later):
    """`first` is on the page, and `later`, if it is there too, comes after it."""
    names = profile_names(results)
    if first not in names:
        raise ValueError(f"missing profile link for {first}")
    if later in names and names.index(later) < names.index(first):
        raise ValueError(f"{later} is listed before {first}")


def check_best(profile, rank, day):
    path = f"/days/{day}/" + ("more/" if rank > 50 else "")
    if f'Best rank #{rank} · first reached on <a href="{SITE}{path}">{day}</a>' not in profile:
        raise ValueError(f"expected best rank #{rank} first reached on {day} with a link to {path}")


def benchmark(get, boards):
    latest = boards[-1]
    day = latest["board_day"]
    print(f"Rising Repos discovery v2 · {day}")

    def rust():
        check_rust(get, latest)

    def projects(route, names):
        results = follow(get, *route)
        for name in names:
            link = rf'<a href="{re.escape(SITE)}/api/profile/\d+\?format=html">{re.escape(name)}</a>'
            if not re.search(link, results):
                raise ValueError(f"missing profile link for {name}")

    def pdf():
        route = ("/for-agents/", "/api/discover?q=pdf+extraction&lang=Python&format=html")
        projects(route, PDFS.values())
        for key, name in PDFS.items():
            profile = follow(get, *route, f"/api/profile/{key}?format=html")
            if f"<h1>{name}</h1>" not in profile or "<p>Python ·" not in profile:
                raise ValueError(f"expected the Python profile for {name}")
            best = min((r["rank"], b["board_day"]) for b in boards for r in b["rows"] if r["github_id"] == key)
            check_best(profile, *best)

    def photos():
        route = ("/search/", "/api/discover?q=self-hosted+photo+album&format=html")
        projects(route, ["immich-app/immich", "LC044/TrailSnap"])

    def windows():
        route = ("/search/", "/api/discover?q=improving+Windows+performance&format=html")
        projects(
            route,
            [
                "Raphire/Win11Debloat",
                "flick9000/winscript",
                "itsfatduck/optimizerDuck",
                "farag2/Sophia-Script-for-Windows",
                "valleyofdoom/PC-Tuning",
            ],
        )

    def budget():
        route = (
            "/search/",
            "/api/topics?format=html",
            "/api/topics?q=Personal%20Finance&format=html",
            "/api/discover?topic=Personal%20Finance%20%3E%20Budget%20Apps&format=html",
        )
        projects(route, ["actualbudget/actual", "securo-finance/securo"])

    # The five searches that missed on 20 December 2026, asked of the service directly, since no page links them
    # (#618). Each passes on the evidence that the miss lacked.
    def answer(words, evidence):
        results = get(f"/api/discover?q={words}&format=html")
        if evidence not in results:
            raise ValueError(f"expected {evidence!r} for {words}")
        return results

    def typo():
        if matches(answer("postgress", "corrected to postgres")) == 0:
            raise ValueError("expected matches for postgress")

    def acronym():
        found = matches(answer("k8s+monitoring", "k8s via kubernetes"))
        if found <= 2:
            raise ValueError(f"expected more than the 2 matches of the miss, found {found}")

    def sibling():
        names = profile_names(get("/api/discover?q=postman+alternative&format=html"))
        for name in ("usebruno/bruno", "mountain-loop/yaak"):
            if name not in names:
                raise ValueError(f"missing profile link for {name}")

    def relaxed():
        results = answer("lightweight+notion+alternative+raspberry+pi", "Partial matches only")
        if "toeverything/AFFiNE" not in profile_names(results):
            raise ValueError("missing profile link for toeverything/AFFiNE")

    def compound():
        check_ahead(get("/api/discover?q=selfhosted+photo&format=html"), "immich-app/immich", "norish-recipes/norish")

    checks = [rust, windows, pdf, photos, budget, typo, acronym, sibling, relaxed, compound]
    passed = 0
    for check in checks:
        try:
            check()
        except ValueError as error:
            print(f"FAIL     {check.__name__}  {error}")
        except OSError as error:
            if isinstance(error, HTTPError) and error.code in {404, 410}:
                print(f"FAIL     {check.__name__}  {error.url}  {error}")
                continue
            print(f"BLOCKED  {check.__name__}  {error}")
            if isinstance(error, HTTPError) and error.code == 429:
                print("Rate limited. Stop here and try again later.")
                return 2
        else:
            print(f"PASS     {check.__name__}")
            passed += 1
    print(f"{passed}/{len(checks)} routes passed")
    return int(passed != len(checks))


if __name__ == "__main__":
    raise SystemExit(benchmark(read, [json.loads(p.read_bytes()) for p in sorted(DAYS.glob("*/daily.json"))]))
