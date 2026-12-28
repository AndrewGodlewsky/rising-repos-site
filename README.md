# Rising Repos roadmap

[The roadmap](https://andrewgodlewsky.github.io/rising-repos-site/) follows
the seven issues for invite-only likes, #660 to #666. Two plans
come next: architecture diagrams for the repositories that rank (#667, #760,
#762) and a study of AGENTS.md files (#668, #761).
GitHub Pages publishes this directory on its own from the root of `gh-pages`.
The daily board at risingrepos.com has a separate deployment.

## What updates automatically

The page uses the header's GitHub issues search when it opens and every five
minutes while visible. It looks for `Invite-only likes`, `GitDiagram`,
`uhstray-io/agents.md` or `repository data plan` in the issue body. The issue links in the page select
which matches it displays. GitHub search can take time to index a change.
No token or scheduled job is needed.

A completed pilot issue counts towards progress. Each open idea follows its
own issue and never changes the pilot count. Other closed issues say Closed.
Among open issues, a hold takes precedence over work in progress, then
approval, then Planned for pilot issues and for `data-proposal="Planned"`, or
Proposed for any other open idea. `data-done` replaces the word Completed, as
it does for research that built nothing.

A step marked Data is an issue in the private RisingRepos repository. It has
no link and no automatic status: change its two status words by hand.

If GitHub limits requests or returns a partial set,
the last complete result stays in place with a notice. Without a successful
check the page shows the dated snapshot in the HTML.

## How to change the plan

Edit the phases, descriptions, links and fallback statuses in `index.html`.
Mark ideas outside the pilot with `data-proposal` on the article. Update the
search in the header to include their issues. Update the
snapshot date and completion count when refreshing the static copy.

## Design note

The page uses the board's paper and ink colours, rising mark, Rising Sans
and Rising Mono. The four font files travel with [their licence](OFL.txt).
Each phase groups disclosures beside its heading on wide screens and below
it on narrow screens. The issue number always leads straight to GitHub.
The theme starts from the device setting and the switch lasts for this visit.
