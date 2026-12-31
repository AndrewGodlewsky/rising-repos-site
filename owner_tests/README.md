# The owner's tests

What a reader can do on risingrepos.com, and what the site promises that
reader: one plain sentence each, and one test to a sentence. The sentences are
the owner's, and so the folder is theirs to read and approve. Every other test
is in `tests/`, and is an agent's to write, change, and remove as a feature
needs. `docs/workflow-plan.md`, under D19, is where the two kinds were decided.

A test here drives the site from outside, as a reader does. It builds the
pages with the build's public command, hands them out from this machine, and
reads them in Chrome. It finds a thing by what it is and what it is called
(the button named New, the board's table, a link), by the words on the screen,
or by the address in the bar, and names no class and no id. A feature can
change a page's markup round a test and leave it standing. A test that fails
has found something a reader would notice.

## The rule

- A feature's change may add to this folder, and changes nothing that is
  here. `python -m sitework guard` holds this.
- When a feature adds something a reader can do, the agent that builds it
  adds a sentence and its test for it, and changes none that is here. The
  owner chose this on 29 November 2026, in the place of the reviewer adding
  them (#288).
- The owner reads what was added.
- A feature that fails one of these tests mends its code. A feature that is
  meant to change what a sentence says waits for the owner.

**What that means for a file of Python.** A line that is added can take a
test away: a `return` at the head of a test, a skip, a second definition of
a helper under the first. So the guard reads such a file for what it means,
and not for its lines.

- Each statement at the top of a file, and each member of a class there,
  stays as it was and where it was, with its decorators and its body. A
  comment, a line's layout, and the docstring that begins a file or a class
  may change.
- What a change adds has a name the file, or the class, did not have, since
  a second definition would take the first one's place. At the top of a file
  it adds only an import of names, a function, a class, an assignment to a
  name, a docstring, or the two lines that run the file as a program. A name
  may be added to an import the file has.
- The made-up boards stay as they are too, since every other sentence is
  tested on them. A new scenario that needs a board of another kind makes
  one under a new name. One that needs the boards here changed waits for
  the owner, who allows it on the issue.

In a file that is not Python, as this one is not, a change may add lines and
may take none away. So this file gives no count of the tests: a file that is
only added to cannot keep one true (#54). A run's last lines say how many ran.

No rule of this kind is whole: a statement that is allowed can still run
code when its file is read. So the reviewer reads what a change added here,
and the owner reads it after.

## The sentences

Each sentence is followed by the name of the test that holds it. The test's
docstring starts with the sentence's number and says how it is checked. A
sentence marked *made-up boards* needs something only those boards can give
it, and is left out of a run against a live site.

### A board (`test_a_board.py`)

1. The root shows the newest board, with every repository its file lists, in
   the file's order. *Made-up boards.*
   `test_the_root_shows_the_newest_board_with_every_repository_its_file_lists_in_the_files_order`
2. Every board day that was published has a page at its own address.
   *Made-up boards.*
   `test_every_board_day_that_was_published_has_a_page_at_its_own_address`
3. A row gives its rank, its name as a link to the repository on GitHub, the
   stars it gained on the day, and its total stars.
   `test_a_row_gives_its_rank_its_name_linked_to_github_the_stars_it_gained_on_the_day_and_its_total_stars`
4. A row opens on what its history gives it with scripts on, and offers
   nothing to open with scripts off.
   `test_a_row_opens_on_what_its_history_gives_it_with_scripts_on_and_offers_nothing_to_open_with_them_off`
5. A board says above its rows when it is an earlier board, when its ranking
   is provisional, when a star band is held back, and when repositories could
   not be ranked. *Made-up boards.*
   `test_a_board_says_above_its_rows_when_it_is_earlier_provisional_holds_a_band_back_or_could_not_rank_some`
6. A board with no rows says why. *Made-up boards.*
   `test_a_board_with_no_rows_says_why`

### Getting about (`test_getting_about.py`)

7. Every page has the site's bar, and each link in it leads to a page that is
   there.
   `test_every_page_has_the_sites_bar_and_each_link_in_it_leads_to_a_page_that_is_there`
8. The day bar leads to the board day before and to the one after.
   `test_the_day_bar_leads_to_the_board_day_before_and_to_the_one_after`
9. History lists every board day, and each leads to its board.
   *Made-up boards.*
   `test_history_lists_every_board_day_and_each_leads_to_its_board`
10. No link within the site leads to a page the build did not write.
    *Made-up boards.*
    `test_no_link_within_the_site_leads_to_a_page_the_build_did_not_write`

### The filter and an opened row, in a browser (`test_the_filter_and_an_opened_row.py`)

11. New shows only the repositories that are new, and says how many.
    `test_new_shows_only_the_repositories_that_are_new_and_says_how_many`
12. A star band's button shows only that band's repositories.
    `test_a_star_bands_button_shows_only_that_bands_repositories`
13. Choosing a language shows only that language's repositories.
    `test_choosing_a_language_shows_only_that_languages_repositories`
14. Each order puts the rows in that order.
    `test_each_order_puts_the_rows_in_that_order`
15. A search shows only the rows whose name or description holds it, and says
    so when none does.
    `test_a_search_shows_only_the_rows_whose_name_or_description_holds_it_and_says_so_when_none_does`
16. A filtered board's address, opened again, shows the same rows.
    `test_a_filtered_boards_address_opened_again_shows_the_same_rows`

    It does not claim that two or more filters chosen together give the
    same rows again, or anything of a board on which no row matches. Each of
    its four addresses holds one filter, or a language with an order.
    `tests/test_filters_together.py` holds the filters, the search, and the
    order used together since #41, and sentence 40 holds a board that matches
    nothing since #33.
17. An opened row shows its facts and the boards it was on, once the history
    arrives.
    `test_an_opened_row_shows_its_facts_and_the_boards_it_was_on_once_the_history_arrives`

    It does not claim anything of a history that arrives late or not at
    all, where the row says "The rest of this row could not be loaded.", or
    that the history is asked for once however many rows are opened. #42 is
    to test those.

### The other pages (`test_the_other_pages.py`)

18. Baseline draws and lists every repository of the newest board.
    `test_baseline_draws_and_lists_every_repository_of_the_newest_board`
19. Moving over Baseline's chart names the nearest repository.
    `test_moving_over_baselines_chart_names_the_nearest_repository`

    It does not claim a tap on a phone or finding a repository by its name,
    which sentences 36 and 37 hold since #29, or that the chart's labels do
    not print over each other on a phone, which `tests/test_baseline_chart.py`
    holds since #34. It moves a mouse's pointer over the chart on a desktop.
20. How it works names the formula that ranked the newest board.
    `test_how_it_works_names_the_formula_that_ranked_the_newest_board`

### For every reader (`test_for_every_reader.py`)

21. With scripts off, every row is listed, a long board's later rows on the
    page its link leads to, and no control shows that would do nothing.
    `test_with_scripts_off_every_row_is_listed_and_no_control_shows_that_would_do_nothing`
22. The theme switch turns the page light or dark, and the choice is kept.
    `test_the_theme_switch_turns_the_page_light_or_dark_and_the_choice_is_kept`
23. On a phone, nothing reaches past the edge of the screen, with a row
    opened.
    `test_on_a_phone_nothing_reaches_past_the_edge_of_the_screen_with_a_row_opened`

    It does not claim anything of Baseline's page, or of how the star-band
    filter wraps on a phone. It opens the first row of the newest board on a
    screen 390 pixels wide, and holds that nothing is past either edge.
    `tests/test_star_bands_on_a_phone.py` holds the filter's wrap since #32,
    and `tests/test_baseline_chart.py` holds Baseline's labels since #34.
24. The keyboard reaches every control, and each shows its ring.
    `test_the_keyboard_reaches_every_control_and_each_shows_its_ring`
25. Every text colour meets 4.5:1 against what it is set on, in both themes.
    `test_every_text_colour_meets_4_5_to_1_against_what_it_is_set_on_in_both_themes`

### What the site promises (`test_what_the_site_promises.py`)

26. A page asks nothing of another site, and its browser refuses nothing.
    `test_a_page_asks_nothing_of_another_site_and_its_browser_refuses_nothing`
    The host has added no script of its own to a live page since #146, so the
    test passes over nothing there. The page's policy refuses nothing to a
    script put in ahead of it. Sentence 27 counts one that stays in the page,
    and this test finds what one asks for under `/cdn-cgi/`, the host's own
    folder on the site's address (#193).
27. A page runs one script, and no other.
    `test_a_page_runs_one_script_and_no_other`
28. What a repository's owner wrote is shown as text, and is never a link.
    *Made-up boards.*
    `test_what_a_repositorys_owner_wrote_is_shown_as_text_and_is_never_a_link`
29. No page is over the page limit in `limits.json`, and the root of a long
    board is under its budget on the wire. *Made-up boards.*
    `test_no_page_is_over_its_limit_and_the_root_of_a_long_board_is_under_its_budget_on_the_wire`
30. A newest board that is 26 hours old says so, and after a week the boards
    are not shown.
    `test_a_newest_board_that_is_26_hours_old_says_so_and_after_a_week_the_boards_are_not_shown`
31. The root states its board day and its publish time in the data contract's
    two tags.
    `test_the_root_states_its_board_day_and_its_publish_time_in_the_data_contracts_two_tags`
32. A data file that breaks the data contract fails the build.
    *Made-up boards.*
    `test_a_data_file_that_breaks_the_data_contract_fails_the_build`

Sentences 29 and 32 are about the build and its files, and are tested through
the build command and what it writes, and not through the browser.

### On the live site, after each deploy

33. The site eval's six numbers are within their limits.

Sentence 33 has no test here. The site eval is that test: it measures the
live site after each deploy, and `evals/site/` holds it and its limits.

### An opened row, on a phone (`test_an_opened_row_on_a_phone.py`)

34. On a phone, each board an opened row was on gives every figure under its
    heading, and none is cut.
    `test_on_a_phone_each_board_an_opened_row_was_on_gives_every_figure_under_its_heading_and_none_is_cut`

Sentence 34 came with #27, and reads a live site as it reads the made-up one.

### The way to the newest board, on a phone (`test_the_way_to_the_newest_on_a_phone.py`)

35. On a phone, an earlier board's day bar leads to the newest board, with
    scripts on or off.
    `test_on_a_phone_an_earlier_boards_day_bar_leads_to_the_newest_board_with_scripts_on_or_off`

Sentence 35 came with #28, and reads a live site as it reads the made-up one.

### Choosing a dot of Baseline's chart (`test_choosing_a_dot_of_baseline.py`)

36. On a phone, a tap on a dot of Baseline's chart names its repository, with
    its rank and figures as the table gives them, until a tap away from every
    dot.
    `test_on_a_phone_a_tap_on_a_dot_of_baselines_chart_names_its_repository_as_the_table_does_until_a_tap_away`
37. Typing part of a repository's name in Baseline's "Find a repository"
    names the first by rank whose name holds it, and says so when none does.
    `test_typing_part_of_a_repositorys_name_in_baselines_find_field_names_the_first_by_rank_that_holds_it`

Sentences 36 and 37 came with #29, and read a live site as they read the
made-up one.

### A row's name on GitHub (`test_a_rows_name_on_github.py`)

38. A row's name opens its repository on GitHub in a new tab, and the board
    stays in its own, with scripts on or off.
    `test_a_rows_name_opens_its_repository_on_github_in_a_new_tab_and_the_board_stays_with_scripts_on_or_off`

    It does not claim anything of the mark drawn after the name, which the
    agents' tests hold. GitHub answers with a stand-in, so the test asks nothing
    of it.

Sentence 38 came with #30, and reads a live site as it reads the made-up one.

### A history that cannot be had (`test_a_history_that_cannot_be_had.py`)

39. An opened row whose history cannot be had still opens, and says the
    rest could not be loaded.
    `test_an_opened_row_whose_history_cannot_be_had_still_opens_and_says_the_rest_could_not_be_loaded`

Sentence 39 came with #42. It keeps the history from the reader's own browser,
so it reads a live site as it reads the made-up one, and asks nothing of the
site but what a reader with a fault on the way would ask.

### A view that matches nothing (`test_a_view_that_matches_nothing.py`)

40. A view that leaves no row says what is chosen, and its button "Clear
    search and filters" shows every row of the board in the order chosen,
    until Back returns that view.
    `test_a_view_that_leaves_no_row_says_what_is_chosen_and_clear_search_and_filters_shows_all_rows_until_back`

Sentence 40 came with #33, and reads a live site as it reads the made-up one.

### The shaded gain

41. Retired. It held the shaded gain in an opened row's drawing of its own
    pace, which the redesign of the opened row took out, and its number is
    not given to another sentence.

Sentence 41 came with #89, and the owner retired it with the drawing in #487,
which closed #481, its failure against the live site.

### An empty board on History (`test_an_empty_board_on_history.py`)

42. History draws a board with no repository unfilled, where a board that
    lists repositories is shaded, says no count of new for it, and its legend
    names it and a day with no board.
    `test_history_draws_a_board_with_no_repository_unfilled_with_no_count_of_new_and_its_legend_names_it`

    It does not claim the dashed edge, the third ink of its 0, or how the
    cells look in forced colours, which the agents' tests hold.

Sentence 42 came with #91, and reads a live site as it reads the made-up one.

## How to run them

From the repository, with the pinned dependencies in place (`uv sync
--locked`) and Google Chrome on the machine:

```sh
uv run --locked python -m unittest discover -s owner_tests -t .
```

The run builds one site from the made-up boards, into a temporary folder,
serves it from 127.0.0.1 on a free port, and opens one browser for every
test. It takes about 40 seconds.

One file, or one test, runs by its name:

```sh
uv run --locked python -m unittest owner_tests.test_a_board
uv run --locked python -m unittest owner_tests.test_a_board.ABoard.test_a_board_with_no_rows_says_why
```

### Against a live site

With the environment variable `SITE` set to a site's address, the run builds
nothing and reads that site:

```sh
SITE=https://risingrepos.com uv run --locked python -m unittest discover -s owner_tests -t .
```

In PowerShell:

```powershell
$env:SITE = "https://risingrepos.com"
uv run --locked python -m unittest discover -s owner_tests -t .
Remove-Item Env:SITE
```

The loader leaves out the nine scenarios marked *made-up boards* above, and
the run's first line says how many it left out and how many run. The others
name no repository and no board day: each takes the first row, or a language
the filter offers, so it reads whatever board the site shows that day. Every
one of them only reads. A scenario that the day's board gives nothing to start
from, such as a board with no new row, is skipped, and says what was missing.
The run takes about 75 seconds.

## What is in the folder

| File | What it holds |
| --- | --- |
| `made_up.py` | The made-up boards, and the files they are written to. Nothing here is copied from `site-data/` |
| `contract/` | The data contract's two schemas as formula 2's board days were published with them, which the made-up boards are checked against (#428) |
| `the_site.py` | The one site and the one browser of a run: built and served here, or the address `SITE` names |
| `scenario.py` | What every test starts from: a reader with a browser, and the handles a reader has on a page |
| `test_*.py` | The tests, one file for each group of sentences above |
| `__init__.py` | The loader, which leaves out what a live site cannot be asked |

The folder imports nothing from `tests/` or `sitework/`, and reaches the
generator only through `python -m sitebuild <out> --data <folder>`, so that it
holds whatever is behind that command.

## Adding a sentence

- Write the sentence in the list above, under the next number, and name its
  test after it. The test's docstring starts with that number.
- Find things as `scenario.py` does: by role and name, by the words on the
  screen, by the address. Name a tag only where the browser gives a thing no
  role, and say so where you do.
- Wait with `expect(...)`, and never for a fixed time.
- Name no repository and no board day. If the scenario cannot start from
  whatever board a live site shows, mark it `@needs_made_up_boards`, and add
  what it needs to `made_up.py` under a new name, as the rule above asks.
- Against a live site a scenario only reads.

### A link to the site, shared (`test_a_link_to_the_site.py`)

43. A link to any page shows a large card, with the page's title, a
    description, and an image of a board day that the site serves, 1200 by
    630 pixels: the root's is the newest board day's, and a board day's is its
    own.
    `test_a_link_to_any_page_shows_a_large_card_with_its_title_a_description_and_a_board_days_image`

    It does not claim what Discord or X draw from the card, which the owner
    looks at, or what the image shows, which the agents' tests hold. It reads
    the head of each kind of page with scripts off, as a crawler reads it, and
    asks the site being read for the image's path.

Sentence 43 came with #35, and reads a live site as it reads the made-up one.

### Stepping a day with a view chosen (`test_stepping_a_day.py`)

44. Stepping to the board day before, the one after, or the newest keeps the
    language and the order chosen, and not the search.
    `test_stepping_to_the_board_day_before_after_or_the_newest_keeps_the_language_and_order_and_not_the_search`

    It does not claim anything of New or a star band, or of a value the next
    board does not hold, which the agents' tests hold, or of the links at the
    foot of a board or in the earlier board's note. It takes the first
    language that the newest board and the one before it both offer.

Sentence 44 came with #148, and reads a live site as it reads the made-up one.

### The count of the "Most often" order (`test_the_count_of_the_most_often_order.py`)

45. With "Most often in 14 boards" chosen, each row says after its name on
    how many of the boards counted it was, and in every other order no row
    says so.
    `test_with_most_often_chosen_each_row_says_on_how_many_of_the_boards_counted_it_was_and_in_no_other_order`

    It does not claim anything of a phone, of the counts' look, of a row a
    filter shows later, or of a page with scripts off, which the agents'
    tests hold. It reads each count against the row's own strip of board
    days, as sentence 14 does.

Sentence 45 came with #186, and reads a live site as it reads the made-up one.

### The search down a board, on a desktop (`test_the_search_down_a_board.py`)

46. On a desktop, the search stays in view in the day bar all the way down a
    board, and a word typed into it at the board's foot shows only the rows
    whose name or description holds it.
    `test_on_a_desktop_the_search_stays_in_view_in_the_day_bar_down_a_board_and_finds_rows_from_its_foot`

    It does not claim anything of a phone, where the search stays at the top
    of the filter, or that the filter keeps one row, which the agents' tests
    hold. It scrolls the newest board's last row into view, and reads the
    search box against the board's date, which the day bar holds.

Sentence 46 came with #213, and reads a live site as it reads the made-up one.

### Following an example on How it works (`test_following_an_example.py`)

47. On How it works, choosing an example shows that example's figures alone,
    and marks the way off the board where it stops, or says it is on the
    board.
    `test_on_how_it_works_an_example_shows_its_figures_alone_and_marks_where_it_stops_or_that_it_is_on_the_board`

    It does not claim at which check each example stops, or what its figures
    are, which the agents' tests hold, or the colour of the path it lights,
    where its figures sit on a phone, or the page with scripts off, which
    sentence 21 holds for its buttons. It presses each example the group
    offers, and reads the figures headed by its name.

Sentence 47 came with #214, and reads a live site as it reads the made-up one.

### The cards (`test_the_cards.py`)

48. Pressing Cards lays a board's rows out as boxes side by side, the same
    rows in the same order, and a reader who comes back in the same browser
    finds the board in cards until they press List.
    `test_pressing_cards_lays_the_rows_out_side_by_side_and_the_browser_keeps_it_until_list_is_pressed`

    It does not claim how many cards lie to a line at a given width, what a
    card holds, where the switch stands, the address's `view=cards`, the
    links to other board days, a frame of the list before the cards, or the
    board with scripts off, which the agents' tests hold. It reads a desktop
    1440 pixels wide, and the rows' places on the page.

Sentence 48 came with #227, and reads a live site as it reads the made-up one.

### The boards before an opened row's table (`test_the_boards_before_an_opened_rows_table.py`)

49. An opened row's table of the boards it was on says it covers the last 30,
    and a repository that was on boards older than those says under it how
    many there were and the first of them, and leads to History.
    *Made-up boards.*
    `test_an_opened_row_on_boards_older_than_its_table_says_how_many_and_leads_to_history`

    It does not claim its best rank on any board, the wording for a single
    older board, or the line's place on a phone, which the agents' tests
    hold. The made-up site's nine board days all fit in the table, so it
    builds a site of its own from 34 made-up board days, `older_boards` in
    `made_up.py`, and opens both rows of its newest board.

Sentence 49 came with #221. It needs a board with more than 30 boards before
it, which the made-up boards of sentence 1 do not give, and so it is left out
of a run against a live site.

### Languages (`test_the_languages.py`)

50. Languages, reached from the site's bar, gives each language it lists a
    count on the newest board, and choosing that language in the newest
    board's Language filter shows that many rows.
    `test_each_count_languages_gives_for_the_newest_board_is_the_rows_its_filter_shows`

    It does not claim the lines, the highest counts, the change in a week, or
    the page on a phone, which the agents' tests hold. A language with no
    repository on the newest board is one the filter does not offer.

Sentence 50 came with #310, and reads a live site as it reads the made-up one.

51. On Languages, the name of each language the newest board lists leads to
    the newest board with that language chosen in its Language filter,
    showing as many rows as Languages counts for it, and the repository
    Languages names as leading it leads to the same board, with that
    repository's row first among those shown, and opened.
    `test_following_a_language_or_the_repository_leading_it_opens_the_newest_board_on_it`

    It does not claim the link of a language's count, how a language is
    written into the address, the leader of a language the newest board does
    not list, or the page on a phone, which the agents' tests hold.

Sentence 51 came with #375, and reads a live site as it reads the made-up one.

### A month's best rank (`test_a_months_best_rank.py`)

52. On a month's page, reached from History, a repository's best rank leads
    to the board day it names, with the row that had that rank there opened
    and in view.
    `test_a_months_best_rank_leads_to_its_board_day_with_that_repositorys_row_opened`

    It does not claim where a name leads, the mark after it, or a best rank
    followed with scripts off, which leads to the board day at its top. The
    agents' tests hold those.

Sentence 52 came with #376, and reads a live site as it reads the made-up one.

### A best rank on Search (`test_a_best_rank_on_search.py`)

70. On Search, a repository's best rank leads to the board day it first
    reached it, with that repository's row opened and in view.
    `test_a_best_rank_on_search_leads_to_its_board_day_with_that_repositorys_row_opened`

    It takes a repository from the board before the newest and stands in for
    the query service, which gives that board day and the rank there. The
    agents' tests hold a repository renamed since.

Sentence 70 came with #599, and reads a live site as it reads the made-up one.

### The Age menu (`test_the_age_menu.py`)

53. Choosing an age in the newest board's Age menu shows only the
    repositories of that age, as many as the menu says.
    `test_choosing_an_age_shows_only_the_repositories_of_that_age_as_many_as_the_menu_says`

    An age is counted to the board's own day: under 3 months old is 90 days
    or less, under a year old 365 days or less, and 5 years old or more is
    made on or before the same date five years before. It does not claim the
    menu's place at the end of All and New, an age kept in the address or
    carried to another board day, or an age chosen with the other filters,
    which the agents' tests hold.

Sentence 53 came with #387, and reads a live site as it reads the made-up one.

### A board day not out yet (`test_a_board_day_not_out_yet.py`)

54. The address of the day after the newest board, before that day's board
    is out, names that day, says it has no board yet, and leads to the
    newest board.
    `test_the_day_after_the_newest_board_says_its_board_is_not_out_yet_and_leads_to_the_newest`

    It does not claim the page at a day between two boards that had none, at
    a day before the first board, at an address of another kind, or with
    scripts off, which the agents' tests hold.

Sentence 54 came with #411, and reads a live site as it reads the made-up one.

### An age said in words (`test_an_age_said_in_words.py`)

55. A shared address that chooses an age opens the newest board with a line
    under the filter that names that age in words, with its count, and its
    Show any age button gives back every repository.
    `test_an_address_that_chooses_an_age_names_it_in_words_and_show_any_age_gives_back_every_repository`

    It does not claim the line's place before the first frame is drawn, its
    look in either theme or in forced colours, the line on another board day,
    or that the filter keeps its width, which the agents' tests hold.

Sentence 55 came with #418, and reads a live site as it reads the made-up one.

### A row's biggest day (`test_a_rows_biggest_day.py`)

56. An opened row's candles of its stars over the last 30 days write over a
    candle only what that day gained, and always the biggest day's gain and
    the last candle's, which the sentence under them says this board day
    brought, or names with that earlier day.
    `test_an_opened_rows_candles_write_each_gain_over_its_own_day_and_always_the_biggest_days_and_the_last`

    It does not claim where a candle or its gain stands, which gains a
    crowded chart leaves out, that no two written gains touch, that the
    gains turn on end on a phone, the comparison with the board day's gain,
    the candles in either theme or in forced colours, or what a reader who
    points at a day reads, which the agents' tests hold. It reads the
    candles of the board's first five rows.

Sentence 56 came with #419, and reads a live site as it reads the made-up one.
The owner rewrote it for the candles in #487, which took the place of the line.

### A language's row (`test_a_languages_row.py`)

57. On Languages, on a phone, a tap on the line of a language the newest
    board lists, away from its name, opens the newest board with that
    language chosen in its Language filter, showing as many rows as
    Languages counts for it.
    `test_a_tap_on_a_languages_line_opens_the_newest_board_with_that_language_chosen`

    It does not claim a tap on the row's other cells or its empty space, on
    a desktop, the row's tint under the pointer, or what the keyboard meets,
    which the agents' tests hold. It taps the middle of each line.

Sentence 57 came with #430, and reads a live site as it reads the made-up one.

### The order of the biggest multiple (`test_the_biggest_multiple_order.py`)

58. With "Biggest multiple first" chosen, the newest board's rows go from
    the biggest multiple of their usual pace to the smallest, any row that
    gives none after them, and each keeps its rank.
    `test_with_biggest_multiple_first_chosen_the_rows_go_from_the_biggest_multiple_to_the_smallest_at_their_ranks`

    It does not claim the multiple's colour in that order, the order with a
    filter, the address's `sort=multiple`, the links to other board days, a
    board that offers no such order, or the page with scripts off, which the
    agents' tests hold. It reads each row's multiple among its opened row's
    facts.

Sentence 58 came with #445, and reads a live site as it reads the made-up one.

### A board day an opened row was on (`test_a_board_day_an_opened_row_was_on.py`)

59. In an opened row's table of the boards it was on, a board day before
    this one leads to that board day's board, with the row of that
    repository opened and in view.
    `test_a_board_day_in_an_opened_rows_table_leads_to_that_board_with_the_repositorys_row_opened_and_in_view`

    It does not claim where the cells of the strip of its last 30 board days
    or the earlier boards behind "Show all earlier boards" lead, the name a
    renamed repository is linked by, a row past the first 50 of that board,
    the cards, or a phone, which the agents' tests hold. It follows the first
    row that was on an earlier board.

Sentence 59 came with #462, and reads a live site as it reads the made-up one.

### A link to an opened row

60. Retired. It held "Copy link to this row" in an opened row, which the
    owner took out, and its number is not given to another sentence.

Sentence 60 came with #491, and the owner retired it with the button on
25 December 2026, in the place of #669, which would have moved it.

### A day of an opened row's activity (`test_a_rows_activity_day.py`)

61. In an opened row's GitHub activity, each day shows its date, and a day
    tapped, or reached from it with the arrow keys, has its counts given
    under the days, in the words a screen reader hears for it.
    `test_a_day_of_an_opened_rows_activity_tapped_or_reached_with_an_arrow_key_gives_its_counts_under_the_days`

    It does not claim the shades, the five views, Shade or Count, the key,
    the Tab key, the pointer, a desktop, or what a screen reader hears when a
    day is reached, which the agents' tests hold. The made-up boards are formula
    2's, whose rows carry no activity, so it is skipped on them, and reads
    only a site built from real board days: a live one, or the build of
    `site-data/` served with `SITE`.

Sentence 61 came with #495, and reads only a live site, or one built from
`site-data/`.

### No language named (`test_no_language_named.py`)

62. On the newest board, when it lists repositories that GitHub named no
    language for, the Language menu offers "No language named" last, with
    its count, and choosing it leaves only those repositories, as many as it
    says, each giving no language once opened.
    `test_choosing_no_language_named_shows_only_the_repositories_with_no_language_as_many_as_it_says`

    It does not claim the counts of the other options, the name the closed
    menu shows, the address's `lang=none`, a board with no such repository,
    or the line that says nothing matches, which the agents' tests hold.

Sentence 62 came with #457, and reads a live site as it reads the made-up
one. On a day whose newest board names a language for every repository, it
is skipped.

### The order of the most forks gained (`test_the_most_forks_order.py`)

63. With "Most forks gained" chosen, the newest board's rows go from the
    most forks gained to the fewest, each keeps its rank, and each says
    under its line of stars the forks it gained and in how many days, as
    its opened row gives them; back in "By rank", none says forks there.
    `test_with_most_forks_gained_chosen_the_rows_go_from_most_forks_to_fewest_each_saying_its_forks_under_its_stars`

    It does not claim the colour of the forks, the cards, the order with a
    filter, the address's `sort=forks`, the links to other board days, a
    board that offers no such order, the line of stars itself, or the page
    with scripts off, which the agents' tests hold. The made-up boards are
    formula 2's, whose rows carry no forks, so it is skipped on them, and
    reads only a site built from real board days: a live one, or the build
    of `site-data/` served with `SITE`.

Sentence 63 came with #458, and reads only a live site, or one built from
`site-data/`. There it is skipped only when the newest board's first row,
opened, gives no "Forks gained", and on a board that gives forks it fails if
the menu does not offer the order.

### The topic map on Search (`test_the_topic_map.py`)

64. On a phone the keyboard can go from the topic map to the results and
    back.
    [`test_on_a_phone_the_keyboard_can_go_from_the_topic_map_to_the_results_and_back`](test_the_topic_map.py)

    It reads the headings the links lead to. The agents' tests hold the
    counts, the choice of a topic and the matches the query service returns.

Sentence 64 came with #600 and reads a live site as it reads the made-up one.

65. On a phone a reader can start over and go back to the previous search.
    [`test_on_a_phone_a_reader_can_start_over_and_go_back_to_the_previous_search`](test_the_topic_map.py)

    It reads the words in the search box, whatever the search finds.

Sentence 65 came with #601 and reads a live site as it reads the made-up one.

66. On a phone Back from Related returns the keyboard to the result.
    [`test_on_a_phone_back_from_related_returns_the_keyboard_to_the_result`](test_the_topic_map.py)

    It takes a name from the board and stands in for the query service,
    giving the search one result and that result no assigned topics (#602).

67. On a phone a reader can remove a best rank and go back to it.
    [`test_on_a_phone_a_reader_can_remove_a_best_rank_and_go_back_to_it`](test_the_topic_map.py)

    It starts from a shared search and stands in for the query service
    with an empty answer, so the reader can broaden that search (#603).

68. On a phone the keyboard can choose a task and go back to the previous
    search.
    [`test_on_a_phone_the_keyboard_can_choose_a_task_and_go_back_to_the_previous_search`](test_the_topic_map.py)

    It reads the chosen task and the words before and after Back, whatever
    the search finds (#604).

### The new of a month (`test_the_new_of_a_month.py`)

69. On a month's page, reached from History, the repositories new that month
    are as many as its opening says, and a best rank among them leads to the
    board day it names, with the row that had that rank there opened and in
    view.
    `test_a_months_new_are_as_many_as_its_opening_says_and_a_best_rank_opens_its_row`

    It does not claim which repositories are new, their order, or how many
    are listed, which the agents' tests hold.

Sentence 69 came with #636, and reads a live site as it reads the made-up one.
It is skipped when none of a month's repositories is new.

### The Ownership menu (`test_the_owner_menu.py`)

71. Choosing Organisations or Individuals in the newest board's Ownership menu
    shows only the repositories whose opened rows say that owner.
    `test_choosing_an_owner_shows_only_the_repositories_whose_opened_rows_say_that_owner`

    A line under the filter says the choice in words, with as many
    repositories as are left, and its Show every owner button gives back every
    one. It does not claim the menu's place or its width, an owner kept in
    the address or carried to another board day, or an owner chosen with the
    other filters, which the agents' tests hold. The made-up boards are from
    before a file said who owns a repository, so it is skipped on them.

Sentence 71 came with #637, and reads only a live site, or one built from
`site-data/`.

### Sorting the languages (`test_sorting_the_languages.py`)

72. On Languages, pressing "Newest board" over the counts sorts the
    languages from the largest count on the newest board to the smallest,
    and pressing it again from the smallest to the largest.
    `test_sorted_by_the_newest_board_the_languages_go_from_the_largest_count_to_the_smallest`

    It does not claim the other headings, the third press, the arrow, the
    line that says the order, or the keyboard, which the agents' tests hold.

Sentence 72 came with #652, and reads a live site as it reads the made-up one.

73. Languages shows ten languages, "Show all" shows as many as it says, and
    the last of them, past the tenth, can be found by its name while only the
    ten show.
    `test_every_language_can_be_shown_and_one_past_the_tenth_found_by_its_name`

    It does not claim a language's place, a name no language has, or the page
    with scripts off, which the agents' tests hold. The made-up boards name
    ten languages or fewer, so it is skipped on them, and reads only a site
    built from real board days: a live one, or the build of `site-data/`
    served with `SITE`.

Sentence 73 came with #652, and reads only a live site, or one built from
`site-data/`.

### A surprise on the topic map (`test_the_topic_map.py`)

74. On a phone the keyboard can ask for a surprise and return to the start.
    [`test_on_a_phone_the_keyboard_can_ask_for_a_surprise_and_return_to_the_start`](test_the_topic_map.py)

    A pair opens a search that Back undoes. With no pair, as on the
    made-up boards, the reader stays at the start and hears why (#605).

### The examples on Search (`test_the_topic_map.py`)

77. On a phone a reader can run an example search and go back to the
    examples.
    [`test_on_a_phone_a_reader_can_run_an_example_search_and_go_back_to_the_examples`](test_the_topic_map.py)

    It reads the chosen words, the address and that the page answers. It
    stands in for the query service, whatever the search finds (#722).

### Past the last page of a search (`test_the_topic_map.py`)

78. On a phone a link past the last page of a search says so and leads to the
    last page.
    [`test_on_a_phone_a_link_past_the_last_page_of_a_search_says_so_and_leads_to_the_last_page`](test_the_topic_map.py)

    It stands in for the query service with 41 matches and asks for page 99,
    since a live search's count changes with the archive (#724).

### A rank on Baseline (`test_a_rank_on_baseline.py`)

75. On Baseline, a repository's rank leads to the board day shown, with that
    repository's row opened.
    `test_on_baseline_a_repositorys_rank_leads_to_the_board_day_shown_with_that_repositorys_row_opened`

    It follows the first rank and the last. It does not claim how the rank
    is written, which the agents' tests hold, or anything of the page with
    scripts off, where no row opens.

Sentence 75 came with #598, and reads a live site as it reads the made-up one.

### A shared Related view (`test_the_topic_map.py`)

81. On a phone the address of Related shows another reader the same
    repositories.
    [`test_on_a_phone_the_address_of_related_shows_another_reader_the_same_repositories`](test_the_topic_map.py)

    It takes two names from the board and stands in for the query service.
    It does not claim the topics, an address that names no repository, or
    a service that fails, which the agents' tests hold (#725).

### The README card's Markdown (`test_the_readme_cards_markdown.py`)

82. With scripts off, the README card page gives Markdown that shows the dark
    card to a reader in the dark theme and the light one to any other, with
    one link round both.
    `test_with_scripts_off_the_markdown_given_shows_a_dark_reader_the_dark_card_and_any_other_the_light_one`

    It does not claim how GitHub draws the Markdown, what the card looks
    like, where the link leads, or the page with scripts on, which the
    agents' tests hold in part. It asks the service that draws the cards for
    nothing.

Sentence 82 came with #502, and reads a live site as it reads the made-up one.

### The new of each board day on History (`test_the_new_on_history.py`)

76. On a phone, pressing New on History shows how many of each board day's
    repositories were new, shades the days by that count, in the steps the
    legend then gives, and Back brings the total back.
    `test_on_a_phone_new_on_history_shows_and_shades_each_days_count_of_new_and_back_brings_the_total_back`

    It does not claim the shades themselves, the dash of a day whose new
    repositories cannot be told, the total under each count on a wider
    screen, or the keyboard, which the agents' tests hold.

Sentence 76 came with #721, and reads a live site as it reads the made-up one.

### The results of a search on a phone (`test_the_topic_map.py`)

79. On a phone a search shows its results before the topic map.
    [`test_on_a_phone_a_search_shows_its_results_before_the_topic_map`](test_the_topic_map.py)

    It searches from the search box, and reads the order that is drawn and
    the order the keyboard follows. It stands in for the query service with
    one result (#723).

### The testers' pilot, before signing in (`test_a_testers_likes.py`)

83. The page a tester is sent to says who sees a tester's likes before anyone
    signs in, and until then a board shows no heart and the pilot hears
    nothing of the reader.
    [`test_tester_sign_in_says_what_is_kept_first_and_until_then_the_pilot_hears_nothing_of_a_reader`](test_a_testers_likes.py)

    It does not claim what a tester sees or what the pilot keeps, which the
    agents' tests and the pilot's own hold (#661).

Sentence 83 came with #663, and reads a live site as it reads the made-up one.

### The languages on the newest board (`test_the_languages_on_the_newest_board.py`)

84. On Languages, "On the newest board" leaves only the languages with a
    repository on the newest board, and the page says how many of how many
    it shows. Pressed again, it brings the others back.
    `test_on_the_newest_board_leaves_the_languages_with_a_count_there_and_pressed_again_brings_the_rest_back`

    It does not claim the sorts, the filter by name, "Show all", or the
    keyboard beside it, which the agents' tests hold. The made-up boards name
    ten languages or fewer, so it is skipped on them, and reads only a site
    built from real board days: a live one, or the build of `site-data/`
    served with `SITE`.

Sentence 84 came with #770, and reads only a live site, or one built from
`site-data/`.

### The README card's page (`test_the_readme_cards_page.py`)

85. The address GitHub's Clone button gives for a repository gives the
    Markdown for its README card.
    [`test_the_address_a_repository_is_cloned_from_gives_the_markdown_for_its_card`](test_the_readme_cards_page.py)

    It takes the newest board's repository with the shortest name, and stands
    in for the service that draws the cards. It does not claim the other forms
    of the address, or one that names no repository, which the agents' tests
    hold.

Sentence 85 came with #776, and reads a live site as it reads the made-up one.

86. The design and the rank chosen for a README card on a board are those the
    README card's page opens with.
    [`test_the_design_and_rank_chosen_on_a_board_are_those_the_readme_cards_page_opens_with`](test_the_readme_cards_page.py)

    It takes the second design, with the rank off, from the newest board's
    first row, and another reader opens the link. It stands in for the
    service that draws the cards. It does not claim the other designs, or the
    link the page itself copies, which the agents' tests hold.

Sentence 86 came with #773, and reads a live site as it reads the made-up one.

87. A reload of the README card's page gives the repository, the design, and
    the rank that were chosen, with the same Markdown.
    [`test_a_reload_of_the_readme_cards_page_gives_the_repository_design_and_rank_chosen`](test_the_readme_cards_page.py)

    It takes the newest board's first repository, the last design, and Hide
    rank, and stands in for the service that draws the cards. It does not
    claim the address's own words, a preview that fails, or Back, which the
    agents' tests hold.

Sentence 87 came with #774, and reads a live site as it reads the made-up one.

### The search beside a board (`test_the_search_beside_a_board.py`)

88. A search of a board finds a repository in Climbing steadily or Just
    launched too, says which list it is in, and leaves the board's own count
    as it is.
    [`test_a_search_finds_a_repository_listed_beside_the_board_names_its_list_and_leaves_the_boards_count_alone`](test_the_search_beside_a_board.py)

    It takes the first repository of each list on the newest board. It does
    not claim a search by a description, what the filters do, or an earlier
    board, which the agents' tests hold. It is skipped on the made-up boards,
    which have no such list, and on a day that lists nothing there.

Sentence 88 came with #797, and reads only a live site, or one built from
`site-data/`.

### Sorting a board by a heading (`test_sorting_a_board.py`)

89. On a board, pressing "Stars gained" over the gains puts the most stars
    gained first, pressing it again the fewest, and pressing it a third time
    gives back the board's own order.
    [`test_pressing_stars_gained_sorts_by_the_most_then_the_fewest_and_then_gives_back_the_boards_own_order`](test_sorting_a_board.py)

    It does not claim "Total stars", the arrow, the address, the keyboard, or
    a phone, where the headings are not drawn, which the agents' tests hold.

Sentence 89 came with #810, and reads a live site as it reads the made-up one.
