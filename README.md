# Rising Repos roadmap

[The roadmap](https://andrewgodlewsky.github.io/rising-repos-site/) follows
the seven issues for invite-only likes, #660 to #666. GitHub Pages publishes
this directory on its own from the root of `gh-pages`. The daily board at
risingrepos.com has a separate deployment.

## What updates automatically

The page asks GitHub for public issues whose body contains
`Invite-only likes` when it opens and every five minutes while visible.
The issue links in the page select which matches it displays. GitHub search
can take time to index a change. No token or scheduled job is needed.

A completed issue counts towards progress. Other closed issues say Closed.
Among open issues, a hold takes precedence over work in progress, then
approval, then Planned. If GitHub limits requests or returns a partial set,
the last complete result stays in place with a notice. Without a successful
check the page shows the dated snapshot in the HTML.

## How to change the plan

Edit the phases, descriptions, links and fallback statuses in `index.html`.
Keep the heading of each issue body searchable. When adding another project,
update the GitHub search and the link in the header together. Update the
snapshot date and completion count when refreshing the static copy.

## Design note

The page uses the board's paper and ink colours, rising mark, Rising Sans
and Rising Mono. The four font files travel with [their licence](OFL.txt).
Each phase groups disclosures beside its heading on wide screens and below
it on narrow screens. The issue number always leads straight to GitHub.
The theme starts from the device setting and the switch lasts for this visit.
