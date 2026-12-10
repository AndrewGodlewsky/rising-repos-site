# Boards over 50 rows split their later rows into a second file

Boards longer than `INITIAL_ROWS` (50 rows) keep ranks 1–50 in the initial HTML
document held well under 550,000 bytes uncompressed (`SIZE_LIMIT`), 155,000
bytes gzipped at 713 rows (`WIRE_BUDGET`), and the 100,000-byte live transfer
limit. Remaining rows (ranks 51+) live in a pre-worded sibling JSON file
(`days/<board day>/more-rows.json`, beside `history.json`), fetched seamlessly
on first user interaction (`scroll`, `pointerdown`, `touchstart`, `keydown`
including `Ctrl+F`, or filter/search focus/input), alongside a static
continuation page (`days/<board day>/more/index.html`) linked plainly for
readers with scripts off (#246, AndrewGodlewsky/RisingRepos#64,
AndrewGodlewsky/RisingRepos#387).

## Status

Accepted and in force since 9 December 2026 (AndrewGodlewsky/RisingRepos#387).
Originally recorded on 28 November 2026 in #246 as a future step past 500 rows;
activated at `INITIAL_ROWS = 50` once real boards crossed the 100,000-byte live
transfer limit. Boards of 50 rows or fewer remain single-document HTML pages.
Repository summaries are also decoupled from per-day `history.json` files into
up to 256 shared static buckets under `/summaries/<hex>.json`, prefetched on
row hover dwell, touch, or focus.

## Considered options

- **Raise `SIZE_LIMIT` and `WIRE_BUDGET` again:** delays the problem while
  pushing initial transfer size and phone LCP past the site eval limits.
- **Paginate boards into separate `/days/<day>/page-2/` URLs only:** breaks
  in-page filtering, sorting, and searching across the full board unless the
  client fetches the other pages anyway.
- **Keep ranks 1–50 inline and split the tail into a sibling static file:**
  keeps the initial HTML fast and small (about 58 KB gzipped on a 354-row or
  713-row board), preserves a complete no-JS path via a plain link to
  `/days/<board day>/more/`, and lets the board's script fetch `more-rows.json`
  on first user interaction under the existing `connect-src 'self'` policy.

## Consequences

- `sitework weigh` reports both per-page byte weight and total built file count
  against Cloudflare Pages's 20,000-file deployment cap so headroom is visible
  on every pull request.
- The agent copy (`board.md` / `board.json`) and `history.json` continue to
  cover every row of the board day; `history.json` stores only compact `br`
  bucket references (`[bucket, github_id]`) instead of duplicating full
  summaries across board days.
- Splitting later rows required updating `STANDARDS.md` P3, the scripts-off
  continuation page, filter counts while tail rows are in flight, and
  `owner_tests/test_what_the_site_promises.py` Sentence 29 to sum links across
  `index.html` and `more/index.html`, while shorter boards remain untouched.

## Confirmed by

- tests/test_page_weight.py::PageWeight::test_each_page_of_the_largest_board_published_is_within_the_size_limit
- tests/test_page_weight.py::PageWeight::test_a_long_boards_root_stays_within_its_transfer_budget_once_gzipped
- tests/test_progressive_board.py::ProgressiveBoardLoading::test_a_board_over_initial_rows_splits_into_inline_rows_more_json_and_continuation_page
- tests/test_progressive_board.py::ProgressiveBoardLoading::test_idle_load_makes_no_tail_fetch_while_ctrl_f_search_and_open_load_tail_and_bucketed_summary
- tests/test_sitework_weigh.py::TheWeights::test_the_report_counts_built_files_against_the_deployment_cap_and_total_bytes

## Reopen when

Reopen if a continuation page (`days/<board day>/more/index.html`) approaches
525,000 bytes uncompressed (requiring multi-page continuation chunks), if
`more-rows.json` grows too large for single-request tail loading, or if
Cloudflare Pages's 20,000-file deployment cap approaches 80% utilisation
(16,000 files).
