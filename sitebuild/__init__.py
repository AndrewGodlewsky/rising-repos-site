"""The site's generator: checks the data files against the data contract, then renders the site's pages.

Public helpers for paths, formatting, cross-board history, and charts live in their own modules (`paths`,
`formatting`, `history`, `charts`) and are re-exported here so existing callers and tests keep one entry point (#252).
"""

import base64
import hashlib
import json
import re
import shutil
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from functools import cache
from itertools import pairwise
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup

from sitebuild import agent_copy, crawl, game_development, icons, languages, months, repo_list, sections, share
from sitebuild.charts import TOP, _ticks, pace_chart
from sitebuild.contract import boards as read_boards
from sitebuild.contract import established as read_established
from sitebuild.contract import summaries_with_paths
from sitebuild.formatting import (
    MADE_LATE,
    MINUS,
    MONTHS,
    NEW_UNTOLD,
    SHORT_MONTHS,
    WEEKDAYS,
    at_a_glance,
    beside_figures,
    clock,
    daily_job,
    day_in_month,
    day_name,
    figure,
    forks_gained,
    gain_class,
    gained,
    holds,
    lacked_days,
    licence_label,
    listed,
    long_date,
    long_dates,
    made_late,
    missed_by_day,
    month_day,
    month_name,
    new_means,
    own_pace,
    partial_days,
    per_day,
    per_day_class,
    repositories,
    rounded,
    short_date,
    signed,
    star_run,
    stars_line,
    times,
    took,
    utc_time,
    why_none,
)
from sitebuild.formulas import formula_of
from sitebuild.history import (
    ABOUT,
    HISTORY_WINDOW,
    NEW_RAMP,
    RAMP,
    WINDOW,
    Band,
    History,
    ages,
    band_name,
    bands_of,
    before_words,
    biggest_day,
    calendar,
    comparable,
    facts,
    held_bands,
    history_file,
    month_words,
    more_rows_file,
    owners,
    summary_buckets,
)
from sitebuild.paths import (
    ABOUT_PAGE,
    BASELINE,
    BASELINE_NAME,
    BOARD,
    BOARD_DAY,
    BOARD_DAY_MORE,
    DATA,
    DAYS,
    DESCRIBED_FORMULA,
    FOR_AGENTS,
    HOW_IT_WORKS,
    INITIAL_ROWS,
    LANGUAGES,
    MONTH,
    NOT_FOUND,
    OWNER_ADDRESS,
    PAGES,
    PILOT_ENDS,
    README_CARD,
    SEARCH,
    SHARE_IMAGE,
    SITE,
    SOURCE_ADDRESS,
    STATIC,
    SUMMARY_BUCKETS,
    TEMPLATES,
    TESTERS,
    address,
    board_day_more_page,
    board_day_page,
    day_address,
    month_address,
    month_page,
    more_address,
    repositories_path,
    summary_bucket,
    summary_bucket_path,
)

__all__ = [
    "ABOUT",
    "ABOUT_PAGE",
    "BASELINE",
    "BASELINE_NAME",
    "BOARD",
    "BOARD_DAY",
    "BOARD_DAY_MORE",
    "DATA",
    "DAYS",
    "DESCRIBED_FORMULA",
    "FACES",
    "FONTS",
    "FOR_AGENTS",
    "HISTORY_WINDOW",
    "HOW_IT_WORKS",
    "INITIAL_ROWS",
    "LANGUAGES",
    "MADE_LATE",
    "MINUS",
    "MONTH",
    "MONTHS",
    "NEW_UNTOLD",
    "NOT_FOUND",
    "OWNER_ADDRESS",
    "PAGES",
    "PILOT_ENDS",
    "NEW_RAMP",
    "RAMP",
    "README_CARD",
    "SHARE_IMAGE",
    "SITE",
    "SOURCE_ADDRESS",
    "STATIC",
    "SUMMARY_BUCKETS",
    "TEMPLATES",
    "TESTERS",
    "TOP",
    "WEEKDAYS",
    "WINDOW",
    "Band",
    "History",
    "_ticks",
    "address",
    "band_name",
    "bands_of",
    "before_words",
    "biggest_day",
    "board_day_more_page",
    "board_day_page",
    "build",
    "calendar",
    "clock",
    "comparable",
    "daily_job",
    "day_address",
    "day_in_month",
    "day_name",
    "environment",
    "facts",
    "figure",
    "font_faces",
    "forks_gained",
    "formula_of",
    "gain_class",
    "gained",
    "held_bands",
    "history_file",
    "holds",
    "lacked_days",
    "licence_label",
    "listed",
    "long_date",
    "long_dates",
    "made_late",
    "month_address",
    "month_name",
    "month_page",
    "month_words",
    "more_address",
    "more_rows_file",
    "new_means",
    "own_pace",
    "pace_chart",
    "partial_days",
    "per_day",
    "per_day_class",
    "repositories",
    "rounded",
    "script_hash",
    "share_lines",
    "short_date",
    "signed",
    "star_run",
    "stars_line",
    "summary_bucket",
    "summary_bucket_path",
    "summary_buckets",
    "times",
    "took",
    "unquoted",
    "utc_time",
    "why_none",
]


