# Showing data so that it is understood

Researched 11 December 2026, for [the chart guide](../charts.md).

## The question

What makes a chart or a dashboard quick to understand and hard to misread,
and which agent skills or chart tools would help an agent draw better ones,
for this site and for the owner's other dashboards?

## Where it came from

The owner gave a research brief, written by another agent, on designing
dashboards for comprehension: principles, a chart-selection table, layout
patterns, checks, and a list of repositories, several of them found on
risingrepos.com's own boards. The brief built nothing and installed nothing,
and said so. It knew nothing of this site, so what it advised was read
against the standards, the style guide, and the design note before any of it
went into the guide.

Its design principles rest on these sources, which the guide links:

- [The Financial Times' Visual Vocabulary][ft]: chart forms by what they
  show.
- Nielsen Norman Group: [5 principles of visual design][nng-design],
  [minimising cognitive load][nng-load], and
  [recognition and recall][nng-recall].
- [Storytelling with Data on preattentive attributes][swd].
- Tableau's [visual best practices][tableau], [chart guidance][tableau-tips],
  and [dashboard refinement][tableau-refine].

[ft]:
  https://github.com/Financial-Times/chart-doctor/tree/main/visual-vocabulary
[nng-design]: https://www.nngroup.com/articles/principles-visual-design/
[nng-load]: https://www.nngroup.com/articles/minimize-cognitive-load/
[nng-recall]: https://www.nngroup.com/articles/recognition-and-recall/
[swd]: https://www.storytellingwithdata.com/blog/2011/10/google-example-preattentive-attributes
[tableau]:
  https://help.tableau.com/current/blueprint/en-us/bp_visual_best_practices.htm
[tableau-tips]:
  https://www.tableau.com/visualization/data-visualization-best-practices
[tableau-refine]:
  https://help.tableau.com/current/pro/desktop/en-gb/dashboards_refine.htm

The principles as the brief put them are a synthesis of those sources, and
the guide is a synthesis of the brief and of this site. No rule in either is
quoted from one source.

## What the guide took, and what it left

The guide took what holds on a static site that a reader comes back to each
day:

- Choosing a form by the reader's question, and treating an unusual form as a
  candidate that has to beat a familiar one.
- A card for each drawing before it is built: its question, its fields, its
  unit and comparison, its form, and its likeliest misreading.
- What a figure needs beside it: its unit, period, comparison, and scale; the
  difference between a multiple, a percent, and percentage points; and
  missing data that is never drawn as a 0.
- Position and length for exact comparison, and shade for a broad pattern; a
  bar from 0; days spaced as they passed; labels on the marks; one meaning per
  colour; never colour alone.
- Checking by tasks a reader does, and saying that an agent's reading stands
  in for a reader's and is not a test with readers.

Each of these was matched to a part the site already has, where there is
one, so that the guide's examples are the site's own.

It left what the site's standards already settle, or rule out:

- Filters, drill-downs, exports, and loading and error states, as a dashboard
  framework has them. The site's board already has its filters, and a page is
  built ahead of time and whole without its script (P3).
- Any chart library or rendering service. A page runs one script, its own,
  and requests nothing from another site (P1, P2). A dependency is a guarded
  path.
- Animation that draws a chart in. Nothing on a page moves after it is first
  drawn (P11).
- "Takeaway" headings as a default. They suit a report that argues a point.
  The site's pages are for looking around, and a board's figures change each
  day, so its headings name what they show.

## The skills and chart tools that were looked at

Each repository was read through the GitHub API on 11 December 2026: its
README, its skill files, and its licence. None was installed, cloned, or run
for this note. Two questions were asked of each. Does it help an agent design
a clear chart in any project? And does it help on this site, whose charts are
SVG written at build time, with no library, no outside request, and a tight
size limit?

| Repository | What it is | Licence | Any project | This site |
| --- | --- | --- | --- | --- |
| [cathrynlavery/diagram-design](https://github.com/cathrynlavery/diagram-design) | A Claude Code plugin that draws diagrams and charts as HTML and SVG, with a reference file for each of many types, bar, line, heatmap, scatter, and waterfall among them. Python and a headless browser only to export | MIT | Strong for diagrams, a supplement for charts | Its SVG is the right kind, but its pages load Google Fonts unless its font source is set to `system` |
| [Junhan2/ztd-charts](https://github.com/Junhan2/ztd-charts) | A React chart library whose `skills/ztd-charts/` holds a table from a question to a chart over 47 types, a list of mistakes, and one rule of emphasis: a single highlighted item in the accent | MIT | Good, as guidance | The guidance helps. Its steps that run `npx` packages do not apply |
| [microsoft/flint-chart](https://github.com/microsoft/flint-chart) | Five agent skills that teach Flint's own chart specification, compiled to Vega-Lite, ECharts, Chart.js, or Plotly, and an MCP server, local or hosted | MIT | Only in a project that adopts Flint. Its hosted server would receive the data | None |
| [nicobailon/visual-explainer](https://github.com/nicobailon/visual-explainer) | A plugin for explanatory HTML pages and slides, rendered by Node, with libraries from CDNs | MIT | Good for an explainer, not a dashboard | Poor |
| [markdown-viewer/skills](https://github.com/markdown-viewer/skills), documd-visuals | Routes a figure to a Vega, ECharts, PlantUML, or infographic block in a Markdown document | CC-BY-4.0 | Weak, for Markdown documents | None |
| [TingxiYu/academic-figure-skill](https://github.com/TingxiYu/academic-figure-skill) | Figures for scientific journals, with matplotlib and R. Its own description says it is not for dashboards | Apache-2.0 | None | None |
| [Financial-Times/chart-doctor](https://github.com/Financial-Times/chart-doctor), visual-vocabulary | Not a skill: the poster's text, nine relationships, each with its chart forms and when to use them | The repository's LICENSE is MIT, but the README's own licence section reserves all rights in its text to the Financial Times | Good, as ideas to rewrite and a source to link | Good: plain text, no runtime |

The brief listed others that were not read for this note. Some were chart
libraries, such as evilcharts and TanStack Charts. Others were the AntV
projects, Infographic and AVA. vivid-illustration-skill is for personal,
noncommercial use only. Several more were for financial charting. None of
them could be a dependency here, and only their galleries could serve as
ideas.

What the reading led to in the owner's own setup, outside this repository,
on 11 December 2026:

1. ztd-charts' `skills/ztd-charts/` folder was copied into the user's skills,
   with its MIT licence, for its question-to-chart table and its list of
   mistakes, and with a note that outside a project using the library only its
   guidance applies.
2. A short skill on choosing a chart was written in new words around the
   Visual Vocabulary's nine relationships, linking to the FT for the original,
   since the README's text is the FT's with all rights reserved.
3. diagram-design was kept and brought up to date. Its font source is to be
   set to `system` for any page that may make no outside request.

## Limits

- The repositories were judged by their documentation, not by use. No skill
  was tried on a chart of this site.
- Counts, versions, and features are as the repositories stood on
  11 December 2026, and may change.
- A repository's place on a board says that it was rising, not that it is
  sound, safe, or right for a project.
- chart-doctor's LICENSE file and its visual-vocabulary README disagree. The
  README's closing section says that its content is the Financial Times'
  with all rights reserved, so its text, the poster, and the FT's name are
  treated as not free to copy, and its ideas are restated instead.
