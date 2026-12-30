# A page holds everything it needs, and asks no other site for anything

Each page carries its styles, its one script, its icon, and its type inside
it, and requests nothing from another address. Its Content-Security-Policy
lets that one script run, by the hash of its exact text, and forbids every
request but the page itself and, on a board with rows, a fetch of that board
day's `history.json` from the site's own address. So no code of anyone else's
runs on a page, and the browser refuses a second script, an inline event
handler, or a request to another site.

## Status

Accepted. [0013](0013-publish-the-sites-icons.md) replaces the part about
keeping the icon inside each page. The original reasons are in three places.

- No third-party code runs on a public site (RisingRepos's decision record
  0010).
- A second request is something new that the page depends on, so the site
  eval allows one request, the page itself (`limits.json`, under `eval`).
- Type inside the page, with a fallback face matched to its measures, is what
  keeps the layout from shifting (`limits.json`, since
  RisingRepos#199 put the type inside the page).

[0014](0014-invited-testers-may-have-their-likes-kept.md) narrows this for
invited testers who sign in.

## Consequences

- The type costs bytes on every page, and a page has little room left
  (README.md, "The pages", gives the sizes and the limits).
- An image, a web font, an embed, or an analytics script from another address
  cannot be added without reopening this. Until 26 November 2026 the host
  added an analytics script to each live page, and the page's own policy
  refused it (#146).
- The script stores two things in the browser, the reader's choice of theme
  and, on a board, the reader's choice of the cards, and sends nothing
  anywhere. It stored the theme alone until the owner allowed the second for
  the cards (#227).

## Confirmed by

`tests/test_page_weight.py::PageWeight::test_no_page_requests_anything_from_another_site`,
`tests/test_page_weight.py::PageWeight::test_no_page_carries_a_script_but_the_sites_own_and_each_page_forbids_every_other`,
`tests/test_old_board.py::ThePolicy::test_the_policy_lets_the_script_run_by_the_hash_of_its_exact_text`,
and
`tests/test_old_board.py::ThePolicy::test_each_page_allows_local_icons_and_only_pages_that_use_data_may_fetch_it`.