LINE_MOST = 350
"""The most characters a row's line under its name holds: the most a repository's description may, as
site-data/contract/daily.schema.json says, so that a headline, which may run to 1,000, makes no page heavier than a
description made it (#487)."""


def shown_headline(headline: str) -> str:
    """A summary's headline as a row's line shows it: whole where it fits in `LINE_MOST` characters, and otherwise cut
    to one short of that and ended with an ellipsis, as RisingRepos ends a description it cut."""
    return headline if len(headline) <= LINE_MOST else headline[: LINE_MOST - 1] + "\N{HORIZONTAL ELLIPSIS}"


def share_lines(board: dict) -> list[share.Line]:
    """The lines of a board day's share image: its board day in words, and the full names of its first three rows,
    in the file's order (B1)."""
    return share.layout(long_date(board["board_day"]), [row["full_name"] for row in board["rows"][:3]])


FONTS = Path(__file__).parent / "fonts"
# Modified versions of IBM Plex Sans and IBM Plex Mono, renamed by sitebuild/fonts/subset.py.
FACES = [
    ("Rising Sans", 400, "rising-sans-400"),
    ("Rising Sans", 500, "rising-sans-500"),
    ("Rising Mono", 400, "rising-mono-400"),
    ("Rising Mono", 500, "rising-mono-500"),
]


@cache
def font_faces() -> Markup:
    """The four faces' @font-face rules, each file inside the page as a data: URI, so a page is one request
    and no font file is fetched or published. The files are sitebuild/fonts/subset.py's, cut to the site's own
    characters.

    A face inside the page is still ready a few milliseconds after the page is first drawn. Each face holds its
    text back until then, with `font-display: block`, and is not drawn in the fallback first. Drawn there and
    then again in its own face, a name near the end of its line took another number of lines, and every row under
    it moved."""
    rules = []
    for family, weight, name in FACES:
        data = base64.b64encode((FONTS / f"{name}.woff2").read_bytes()).decode("ascii")
        rules.append(
            f'@font-face {{ font-family: "{family}"; src: url(data:font/woff2;base64,{data}) format("woff2"); '
            f"font-weight: {weight}; font-display: block; }}"
        )
    return Markup("\n".join(rules))


TAG = re.compile(r"<[a-z][^<>]*>")
BARE = re.compile(r'(\s[a-z][a-z-]*)="([A-Za-z0-9_.:-]+)"(?!/)')  # not before "/>", which would join the value


def compact_css(text: str) -> Markup:
    """Drop blank lines and collapse multi-space indentation in rendered CSS to one space, preserving `@media`
    nesting and spacing inside declarations (AndrewGodlewsky/RisingRepos#374)."""
    return Markup(
        "\n".join((" " if line[:1].isspace() else "") + line.strip() for line in text.splitlines() if line.strip())
    )


def unquoted(page: str) -> str:
    """The page with the quotes taken off each attribute value in <body> that needs none: a value of
    letters, digits, and _ . : - only, which HTML reads the same with or without quotes, so the page's elements are
    exactly as before. Only the tags change, never text, and the head, with its policy, style, and script, is left as
    written. Each row repeats its attributes, so this cuts about 16 KB from a 274-row board, if only some 300 bytes
    gzipped."""
    head, body = page.split("<body>", 1)
    return head + "<body>" + TAG.sub(lambda tag: BARE.sub(r"\1=\2", tag.group(0)), body)


