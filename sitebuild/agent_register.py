"""What a reader can see on the site, set against what a visiting agent can get instead (#179, decided in #160).

A column, a filter, a section, and a page are each built for a reader. A later change that gives readers a new one is
reminded, by `tests/test_agent_register.py`, to give a visiting agent its counterpart in the agent route, or to write
why it has none. The route is each board's agent copy (#176), `/llms.txt` (#178), and the query service (#173), which
answers at /api/ from its own repository, AndrewGodlewsky/rising-repos-api, live since 27 November 2026. A filter that
searches or narrows the repositories has its counterpart in the service, which does the same across every repository
ever on a board, by a parameter that `/llms.txt` documents (#180).
"""

from sitebuild.formulas import FORMULAS

PACE_FIGURES = "agent copy: pace"
MONTH_COPY = "llms.txt: Boards as text"
LANGUAGE_COUNTS = (
    "none: its figures are counts of each board's rows by their language, which each row of the agent copy gives, so"
    " an agent counts them itself"
)
LANGUAGE_SHARES = (
    "none: a language's share of a board is its count over the board's rows, both of which an agent counts itself from"
    " the rows of the agent copy, each with its language"
)

REGISTER: dict[str, dict[str, str]] = {
    "column": {
        "Rank": "agent copy: rank",
        "Repository": "agent copy: full_name",
        "Description": "agent copy: description",
        "More on the repository": (
            "none: what a row opens on is drawn by the script from the board day's history.json and the repository's"
            " summary"
        ),
        "Language": "agent copy: language",
        "Stars gained on the board day": "agent copy: growth",
        "Stars a day over the last 2 days": "agent copy: growth",
        # A row's stars over the last 30 days, which took the place of its own pace (#477): the agent copy gives what
        # the line shows a reader in figures, what it gained over the days drawn. Since #487 it is headed as Languages
        # heads its count of the rows of the boards of the last 30 days, which the agent copy gives row by row for an
        # agent to count, so the one heading is named here once, by the board's counterpart.
        "Last 30 days": "agent copy: last_30_days",
        # Baseline's column of usual paces, headed in the words of the formula that ranked the board, so each
        # formula's heading is named here from its own words (#428).
        **{f"{formula.BASELINE_COLUMN}, a day": PACE_FIGURES for formula in FORMULAS},
        "Total stars": "agent copy: stars",
        # A tester's hearts (#663), which the script draws, and only in a browser that signed in to the pilot.
        "Like": "none: likes are private to an invited tester and the site's owner (docs/adr/0014)",
        "Recent, a day": PACE_FIGURES,
        "Growth": (
            "none: the multiple is the score that orders the board, and the agent copy gives the two paces it divides"
        ),
        # A month's page (#320), whose own agent copy, month.md and month.json, gives each as its `boards`, `best`
        # and `best_day`, and `stars`.
        "Boards": MONTH_COPY,
        "Best rank": MONTH_COPY,
        "Stars": MONTH_COPY,
        # Languages (#310), whose figures are counts of the rows of the boards of the last 30 days by their language.
        "Highest": LANGUAGE_COUNTS,
        "Newest board": LANGUAGE_COUNTS,
        # The change in each language's share in a week, in points, which took the place of its count's (#442). The
        # share itself stands under the count, in "Newest board".
        "Share in a week, points": LANGUAGE_SHARES,
        # Its leader (#375): the newest board's agent copy lists its rows by rank, each with its language.
        "Leading on the newest board": (
            "none: it is the first row of that language in the newest board's agent copy, which lists its rows by rank"
            " with each one's language"
        ),
    },
    "filter": {
        "kinds": "agent copy: new",
        "bands": "agent copy: stars",
        # History's Total and New (#721), two counts of each board's rows, each of which says whether it is new.
        "counts": "agent copy: new",
        "language": "query service: lang",
        # The Age menu (#387), which narrows a board by when each repository was created.
        "age": (
            "none: a repository's age is the time since GitHub created it, which GitHub's own API gives an agent for"
            " each full_name the agent copy lists"
        ),
        # The Ownership menu (#637), which narrows a board by whether an organisation or an individual owns each
        # repository.
        "owner": (
            "none: the dated daily files that /llms.txt names give owned_by_organisation for each row of a board, by"
            " which an agent narrows the rows itself"
        ),
        # The orders, "Biggest multiple first" among them (#445): a multiple is the recent pace over the usual one, the
        # two paces of the agent copy's `pace`. "Most forks gained" (#458) orders by the forks each row gained, which
        # the agent copy does not give, and the discovery catalogue gives for the newest board each repository was on.
        "sort": (
            "none: the agent copy lists the rows in rank order with each row's gain, stars, earlier boards, and the two"
            " paces its multiple divides, which an agent orders by itself; it gives no row's forks, which"
            " /catalogue/index.json and its parts give as recent_forks for the newest board each repository was on"
        ),
        "q": "query service: q",
        "day-q": "query service: q",
        "find": "query service: q",
        # Languages' filter, its "Show all" (#652), and its "On the newest board" (#770), over the same list of the
        # languages its counts give.
        "languages-find": LANGUAGE_COUNTS,
        "languages-all": LANGUAGE_COUNTS,
        "languages-newest": LANGUAGE_COUNTS,
        "archive-q": "query service: q",
        "archive-lang": "query service: lang",
        "archive-since": "query service: since",
        "archive-band": "query service: band",
        "archive-license": "query service: license",
        "archive-age": "query service: age",
        "archive-best": "query service: best",
        "archive-appearances": "query service: appearances",
        "archive-order": "query service: order",
        "archive-topics": "query service: topic, graph",
        "topic-words": "query service: topic",
        "card-repo": "agent copy: full_name",
        "layout": (
            "none: the cards lay out the same rows, in the same order, that the agent copy lists, so a layout is"
            " the reader's alone"
        ),
    },
    # The sections beside a board (#619), each the list of its repositories in the board's JSON (#621).
    "section": {
        "Climbing steadily": "agent copy: climbing",
        "Just launched": "agent copy: launches",
    },
    "page": {
        "index.html": "llms.txt: Boards as text",
        "days/index.html": "llms.txt: Boards as text",
        "days/{board_day}/index.html": "llms.txt: Boards as text",
        "days/{board_day}/more/index.html": "llms.txt: Boards as text",
        "months/{month}/index.html": "llms.txt: Boards as text",
        "search/index.html": "llms.txt: Search every repository",
        "readme-card/index.html": (
            "none: the builder gives readers Markdown for their README. An agent can read the repository's name"
            " and rank from each board's agent copy (#333)"
        ),
        "testers/index.html": (
            "none: it is where an invited person signs in, whose likes are private to that person and the owner"
            " (docs/adr/0014)"
        ),
        "how-it-works/index.html": "llms.txt: More",
        "for-agents/index.html": "llms.txt: More",
        "about/index.html": "llms.txt: More",
        "baseline/index.html": (
            "none: its figures are the pace that each row of the agent copy gives. A repository's growth is about the"
            " second figure of that pace over the first, which are both rounded, and the strip over the chart counts"
            " those (#772)"
        ),
        "languages/index.html": LANGUAGE_COUNTS,
        "404.html": (
            "none: it answers an address that holds no page. What it says at a board day's, that its board is not out"
            " yet, that none was published, or that boards start on the first board day, an agent reads from the"
            " first and the newest board day that llms.txt names, and from History's list of every board day (#411)"
        ),
    },
}
"""What a reader sees, by its kind, each with its counterpart for an agent: `agent copy: <field>` of a row of a board's
JSON, or `agent copy: <field>, <field>` for a control that reads two, `query service: <parameter>` for a parameter of
its search that `/llms.txt` names, `llms.txt: <section>`, or `none: <reason>`. A column is named by its heading, a
filter by the `id` of its control, a section beside a board by its heading, whose counterpart is a list of the JSON
itself and not a field of a row, and a page by its path in `PAGES`."""
