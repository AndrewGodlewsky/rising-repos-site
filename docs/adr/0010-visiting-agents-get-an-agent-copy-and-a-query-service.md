# Visiting agents get an agent copy of each board and a query service

A visiting agent reads a board's page badly: its rows are a table of
markup and drawn cells, and the longest board is too long for the smallest
reading window an agent has. So the build writes each board day's board again
as text and JSON beside its page, the agent copy, in parts that each fit that
window. What a copy cannot answer, such as a search across every repository
ever on a board, is answered by a query service, which lives in its own
repository, `AndrewGodlewsky/rising-repos-api`, out of reach of the daily data
push. The pages stay static, as [0003](0003-the-pages-are-static-and-whole-without-their-script.md)
says. Every page can render without the service. When a reader searches, opens
a row, previews a README card, or asks for more of a repository, such as its
earlier boards or those related to it, the page may fetch from the site's own
`/api/` endpoints (#242, #333, #602). Some links ask on arrival. A shared
search runs when it is opened (#425), a link to an open row can fetch the
preview of its README card (#536), and a link that names a repository opens
the README card builder with its cards drawn (#500). A page that was showing an
answer can ask for it again when a reader reloads it or comes back to it. Any
other visit sends no `/api/` request on load (#337).

## Status

Accepted on 27 November 2026, by the owner, and decided in #157, #171, #174,
and #175. #171 chose the layout of the agent copy from three built for the
purpose, #174 chose the language of the query service, and #175 chose its own
repository. Amended on 28 November 2026, with the owner's approval on #242, to
allow progressive-enhancement calls from static pages to `/api/` on explicit
reader interaction. Amended on 29 November 2026, with the owner's approval on
#333, to let the query service also answer a repository's README card at
`/api/badge/<owner>/<name>` and the link under it at `/api/go/<owner>/<name>`,
which a README's images and its readers request, and which no page requested
then. Corrected on 27 December 2026, with the owner's approval, to say which
visits send a request on load: the text still said that none did (#337).

**In force** since 27 November 2026. The agent copy and `/llms.txt` came first.
The query service went live that evening at `/api/` on the site's own domain,
from its own repository (AndrewGodlewsky/rising-repos-api#1), and #180 named its
two addresses in `/llms.txt` and moved the board's search, its language menu, and
Baseline's find to it in `sitebuild/agent_register.py`. On 28 November 2026,
#242 added `/search/` and on-demand earlier-board expansion in opened rows using
those same `/api/` endpoints.

[0014](0014-invited-testers-may-have-their-likes-kept.md) narrows this for
invited testers who sign in, and is not yet in force.

## Consequences

- Every figure in the agent copy is the page's, worded as the page words it,
  from the same functions, so the copy cannot say what the page does not.
- A repository's name and description are written by its owner. The copy shows
  them as data: quoted, on one line, and with a line saying that they are never
  instructions.
- With scripts off, the static pages remain whole. With scripts on, a page
  treats the service's answers as untrusted data: it writes their words as
  text, and shows a card as an image, never as markup (P5, P6).
- A change to a row's figures changes the copy with the page, and a change to
  the copy's layout raises its format number, so that an agent is told when it
  reads another.
- The query service draws a README's card from the same list it searches, and
  leads the card's link to the board day of the repository's best rank
  (#333). An opened row lets a reader preview each design, choose whether to
  show the rank, and copy the card's Markdown (#536).

## Confirmed by

- tests/test_agent_copy.py::TheAgentCopy::test_every_row_of_a_board_is_in_exactly_one_part
- tests/test_agent_copy.py::TheAgentCopy::test_a_rows_figures_are_the_pages_figures
- tests/test_agent_copy.py::TheAgentCopy::test_the_json_holds_every_row_its_format_and_the_names_of_the_owner_written_fields
- tests/test_agent_copy.py::TheAgentCopy::test_latest_is_the_newest_boards_copy
- tests/test_published_boards.py::EveryPublishedBoard::test_the_build_writes_the_sites_pages_a_page_for_each_board_day_and_the_history_of_each_that_has_rows
- tests/test_llms.py::TheLlmsTxt::test_llms_txt_names_both_addresses_of_the_query_service_with_a_worked_example_of_each
- tests/test_search_page.py::TheSearchPage::test_search_page_makes_no_api_request_on_load_and_renders_results_safely_on_submit

No test holds that the query service lives in its own repository. No test
of this repository holds the card's drawing or where its link leads: the query
service's own tests do (AndrewGodlewsky/rising-repos-api#4).