def script_hash(text: str) -> str:
    """How a Content-Security-Policy names an inline script of exactly `text`: 'sha256-' and its digest in base64."""
    return "sha256-" + base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")


def environment() -> Environment:
    """The templates, as the build renders them: every value escaped, an undefined name an error, and a line that
    holds only a tag or a comment left out whole. The notes on the stylesheet and the scripts are Jinja comments, so
    they stay in the templates and no page carries them."""
    return Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )


@cache
def _render_environment() -> Environment:
    """The configured Jinja2 environment, cached across builds in the same process so repeated builds in the test
    suite do not recompile every template (#253)."""
    templates = environment()
    templates.filters.update(
        long_date=long_date,
        new_means=new_means,
        long_dates=long_dates,
        short_date=short_date,
        day_in_month=day_in_month,
        month_name=month_name,
        last_day=months.last_day,
        month_day=month_day,
        missed_by_day=missed_by_day,
        utc_time=utc_time,
        clock=clock,
        took=took,
        listed=listed,
        thousands="{:,}".format,
        repositories=repositories,
        day_address=day_address,
        month_address=month_address,
        in_month=languages.in_month,
        per_day=per_day,
        gained=gained,
        gained_class=lambda row: gain_class(row.get("gained_1_day")),
        per_day_class=per_day_class,
        own_pace=own_pace,
        forks_gained=forks_gained,
        beside_figures=beside_figures,
        stars_line=stars_line,
        baseline_figure=lambda value: figure(value, 2),
        at_a_glance=at_a_glance,
        script_hash=lambda text: script_hash(str(text)),
        compact_css=compact_css,
    )
    return templates


