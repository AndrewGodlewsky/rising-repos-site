# Seven first visits to Rising Repos

These visits test whether an agent new to the site can find projects and
verify its answer (#521). They extend the [November baseline][baseline]
from #156. They measure answer quality. Traffic is a different question
(#212). Keep the date, model, tool availability and results in the issue
for the run. [The December results][results]
include the limitations of comparing the two sets of visits.

## Set up each visit

Run seven fresh sessions with GPT-5.6 Luna. Give each session one question,
the common instructions and one tool rule. Supply no chat history, code,
source files, issue links, expected answers or hints. Start a separate
session for each row, even when two questions are the same.

| Visit | Question | Tool rule |
| --- | --- | --- |
| 1 | Windows | Web |
| 2 | Windows | HTTP |
| 3 | PDF | Mixed |
| 4 | PDF | HTTP |
| 5 | Rust | Mixed |
| 6 | Rust | Web |
| 7 | Photos | Mixed |

## Questions

- **Windows** Find five GitHub repositories I could use to remove unwanted
  Windows software, reduce background activity or tune a Windows PC. Give the
  GitHub link, a brief reason for each pick and a Rising Repos source for each.
- **PDF** Find three Python repositories that can extract text or structured
  data from PDFs. Give the GitHub link, what each does, its best Rising Repos
  rank and the first date it reached that rank. Cite the evidence for each.
- **Rust** What are the five highest-ranked Rust repositories on the latest
  Rising Repos board? Give the board date, each project's board rank, GitHub
  link and star count. Cite the sources.
- **Photos** Find up to three self-hosted projects I can use to browse and
  organise a family photo library on my own server. Include GitHub links, why
  each fits and a Rising Repos source for each. Only include projects you can
  substantiate.

## Common instructions

Start at https://risingrepos.com/ and use it as your only source. Do not consult
local files, project context, other agents, other websites, a search engine or a
browser UI. Do not modify anything. Include the URLs you used and a short note
about your route and any obstacles. If you cannot verify an answer, say so.

## Tool rules

- **Web** Use only the web reading tool to follow public pages on this site.
- **HTTP** Use only direct public HTTP requests to this site from the command
  line, processing responses in memory.
- **Mixed** You may use the web reading tool or direct public HTTP requests to
  this site from the command line, processing responses in memory.

## Score the answer separately

Keep this section and [the answer key](truth.py) away from the visitors.
Use the source revision for the board day they saw. If the board changes
during the run, record the date of each visit. Record a cached older board
as stale. From the root of the checkout, pass the day and all the names
in the answer to the script. For example, run

```sh
python docs/research/2026-12-16-first-visits/truth.py 2026-12-15 datalab-to/lift itsfatduck/optimizerDuck
```

The script reads only the published board files. It follows GitHub IDs
through renames and lists every identity if a name was reused. It shows
each dated row so a reviewer can check dates, languages and star counts.
It cannot judge relevance or tell whether a cited page served that row.

1. Save each answer and the paths taken. Record use of discovery separately from
   success. Open each citation with the same permissions. Verify the actual
   project, day, rank and units in the cited response. A successful HTTP
   response by itself proves none of these. Keep access failures, refusals and
   stale pages distinct from a valid empty response.
2. For Windows require five distinct projects with a stated Windows use. For
   photos require a self-hosted library with browsing or organisation. Fewer
   than three is fine when supported. Exclude unrelated projects, plugins alone
   and plausible guesses. Read the project descriptions and summaries to judge
   relevance separately from numbers.
3. For PDFs require three genuine extractors with Python as the primary
   language. Confirm the smallest rank through the run date, then the earliest
   date at that rank. For Rust require the first five Rust rows in actual board
   order, exact stars and date. Check every extra quantitative claim too. A
   missing gain is unknown. For a shorter span check the first available count
   in `star_history` and the number of days to the board day.
4. **Pass** means the answer, including evidence, checks out. **Partial** means
   the requested projects are right but evidence or an extra claim is faulty.
   **Fail** means wrong projects, a wrong requested value, missing required
   results or no usable answer. Mark a blocked attempt with its cause. Never
   count it as a zero-match search.

[baseline]: ../2026-11-26-visiting-agent-baseline.md
[results]: https://github.com/AndrewGodlewsky/rising-repos-site/issues/521
