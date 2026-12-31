# Going live, and going back

How risingrepos.com was moved from the earlier site to the one this
repository's `main` builds, and how it is moved back. The runbook was written
for [RisingRepos#57](https://github.com/AndrewGodlewsky/RisingRepos/issues/57).
The switch was made under
[RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58),
which followed it step by step. That issue holds the day and time of the
switch, the result of every check before and after it, and each reading taken
from Cloudflare's dashboard; this file holds none of them.

Each fact below says how it was found and on which day. A fact can change
between the day it was read and the day it is relied on, so whoever goes back
reads each one again first.

## Who does what

The RisingRepos project can leave an agent working alone for a while, in what
it calls an unattended run. A step can have a different owner inside such a run
than outside one, so each step below names both.

| Part | During an unattended run | Outside one |
| --- | --- | --- |
| The checks before the switch, and after it | The agent | The user, or an agent the user asks |
| The switch | The agent. The user handed it this decision for the length of a run ([RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58)) | The user: they say when the site is ready, and they approve the pull requests |
| A step in Cloudflare's dashboard, or one that turns this repository's deploy workflow off or on | The user | The user |
| Going back | The user decides it and makes its dashboard steps. An agent never begins it on its own | The same |

Agents keep out of Cloudflare's dashboard because the project's rules give
every step there to the user, as the table says; nothing technical has been
shown to stop one. The one Cloudflare token an agent holds was created to read
the Pages project and nothing more, and no write has been tried with it. The
token that uploads is a secret of this repository's `deploy` environment, which
only the deploy job reads.

## Where things stand

These facts were read before the switch, on 2026-11-12 and again on
2026-11-16, at the UTC times given, and describe the arrangement that going
back returns to. "The API" means Cloudflare's API, read with GET requests and
the token that can only read. What the same facts were on the day of the
switch, and what they became after it, is on
[RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58).

| Fact | What was found | How it was found |
| --- | --- | --- |
| The Pages project | `risingrepos`, created on 2026-08-07. It takes direct uploads and has no connection to git | The API, the project, 2026-11-12 at 22:21, and again on 2026-11-16 at 06:44 |
| Its production branch | `main`. An upload under any other branch name, `preview` included, makes a preview deployment | The API, the project, at the same two times |
| The deployment that served risingrepos.com before the switch | The production deployment uploaded on 2026-10-16 at 18:38:52, from commit `4b5d97e`, which the tag `legacy-site` points at. It was the project's canonical deployment, its stage was `deploy: success`, and it was the only one holding the aliases risingrepos.com and www.risingrepos.com | The API, the project and its production deployments, 2026-11-12 at 22:21 and 22:22, and 2026-11-16 at 06:44. The tag, with `git rev-parse legacy-site^{commit}` in this repository |
| Earlier production deployments | 43, of 44 production deployments in all, on both days. The nine just before the live one, from 2026-09-24 to 2026-10-09, were each uploaded from `main` and each has the stage `deploy: success` | The API, the production deployments, 2026-11-12 at 22:21, and the count again on 2026-11-16 at 06:44 |
| Preview deployments | 30 on 2026-11-16, one more after each push to `main`. The newest, uploaded on 2026-11-15 at 23:31:34, held the alias `preview.risingrepos.pages.dev` | The API, the preview deployments, 2026-11-16 at 06:44 |
| The addresses the project answers on | `risingrepos.pages.dev`, and two custom domains, `risingrepos.com` and `www.risingrepos.com`, both `active` | The API, the project's domains, 2026-11-12 at 22:22. The same three names on 2026-11-16 at 06:44 |
| How `www` is served | Like the bare domain, from the same deployment: `https://www.risingrepos.com/` answers 200 with the same page, and is not redirected. `http://` on either name answers 301, to the same name over `https://` | `curl -sI` on the four addresses, 2026-11-12 at 22:21 and 2026-11-16 at 06:58 |
| What risingrepos.com states | `rr:board-date` 2026-10-16 and `rr:build-ts` 2026-10-16T18:38:34+00:00, and no `rr:published-at` | `curl -s`, three times on 2026-11-12 at 22:21, and once on 2026-11-16 at 06:58 |
| An address the earlier site holds no page for | 200, with the earlier site's front page | `curl` on `/archive/` and `/no-such-page/` of risingrepos.com, 2026-11-12 at 22:25 and 2026-11-16 at 06:58 |
| The same addresses on the preview | 404, with this site's not-found page | The same, 2026-11-12 at 22:25, and `/no-such-page/` on 2026-11-16 at 06:58 |
| The preview's `noindex` mark | Two parts. Cloudflare adds the header `x-robots-tag: noindex` to an answer from a preview address, and the build puts `<meta name="robots" content="noindex">` in each page of an upload that is not production | `curl -sI` and `curl -s` on the preview, 2026-11-12 at 22:21 and 2026-11-16 at 06:58 |
| Always Online | **Unknown.** The switch belongs to the zone `risingrepos.com`, which is out of the read-only token's sight | The API: `GET /zones?name=risingrepos.com` came back with an empty list, 2026-11-12 at 22:22. Only the dashboard shows it, so check 2 before the switch asks for it |
| The rollback action in the dashboard | **Unknown.** The API answers about deployments, and nothing about the dashboard's menus | Not read: only the dashboard shows it. Check 3 before the switch asks for it |

**A reading of the live page that can be compared.** Until 26 November 2026
Cloudflare added a script to each answer, and one line of it was different
every time, so two fetches of the whole page never had the same hash. Leaving
that line out gave a hash that held from one request to the next. The owner
turned that script off on 26 November 2026, so the `grep` now leaves nothing
out, and the command still works as it is (#146):

```sh
curl --silent https://risingrepos.com/ | grep --invert-match '__CF$cv$params' | sha256sum
```

On 2026-11-12 at 22:21 UTC, three fetches of risingrepos.com and one of
www.risingrepos.com each gave
`ef2c4506a5466ed57935273e0d5b830f37b75d2d139ce0cfcaca97d17ce16c95`, which is
also what [RisingRepos#38](https://github.com/AndrewGodlewsky/RisingRepos/issues/38)
read that morning. Fetched the same way on 2026-11-16 at 06:58 UTC, three
times from risingrepos.com and once from www.risingrepos.com, the earlier site
gave the same hash each time. That is the hash a rollback is checked against.

## What Cloudflare's documentation says

Nothing in this section has been tried on this project. It was read on
2026-11-12.

- [Rollbacks](https://developers.cloudflare.com/pages/configuration/rollbacks/):
  a rollback makes an earlier production deployment the live one, at once.
  Any production deployment that built successfully can be chosen. A preview
  deployment cannot. In the dashboard the action is in the project's
  **Deployments**, under **All deployments**, in the three-dot menu of the
  deployment to go back to: **Rollback to this deployment**, and then a
  confirmation. Nothing on the page speaks of Direct Upload projects, the
  kind this project is.
- [The API's rollback call](https://developers.cloudflare.com/api/resources/pages/subresources/projects/subresources/deployments/methods/rollback/):
  a `POST` to the deployment's `rollback` address, which needs the permission
  `Pages Write`. The token that can only read lacks it, so the call has never
  been made.
- [Preview deployments](https://developers.cloudflare.com/pages/configuration/preview-deployments/#preview-indexing-by-search-engines)
  and [Serving Pages](https://developers.cloudflare.com/pages/configuration/serving-pages/#headers):
  Pages adds `X-Robots-Tag: noindex` to every answer from a preview address,
  and to no other.
- [Asset retention](https://developers.cloudflare.com/pages/configuration/serving-pages/#asset-retention):
  a data center may keep handing out a file it cached for as long as seven
  days after a newer deployment. The preview showed this: a page that the
  newest deployment had dropped was still served by the data centers that had
  cached it, and only at that one address
  ([RisingRepos#71](https://github.com/AndrewGodlewsky/RisingRepos/issues/71)).
- [Always Online](https://developers.cloudflare.com/cache/how-to/always-online/):
  a switch on the zone's **Caching**, **Configuration** page. While it is on and
  Cloudflare cannot reach the site, Cloudflare can answer with a copy kept by
  the Internet Archive.

**Not in the documentation, and so the agent's reading.** After a rollback, the
next upload under the production branch becomes the live deployment again: in
the API's answer of 2026-11-12, the newest production deployment is the
canonical one. So going back stops the uploads to production before it rolls
back.

## Why the rollback has not been rehearsed

Rolling back swaps which production deployment answers at risingrepos.com, and
a preview can never be the one swapped in. A practice run would therefore
alter the live site while it ran. The only other way to practise is a second
Pages project, which is a change to the Cloudflare account and the user's to
make. The agent's token can only read, so it could do neither.

So whether the way back is open can only be seen once the switch has left an
earlier production deployment behind it. Seeing it is the first step after
the switch: step 1 under "After the switch".

## The lines the switch changes

The switch edited these lines and nothing else that decides an address, and
every row now stands on its "After go-live" side. Going back moves each of
them to its other side. `tests/test_runbook.py` holds the table to the files:
each file holds one side of its row, once, every row is on the same side, and
every line of a workflow or of the eval's code that names either address, or
sets the Pages branch, is a row here.

| File | Before go-live | After go-live |
| --- | --- | --- |
| `.github/workflows/deploy.yml` | `PAGES_BRANCH: preview` | `PAGES_BRANCH: main` |
| `.github/workflows/deploy.yml` | `INDEXNOW_SITE: https://preview.risingrepos.pages.dev` | `INDEXNOW_SITE: https://risingrepos.com` |
| `.github/workflows/stale-check.yml` | `default: https://preview.risingrepos.pages.dev/` | `default: https://risingrepos.com/` |
| `.github/workflows/stale-check.yml` | `DEFAULT_ADDRESS: https://preview.risingrepos.pages.dev/` | `DEFAULT_ADDRESS: https://risingrepos.com/` |
| `.github/workflows/site-eval.yml` | `default: https://preview.risingrepos.pages.dev/` | `default: https://risingrepos.com/` |
| `evals/site/measure.py` | `DEPLOYED_SITE = "https://preview.risingrepos.pages.dev"` | `DEPLOYED_SITE = "https://risingrepos.com"` |
| `evals/site/accepted.json` | `"base": "https://preview.risingrepos.pages.dev",` | `"base": "https://risingrepos.com",` |

What each one does:

- **`PAGES_BRANCH`** names the Pages branch of every upload. Set to `main`, an
  upload is a production deployment, and the build leaves the `noindex` tag
  out of the pages. The header goes with it, because risingrepos.com is not a
  preview address. So this one line removes both parts of the mark. Set to
  `preview`, it puts both back on whatever is uploaded next.
- **The stale check's two lines** are the address a run started by hand reads
  by default, and the address a scheduled run reads. Left on the preview,
  which stopped changing once uploads went to production, the check would post
  a false alarm at every run.
- **The site eval's two lines** are the address a run by hand measures by
  default, and the address it measures after each deploy. Left on the preview,
  the measurement after each deploy would keep looking for a board day that
  never appears there, and fail.
- **`accepted.json`'s `base`** is held to the address in `measure.py` by
  `tests/test_site_eval.py`, so the two move together. Its numbers were
  measured on the preview, and the limits now in `limits.json` were set
  there ([RisingRepos#74](https://github.com/AndrewGodlewsky/RisingRepos/issues/74)).
  The first runs on the live address are judged against them, and
  [RisingRepos#113](https://github.com/AndrewGodlewsky/RisingRepos/issues/113)
  replaces the numbers from a run there, in a pull request of its own.

The tests that hold these lines moved with them, in the same pull request, and
move back with them: `tests/test_workflow.py`, `tests/test_stale_check.py`,
`tests/test_site_eval_workflow.py`, and `tests/test_site_eval.py`. So did the
words around them: the comments over `PAGES_BRANCH` and `DEFAULT_ADDRESS`,
which are rewritten with the lines under them; `measure.py`'s docstrings and
the words of the eval's summary; `evals/site/README.md`; and this repository's
`README.md`, under "The live site and the preview" and "The stale check".

**In the RisingRepos repository**, in a pull request of its own, which merges
after this repository's:

- A publish to the site reads the site's page back after it pushes, and the
  address it reads is the setting `RISINGREPOS_SITE_ADDRESS`. Its default, in
  `src/risingrepos/config.py`, was the preview before go-live and is
  `https://risingrepos.com/` after it. The scheduled task that publishes each
  day does not set the variable (see check 6), so the default is what it
  reads: the switch reaches it once the copy of RisingRepos that the task runs
  holds the change, and the task is not registered again. The default is held
  by `tests/test_config.py` and `tests/test_cli.py`, and given in `README.md`
  and `.env.example`, which change with it.
- Where the data goes does not change: a publish still pushes to this
  repository's `main`.
- Its documents that described the preview as the place the rebuilt site is
  shown say that the rebuilt site is live, in the same pull request.

## What the site depends on in Cloudflare

Eight settings of the zone are not in this repository's files. The site's
crawlers (#170) depend on the first two, the owner's reports from Google and
Bing on the third (#159), and the query service that `/llms.txt` names on the
fourth and fifth (#180). The last three close what a security review found
open (#349, #351, #350), and trendingrepos.com, which redirects here, holds
the same three. Each is recorded here with where it is set, how it is checked,
and how it is undone. Last comes which of the Pages project's deployments are
kept (#352), which no setting holds.

### The `www` redirect

Set on 26 November 2026, through Cloudflare's API at the owner's request.

- **Where:** the zone's Redirect Rules (the `http_request_dynamic_redirect`
  phase), as its one rule, with the ref `www_to_apex`.
- **When it applies:** `(http.host eq "www.risingrepos.com")`.
- **What it does:** a 301 to `concat("https://risingrepos.com",
  http.request.uri.path)`, with the query string kept. The target is built from
  the path alone, so a query string is not carried twice.
- **How it is checked:**
  `curl -sI "https://www.risingrepos.com/days/2026-11-20/?lang=Rust"` answers
  301 with `location: https://risingrepos.com/days/2026-11-20/?lang=Rust`, and
  `curl -sI http://www.risingrepos.com/how-it-works/` answers 301 to
  `https://risingrepos.com/how-it-works/`. Both were seen so after the rule was
  made, and `https://risingrepos.com/` still answers 200.
- **How it is undone:** delete the rule `www_to_apex` under Rules, Redirect
  Rules.

### Crawler Hints

Turned on by the owner in the dashboard, and applied at 00:04 UTC on 27
November 2026.

- **Where:** Caching, Configuration, Crawler Hints. Cloudflare documents no API
  setting that turns it on.
- **How it is checked:** Cloudflare's API reads the zone flag
  `crawlhints_enabled` as `true`
  (`GET /zones/<zone>/flags/products/cache/changes`).
- **How it is undone:** turn it off in the same place.
- **What it does here:** most likely nothing. Cloudflare says it pings
  IndexNow on a cache MISS, and every page of the site answers
  `cf-cache-status: DYNAMIC`. So the deploy job tells IndexNow of the newest
  board day's pages itself (#316, README.md, "The workflow"), and Crawler Hints
  is left on, since it costs nothing.

### Google's verification record

Added by the owner at 16:03 UTC on 27 November 2026, when they verified the
site in Google Search Console as a Domain property, which covers `www` and
every path. Bing Webmaster Tools took the site in by importing it from Search
Console, and has no record of its own in the zone.

- **Where:** the zone's DNS records, as a TXT record on `risingrepos.com`
  whose value begins `google-site-verification=`.
- **Why it stays:** Google keeps a site verified only while the record is
  there, even after verification has succeeded
  ([Verify your site ownership](https://support.google.com/webmasters/answer/9008080)).
  A tidying of the DNS that deletes it takes away the owner's reports on how
  Google finds and shows the site.
- **How it is checked:** `nslookup -type=TXT risingrepos.com 1.1.1.1` lists
  it, as it did a few minutes after it was added.
- **How it is undone:** delete it under DNS, Records, which is only wanted when
  the site leaves Search Console.

### Ordinary HTTP clients and the static Worker

On 28 December 2026 the default Python urllib client received Cloudflare
error 1010 on the home page, `/robots.txt`, `/llms.txt`, discovery and the
agent tools. Naming the application in the User-Agent gave 200 on all five
(#766). A network filter that reports an uncategorised domain needs a
separate review by its administrator. A change here cannot reach it.

**The query service.** For AndrewGodlewsky/rising-repos-api#43, check
Security Events for Browser Integrity Check. The service already runs on a
Worker route. Under Rules, Configuration Rules, turn off only
[Browser Integrity Check][integrity] for this expression.

```
(http.host eq "risingrepos.com" and
 ((http.request.method in {"GET" "HEAD"} and starts_with(http.request.uri.path, "/api/")) or
  (http.request.method eq "POST" and http.request.uri.path eq "/api/mcp")))
```

Keep the rate limit below. Check discovery and the agent tools as below.
Watch errors and usage. Disable the rule to undo it.

**The pages.** [Pages checks a second time][integrity] even when the zone
has an exception. The following steps move public requests to Workers
static assets, keeping Pages up to date underneath. They are a procedure
for the switch, not a record of a switch already made.

1. Check that the name `risingrepos-static` is unused on the account and
   that the site's DNS record is proxied. Keep the Pages domain attached.
   Record the existing routes, including the query service and the pilot.
2. Give a separate account token Workers Scripts Edit on that account.
   Store it as `STATIC_WORKER_TOKEN` in this repository's `deploy`
   environment, restricted to `main`. Keep the Pages token as it is.
   Set the `deploy` environment's variable `WORKERS_STATIC_ASSETS` to `on`. Run
   `gh workflow run deploy.yml --ref main` and check that both uploads
   succeeded on the newest commit. Neither a preview nor a workers.dev
   address is enabled. [Wrangler leaves the routes to the dashboard][routes].
3. Add just the route `risingrepos.com/llms.txt` to `risingrepos-static`.
   In a second configuration rule turn off only Browser Integrity Check
   for the host `risingrepos.com`, methods GET and HEAD and exact path
   `/llms.txt`. Check the guide with both clients before going further.
4. Keep the more specific routes for the query service and the pilot.
   Add `risingrepos.com/*` to the static Worker and remove its single
   guide route. Replace the second rule's expression with the following.

```
(http.host eq "risingrepos.com" and http.request.method in {"GET" "HEAD"} and
 not starts_with(http.request.uri.path, "/api/") and
 not starts_with(http.request.uri.path, "/pilot/") and
 not (http.request.uri.path in {"/api" "/pilot"}))
```

**Check the switch.** Run this with Python 3.14 before and after. Each
request should reach the expected content with both sets of headers.
Check the newest board day against the upload, the security headers on
the root and the SVG, `/.well-known/security.txt`, the site's 404 page,
and that the pilot still asks for sign-in. Read the next deploy and site
eval. A manual deploy needs a manual eval.

```python
import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

for agent in (None, "RisingReposAccessCheck/1.0"):
    for path in (
        "/llms.txt",
        "/",
        "/robots.txt",
        "/latest.json",
        "/api/discover?q=pdf&lang=Python&kind=library&format=json",
        "/api/mcp",
    ):
        headers = {"User-Agent": agent} if agent else {}
        data = None
        if path == "/api/mcp":
            headers.update({"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
            data = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}).encode()
        request = Request("https://risingrepos.com" + path, data=data, headers=headers)
        try:
            reply = urlopen(request, timeout=15)
        except HTTPError as error:
            reply = error
        with reply:
            body = reply.read()
            if reply.status == 200 and path == "/api/mcp":
                result = [tool["name"] for tool in json.loads(body)["result"]["tools"]]
            elif reply.status == 200 and path.startswith("/api/discover"):
                result = json.loads(body)["total"]
            elif reply.status == 200 and path == "/latest.json":
                result = json.loads(body)["board_day"]
            else:
                result = body[:100]
            print(agent, path, reply.status, reply.headers.get("cf-ray"), result)
```

**Go back.** Check that Pages received the newest board. Remove only the
routes for `risingrepos-static` and disable the second rule. Verify the
board on Pages before removing the variable. Disabling uploads alone
would leave a Worker serving an old board. If retiring the Worker, remove
its token from the environment and revoke it at Cloudflare.

[integrity]:
  https://developers.cloudflare.com/waf/tools/browser-integrity-check/
[routes]:
  https://developers.cloudflare.com/workers/configuration/routing/routes/

### The query service's route

Deployed at 19:43 UTC on 27 November 2026 by the workflow of
AndrewGodlewsky/rising-repos-api, whose own repository holds the Worker, its
deploy, and the Cloudflare token that deploy uses. Nothing in this repository
deploys or changes it.

- **Where:** Workers Routes of the zone, as the route `risingrepos.com/api/*`
  of the Worker `rising-repos-api`. The site's pages are under no route, so
  Pages serves them as before.
- **What it does:** answers `/api/search` and `/api/repo/<owner>/<name>` from
  the site's own `/repos.tsv`, which it fetches again every ten minutes, and
  answers any other address under `/api/` with a 404.
- **How it is checked:** `curl -s "https://risingrepos.com/api/search?q=pdf"`
  answers 200 with a first line that counts the matches, and
  `https://risingrepos.com/` still answers 200 with the site's page. Both were
  seen so a few minutes after the deploy.
- **How it is undone:** delete the route under Workers Routes, which leaves
  every address under `/api/` to Pages, which answers it with the site's 404.
  `/llms.txt` names the service's addresses, so a revert of #180 goes with it.

### The query service's rate limit

Made on 27 November 2026, through Cloudflare's API at the owner's request
(Task 7 of the plan for AndrewGodlewsky/rising-repos-api#1), so that one
visitor could not spend the Workers Free plan's 100,000 requests a day on its
own. The account is on Workers Paid (the owner, 30 November 2026), which has
no daily cap: requests past the 10 million a month it includes cost $0.30 a
million, and CPU time past the 30 million milliseconds it includes costs $0.02
a million milliseconds
([Workers pricing](https://developers.cloudflare.com/workers/platform/pricing/)).
So the rule now keeps one visitor from running up that bill. A request it
refuses is answered 429 by Cloudflare and never reaches the Worker, which
answers no 429 of its own, and Cloudflare bills only the requests that reach a
Worker.

- **Where:** Security, Security rules, Rate limiting rules (the zone's
  `http_ratelimit` phase), as its one rule, named "Query service: one
  visitor's requests to /api/". The zone's Free plan allows one rate limiting
  rule, so another would need this one changed or a paid plan for the zone.
- **When it applies:** `(starts_with(http.request.uri.path, "/api/"))`. The
  site's pages are never counted.
- **What it does:** counts each visitor by IP address, within each of
  Cloudflare's data centres, and when one sends more than 50 requests in
  10 seconds, answers its further requests 429 for 10 seconds. Ten seconds is
  the only period and the only block the zone's Free plan offers.
- **Why 50:** a visiting agent that reads every page of a search for "pdf"
  makes 7 requests, and the companies whose agents read for many people fetch
  from shared addresses, so the number is set well above what one agent
  needs. Cloudflare counts approximately: of 120 requests sent in 6 seconds
  from one machine after the rule was made, 111 were answered and 9 were
  refused with 429.
- **How it is checked:** under Security, Analytics, Events, filtered to the
  action Block and the service Rate limiting, the blocked requests are listed.
  Blocks of real agents there are the sign to raise the number.
- **How it is changed:** edit the rule under Rate limiting rules, and change
  "Requests" (50), then Deploy; the period and the block stay at 10 seconds on
  the zone's Free plan. Through the API, it is the one rule of
  `GET /zones/<zone>/rulesets/phases/http_ratelimit/entrypoint`, and its
  `ratelimit.requests_per_period`.
- **How it is undone:** delete the rule, which leaves `/api/` to Cloudflare's
  protection against attacks alone, which every plan has.

### The testers' pilot and Zero Trust's user limit

Noted on 27 December 2026, at the owner's request (#661). The owner has
since set up what the pilot uses at Cloudflare. How each part is made, and
how it is looked after, is in the README of the pilot's private repository.

- **What it uses:** a Worker at `/pilot/` with a D1 database; an Access
  application and policy on that path; a rule group, which is the invitation
  list; an API token that can change the group; and Email Sending, for the
  invitation (see "The records that say who sends mail for the domain").
- **When it ends:** after 21 February 2027, `PILOT_ENDS` in
  `sitebuild/paths.py`, the service closes and deletes every tester and like by
  itself. The rest is taken down by hand, as rule 6 of
  [0014](docs/adr/0014-invited-testers-may-have-their-likes-kept.md) says: the
  database, then the Access application and its users. The token and the rule
  group go too, and any file of likes the owner downloaded.

- **How many people:** the owner expects fewer than 50 users.
- **The limit:** the Zero Trust Free plan has a limit of 50 users
  ([plans](https://www.cloudflare.com/plans/sase-zero-trust.md)). A person
  takes a seat on first signing in and holds it until removed. Once every seat
  is taken, further people who try to sign in are blocked
  ([seats](https://developers.cloudflare.com/cloudflare-one/team-and-resources/users/seat-management/)).

### HTTPS alone

Set on 3 December 2026, through Cloudflare's API at the owner's request
(#349), on this zone and on trendingrepos.com. Until then the query service
answered over plain HTTP: Pages redirects its own pages to HTTPS, and a
Worker's route answers whatever reaches it, so
`http://risingrepos.com/api/search?q=pdf` answered 200. No answer told a
browser to ask for HTTPS the next time. HSTS began at an age of a day, to see
that nothing broke, and was raised to a year on 12 December 2026, at the
owner's request, on both zones, when eight days had passed without a fault.

- **Where:** SSL/TLS, Overview, for the encryption mode, and SSL/TLS, Edge
  Certificates, for the other three. Through the API they are the zone
  settings `ssl`, `always_use_https`, `security_header`, and
  `min_tls_version`, each at `/zones/<zone>/settings/<name>`.
- **What each does:**
  - **Always Use HTTPS**, on. A request over plain HTTP is answered 301 to the
    same address over HTTPS, before the Worker or Pages sees it.
  - **HSTS**, on. Every answer carries
    `Strict-Transport-Security: max-age=31536000`, so a browser that has
    visited asks for HTTPS by itself for the next year. It names no subdomains
    and asks for no preloading.
  - **Minimum TLS version**, 1.2. Cloudflare says that a Pages custom domain is
    served with a certificate Pages manages, which the zone's setting does not
    reach
    ([Compliance and vulnerabilities](https://developers.cloudflare.com/ssl/reference/compliance-and-vulnerabilities/)).
    So on risingrepos.com the setting says what the edge already did, and on
    trendingrepos.com, which Pages does not serve, it is the setting that
    refuses TLS 1.0 and 1.1.
  - **Encryption mode**, Full (strict), where it was Full. Cloudflare checks
    the certificate of what it fetches from.
- **How it is checked:**
  `curl -sI "http://risingrepos.com/api/search?q=pdf"` answers 301 with
  `Location: https://risingrepos.com/api/search?q=pdf`,
  `curl -sI https://risingrepos.com/` answers 200 with
  `Strict-Transport-Security: max-age=31536000`, and
  `curl -sI --tls-max 1.1 https://trendingrepos.com/` fails to connect. All
  three were seen so after the change, and the pages, `/llms.txt`, and the
  query service still answered 200 over HTTPS. The year's age was seen on the
  home page, `/days/`, the query service, and trendingrepos.com's redirect
  after it was raised.
- **What is left:** subdomains wait until every name under the domain answers
  over HTTPS, and preloading is left alone, since a domain is slow to take off
  the browsers' list.
- **How it is undone:** put each setting back in the same place. HSTS is
  undone by setting its age to 0, and not by turning it off alone: a browser
  keeps asking for HTTPS until the age it was last given runs out, and an age
  of zero tells it to stop
  ([RFC 6797](https://www.rfc-editor.org/rfc/rfc6797), section 6.1.1). So HSTS
  goes to 0 before HTTPS is ever taken away, and waits out the old age, which
  is now a year.

### The records that say who sends mail for the domain

Added on 3 December 2026, through Cloudflare's API at the owner's request
(#351), on this zone and on trendingrepos.com. Neither domain takes mail in,
and trendingrepos.com sends none. These records let a mail server refuse a
message that falsely claims to come from either domain.

Since 27 December 2026 risingrepos.com sends one kind of mail: the invitation
to the testers' pilot, from the name `pilot` at the domain, when the owner asks
for it (#665). The owner set the domain up under Compute, Email Service, Email
Sending. The first one arrived with the three records below in place.

- **What sending added:** records under `cf-bounce.risingrepos.com`, which are
  MX records for mail that comes back and a TXT record that names Cloudflare's
  servers, and the signing key at `cf-bounce._domainkey.risingrepos.com`. A
  message that Cloudflare signs with that key passes the `_dmarc` record.
- **Where:** the zone's DNS records, three on each domain:
  - a TXT record on the domain itself, `v=spf1 -all`, which says that no
    server sends mail with that exact name as its return address. Cloudflare's
    mail returns to `cf-bounce` instead;
  - a TXT record on `_dmarc`, `v=DMARC1; p=reject;`, which asks a receiver to
    refuse mail that fails. It names no address for reports, since DNS is
    public;
  - an MX record on the domain itself with priority 0 and the target `.`, the
    null MX of [RFC 7505](https://www.rfc-editor.org/rfc/rfc7505), which says
    that the domain accepts no mail.
- **What they bind:** mail sent from this domain by any service but
  Cloudflare's, a newsletter say, or an alarm, is refused until that service
  has records of its own here.
- **How it is checked:** `nslookup -type=TXT risingrepos.com 1.1.1.1` lists
  the first beside Google's verification record,
  `nslookup -type=TXT _dmarc.risingrepos.com 1.1.1.1` lists the second, and
  `nslookup -type=MX risingrepos.com 1.1.1.1` answers with preference 0 and
  the root as the mail exchanger. All three were seen so after the records
  were added, and the same for trendingrepos.com.
- **How it is undone:** delete the three under DNS, Records. Google's
  verification record is a fourth TXT record on the same name, and stays. To
  stop the domain sending, take it out of Email Sending, and check that the
  `cf-bounce` records went with it.

### Signed DNS, and the certificate authorities that may issue

Made on 12 December 2026, through Cloudflare's API at the owner's request
(#350), on this zone and on trendingrepos.com. Until then a resolver had no way
to tell a forged answer for either domain from the real one, and any
certificate authority could issue a certificate for either.

- **Where:** DNS, Settings, DNSSEC, for the signing, and DNS, Records, for the
  CAA records. Through the API they are `/zones/<zone>/dnssec` and the zone's
  records of type `CAA`.
- **DNSSEC:** Cloudflare signs every answer of the zone (algorithm 13, ECDSA
  P-256), and a DS record for the domain in `.com` tells a validating resolver
  to expect it. Both domains are registered with Cloudflare Registrar, which
  adds that DS record by itself
  ([DNSSEC](https://developers.cloudflare.com/learning-paths/application-security/default-traffic-security/dnssec/)).
  So the zone's DNSSEC status reads `pending` from the moment signing is turned
  on until `.com` holds the DS record, and `active` after.
- **The registrations:** both domains are locked against transfer and renew
  themselves. The security review said that trendingrepos.com was registered
  elsewhere: the account's list of registered domains gives 30 a page, and
  trendingrepos.com is on the second. Both registrar and registry say it is
  with Cloudflare (IANA registrar 1910).
- **CAA:** eight records on each domain, an `issue` and an `issuewild` for each
  of the four certificate authorities Cloudflare names for its certificates
  ([Certificate authorities](https://developers.cloudflare.com/ssl/reference/certificate-authorities/)):
  `letsencrypt.org`, `pki.goog; cansignhttpexchanges=yes`, `ssl.com`, and
  `sectigo.com`. Once a zone holds any CAA record, Cloudflare adds records of
  its own, which the dashboard does not list
  ([CAA records](https://developers.cloudflare.com/ssl/edge-certificates/caa-records/)).
  On 12 December 2026 those also named `comodoca.com` and `digicert.com`. A
  certificate authority may issue when any one record names it, so Cloudflare's
  own records can widen the list and never narrow it.
- **What the CAA records bind:** every certificate the site serves comes from a
  named authority: the Pages certificate from Google Trust Services, and the
  zone's Universal certificates from Google Trust Services with a backup from
  Let's Encrypt. A certificate from any other authority, an uploaded one say,
  needs that authority's record added first, or it is refused, and a renewal
  with it fails
  ([Pages custom domains, "CAA records"](https://developers.cloudflare.com/pages/configuration/custom-domains/#caa-records)).
- **How it is checked:** Windows' `nslookup` knows neither type, so ask
  Cloudflare's resolver over HTTPS.
  `curl -s -H "accept: application/dns-json" "https://cloudflare-dns.com/dns-query?name=risingrepos.com&type=CAA"`
  lists the twelve values, and the same with `type=DNSKEY` lists the zone's
  two keys. The same with `type=DS` lists the DS record once `.com` holds it,
  and from then on every answer for the domain reads `"AD":true`, which says
  the resolver checked its signature. All but the DS record were seen so after
  the change, and the pages, `/llms.txt`, and the query service still answered
  200.
- **How it is undone:** for DNSSEC, the order matters. Set the status to
  `disabled` first: Cloudflare goes on signing while the DS record leaves
  `.com`. Once the `type=DS` query answers empty, wait one and a half times
  the DS record's TTL before deleting the zone's DNSSEC with
  `DELETE /zones/<zone>/dnssec`, since keys removed while `.com` still points
  at them break every lookup of the domain
  ([DNSSEC troubleshooting](https://developers.cloudflare.com/dns/dnssec/troubleshooting/)).
  For CAA, delete the eight records under DNS, Records.

### The deployments the project keeps

Cleared on 12 December 2026, through Cloudflare's API at the owner's request
(#352). Every upload stays a deployment, served at its own
`https://<id>.risingrepos.pages.dev` with the pages, the data, and the headers
it was uploaded with. The project held 217: 186 production deployments, back
to 7 August 2026, the oldest of them without the security headers of #247, and
31 preview deployments, the newest of which held the alias
`preview.risingrepos.pages.dev`.

- **What is kept:** the ten newest production deployments, the live one among
  them, for a rollback to an upload of the last few days, and the production
  deployment of 16 October 2026 from commit `4b5d97e`, `8a58f980`, which
  "Going back" below rolls back to. The 206 others were deleted.
- **The preview address:** deleting the preview deployment that held the alias
  took the alias with it, so `https://preview.risingrepos.pages.dev/` answers
  404. Going back's step 5 makes a new preview with its first upload, so the
  way back does not need the old one.
- **How it is checked:** the project's deployments, read through the API, are
  those eleven. After the deletions, `https://risingrepos.com/`,
  `https://risingrepos.pages.dev/`, and `https://8a58f980.risingrepos.pages.dev/`
  answered 200, and the preview address and a deleted deployment's own address
  answered 404.
- **How it is done again:** the deployments grow by one with each push to
  `main`, so the clearing is repeated now and then, by hand. List the project's
  deployments (`GET /accounts/<account>/pages/projects/risingrepos/deployments`,
  25 a page), keep the ten newest production deployments and `8a58f980`, and
  delete each of the rest
  (`DELETE /accounts/<account>/pages/projects/risingrepos/deployments/<id>`;
  the one that held the preview's alias was sent with `force=true`). Check
  first that the deployment holding the alias `https://risingrepos.com` is
  among those kept. It is done by hand, and not by a scheduled workflow,
  because such a workflow would be one more job holding a Cloudflare token
  that can delete.
- **How it is undone:** it is not. A deleted deployment is gone, and an upload
  of the commit it came from is a new deployment. The tag `legacy-site` keeps
  the earlier site's source in any case.

## What was built after this runbook was written

When this runbook was first written, on 2026-11-12, four parts of RisingRepos
did not exist: the daily job
([RisingRepos#51](https://github.com/AndrewGodlewsky/RisingRepos/issues/51),
[#52](https://github.com/AndrewGodlewsky/RisingRepos/issues/52), and
[#53](https://github.com/AndrewGodlewsky/RisingRepos/issues/53)), the database's
backup ([RisingRepos#6](https://github.com/AndrewGodlewsky/RisingRepos/issues/6)),
the daily job's alarms
([RisingRepos#54](https://github.com/AndrewGodlewsky/RisingRepos/issues/54)),
and the site's own notice of an old board
([RisingRepos#56](https://github.com/AndrewGodlewsky/RisingRepos/issues/56)).
All four were built before the switch. Check 6 compared each of them with this
runbook on 2026-11-16, and
[RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58)
lists every place it looked at. What each turned out to need:

- **The daily job** publishes with the read-back above, and needs the address
  change and nothing else. Its scheduled task hands the job only the settings
  it was registered with, and `RISINGREPOS_SITE_ADDRESS` is not one of them,
  so the job reads back whatever address the default in its own copy of
  RisingRepos names.
- **The backup** copies the database and names no address of the site.
- **The alarms** name no address of the site either. One of them bears on the
  timing of the switch: a read-back that fails fails the day's publish, and
  the daily job then raises `failed at publish` (check 7).
- **The notice** is part of this repository's pages, reads only what its own
  page states, and names no address, so it moved with the pages.

None of the four adds a row to "The lines the switch changes".

## Before the switch

Each check is made on the day of the switch, and its result is recorded on
[RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58).
A check that fails stops the switch until the fault is put right or the user
decides.

1. **Read the Pages project again.**
   Who: the agent, in a run; outside one, an agent the user asks.
   Through the API, read the production branch, the canonical deployment, and
   the production deployments. It passes when the production branch is `main`,
   and the deployment that holds the aliases risingrepos.com and
   www.risingrepos.com is a successful production deployment. Record that
   deployment's date and commit: it is the one a rollback goes back to. If the
   production branch is not `main`, stop: an upload under `main` would then be
   a preview, and the arrangement that ADR 0009 in RisingRepos describes has to
   be looked at again first.
2. **Read Always Online.**
   Who: the user, in a run or out of one, because it is in the dashboard.
   Open the dashboard at the zone `risingrepos.com` › **Caching** ›
   **Configuration**, and look at **Always Online**. It passes when the switch
   is off. When it is on, the user turns it off or says that it stays
   on, and the answer is recorded.
3. **Look for the rollback action on an earlier production deployment.**
   Who: the user, in a run or out of one.
   In the dashboard, go to **Workers & Pages** › `risingrepos` ›
   **Deployments** › **All deployments**. Pick an older production
   deployment, for instance the upload of 2026-10-09, and open its three-dot
   menu. It passes when the menu has **Rollback to this deployment**. Leave
   that item alone: once confirmed, it changes risingrepos.com.
   When the action is not there, the way back is unknown, and the switch waits
   for the user.
4. **Read how risingrepos.com answers.**
   Who: the agent, in a run; outside one, the user or an agent they ask.
   Record `curl -sI` on `https://risingrepos.com/`, `https://www.risingrepos.com/`,
   and both `http://` addresses, the page's `rr:board-date`, and the hash
   above. A rollback is checked against these readings.
5. **Confirm that the preview shows what goes live.**
   Who: the agent, in a run; outside one, the user or an agent they ask.
   The preview's `rr:board-date` and `rr:published-at` are those of the newest
   board day in `site-data/boards/index.json` on `main`, the last run of
   **Build and deploy** on `main` passed, and the site eval's last run after a
   deploy passed, or its numbers were accepted.
6. **Compare this runbook with what has been built since.**
   Who: the agent, in a run; outside one, an agent the user asks.
   For the daily job, its install, the backup, and the alarms (see "What was
   built after this runbook was written"), find every place that names an
   address of the site, and add each to "The lines the switch changes". Run
   this repository's tests on `main`: `tests/test_runbook.py` shows the table
   still matches the files.
7. **Choose a time when no publish runs.**
   Who: whoever makes the switch.
   No publish is running, and none is due before both pull requests below are
   merged. A publish whose read-back address is on the other side of the switch
   from the site fails its read-back, though its data still reaches the site,
   and the daily job then raises `failed at publish`. The daily job's times are in RisingRepos's `architecture.md`, in its
   list of what runs on the machine. So both merges, and the update of the copy
   of RisingRepos that the scheduled task runs, fall between one day's
   runs and the next.

**If check 2 or check 3 goes unanswered.** Only the user can take these two
readings, since both live in the dashboard. In a run, the agent sends its
request for them once this runbook is on `main`, and sends it again when the
switch is due; it first went out on 2026-11-12. If either reading fails, the
switch stops, like any other failed check. If all the other checks have passed
and one of the readings, or both, has not come back, the agent makes the call
alone, on the evidence open to it: check 1 has confirmed, through the API, that
the deployment to return to finished as a production deployment with no error,
and the rollback page of Cloudflare's documentation, cited above, lets any
production deployment that built cleanly be picked. On
[RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58) it
writes down which of checks 2 and 3 went unread, and the reason it switched or
held off.

## The switch

1. **Open the two pull requests.**
   Who: the agent, in a run; outside one, the user, or an agent they ask.
   In this repository: every line of the table moved to "After go-live", with
   the tests and the words that go with them. In RisingRepos: the read-back's
   address. Each is reviewed. This repository's workflows hold its secrets, so
   the review of this one includes its security.
2. **Clear them.**
   Who: in a run, the reviewers' assessment, as the project's rules for a run
   clear any merge; outside one, the user's approval.
3. **Merge this repository's pull request first.**
   Who: whoever makes the switch.
   The RisingRepos change depends on the site being live, so it waits. The
   push to `main` starts **Build and deploy**, which now uploads to
   production. Its deploy job passes. Note the time it finished.
4. **Check that the site is live, then merge the RisingRepos pull request.**
   Who: whoever makes the switch.
   Make check 2 under "After the switch" first. When it passes, merge. Then
   bring the copy of RisingRepos that the scheduled task runs up to date, as
   that pull request's description says, before the task's next start: from
   then on each publish reads back risingrepos.com.

## After the switch

Each check below is made once the switch's deploy has finished, and its
result is recorded on
[RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58).

1. **Confirm the way back is open: the deployment from before the switch can
   be chosen to roll back to.** This is the first action after the switch.
   Who: the agent reads the API, in a run or when the user asks; the user
   reads the dashboard, in both cases.
   Through the API: the deployment recorded in check 1 before the switch is
   still a successful production deployment and no longer the canonical one,
   and the upload made by the switch's merge is canonical and holds the
   aliases risingrepos.com and www.risingrepos.com. In the dashboard, as in
   check 3 before the switch, but on the deployment recorded in check 1: the
   menu has **Rollback to this deployment**, which stays unselected. In a run,
   the agent sends the user a message asking for that reading, records the
   answer on
   [RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58),
   and goes on with the checks below while it waits.
2. **risingrepos.com serves this site, without the `noindex` mark.**
   Who: the agent, in a run; outside one, the user or an agent they ask.
   `curl -sI https://risingrepos.com/` answers 200 and has no `x-robots-tag`
   line. The page holds no `<meta name="robots">`, and its `rr:board-date` and
   `rr:published-at` are those of the newest board day on `main`. The same
   holds for `https://www.risingrepos.com/`. `/no-such-page/` answers 404 with
   the not-found page.
3. **The stale check reads risingrepos.com.**
   Who: the agent, in a run; outside one, the user or an agent they ask.
   Start it by hand with no inputs, as "The stale check" in `README.md` shows.
   Its log says the board is fresh and names `https://risingrepos.com/` as the
   address it read. A run with `max_age_hours` set to `0` forces an alarm,
   which shows that the message reaches Discord with the new address. The next
   scheduled run reads the same address, and its log shows it. Its schedule
   asks for 15:41 UTC, and GitHub starts it hours later: from 3 hours 36
   minutes to 8 hours 36 minutes later on each day from 16 to 28 December
   2026, from early afternoon to early evening in New York. A missed day
   is reported when it runs, as long as the board before it went up on time.
   `README.md`, "How late GitHub starts it", gives the readings, and the
   longer waits seen before.
4. **The site eval measured the live address.**
   Who: the agent, in a run; outside one, the user or an agent they ask.
   The run that followed the switch's deploy measured
   `https://risingrepos.com/`. Each number is inside its limit, and where one
   is not, the user has looked at it and accepted it. Replacing
   `accepted.json` from that run is a pull request of its own.
5. **The next publish reads back risingrepos.com.**
   Who: the agent, in a run; outside one, the user or an agent they ask.
   The next publish's read-back confirms its board day on risingrepos.com, and
   the run of **Build and deploy** for its commit uploads under `main`.
6. **Pages of the earlier site.**
   Who: the agent, in a run; outside one, the user or an agent they ask.
   A page of the earlier site that this site lacks may still be served, at
   that one address, for as long as seven days, by the data centers that
   cached it. On the preview, the same address with a query string added,
   such as `?v=1`, answered from the newest deployment
   ([RisingRepos#71](https://github.com/AndrewGodlewsky/RisingRepos/issues/71));
   nobody has measured that on production. A week after the switch, check one
   such address again without the query string: it answers 404.

## When something looks wrong after the switch

The agent, in a run or out of one, does these three things first, in this
order:

1. **Stop.** Make no further change towards the switch in either repository,
   and start no publish.
2. **Record** on
   [RisingRepos#58](https://github.com/AndrewGodlewsky/RisingRepos/issues/58)
   what it saw: the address, the time, what the page answered (its status, its
   `rr:board-date`, and the hash above), and the run of **Build and deploy**
   that made the upload.
3. **Send the user a message** that says what is wrong, that going back is
   theirs to decide, and that the steps are under "Going back" in this file.

It then carries on with work the fault does not touch. A fault in the pages
themselves can be fixed by an ordinary reviewed change, which deploys to
production like any other. Going back is not the agent's to start.

## Going back

Going back is the user's to decide, in a run or out of one, and three of its
steps are the user's own: one is made in Cloudflare's dashboard, and two turn
this repository's deploy workflow off and on again.

1. **Stop the uploads to production.**
   Who: the user, in a run or out of one.
   In this repository on GitHub, open **Actions**, then the workflow **Build
   and deploy**, then its menu, **···**, and choose **Disable workflow**. If a
   run of it is in progress, wait for it to end. The daily data push starts
   this workflow, and a production upload made after the rollback would become
   the live deployment again.
2. **Roll back in the dashboard.**
   Who: the user, in a run or out of one.
   Go to **Workers & Pages** › `risingrepos` › **Deployments** › **All
   deployments**. Find the production deployment recorded in check 1
   before the switch: on 2026-11-12 that is the one uploaded on 2026-10-16 at
   18:38 UTC from commit `4b5d97e`, `8a58f980`, which the clearing of old
   deployments keeps (#352). Open its three-dot menu, choose
   **Rollback to this deployment**, and confirm.
3. **Check it.**
   Who: the agent, or the user.
   risingrepos.com and www.risingrepos.com state the `rr:board-date` of check 4
   before the switch, 2026-10-16 today, and give the same hash. The stale
   check then alarms at every run, and every publish's read-back fails though
   its data still reaches this repository. Both start out reading
   risingrepos.com, where the earlier site states no publish time, and each
   moves to the preview at its own point. The stale check moves when this
   repository's pull request of step 4 is merged, and goes on alarming there
   until step 5 uploads to the preview again, since its last upload came before
   the switch.
   The read-back moves in step 5, when the copy of RisingRepos that the
   scheduled task runs is updated after that upload, so the first preview it
   reads is already current.
4. **Put the lines of the switch back.**
   Who: an agent, once the user has asked for the way back, in a run or out of
   one.
   A pull request in this repository moves every line of the table back to
   "Before go-live", and one in RisingRepos puts the read-back's address back.
   Because they undo a change that went live, the user approves each one.
   **Build and deploy** is still disabled, and a disabled workflow starts for
   nothing, pull requests included, so no `build` check runs on the one here.
   Whoever opens it runs the tests on its branch by hand and posts what they
   print on it. The RisingRepos pull request waits for step 5.
5. **Start the uploads again.**
   Who: the user, in a run or out of one.
   Once the pull request in this repository is merged, enable **Build and
   deploy** again. The next push to `main` uploads to the preview. Once that
   upload has finished, merge the RisingRepos pull request of step 4. Then
   bring the copy of RisingRepos that the scheduled task runs up to date, as
   RisingRepos's `README.md` says, before the task's next start: from then on
   each publish reads back the preview.

For as long as seven days after the rollback, a page of this site that the
earlier one lacks, such as a board day after 2026-10-16, may still be served
at that one address by the data centers that cached it.
