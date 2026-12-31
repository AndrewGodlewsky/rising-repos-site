"""The lines under a board's filter when an age or an owner is chosen beside another filter or a search (#798).

Alone, an age or an owner is said with its count of the whole board: "Only repositories under 3 months old: 186 of
375." Beside New, a star band, a language, a search, or each other, two such counts stood over the three rows left, and
the filter looked broken. So one count of what they all leave is said first, and then the age and the owner with their
buttons and no count of their own.

What is drawn, and where, is for a browser to say, so these open the boards of `tests/test_owner_menu.py`, whose newest
has ten rows, in the Chrome the machine already has. A longer board shows what is said while its later rows load.
"""

import itertools
import unittest
from urllib.parse import parse_qs, urlencode, urlparse

from helpers import BuildTest, read_json, write_json
from test_age_menu import AGES, BANDS, FACTS, MOVE, NEWEST, write_boards, written
from test_colour import contrast
from test_owner_menu import NO_OWNER, OWNERS, Browsing, write_owned_boards
from test_page_weight import typical_rows
from test_star_bands_on_a_phone import BANDS as STAR_BANDS

from sitebuild import board_day_page

NO_AGE = "2026-11-06"
"""A board day whose rows name their owners and not when they were made, so that it offers the Ownership menu alone."""

HELD = STAR_BANDS[0]
"""The band of the fewest stars, in which the newest board has no row, and which that older board holds back."""

ALONE = {
    "age": "Only repositories under a year old: 4 of 10. Show any age",
    "owner": "Only repositories owned by an individual: 5 of 10. Show every owner",
}
"""How the newest board says one choice of each menu, `?age=1y` and `?owner=person`, when nothing else is chosen."""

BESIDE = {"age": "Age: under a year old. Show any age", "owner": "Owner: an individual. Show every owner"}
"""How it says the same two after the one count."""

SAID = """() => {
  const drawn = (element) => element && element.getClientRects().length;
  return ["together", "age-note", "owner-note"].map((id) => document.getElementById(id)).filter(drawn)
    .map((line) => line.innerText.replace(/\\s+/g, " ").trim());
}"""
"""What each line under the filter says, of those that are drawn, in the page's order."""

SHOWN = """() => [...document.querySelectorAll("table.chart > tbody > tr")].filter((row) => !row.hidden).length"""

PLACES = """() => {
  const box = (element) => {
    const at = element.getBoundingClientRect();
    return [at.left, at.top + scrollY, at.width, at.height].map((figure) => Math.round(figure * 10) / 10);
  };
  return {
    parts: [...document.querySelectorAll("#narrowing > p")].filter((p) => p.getClientRects().length).map(box),
    board: box(document.querySelector("section.board > :is(#none-shown:not([hidden]), table.chart)"))[1],
    over: document.documentElement.scrollWidth - innerWidth,
  };
}"""
"""The box of each line under the filter, the top of what follows them, and how far the page reaches past the window."""

BEFORE_THE_SCRIPT = f"""document.addEventListener("DOMContentLoaded", () => {{
  queueMicrotask(() => {{ window.drawnFirst = [({SAID})(), ({PLACES})()]; }});
}}, {{ once: true }});"""
"""Run before the page's own script, so that its listener is the first the parsed page calls: what the lines say, and
where they lie, before the board's script has read the address. A page parsed in one task tells its observers of what
it holds only as the listener returns, and before the next listener, so what they do is waited for."""

COUNTED = """(count) => {
  const line = document.getElementById("together");
  line.querySelector("strong").textContent = count + " of 10";
  line.classList.toggle("one", count === 1);
}"""
"""Write a count of the newest board's ten rows as the board's script does."""

INKS = """() => [...document.querySelectorAll("#narrowing > p")].filter((p) => p.getClientRects().length)
  .flatMap((line) => [line, ...line.querySelectorAll("strong, button")])
  .filter((part) => part.getClientRects().length)
  .map((part) => [part.textContent.trim(), getComputedStyle(part).color])"""
"""The ink of each part that is drawn of the lines under the filter."""


def count_of(chosen: dict[str, str], facts: list[dict], bands: list[dict]) -> int:
    """How many of the newest board's rows every filter of the view `chosen` lets by, from what the page as built says
    of each row and the ranks each age and each owner has."""

    def band_of(stars: int) -> str:
        return next(band["word"] for band in bands if band["below"] is None or stars < band["below"])

    return sum(
        ("age" not in chosen or row["rank"] in AGES[chosen["age"]])
        and ("owner" not in chosen or row["rank"] in OWNERS[chosen["owner"]])
        and ("show" not in chosen or row["fresh"])
        and ("band" not in chosen or band_of(row["stars"]) == chosen["band"])
        and ("lang" not in chosen or row["language"] == chosen["lang"])
        and ("q" not in chosen or chosen["q"] in row["words"])
        for row in facts
    )


