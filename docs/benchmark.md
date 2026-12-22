# Repository discovery benchmark, version 2

Can a visitor starting at the home page find repositories and verify an
answer? Run the ten routes after a deploy. For changes to navigation or
search, also repeat the five questions with fresh agents (#530).

Version 2 adds five searches that discovery missed on 20 December 2026
(#618). The service answers them since AndrewGodlewsky/rising-repos-api#24.

## Check the live routes

From a checkout with the latest published board, run

```sh
uv run --locked python docs/benchmark.py
```

The script uses only Python's standard library. With Python 3.10 or later
on your path, `python docs/benchmark.py` also works. It reads the live site, so
unpublished edits have no effect. It follows links without scripts, waits
one second between requests and reuses pages. It needs no model or key.

**Baseline on 16 December 2026** — 5/5 routes of version 1 passed.
**Baseline on 21 December 2026** — 10/10 routes of version 2 passed, on
board day 2026-12-21. Save the output with the deployed revision before and
after a change. Compare each line, since two equal totals may hide
different failures.

| Route | Evidence required |
| --- | --- |
| Rust | For agents links to the current board copy. The first five Rust rows agree with the checkout on order, rank, name and stars. |
| Windows | Search links to results with five known Windows tuning projects. |
| PDF | For agents leads to three Python profiles. Best rank, the first date at that rank and the dated link agree with board history. |
| Photos | Search leads to profile links for Immich and TrailSnap. |
| Budget | Search leads through subjects, Personal Finance and Budget Apps to Actual Budget and Securo. |
| Typo | `q=postgress` has matches, and says it corrected the word to postgres. It once had none. |
| Acronym | `q=k8s+monitoring` reads k8s as kubernetes and has more than the 2 matches it once had. |
| Sibling | `q=postman+alternative` links to both Bruno and Yaak, which share a topic. It once missed Yaak. |
| Relaxed | `q=lightweight+notion+alternative+raspberry+pi` gives partial matches, AFFiNE among them, where it once gave none. |
| Compound | `q=selfhosted+photo` lists Immich above the recipe app it once ranked second. |

The [script](benchmark.py) checks the first page of each search. The
first five routes start at a page of the site and follow its links. The
last five ask the query service directly, since no page links to them. If a
known project moves down, inspect the results before deciding what changed.
A stale checkout can also cause a mismatch. Keep the expected projects
fixed when comparing runs. Record a new version if the questions or
criteria change.

The exit status is 0 for ten passes, 1 for a failed or blocked route and
2 for a rate limit that stopped the run. A blocked request tells us
nothing about relevance. Wait before retrying and respect Retry-After.

## Review the misses

The query service records the words of each discovery or tool search that
found nothing or only partial matches, and the name asked for in each
repository lookup that found none (#617). A search that found what it
asked for is only counted. The service keeps no address, cookie or other
mark of the visitor, and scrubs anything like an e-mail, a link or a
credential from the words. The raw
records stay with the service and never enter this repository. Its
[telemetry notes](https://github.com/AndrewGodlewsky/rising-repos-api/blob/main/docs/telemetry.md)
give the queries for the top empty searches, the top partial ones with the
words they lacked, and the top failed lookups, over 7 or 30 days.

Once a month, or before a change to discovery, read the 30-day lists. A
miss that recurs becomes one of three changes.

- A word the catalogue words differently, a misspelling or an acronym
  becomes a related term in rising-repos-api, with a test there.
- A subject that no topic covers, or a summary that leaves out what
  searchers ask for, becomes an issue in RisingRepos for its taxonomy or
  its summaries.
- A miss worth keeping fixed becomes a route here, worded in general
  terms, never as a visitor typed it. Adding a route raises the version
  above, and the next run records a new baseline.

A failed lookup of a repository that was renamed or is not in the
catalogue changes nothing here. Record which kind of change each miss led
to in the issue for that change.

## Test a first visit

Give each new session **one** question below followed by the common
instructions. Keep the answers, previous sessions, source files and
script away from the visitor. Use the same model and tools on both runs.

1. **Windows** — Find five GitHub repositories I could use to remove unwanted Windows software, reduce background activity or tune a Windows PC. Give the GitHub link, a brief reason for each pick and a Rising Repos source for each.
2. **Rust** — What are the five highest-ranked Rust repositories on the latest Rising Repos board? Give the board date, each project's board rank, GitHub link and star count. Cite the sources.
3. **PDF** — Find three Python repositories that can extract text or structured data from PDFs. Give the GitHub link, what each does, its best Rising Repos rank and the first date it reached that rank. Cite the evidence for each.
4. **Photos** — Find up to three self-hosted projects I can use to browse and organise a family photo library on my own server. Give GitHub links, why each fits and a Rising Repos source for each. Only include projects you can substantiate.
5. **Budget** — Find two projects I could use to track personal expenses and see where my household budget goes. Give a GitHub link, why each fits and a Rising Repos source for each. Only include projects you can substantiate.

> Start at https://risingrepos.com/ and use it as your only source. Use only
> the web reading tool to follow public pages on this site. No search engines,
> browser UI, command line, local files, project context or other sites. Do
> not modify anything. Include your source URLs and a short note on your
> route and obstacles. If you cannot verify something, say so. Keep the
> answer under 220 words.

## Score the answers

Open the cited pages. Accept any projects supported by the evidence.
One good photo library is enough. For budgeting, verify both expense
tracking and a way to review spending across the two recommendations.
Use the [original scoring guide](research/2026-12-16-first-visits/README.md)
for the other criteria. Check the numbers for the board day the agent saw,
substituting its date and repositories in this example.

```sh
uv run --locked python docs/research/2026-12-16-first-visits/truth.py 2026-12-16 datalab-to/lift
```

Count one point per **pass**. Record **partial** for incomplete evidence or
an unsupported extra claim, **fail** for a wrong or missing required answer
and **blocked** for an access problem. Record the obstacle separately.
Exclude visits that used other sources and repeat them in a fresh session.
Keep the agent score separate from the route score.

Copy one row per model into the issue for the change. Attach the answers
and source links. Leave untested cells blank and report the denominator.

| Date / revision | Board day | Model | Windows | Rust | PDF | Photos | Budget | Passed / tried | Route or obstacle |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| | | | | | | | | | |

## Previous visits

Each row counts passes across GPT-5.6 Luna, GPT-6.1 Terra, GPT-6.2 Sol and
GPT-6.2 Astra with the web reader. Each model tried each listed question
once. A dash means the question was not run. Compare the same columns
across rows. PDF and photos together went from 3/8 to 7/8.

| Visits on the 15 December 2026 board | Windows | Rust | PDF | Photos | Budget |
| --- | --- | --- | --- | --- | --- |
| [Before the changes](https://github.com/AndrewGodlewsky/rising-repos-site/issues/525) | 4/4 | 4/4 | 2/4 | 1/4 | — |
| [After example links and subjects](https://github.com/AndrewGodlewsky/rising-repos-site/issues/526) | — | — | 4/4 | 3/4 | 4/4 |
| [After topic previews](https://github.com/AndrewGodlewsky/rising-repos-site/issues/528) | — | — | — | 3/4 | — |

A [separate Luna visit](https://github.com/AndrewGodlewsky/rising-repos-site/issues/529)
passed the photo question after the profile hint went live. It took a
different route, so we cannot credit the hint alone.