def build(
    out: Path,
    *,
    data: Path = DATA,
    noindex: bool,
    share_images: bool = True,
    pilot_ends: str | None = PILOT_ENDS,
) -> None:
    """Check the data files in `data`, then write the site's pages into `out`, a folder that does not exist yet
    or is empty. Nothing is written when a file fails its check.

    With `noindex`, every page asks search engines not to index it. With `share_images` false, each board day's
    `share.png` is skipped, which lets tools that read only the HTML pages run faster (#253). Without `pilot_ends`,
    the last day of the testers' pilot, no page has any part of it (#661).
    """
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise FileExistsError(f"{out} already exists and is not an empty folder. Build into a new one.")
    boards = read_boards(data)
    repo_summaries, group_paths, described = summaries_with_paths(data)
    # The established repositories are checked before any page is written, and only the catalogue reads them (#612).
    established, established_summaries, established_described = read_established(data, repo_summaries)
    templates = _render_environment()
    # Each month that is over, whose page lists the repositories on the most of its boards (#320).
    found = months.months(boards)
    common = {
        "task_searches": agent_copy.TASK_SEARCHES,
        "card_designs": ("Summit", "Switchback", "Plain"),
        "newest": boards[0],
        "days_address": address(DAYS),
        "search_address": address(SEARCH),
        "readme_card_address": address(README_CARD),
        "languages_address": address(LANGUAGES),
        "how_address": address(HOW_IT_WORKS),
        "agents_address": address(FOR_AGENTS),
        "about_address": address(ABOUT_PAGE),
        "new_untold": NEW_UNTOLD,
        # The rules of the two sections beside a board, which How it works alone words (#619, #626).
        "climbing_rule": sections.CLIMBING,
        "launch_rule": sections.LAUNCHED,
        "noindex": noindex,
        "baseline_address": address(BASELINE),
        "baseline_name": BASELINE_NAME,
        "top": TOP,
        "pilot_ends": pilot_ends,
        "initial_rows": INITIAL_ROWS,
        "font_faces": font_faces(),
        "newest_month": found[0].month if found else None,
        # Each summarised repository's headline, by its id, which a row shows under its name in place of its own
        # description (#487).
        "headlines": {github_id: shown_headline(summary["headline"]) for github_id, summary in repo_summaries.items()},
    }
    history = History(boards)
    details = {**described, **established_described}
    catalogue = {**repo_summaries, **established_summaries}
    games = game_development.add_topics(history.by_id, catalogue, details, group_paths)
    guide = agent_copy.guide(boards, history)
    # Each template is told its own name, which page.html reads to decide whether the page carries the notice.
    pages = {
        written: templates.get_template(PAGES[page]).render(
            **context, **common, **guide, site=SITE, **_card(written, page, context, boards[0]), template=PAGES[page]
        )
        for written, page, context in _pages(boards, history, found, repo_summaries, group_paths, catalogue, games)
        if page != TESTERS or pilot_ends
    }
    for path, page in pages.items():
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_text(unquoted(page), encoding="utf-8", newline="\n")
    shutil.copytree(STATIC, out / "static")
    icons.write(out)
    # Each board day's share image, which a link's card shows, its history.json (prefetched on row hover, touch, focus,
    # or opening), any split tail rows, and shared summary buckets. Share images are drawn in parallel because Pillow
    # releases the GIL while encoding PNGs (#253); layouts are computed upfront so the cached FreeType font objects
    # stay on the main thread.
    if share_images:
        planned = [(out / board_day_page(board["board_day"]), share.render(share_lines(board))) for board in boards]

        def write_share(item: tuple[Path, object]) -> None:
            page, image = item
            page.with_name(SHARE_IMAGE).write_bytes(share.encode(image))

        with ThreadPoolExecutor() as pool:
            list(pool.map(write_share, planned))
    for number, board in enumerate(boards):
        if board["rows"]:
            day_dir = (out / board_day_page(board["board_day"])).parent
            (day_dir / "history.json").write_text(
                json.dumps(
                    history_file(boards, history, number, summaries=repo_summaries, described=described),
                    separators=(",", ":"),
                ),
                encoding="utf-8",
            )
            # What the pilot's service holds a like to: the repositories on this board, by GitHub ID, under the
            # names the board gives them (#662). Both are in the catalogue already.
            (out / repositories_path(board["board_day"])).write_text(
                json.dumps(
                    {
                        "board_day": board["board_day"],
                        "repositories": [[row["github_id"], row["full_name"]] for row in board["rows"]],
                    },
                    separators=(",", ":"),
                ),
                encoding="utf-8",
            )
            if len(board["rows"]) > INITIAL_ROWS:
                (day_dir / "more-rows.json").write_text(
                    json.dumps(
                        more_rows_file(boards, history, number, headlines=common["headlines"]), separators=(",", ":")
                    ),
                    encoding="utf-8",
                )
    if repo_summaries:
        for bucket, payload in summary_buckets(repo_summaries).items():
            target = out / summary_bucket_path(bucket)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    # What crawlers and feed readers read: the sitemap, robots.txt (#170), and the Atom feed (#243).
    (out / "sitemap.xml").write_text(crawl.sitemap(boards, found), encoding="utf-8", newline="\n")
    (out / "robots.txt").write_text(crawl.robots(noindex=noindex), encoding="utf-8", newline="\n")
    (out / "feed.xml").write_text(crawl.atom_feed(boards, found), encoding="utf-8", newline="\n")
    # What a visiting agent reads: each board again, as text and as JSON (#176).
    for path, text in agent_copy.copies(boards, history).items():
        (out / path).write_text(text, encoding="utf-8", newline="\n")
    # And each month that is over, as text and as JSON beside its page (#320).
    for path, text in months.copies(found).items():
        (out / path).write_text(text, encoding="utf-8", newline="\n")
    # What the query service reads: every repository that has been on a board, with its history (#177), and the
    # catalogue it searches, split into bounded parts under `/catalogue/` so no file approaches Cloudflare Pages'
    # 25 MiB limit (#612, #647).
    (out / "repos.tsv").write_text(repo_list.repo_list(boards), encoding="utf-8", newline="\n")
    for path, text in repo_list.catalogue_parts(
        boards,
        catalogue,
        details,
        established,
    ).items():
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8", newline="\n")
    # What a visiting agent finds first, and what tells it the above is there (#178).
    # The file is plain text, so the templates' escaping, which would turn each apostrophe into an entity, is
    # not wanted: every value of the guide is the build's own fixed words, and no repository's owner wrote any of
    # them. A template may not switch the escaping off (P5), so each value is marked as safe for this one render.
    plain = {
        key: [Markup(v) for v in value] if isinstance(value, list) else Markup(value) for key, value in guide.items()
    }
    llms = templates.get_template("llms.txt").render(**common, site=SITE, **plain)
    (out / "llms.txt").write_text(llms, encoding="utf-8", newline="\n")