class OnTheNewestBoard(Browsing):
    @classmethod
    def setUpClass(cls):
        """The boards of `tests/test_owner_menu.py`, and one more, the oldest, that offers the Ownership menu alone, no
        New, since no board is before it, and not the lowest band, which it holds back."""

        def write(test: BuildTest) -> None:
            write_owned_boards(test)
            newest = read_json(test.board_file(NEWEST))
            test.board_file(NO_AGE).parent.mkdir(parents=True, exist_ok=True)
            at = "2026-11-07T00:41:07Z"
            old = {**newest, "board_day": NO_AGE, "published_at": at, "daily_job_started_at": at}
            old |= {"state": "held", "holds": [HELD], "missed_stars": [HELD]}
            rows = [{**row, "created_at": None} for row in newest["rows"]]
            write_json(test.board_file(NO_AGE), {**old, "rows": rows})
            index = read_json(test.index)
            entry = {"board_day": NO_AGE, "row_count": len(rows)}
            write_json(test.index, {**index, "board_days": [*index["board_days"], entry]})

        cls.serve(write)

    def views(self, page) -> list[tuple[dict[str, str], int]]:
        """Every mix of a filter's one choice and none, but for those with no age and no owner, and how many rows each
        leaves."""
        facts, bands = page.evaluate(FACTS), page.evaluate(BANDS)
        band = next(band["word"] for band in bands if band["below"] is None or facts[0]["stars"] < band["below"])
        values = {
            "age": ["", "1y"],
            "owner": ["", "person"],
            "show": ["", "new"],
            "band": ["", band],
            "lang": ["", next(row["language"] for row in facts if row["language"])],
            "q": ["", facts[2]["words"].split()[0], "held-by-no-row"],
        }
        mixes = [dict(zip(values, chosen, strict=True)) for chosen in itertools.product(*values.values())]
        views = [{name: word for name, word in mix.items() if word} for mix in mixes if mix["age"] or mix["owner"]]
        return [(view, count_of(view, facts, bands)) for view in views]

    def test_beside_another_filter_one_count_of_the_rows_left_stands_before_the_age_and_the_owner(self):
        page = self.open()
        views = self.views(page)
        self.assertLess(3, len({count for _, count in views}), "too few different counts to tell them apart")
        self.assertIn(0, {count for _, count in views})
        for view, count in views:
            with self.subTest(**view):
                page.evaluate(MOVE, "?" + urlencode(view))
                self.assertEqual(page.evaluate(SHOWN), count)
                match = "matches" if count == 1 else "match"
                said = [f"{count} of 10 {match} all active filters."] + [
                    BESIDE[name] for name in BESIDE if name in view
                ]
                (first, *others) = view
                self.assertEqual(page.evaluate(SAID), said if others else [ALONE[first]])

    def test_each_control_changes_the_count_as_a_reader_uses_it(self):
        page = self.open()
        words = page.evaluate(FACTS)[2]["words"].split()[0]
        steps = (
            lambda: page.select_option("#age", "1y"),
            lambda: page.select_option("#owner", "person"),
            lambda: page.click('#kinds [data-kind="new"]'),
            lambda: page.select_option("#language", index=1),
            lambda: page.select_option("#language", ""),
            lambda: page.fill("#day-q", words),
            lambda: page.fill("#day-q", "held-by-no-row"),
            lambda: page.fill("#day-q", ""),
            lambda: (page.click("#band-toggle"), page.click("#band-grid button[data-below]:not([hidden])")),
        )
        for number, step in enumerate(steps):
            step()
            with self.subTest(step=number):
                said = page.evaluate(SAID)
                left = page.evaluate(SHOWN)
                match = "matches" if left == 1 else "match"
                self.assertEqual(said[0], f"{left} of 10 {match} all active filters." if number else ALONE["age"])

    def test_each_button_clears_its_own_filter_and_the_one_left_alone_has_its_own_line_again(self):
        for name, button, left in (("age", "Show any age", "owner"), ("owner", "Show every owner", "age")):
            with self.subTest(button):
                page = self.open(query="?age=1y&owner=person&show=new")
                page.focus(f"#{name}-note button")
                page.keyboard.press("Enter")
                query = parse_qs(urlparse(page.url).query)
                self.assertEqual(query, {"show": ["new"], left: ["1y" if left == "age" else "person"]})
                count = page.evaluate(SHOWN)
                self.assertEqual(page.evaluate(SAID), [f"{count} of 10 match all active filters.", BESIDE[left]])
                # The button is gone, so the keyboard is on the menu it set back.
                self.assertEqual(page.evaluate("() => document.activeElement.id"), name)
                page.click('#kinds [data-kind=""]')
                self.assertEqual(page.evaluate(SAID), [ALONE[left]])

    def test_an_order_and_the_cards_are_no_filter_and_leave_a_line_its_own_count(self):
        for name, word in (("age", "1y"), ("owner", "person")):
            with self.subTest(name):
                page = self.open(query="?" + urlencode({name: word, "sort": "small", "view": "cards"}))
                lines = page.locator("#age-note, #owner-note").filter(visible=True)
                self.assertEqual([line.strip() for line in lines.all_inner_texts()], [ALONE[name]])

    def test_an_address_draws_the_lines_as_they_stay_before_the_boards_script_runs(self):
        """P11: the build's lines and the root's marks draw them with the page. A filter the board does not offer, as a
        language of the day before can be, is not a filter there, before the script or after it."""
        language = self.open().evaluate(FACTS)[0]["language"]
        held = self.open(board_day_page(NO_AGE)).locator("#bands [data-word][hidden]").get_attribute("data-word")
        for query, together in (
            ("age=1y", False),
            ("owner=person", False),
            ("age=1y&owner=person", True),
            ("age=1y&show=new", True),
            (urlencode({"owner": "person", "lang": language.upper()}), True),
            ("age=1y&lang=none&q=repo", True),
            ("age=1y&band=1k-3k", True),
            ("age=1y&show=old&band=2k-4k&lang=Nope&q=+", False),
            ("age=2y&owner=person", False),
            (f"owner=person&show=new&band={held}", False),
        ):
            day = board_day_page(NO_AGE) if held in query else "index.html"
            for width in (390, 1440):
                with self.subTest(query, width=width):
                    page = self.open(day, "?" + query, width=width, first=BEFORE_THE_SCRIPT)
                    (first, places), said = page.evaluate("() => window.drawnFirst"), page.evaluate(SAID)
                    self.assertEqual(first[0].startswith("… of 10 match all active filters."), together, first)
                    self.assertEqual(first[together:], said[together:])
                    # Each line's top and height: the type is not in yet, so its width is the fallback face's.
                    after = page.evaluate(PLACES)
                    self.assertEqual([part[1::2] for part in places["parts"]], [part[1::2] for part in after["parts"]])
                    self.assertEqual(places["board"], after["board"])

    def test_a_change_of_the_count_moves_no_line_and_no_row_and_none_runs_past_a_phone(self):
        for width in (320, 390, 768, 1440):
            page = self.open(query="?age=1y&owner=person", width=width)
            before = page.evaluate(PLACES)
            self.assertEqual(before["over"], 0)
            tops = [top for _, top, _, _ in before["parts"]]
            self.assertEqual(len(tops), 3)
            self.assertEqual(len(set(tops)), 3 if width < 768 else 1, tops)
            for count in (0, 1, 8, 10):
                with self.subTest(count, width=width):
                    page.evaluate(COUNTED, count)
                    self.assertEqual(page.evaluate(PLACES), before)

    def test_a_board_with_one_of_the_two_menus_says_its_own_beside_one_count(self):
        for day, rest, said in (
            (NO_OWNER, "age=5y&owner=org&q=repo", "Age: 5 years old or more. Show any age"),
            (NO_AGE, "owner=person&age=1y&q=repo", "Owner: an individual. Show every owner"),
        ):
            with self.subTest(day):
                page = self.open(board_day_page(day), "?" + rest)
                total = page.locator("table.chart > tbody > tr").count()
                count = page.evaluate(SHOWN)
                self.assertEqual(page.evaluate(SAID), [f"{count} of {total} match all active filters.", said])
                # The other menu's word is in the address, and the board, which does not offer it, counts it as none.
                page.fill("#day-q", "")
                self.assertEqual(len(page.evaluate(SAID)), 1)
                self.assertNotIn("match all", page.evaluate(SAID)[0])

    def test_the_lines_are_no_live_region_and_with_scripts_off_none_is_drawn(self):
        page = self.open(query="?age=1y&owner=person")
        self.assertEqual(page.locator("#together, #age-note, #owner-note").filter(visible=True).count(), 3)
        self.assertEqual(page.locator("[aria-live] #together, #narrowing [aria-live], #narrowing [role]").count(), 0)
        self.assertEqual(page.locator("#shown").text_content(), f"{page.evaluate(SHOWN)} of 10 shown")
        plain = self.open(query="?age=1y&owner=person", scripts=False)
        self.assertEqual(plain.evaluate(SAID), [])

    def test_every_part_of_the_lines_meets_4_5_to_1_in_both_themes(self):
        for dark in (False, True):
            page = self.open(query="?age=1y&owner=person", dark=dark)
            ground = page.evaluate("() => getComputedStyle(document.body).backgroundColor")
            inks = page.evaluate(INKS)
            self.assertEqual(len(inks), 8)
            for words, ink in inks:
                with self.subTest(words, dark=dark):
                    self.assertGreaterEqual(contrast(written(ink), written(ground)), 4.5)


