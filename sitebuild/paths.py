"""The site's pages, addresses, and folder paths, kept apart so generator modules import them without cycles (#252)."""

from pathlib import Path

TEMPLATES = Path(__file__).parent / "templates"
STATIC = Path(__file__).parent / "static"
"""Files served as they are, under /static/. The type is inside each page, so the fonts' folder holds only
OFL.txt: the copyright notice and the SIL Open Font License, which the licence asks to travel with the fonts."""
DATA = Path(__file__).resolve().parent.parent / "site-data"

BOARD = "index.html"
DAYS = "days/index.html"
BOARD_DAY = "days/{board_day}/index.html"
BOARD_DAY_MORE = "days/{board_day}/more/index.html"
INITIAL_ROWS = 50
"""How many leading rows a board page renders inline; longer boards write ranks 51+ to `more-rows.json` and
`days/<board day>/more/index.html` (docs/adr/0011, AndrewGodlewsky/RisingRepos#387)."""
SUMMARY_BUCKETS = 256
"""Number of static hex-keyed JSON buckets under `/summaries/` so every repository's summary is written once and
fetched in a small chunk on row hover or open (AndrewGodlewsky/RisingRepos#387)."""
HOW_IT_WORKS = "how-it-works/index.html"
FOR_AGENTS = "for-agents/index.html"
ABOUT_PAGE = "about/index.html"
BASELINE = "baseline/index.html"
SEARCH = "search/index.html"
README_CARD = "readme-card/index.html"
LANGUAGES = "languages/index.html"
MONTH = "months/{month}/index.html"
TESTERS = "testers/index.html"
BASELINE_NAME = "Baseline"
"""The Baseline page's name, as the site's bar and the page's own strip show it: change it here to rename the page."""
NOT_FOUND = "404.html"
PILOT_ENDS: str | None = "2027-02-21"
"""The last day of the invited pilot of likes, which the page for testers states (#661, docs/adr/0014), or None when
there is no pilot. With None the build writes no page for testers, and no board runs the script for likes
or asks for any, so that the pilot can be switched off here alone. The pilot's service holds the same date in
its own settings, and closes after it."""
SHARE_IMAGE = "share.png"
"""A board day's share image, written beside its page (sitebuild/share.py)."""
SITE = "https://risingrepos.com"
"""The site's own address. A card and a canonical address name a page by its whole address, since what reads them,
a crawler or a search engine, reads them away from the page (#35). The preview's pages name the live site's too."""

OWNER_ADDRESS = "https://github.com/AndrewGodlewsky"
SOURCE_ADDRESS = OWNER_ADDRESS + "/rising-repos-site"
"""The owner's GitHub account and this repository, which the About page names and takes messages through (#846)."""

PAGES = {
    BOARD: "latest.html",
    DAYS: "days.html",
    BOARD_DAY: "board.html",
    BOARD_DAY_MORE: "board-more.html",
    HOW_IT_WORKS: "how-it-works.html",
    FOR_AGENTS: "for-agents.html",
    ABOUT_PAGE: "about.html",
    BASELINE: "baseline.html",
    SEARCH: "search.html",
    README_CARD: "readme-card.html",
    LANGUAGES: "languages.html",
    MONTH: "month.html",
    TESTERS: "testers.html",
    NOT_FOUND: "not-found.html",
}
"""Each page the build writes, by its path in the site, and the template in templates/ that renders it.

- `BOARD`, the site's root, is the newest board day's board. It is the one page that states its board day in the
  data contract's two meta tags, which latest.html adds to board.html, so whatever reads them reads the root.
- `DAYS` lists every board day, newest first.
- `BOARD_DAY` is written once for each board day in the index, the newest included, so that each board day keeps
  one address however many come after it.
- `HOW_IT_WORKS` draws how the boards are ranked as one flow diagram of the checks a repository goes through, for
  the formula `DESCRIBED_FORMULA` names, with the newest board's star bands, and says what the site is set in (#214).
- `ABOUT_PAGE` says who runs the site, how to reach them, and what it keeps about a visit (#846).
- `BASELINE` draws each repository on the newest board by its usual pace against its recent pace, and lists them.
- `README_CARD` lets a reader preview a repository's card and copy the Markdown for its README (#333).
- `LANGUAGES` draws how many repositories of each language were on each board of the last 30 days,
  with each one's count on the newest board and its change from the board a week before (#310).
- `MONTH` is written once for each month that is over, as `2026-10`: the repositories on the most of its boards,
  and the five languages with the most repositories that month (#320). History links each one.
- `TESTERS` tells an invited tester what the pilot keeps, and leads on to the sign-in (#661). It is written only while
  there is a pilot (`PILOT_ENDS`), and no page links to it: the owner sends its address to the people invited.
- Every page links to the list, to Baseline, to Languages, and to How it works from the site's bar.
- Cloudflare Pages answers an address that holds no page with `NOT_FOUND` and the status 404. A site with no
  404.html at its root is taken for a single-page app, and every such address gets the root page and the
  status 200.

page.html names the templates whose pages carry the notice of an old board. Pages such as the README card
builder hold no board for the notice to hide (#333).
"""

DESCRIBED_FORMULA = 3
"""The version of the scoring formula that how-it-works.html describes. Its page says so, and says plainly when the
newest board was ranked by another, so that a new formula in RisingRepos never leaves the page describing the wrong
one unnoticed. That notice is all a new formula sets off, since a board day's file brings none of the formula's rules.
Which of the page's checks are this version's, written by hand from RisingRepos's code, and which are not is for
AGENTS.md, "How it works is written for one formula", to say. When RisingRepos raises the version, that section's
checks are redrawn and this raised in the same change (#214)."""


def board_day_page(day: str) -> str:
    """The path of a board day's own page: '2026-11-09' as 'days/2026-11-09/index.html'."""
    return BOARD_DAY.format(board_day=day)


def board_day_more_page(day: str) -> str:
    """The path of a split board day's continuation page: '2026-11-09' as 'days/2026-11-09/more/index.html'."""
    return BOARD_DAY_MORE.format(board_day=day)


def address(path: str) -> str:
    """A page's address on the site, from its path: 'days/index.html' as '/days/'."""
    return "/" + path.removesuffix("index.html")


def day_address(day: str) -> str:
    """The address of a board day's page: '2026-11-09' as '/days/2026-11-09/'."""
    return address(board_day_page(day))


def more_address(day: str) -> str:
    """The address of a split board day's continuation page: '2026-11-09' as '/days/2026-11-09/more/'."""
    return address(board_day_more_page(day))


def repositories_path(day: str) -> str:
    """The path of the GitHub ID and name of each repository on a board day's board (#662)."""
    return f"days/{day}/repositories.json"


def summary_bucket(github_id: int) -> str:
    """Two-character lowercase hex bucket for `github_id` under `/summaries/`."""
    return f"{github_id % SUMMARY_BUCKETS:02x}"


def summary_bucket_path(bucket: str) -> str:
    """Relative output path of a summary bucket JSON file."""
    return f"summaries/{bucket}.json"


def month_page(month: str) -> str:
    """The path of a month's own page: '2026-10' as 'months/2026-10/index.html'."""
    return MONTH.format(month=month)


def month_address(month: str) -> str:
    """The address of a month's page: '2026-10' as '/months/2026-10/'."""
    return address(month_page(month))