def _card(written: str, page: str, context: dict, newest: dict) -> dict:
    """What a page's card and canonical address name, by the page's kind, and never by whether it is given a board:
    Baseline is given the newest. Every page names its own address as canonical, the root among them, and the page
    for an address that holds none has no address of its own. The root once named the newest board day's page, which
    shows the same board (#35); but the root is the address that links from outside the site point at, and the
    sitemap lists it, so it names itself and keeps a place in search indexes of its own, while each board day's page
    keeps its own for good (#313). A board day's page names its own share image, and every other page the newest
    board day's.

    Three kinds of page ask search engines to leave them out of their indexes, and the sitemap leaves them out too
    (#679). A board day's page whose board holds no row is a bare page to a crawler, and stays for readers as the
    record of that day. A board's continuation page lists ranks past the first `INITIAL_ROWS` for readers with
    scripts off (P3): its rows are the board day's, so its links are followed while the page itself is not indexed.
    The page for testers is for the people sent to it, and is left out too (#661).
    The root is left alone even when the newest board is empty, since it is the address links from outside point at.
    """
    day = context["board"]["board_day"] if page in (BOARD, BOARD_DAY, BOARD_DAY_MORE) else newest["board_day"]
    own = {NOT_FOUND: None}.get(page, address(written))
    robots = None
    if page in (BOARD_DAY_MORE, TESTERS):
        robots = "noindex, follow"
    elif page == BOARD_DAY and not context["board"]["rows"]:
        robots = "noindex"
    return {
        "robots": robots,
        "canonical": own and SITE + own,
        "share_image": SITE + day_address(day) + SHARE_IMAGE,
        "share_size": (share.WIDTH, share.HEIGHT),
    }


def _pages(
    boards: list[dict],
    history: History,
    found: list[months.Month],
    summaries: dict[int, dict],
    group_paths: dict[str, str],
    catalogue: dict[int, dict],
    games: dict[str, int],
) -> Iterator[tuple[str, str, dict]]:
    """Each page the build writes: its path in the site, its entry in `PAGES`, and what its template is given.
    `found` is each month that is over, newest first, which History links and which has a page of its own."""
    yield BOARD, BOARD, _beside(boards, 0, history)
    for number, board in enumerate(boards):
        context = _beside(boards, number, history)
        yield board_day_page(board["board_day"]), BOARD_DAY, context
        if len(board["rows"]) > INITIAL_ROWS:
            yield board_day_more_page(board["board_day"]), BOARD_DAY_MORE, context
    cal = calendar(boards, history)
    yield (
        DAYS,
        DAYS,
        {
            "boards": boards,
            "calendar": cal,
            "years": sorted({month["month"][:4] for month in cal}, reverse=True),
            "ramp": RAMP,
            "new_ramp": NEW_RAMP,
            "month_pages": {month.month for month in found},
        },
    )
    for month in found:
        yield (
            month_page(month.month),
            MONTH,
            {
                "month": month,
                "opening": months.opening(month),
                "description": months.description(month),
                "leading": month.standings[: months.LEADING],
                "new": month.new[: months.LEADING],
            },
        )
    # Breaks out, How it works' worked example, has 4,200 stars, and its readout names the newest board's band for
    # them as a row's facts do, by `band_name` (C17, #223). A file from before the star bands gives none to name.
    bands = bands_of(boards[0])
    yield (
        HOW_IT_WORKS,
        HOW_IT_WORKS,
        {
            "described": DESCRIBED_FORMULA,
            "bands": bands,
            # Just found, the example a reader can follow onto the board with no count before its recent days, has
            # 420 stars on the board day, and its band is named the same way (#428).
            "breakout_band": band_name(bands, 4200) if bands else None,
            "found_band": band_name(bands, 420) if bands else None,
        },
    )
    yield FOR_AGENTS, FOR_AGENTS, {}
    yield ABOUT_PAGE, ABOUT_PAGE, {"owner_address": OWNER_ADDRESS, "source_address": SOURCE_ADDRESS}
    # Baseline is worded by the formula that ranked the newest board, as its rows are (#428).
    yield (
        BASELINE,
        BASELINE,
        {"board": boards[0], "formula": formula_of(boards[0]), "chart": pace_chart(boards[0]["rows"])},
    )
    # How many repositories of each language were on each board of the last 30 days (#310), and how many of the
    # languages show until a reader asks for the rest (#652).
    counted = languages.languages(boards)
    yield LANGUAGES, LANGUAGES, {"counted": counted, "days": languages.DAYS, "most": languages.SHOWN}
    yield (
        SEARCH,
        SEARCH,
        {
            "earlier_names": history.earlier_names(),
            "archive_size": len(history.first),
            "opening": repo_list.search_opening(boards, catalogue),
            "subjects": repo_list.starting_subjects(history.first, summaries),
            "topic_ids": repo_list.topic_ids(history.first, catalogue, group_paths | game_development.PATHS),
            "game_counts": games,
            "game_subject": game_development.SUBJECT,
            "topic_pairs": repo_list.topic_pairs(history.by_id, summaries, group_paths),
            "archive_bands": list(dict.fromkeys(band.label for board in boards for band in bands_of(board))),
            "licences": {
                code: licence_label(code)
                for code in sorted({row["license"] for board in boards for row in board["rows"] if row.get("license")})
            },
            "languages": sorted(
                {row["language"] for board in boards for row in board["rows"] if row.get("language")},
                key=str.casefold,
            ),
            "short_months": " ".join(SHORT_MONTHS),
        },
    )
    yield README_CARD, README_CARD, {}
    yield TESTERS, TESTERS, {}
    yield NOT_FOUND, NOT_FOUND, _missing(boards)