class OnALongBoard(Browsing):
    @classmethod
    def setUpClass(cls):
        """A newest board of 70 rows, of which the page holds 50, each made on the board day, whose every third row is
        an organisation's."""

        def write(test: BuildTest) -> None:
            write_boards(test)
            board = read_json(test.board_file(NEWEST))
            rows = [
                {**row, "owned_by_organisation": row["rank"] % 3 == 0, "created_at": f"{NEWEST}T00:00:00Z"}
                for row in typical_rows(70)
            ]
            write_json(test.board_file(NEWEST), {**board, "rows": rows})
            index = read_json(test.index)
            index["board_days"][0]["row_count"] = len(rows)
            write_json(test.index, index)

        cls.serve(write)

    def held(self, width: int, answer):
        """The newest board with an age and an owner in its address, with its later rows held back until `answer`, which
        is given the route, is called; and the list the held route is put in."""
        page = self.browser.new_page(viewport={"width": width, "height": 900}, reduced_motion="reduce")
        page.set_default_timeout(10_000)
        self.addCleanup(page.close)
        routes = []
        page.route("**/more-rows.json", lambda route: routes.append(route))
        page.clock.set_fixed_time(self.open().evaluate("() => new Date().toISOString()"))
        with page.expect_request("**/more-rows.json"):
            page.goto(f"{self.site}/?age=90d&owner=org", wait_until="domcontentloaded")
        page.wait_for_function("() => document.querySelector('table.chart').hasAttribute('aria-busy')")
        waiting = page.evaluate(SAID), page.evaluate(PLACES)
        answer(routes[0])
        page.locator("table.chart:not([aria-busy])").wait_for()
        return waiting, (page.evaluate(SAID), page.evaluate(PLACES)), page

    def narrowest(self) -> int:
        """The narrowest window, from 768 px up, in which the count, the age, and the owner share one line, where a
        count a little longer would push the owner to a second."""
        page = self.open(query="?age=90d&owner=org", width=1000)
        for width in range(1000, 767, -1):
            page.set_viewport_size({"width": width, "height": 900})
            if len({top for _, top, _, _ in page.evaluate(PLACES)["parts"]}) > 1:
                return width + 1
        return 768

    def test_while_the_later_rows_load_the_count_has_no_figure_and_its_arrival_moves_nothing(self):
        for width in (390, self.narrowest(), 1440):
            with self.subTest(width=width):
                (first, before), (last, after), page = self.held(width, lambda route: route.continue_())
                beside = ["Age: under 3 months old. Show any age", "Owner: an organisation. Show every owner"]
                self.assertEqual(first, ["… of 70 match all active filters.", *beside])
                self.assertEqual(page.evaluate(SHOWN), 23)
                self.assertEqual(last, ["23 of 70 match all active filters.", *beside])
                self.assertEqual(after, before)

    def test_when_the_later_rows_cannot_be_had_the_count_says_it_is_of_the_top_rows_and_moves_nothing(self):
        for width in (390, self.narrowest(), 1440):
            with self.subTest(width=width):
                (_, before), (last, after), page = self.held(width, lambda route: route.fulfill(status=500, body=""))
                self.assertEqual(last[0], "16 of top 50 match all active filters.")
                self.assertEqual(after, before)
                # Its longest: one row left, which "matches". The search asks for the later rows again, in vain.
                page.unroute("**/more-rows.json")
                page.route("**/more-rows.json", lambda route: route.fulfill(status=500, body=""))
                page.fill("#q" if width < 768 else "#day-q", page.evaluate(FACTS)[2]["words"].split()[0])
                page.locator("table.chart:not([aria-busy])").wait_for()
                self.assertEqual(page.evaluate(SAID)[0], "1 of top 50 matches all active filters.")
                self.assertEqual(page.evaluate(PLACES), before)


if __name__ == "__main__":
    unittest.main()
