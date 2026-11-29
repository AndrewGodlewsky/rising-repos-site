# README card of a repository's best rank: implementation plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use
> superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** An owner pastes one snippet into their README and gets a card of their
repository's best rank on a board, which links to the board day where it was
reached, with the row opened.

**Architecture:** The query service (a Rust Worker in
`AndrewGodlewsky/rising-repos-api`, answering `risingrepos.com/api/*`) works out
the best rank from the list it already reads, draws the card as an SVG at
`/api/badge/<owner>/<name>`, and redirects `/api/go/<owner>/<name>` to
`/days/<board day>/?open=<owner>/<name>`. The site adds the snippet to an opened
row and amends decision record 0010. The board already opens the row that
`?open=` names (#238).

**Tech Stack:** Rust 1.96.1 with `worker` 0.9.0 (no new crate); the site's
Python generator, its one hand-written script, and its Playwright tests in the
machine's Chrome.

**Spec:** `docs/superpowers/specs/2026-11-29-readme-badge-design.md`, and the
picture of the approved card beside it,
`docs/superpowers/specs/2026-11-29-readme-badge-card.png`. Issues: #333 here,
AndrewGodlewsky/rising-repos-api#4 there.

## Global Constraints

- No dependency is added in either repository (the site's STANDARDS.md, C8; the
  Worker's `Cargo.toml` pins `worker` alone).
- The card shows only the best rank and the board day it was first reached, and
  the site's own words. It holds no text an owner wrote.
- A tie on the best rank keeps the earliest board day. Every board in the list
  counts, held boards included.
- The card is 250 by 82, in the site's light palette, as the reference picture
  shows. Colours: paper `#f7f6f2`, border `rgba(27, 26, 22, 0.22)`, heading
  `#6b675d`, rank `#12704b`, "Best rank" `#1b1a16`, date `#55524a`, icon square
  `#1b1a16` and arrow `#5cc896`.
- Dates are written `28 Nov 2026`, with no leading zero on the day: `3 Nov
  2026`.
- The snippet, exactly, with `<owner>/<name>` as the board writes the row:
  `[![Rising Repos: best rank on the
  board](https://risingrepos.com/api/badge/<owner>/<name>)](https://risingrepos.com/api/go/<owner>/<name>)`
- The service's `main` deploys on every push, and so does the site's. Work goes
  to branches. Neither repository's `main` is pushed to, and no pull request is
  merged, without the owner's word.
- Commits: one plain imperative sentence, British spelling, no type prefix,
  citing `Refs #333` here and `Refs #4` in the service's repository, with the
  GitHub noreply address.

## Review Focus

1. **A repository asked in another case** (`/api/badge/pdf-labs/pdf-kit` for
   `pdf-labs/PDF-Kit`): the card is found, and the redirect names the list's own
   spelling. Task 4, `the_link_keeps_the_lists_own_spelling`.
2. **An address with a slash too many or a part missing** (`/api/badge/a/b/`,
   `/api/go/a`, `/api/badge//b`): not found, as `/api/repo/` already answers.
   Task 2, `badge_and_go_paths_need_exactly_an_owner_and_a_name`.
3. **A repository that tied its best rank on a later day:** the card keeps the
   first day. Task 1, `a_tie_keeps_the_first_day`.
4. **A three-figure rank beside the widest date:** "Best rank" starts at x
   106.2, and the date ends inside the card. Task 3,
   `the_right_column_starts_after_the_rank`, and the visual check of `#999` and
   `28 May 2026`.
5. **An opened row on a phone:** the snippet wraps inside the row and the page
   does not scroll sideways. Task 5,
   `test_on_a_phone_the_snippet_wraps_inside_the_row_and_the_page_does_not_scroll_sideways`.

---

## Part 1: the query service

Work in a checkout of `AndrewGodlewsky/rising-repos-api`, on a branch started
from its newest `origin/main`:

```bash
git fetch origin && git switch -c agent/4-readme-card origin/main
```

Run its tests with `cargo test --locked` (on this machine cargo is in
`~/.cargo/bin`). On `c524c16`, 38 pass.

### Task 1: The best rank and the first day it was reached

**Files:**
- Modify: `src/list.rs` (the `impl<'a> History<'a>` block, and its tests)

**Interfaces:**
- Produces: `impl<'a> History<'a> { pub fn best(self) -> Option<(&'a str, u32)>
  }`: the lowest rank in the history and the earliest board day it was reached;
  `None` only for a history with no day, which `List::parse` never lets through.

- [ ] **Step 1: Write the failing tests** in `src/list.rs`'s `mod tests`:

```rust
#[test]
fn the_best_rank_is_the_lowest_and_the_day_it_was_first_reached() {
    let list = parse(FIXTURE).unwrap();
    assert_eq!(named(&list, "pallets/flask").history.best(), Some(("2026-08-03", 1)));
    assert_eq!(named(&list, "pdf-labs/PDF-Kit").history.best(), Some(("2026-11-26", 3)));
    assert_eq!(named(&list, "tinyorg/pdfquote").history.best(), Some(("2026-11-26", 12)));
}

#[test]
fn a_tie_keeps_the_first_day() {
    let text = format!("{FIXTURE}someone/tied\tRust\t5\t2026-11-26\t4\t2026-11-19:4,2026-11-20:9,2026-11-26:4\tTied.\n");
    assert_eq!(named(&parse(&text).unwrap(), "someone/tied").history.best(), Some(("2026-11-19", 4)));
}
```

- [ ] **Step 2: Run them and see them fail** with `cargo test --locked best` and
  `cargo test --locked tie`. Expected: compile error, no method `best`.
- [ ] **Step 3: Implement `History::best`.** Walk `self.days()` oldest first and
  keep a day only when its rank is strictly lower than the one kept, so the
  first of equal ranks stays.
- [ ] **Step 4: Run `cargo test --locked`.** Expected: 40 passed.
- [ ] **Step 5: Prove the tie test can fail.** Change the comparison to `<=`,
  run `cargo test --locked tie`, see it fail with `2026-11-26`, and put `<`
  back.
- [ ] **Step 6: Commit** `src/list.rs`: "Find a repository's best rank and the
  first day it reached it" with `Refs #4`.

### Task 2: The two addresses

**Files:**
- Modify: `src/route.rs` (the `Route` enum, `route`, and its tests)
- Modify: `src/render.rs` (`not_found`, and its test
  `an_unknown_address_names_the_two_that_exist`)

**Interfaces:**
- Produces: `Route::Badge { owner: String, name: String }` and `Route::Go {
  owner: String, name: String }`, read from `/api/badge/<owner>/<name>` and
  `/api/go/<owner>/<name>` exactly as `Route::Repo` is read from
  `/api/repo/<owner>/<name>`: two parts, neither empty. The query is not read.

- [ ] **Step 1: Write the failing tests** in `src/route.rs`'s `mod tests`:

```rust
#[test]
fn badge_and_go_paths_give_owner_and_name() {
    assert_eq!(route("/api/badge/pallets/flask", &[]), Route::Badge { owner: "pallets".into(), name: "flask".into() });
    assert_eq!(route("/api/go/vercel/next.js", &[]), Route::Go { owner: "vercel".into(), name: "next.js".into() });
}

#[test]
fn badge_and_go_paths_need_exactly_an_owner_and_a_name() {
    for path in ["/api/badge", "/api/badge/", "/api/badge/a", "/api/badge/a/b/", "/api/badge//b", "/api/go/a", "/api/go/a/b/c"] {
        assert_eq!(route(path, &[]), Route::NotFound, "{path}");
    }
}
```

  And in `src/render.rs`, rename `an_unknown_address_names_the_two_that_exist`
  to `an_unknown_address_names_every_address_that_exists`, and add to it:

```rust
assert!(body.contains("https://risingrepos.com/api/badge/<owner>/<name>"), "{body}");
assert!(body.contains("https://risingrepos.com/api/go/<owner>/<name>"), "{body}");
```

- [ ] **Step 2: Run `cargo test --locked`** and see these fail (compile error on
  `Route::Badge`).
- [ ] **Step 3: Implement.** Read the three prefixes through one helper, `fn
  owner_and_name(rest: &str) -> Option<(String, String)>`, which `Route::Repo`
  uses too. Add the two variants to the `match` in `src/lib.rs` as
  `Route::NotFound` answers for now, so it compiles; Task 4 gives them their
  answers. `not_found` says the service answers four addresses, and names the
  two new ones as "a repository's README card, and the link under it".
- [ ] **Step 4: Run `cargo test --locked`.** Expected: 42 passed.
- [ ] **Step 5: Commit** `src/route.rs src/render.rs src/lib.rs`: "Read the
  card's address and its link's" with `Refs #4`.

### Task 3: The card

**Files:**
- Create: `fonts/rising-sans-400.woff2`, `fonts/rising-sans-500.woff2`,
  `fonts/rising-mono-500.woff2`: byte-for-byte copies of the site's
  `sitebuild/fonts/` files at `origin/main`
- Create: `fonts/OFL.txt`: a copy of the site's
  `sitebuild/static/fonts/OFL.txt`, which the licence asks to travel with the
  fonts
- Create: `src/card.rs`
- Modify: `src/lib.rs` (`mod card;`), `README.md` (a short "The card's faces"
  note: what the three files are, where they come from, and that they are copied
  again when the site's faces change)

**Interfaces:**
- Produces: `pub fn card(rank: u32, day: &str) -> Option<String>`: the SVG, or
  `None` when `day` is not written `YYYY-MM-DD`. `pub const SVG: &str =
  "image/svg+xml; charset=utf-8";`
- Inside the module, each with tests: `fn short_date(day: &str) ->
  Option<String>`, `fn column_x(rank: u32) -> f32` (where "Best rank" and the
  date start), and `fn base64(bytes: &[u8]) -> String` (standard alphabet, with
  padding).

The card's layout, read from the approved mockup in Chrome. All text is
`<text>`, with no `text-anchor`:

| Part | Where | Face and size | Fill |
| --- | --- | --- | --- |
| The card | `rect` at 0.5, 0.5, 249 by 81, `rx` 7.5 | | `#f7f6f2`, stroke `rgba(27,26,22,0.22)` |
| The icon | a nested `svg` at x 15, y 11, 14 by 14, `viewBox="0 0 32 32"`: the site's icon from its pages' `<link rel="icon">` | | |
| `RISING REPOS` | x 35, baseline 22, `letter-spacing` 0.63 | Rising Mono 500, 10.5 | `#6b675d` |
| `#` | x 15, baseline 52 | Rising Sans 500, 19.8 | `#12704b` |
| The rank's figures | x 29.4, baseline 63 | Rising Sans 500, 36 | `#12704b` |
| `Best rank` | x `column_x(rank)`, baseline 45 | Rising Sans 500, 13.5 | `#1b1a16` |
| The date | x `column_x(rank)`, baseline 65 | Rising Sans 400, 12.5 | `#55524a` |

`column_x(rank)` is `41.4 + 21.6 × the number of the rank's figures`, written
with one decimal place. Each `<text>` writes its `x` before its `y`, both as
numbers with no unit. In Rising Sans 500 every figure is 600/1000 of an em wide
and `#` is 678/1000 (measured in Chrome), so the rank needs no measuring in the
SVG. The `<svg>` carries `width="250" height="82" viewBox="0 0 250 82"`,
`role="img"`, an `aria-label` and a `<title>` of `Rising Repos: best rank
#<rank>, <date>`, and one `<style>` with three `@font-face` rules, each
`src:url(data:font/woff2;base64,…)`. The style is built once per isolate in a
`std::sync::OnceLock<String>`.

- [ ] **Step 1: Copy the fonts and the licence** from the site's `origin/main`,
  then check that each copy matches its source with `cmp`.
- [ ] **Step 2: Write the failing tests** in `src/card.rs`'s `mod tests`:

```rust
#[test]
fn base64_writes_the_rfc_4648_test_vectors() {
    for (given, written) in [("", ""), ("f", "Zg=="), ("fo", "Zm8="), ("foo", "Zm9v"), ("foob", "Zm9vYg=="), ("foobar", "Zm9vYmFy")] {
        assert_eq!(base64(given.as_bytes()), written, "{given}");
    }
}

#[test]
fn a_date_is_written_as_the_site_writes_it_short() {
    assert_eq!(short_date("2026-11-28").as_deref(), Some("28 Nov 2026"));
    assert_eq!(short_date("2026-11-03").as_deref(), Some("3 Nov 2026"));
    assert_eq!(short_date("2026-01-15").as_deref(), Some("15 Jan 2026"));
    for bad in ["2026-13-01", "2026-00-10", "2026-11-00", "28 Nov 2026", ""] {
        assert_eq!(short_date(bad), None, "{bad:?}");
    }
}

#[test]
fn the_right_column_starts_after_the_rank() {
    assert_eq!(format!("{:.1}", column_x(1)), "63.0");
    assert_eq!(format!("{:.1}", column_x(42)), "84.6");
    assert_eq!(format!("{:.1}", column_x(142)), "106.2");
}

#[test]
fn the_card_says_the_best_rank_the_day_and_the_sites_words_and_nothing_else() {
    let svg = card(3, "2026-11-28").unwrap();
    for part in [r#"width="250" height="82""#, ">RISING REPOS</text>", ">#</text>", ">3</text>", ">Best rank</text>", ">28 Nov 2026</text>",
                 r#"aria-label="Rising Repos: best rank #3, 28 Nov 2026""#] {
        assert!(svg.contains(part), "{part}");
    }
    assert!(svg.contains(r#"x="63.0" y="45""#), "the right column follows a one-figure rank");
}

#[test]
fn the_card_carries_its_three_faces_and_asks_for_nothing() {
    let svg = card(1, "2026-08-03").unwrap();
    assert_eq!(svg.matches("src:url(data:font/woff2;base64,").count(), 3);
    assert_eq!(svg.matches("url(").count(), 3, "every url() is a face's data");
    // The faces' base64 could hold any four letters, so the rest is read without the style.
    let (before, rest) = svg.split_once("<style>").unwrap();
    let (_, after) = rest.split_once("</style>").unwrap();
    let outside = format!("{before}{after}");
    assert_eq!(outside.matches("http").count(), outside.matches("http://www.w3.org/2000/svg").count(), "only the namespace names an address");
    assert!(!outside.contains("<script") && !outside.contains("href"), "no script and no link");
}

#[test]
fn a_day_not_written_as_a_date_gives_no_card() {
    assert_eq!(card(1, "yesterday"), None);
}
```

- [ ] **Step 3: Run `cargo test --locked card`** and see them fail (no module
  `card`).
- [ ] **Step 4: Implement `src/card.rs`** to the table above, the fonts through
  `include_bytes!("../fonts/…")`.
- [ ] **Step 5: Run `cargo test --locked`.** Expected: 48 passed.
- [ ] **Step 6: Prove `the_right_column_starts_after_the_rank` can fail.**
  Return a fixed `63.0` from `column_x`, see the test fail on `84.6`, and put it
  back.
- [ ] **Step 7: Look at it.** Write the cards for `(1, "2026-11-14")`, `(7,
  "2026-11-03")`, `(142, "2026-10-21")`, and `(999, "2026-05-28")` to files with
  a throwaway `#[test] #[ignore]`, show them as `<img>` in one HTML page, and
  screenshot it in headless Chrome at a device scale of 2. Compare with
  `docs/superpowers/specs/2026-11-29-readme-badge-card.png` in the site's
  repository: the same faces, places, and colours, and the `999` card's date
  wholly inside its border. Delete the throwaway test.
- [ ] **Step 8: Commit** `fonts/ src/card.rs src/lib.rs README.md`: "Draw a
  repository's README card in the site's faces" with `Refs #4`.

### Task 4: Answering the card and the link

**Files:**
- Modify: `src/render.rs` (`go_address`, `HOME`, and tests)
- Modify: `src/lib.rs` (the two arms of the `match`, and the headers)
- Modify: `README.md` (the addresses the service answers)

**Interfaces:**
- Consumes: `History::best` (Task 1), `Route::Badge` and `Route::Go` (Task 2),
  `card::card` and `card::SVG` (Task 3), `search::find`.
- Produces: `pub fn go_address(full_name: &str, day: &str) -> String`, giving
  `https://risingrepos.com/days/<day>/?open=<owner>/<name>` with the owner and
  the name each written through `encode` and joined by a plain `/`; and `pub
  const HOME: &str = "https://risingrepos.com/";`.

- [ ] **Step 1: Write the failing tests** in `src/render.rs`'s `mod tests`:

```rust
#[test]
fn the_link_leads_to_the_board_day_of_the_best_rank_with_its_row_opened() {
    assert_eq!(go_address("pallets/flask", "2026-08-03"), "https://risingrepos.com/days/2026-08-03/?open=pallets/flask");
}

#[test]
fn the_link_keeps_the_lists_own_spelling() {
    assert_eq!(go_address("pdf-labs/PDF-Kit", "2026-11-26"), "https://risingrepos.com/days/2026-11-26/?open=pdf-labs/PDF-Kit");
}
```

- [ ] **Step 2: Run `cargo test --locked link`** and see them fail.
- [ ] **Step 3: Implement `go_address`**, then the two arms in `src/lib.rs`:
  - `Route::Badge`: `search::find`, then `history.best()`, then `card::card`.
    Answer 200 with `card::SVG`, `X-Content-Type-Options: nosniff`,
    `Content-Security-Policy: default-src 'none'; style-src 'unsafe-inline';
    font-src data:`, and `Cache-Control: public, max-age=3600`. A repository not
    found answers 404 with `render::repo_not_found`, as `/api/repo/` does.
  - `Route::Go`: a 302 whose `Location` is `go_address(repo.full_name, day)`, or
    `HOME` for a repository not found, with `Cache-Control: public,
    max-age=3600`.
  - Before the list loads, both answer 503 as every address does now. Give
    `answer` a list of extra headers rather than writing a second function.
- [ ] **Step 4: Run `cargo test --locked`.** Expected: 50 passed.
- [ ] **Step 5: Build the Worker** with `worker-build --release` where it is
  installed (the README's "Building and testing"). Where it is not, the pull
  request's build job builds it.
- [ ] **Step 6: Update `README.md`**: the service also answers a repository's
  README card and its link, with both addresses and what each answers, and the
  opening sentence no longer says it answers only an agent's search.
- [ ] **Step 7: Commit and push the branch**: "Answer a repository's README card
  and lead its link to its best board day" with `Refs #4`. Read `git log -p
  origin/main..HEAD` first: the repository is public.
- [ ] **Step 8: Ask the owner** before opening the pull request, and again
  before merging it. The merge deploys the Worker. Nothing links to the two
  addresses yet, so it can go live alone.
- [ ] **Step 9: Once deployed, check it live.** Pick a repository from
  `https://risingrepos.com/repos.tsv` and work out its best rank and first day
  from its `history` field by hand. Then:
  - `curl -sI https://risingrepos.com/api/badge/<owner>/<name>` gives 200,
    `image/svg+xml`, and the `Cache-Control` above.
  - The body's `aria-label` gives that rank and day.
  - `curl -sI https://risingrepos.com/api/go/<owner>/<name>` gives 302 to
    `/days/<that day>/?open=<owner>/<name>`.
  - An unknown repository gives 404 for the card and 302 to the root for the
    link.

## Part 2: the site

Work on `explore/readme-badge` in this repository, pulled first. Measure the
board before any change with `uv run --locked python -m sitework weigh`, and
keep the table it prints.

### Task 5: The snippet in an opened row

**Files:**
- Modify: `sitebuild/templates/js/opened-row.js` (`draw`, and the name check at
  the "Show all earlier boards" button, which becomes one shared `NAME` pattern)
- Modify: `sitebuild/templates/css/board.css` (the new part),
  `sitebuild/templates/css/responsive.css` (a `readme` area under `days` in both
  `grid-template-areas` lines of `.op`, and `.op .readme { grid-area: readme;
  }`)
- Test: `tests/test_opened_row.py` (a new class `TheReadmeCard(BuildTest)`, with
  its own `opened` helper written like `TheBoardsItWasOn.opened`)

**Interfaces:**
- Produces, in `opened-row.js`: `var NAME =
  /^[A-Za-z0-9._-]+\/[A-Za-z0-9._-]+$/;` and `function readmeCard(name) ->
  HTMLElement`, appended by `draw` after the boards it was on, only when
  `NAME.test(row.name)`.

The part, built with `make` and `textContent` alone:
- A title, `make("p", "part-title", "A card for its README")`.
- A line: "Its best rank on any board, for its owner to show. ", then a link
  "See the card" to `/api/badge/<name>`.
- A `<pre class="snippet">` holding the snippet from the Global Constraints,
  with `row.name` in both places.
- A button "Copy" that calls `navigator.clipboard.writeText(snippet)`. It then
  reads "Copied", or, if the browser refuses, "Select the text to copy".

The snippet wraps (`white-space: pre-wrap; overflow-wrap: anywhere`) in Rising
Mono, on `--bg` with a 1 px `--line` edge and 6 px corners. The button takes the
look of `.more-before`.

- [ ] **Step 1: Write the failing tests** in `tests/test_opened_row.py`:

```python
class TheReadmeCard(BuildTest):
    def test_an_opened_row_offers_the_snippet_of_its_readme_card_and_a_link_to_the_card(self):
        """#333: the snippet names the row's own repository in the card's address and in its link's."""
        name = read_json(self.board_file())["rows"][0]["full_name"]
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            row = self.opened(browser, site, DESKTOP)
            self.assertEqual(
                row.locator(".op .readme pre").text_content(),
                f"[![Rising Repos: best rank on the board](https://risingrepos.com/api/badge/{name})]"
                f"(https://risingrepos.com/api/go/{name})",
            )
            link = row.locator(".op .readme a", has_text="See the card")
            self.assertEqual(link.get_attribute("href"), f"/api/badge/{name}")

    def test_the_copy_button_puts_the_snippet_on_the_clipboard(self):
        """#333: one press copies the snippet as the row shows it, and the button says so."""
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            row = self.opened(browser, site, DESKTOP, permissions=["clipboard-read", "clipboard-write"])
            button = row.locator(".op .readme button")
            button.click()
            self.assertEqual(button.text_content(), "Copied")
            copied = row.page.evaluate("navigator.clipboard.readText()")
            self.assertEqual(copied, row.locator(".op .readme pre").text_content())

    def test_on_a_phone_the_snippet_wraps_inside_the_row_and_the_page_does_not_scroll_sideways(self):
        """#333: at a phone's width the snippet's box ends inside the opened row's box, and the page is no wider
        than the screen."""
        self.build_pages()
        with served(self.out) as site, chrome() as browser:
            row = self.opened(browser, site, PHONE)
            snippet, box = row.locator(".op .readme pre").bounding_box(), row.locator(".op").bounding_box()
            self.assertLessEqual(snippet["x"] + snippet["width"], box["x"] + box["width"] + 0.5)
            wide = row.page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
            self.assertFalse(wide, "the page scrolls sideways")
```

  The class's `opened(self, browser, site, width, **options)` is
  `TheBoardsItWasOn.opened` with `options` passed on to `browser.new_page`, so a
  test can grant the clipboard.
- [ ] **Step 2: Run them and see them fail:** `uv run --locked python -m
  unittest discover -s tests -p test_opened_row.py -k ReadmeCard`. Expected: a
  timeout or a missing `.readme`.
- [ ] **Step 3: Implement** the part, the shared `NAME`, and the styles.
- [ ] **Step 4: Run them again.** Expected: 3 pass.
- [ ] **Step 5: Prove the first test can fail.** Drop `row.name` from the link's
  address (leave `/api/badge/`), see the first test fail on the `href`, and put
  it back. While it is out, run the rest of `test_opened_row.py`: none of them
  fails, so the fault is held by the new test alone.
- [ ] **Step 6: Check with scripts off.** Build, serve, and open a board with
  JavaScript disabled: every row is there, and no snippet or "Copy" button shows
  (STANDARDS.md, P3).
- [ ] **Step 7: Weigh again** with `uv run --locked python -m sitework weigh`,
  and compare with the table from before. The script and the styles grow once
  per page and no row grows. A size that no longer fits goes to the keeper
  (docs/workflow/README.md, "The keeper"), and no number is moved here.
- [ ] **Step 8: Commit** the script, the styles, and the tests: "Offer a
  repository's README card in its opened row" with `Refs #333`.

### Task 6: The record and the account of the pages

**Files:**
- Modify:
  `docs/adr/0010-visiting-agents-get-an-agent-copy-and-a-query-service.md`
- Modify: `README.md` ("The pages", the paragraphs on an opened row)

- [ ] **Step 1: Amend 0010** in the way #242 amended it:
  - Its status says that on the merge date, with the owner's approval on #333,
    the query service also answers a repository's README card at
    `/api/badge/<owner>/<name>` and its link at `/api/go/<owner>/<name>`, and
    that no page requests either.
  - Its "Confirmed by" gains
    `tests/test_opened_row.py::TheReadmeCard::test_an_opened_row_offers_the_snippet_of_its_readme_card_and_a_link_to_the_card`.
  - It says no test of this repository holds the card's drawing, which the
    service's own tests hold.
- [ ] **Step 2: Add to README.md's account of an opened row** one paragraph
  saying what the README card part shows, that the script builds it from the
  row's name, that it needs scripts, and where the card and its link are
  answered.
- [ ] **Step 3: Run the whole suite:** `uv run --locked python -m sitework check
  --suite`. Expected: every step passes.
- [ ] **Step 4: Commit and push** `explore/readme-badge`: "Record the README
  card in the query service's decision and the account of an opened row" with
  `Refs #333`. Read `git log -p origin/main..HEAD` first.
- [ ] **Step 5: Ask the owner** before opening the site's pull request. It
  merges only after the service's addresses are live (Task 4, Step 9), since the
  snippet names them. The merge deploys the site.