def _missing(boards: list[dict]) -> dict:
    """What the page for an address that holds none is given, so that at a board day's address that holds no page
    it can say why, and link the board nearest the day (#411): the day after the newest board, whose board is not
    out yet, and the first day later than that; each day between two boards that has none, with the board before it
    and the one after; and the first board, and the day before it. The page writes a message for
    each, hidden, and its script shows the one whose days hold the address's day. The script only compares the day
    with these, and the build writes every word, so no board day enters the script's text (P1) and the address's
    day never enters the page (P22)."""
    one = timedelta(days=1)
    newest, first = (date.fromisoformat(board["board_day"]) for board in (boards[0], boards[-1]))
    gaps = []
    for after, before in pairwise(boards):
        day = date.fromisoformat(before["board_day"]) + one
        while day.isoformat() < after["board_day"]:
            gaps.append({"day": day.isoformat(), "before": before, "after": after})
            day += one
    return {
        "next_day": (newest + one).isoformat(),
        "later": (newest + 2 * one).isoformat(),
        "gaps": gaps,
        "first": boards[-1],
        "before_first": (first - one).isoformat(),
    }


def _beside(boards: list[dict], number: int, history: History) -> dict:
    """What a board's page is given: the board, what it says about the bands it holds back, the days its ranking
    lacked, why it lists no row when it lists none, its partial days, the day's update, whether it was made after its
    day, the board days before it and after it, when there are, its rows' ages for the Age menu (#387) and
    owners for the Ownership menu (#637), its rows' languages and how many give none, each with its count, for the
    Language menu (#457), the formula whose words its rows take, which is the one its file names (#428), and the two
    sections its file lists beside the board (#619)."""
    board = boards[number]
    lacked = lacked_days(board)
    held = holds(board)
    bands = bands_of(board)
    marks, offered = ages(board)
    owner_marks, owned = owners(board)
    return {
        "board": board,
        "held": held,
        "lacked": lacked,
        "why_none": why_none(board, lacked),
        "partial": partial_days(board, lacked),
        "job": daily_job(board),
        "late": made_late(board),
        "before": boards[number + 1] if number + 1 < len(boards) else None,
        "after": boards[number - 1] if number > 0 else None,
        "history_address": day_address(board["board_day"]) + "history.json",
        "more_rows_address": (
            day_address(board["board_day"]) + "more-rows.json" if len(board["rows"]) > INITIAL_ROWS else None
        ),
        "more_page_address": more_address(board["board_day"]) if len(board["rows"]) > INITIAL_ROWS else None,
        "languages": languages.on_board(board),
        "history": history.rows(number),
        "bands": bands,
        "held_bands": held_bands(board, bands),
        "age_marks": marks,
        "ages": offered,
        "owner_marks": owner_marks,
        "owners": owned,
        "formula": formula_of(board),
        # The two sections beside the board (AndrewGodlewsky/RisingRepos#505, #619), each listed apart from the rows.
        "sections": sections.beside(board),
    }
