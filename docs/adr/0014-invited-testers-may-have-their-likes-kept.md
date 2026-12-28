# Invited testers may have their likes kept, apart from the public site

The owner wants to learn which repositories a few invited people like. The
site keeps nothing about a reader (B8), so this is an exception, for people
who were invited, were told what is kept, and then signed in. Their current
likes are kept in a service of its own, under a private label, until they
leave or the pilot ends. Every other visit stays as it was.

## Status

Accepted on 27 December 2026, in a working session, by the owner, who took the
rules recommended in the draft on #660. It is in force from the merge of the
pull request that brought sign-in (#661), which changed B8 of
[STANDARDS.md](../../STANDARDS.md) with it. The owner tried it on the live site
that day with addresses of their own.

An agent changed the draft on the same day, after reading Cloudflare's pages
again: the notice's words, and in rules 5, 6, and 8 the order of a removal,
what an extension keeps, and how a board meets a request that fails. The owner
approved the notice's wording and those three changes later that day, and that
an invitation carries the notice.

The admin area (#665), which the owner asked for on 27 December 2026, changed
rules 3, 5, and 7: the service can change the invitation list, with a token of
its own that only the owner's pages use, and the mark says who signed in, so
that every page can show the way to that person's own. The owner's download of
one tester's likes, asked for the same day, changed rule 6 and three sentences
of the notice, whose new wording the owner approved that day.

After a trial on the live site the same day, the owner asked for the invitation
to be emailed, and for more files of likes. Rules 2 and 6 say so, and the notice
says that Cloudflare emails an invitation too.

Building it added three things, which the owner accepted on the same day, after
the trial: in rule 3, that a tester chooses the label as a nickname on joining,
and that the database holds a random word, the revision, beside each tester;
and in rule 8, that a board asks again when a tester comes back to its tab.

For a signed-in tester alone, it narrows
[0004](0004-a-page-holds-everything-it-needs.md) on what the browser stores
and sends, and
[0010](0010-visiting-agents-get-an-agent-copy-and-a-query-service.md) on
requests made as a page loads.

## The rules

1. **Who sees what.** A tester sees only their own likes. The owner sees each
   tester's likes under a private label. No other tester or visitor sees any,
   and no total is published.
2. **What testers are told.** The invitation carries the words of the notice
   below, and is sent before the owner adds the address to the list, so that a
   person is told before Cloudflare has their address. The notice comes again
   before the sign-in link, and signing in is how a tester agrees to it. When
   the owner adds an address, the service can email that person the way to
   `/testers/`, through Cloudflare. It writes to nobody who is not on the list.
3. **Address and identifier.** The invitation list is kept at Cloudflare
   Access, and only the owner edits it, there or in the pilot's admin area
   (#665). The admin area shows the owner each address beside the tester's
   nickname, matched from Cloudflare for that page and stored nowhere else.
   The feedback database holds no email address. It holds a random tester ID,
   the label, and the ID that Access gives the person, which links the two. A
   like is the tester ID, the repository's numeric GitHub ID, the board day,
   and the time. A label is never an address or a full name. The tester
   chooses it on joining, and the owner can change it. There is no username
   and no password. Beside each tester is a random word that every change of
   their likes replaces, so that a save that arrives late or twice changes
   nothing (#662).
4. **Where it lives.** A new service, with a database and a private repository
   of its own, answers at `/pilot/` on the site's address. Access protects
   that path alone. The service checks the session, and the tester's place in
   the pilot, on every request. It can be switched off without touching the
   boards or the query service, and neither of those can read a like.
5. **Leaving, and being removed.** "Leave the pilot" on My likes deletes the
   tester's likes, label, and IDs from the database at once. The owner then
   takes the address off the list, and deletes the Access user by hand. Until
   the address is off the list, that person can still sign in, and would begin
   again as a new tester. When the owner removes a tester, the address comes
   off the list first, then the tester's sessions are revoked, and then the
   same things are deleted, which the admin area does in that order, and stops
   and says so when a step fails. A tester who is invited again starts with no
   likes.
6. **The end, and backups.** Only current likes are kept, with no history of
   what was unticked. Eight weeks after the first invitation, each tester who
   has not agreed to an extension is removed, as in rule 5. When no tester is
   left, the database is deleted, and then the Access application and its
   users. The database is never exported, and never restored to an earlier
   time, since a restore would undo a tester's deletion. If it is lost, the
   pilot starts again empty. The owner can download the current likes of one
   tester, or of all of them under their nicknames, as a file with no address
   in it, and deletes a file that holds a tester's likes when that tester
   leaves or the pilot ends (#665). A tester can download their own.
7. **What the browser keeps.** A sign-in lasts 7 days. The sign-in cookie is
   limited to the `/pilot/` path and hidden from scripts, so the site's other
   pages and `/api/` do not receive it. Cloudflare Access also sets cookies of
   its own. The site stores one mark that says this browser signed in, whether
   as a tester or as the owner, and when that ends, with no name, address, or
   ID, and, while a tester signs in, the board address to return to, for that
   tab only. A like is never stored in the browser. Signing out, or a session
   that ended, removes the mark and clears the likes from the page.
8. **When a board asks for likes.** Only where the mark is: one request once
   the page has loaded, one for each tick, and one when the tester comes back to
   the tab, so that a sign-in that ended is noticed. A visit without the mark
   sends `/pilot/` nothing. The mark gives no access. When Access answers that
   the session has ended, or the service that this person is no tester, the
   mark is removed, and the board is the public one. After any other failure
   the mark stays, and the board says that likes are unavailable (#663).
9. **Logs, ranking, and agents.** The service's own request logs are off.
   Likes never reach the ranking, the published data, the agent copy,
   `/llms.txt`, or the query service. An agent gets no counterpart, with the
   reason written in `sitebuild/agent_register.py`, as P23 allows.

## The notice before sign-in

> **Tester sign-in, by invitation**
>
> If you sign in, the site's owner can see which repositories you like, and
> that it was you, and can download that list. Other testers and visitors
> cannot see it. Likes do not change the ranking.
>
> The pilot keeps each like with its board day and time, a private label for
> you, and an ID that Cloudflare gives you. It does not keep your email address
> with them.
>
> Cloudflare stores the likes and runs the sign-in. It has had your address
> since you were invited, and it emails you an invitation and a code. The owner
> can see there when you signed in, and from which IP address and country.
>
> This browser stays signed in for 7 days, unless you sign out. It keeps
> Cloudflare's cookies, one of which holds your address and country, and a mark
> that you signed in. On a shared device, sign out when you finish.
>
> You can leave at any time, and all that the pilot keeps about you is deleted
> at once. The owner then deletes any list of your likes they downloaded, and
> takes your address off the list. If you sign in again before that, you start
> as a new tester. The pilot ends on [date], and all of it is deleted then too,
> unless you agree to an extension. For up to 30 days after a deletion,
> automatic backups could bring it back. The owner will not do that.
>
> Cloudflare has records that the owner may not be able to clear. Its log of
> settings can hold your address for up to 18 months after the owner's last
> change that involves it. Its list of people can hold your address and your
> latest sign-ins, with IP address and country, and it gives no end for that.
> Nor does it say how long it keeps deleted data.

## What Cloudflare does

Read in Cloudflare's own pages on 27 December 2026. The rules and the notice
rest on these.

- **Codes.** Sign-in by an emailed code has to be turned on, since a new
  organisation no longer has it from the start. Access emails a code only to
  an address its policy allows. A code works once, within 10 minutes. The page
  says that a code was sent either way, so it does not tell who is invited
  ([one-time PIN](https://developers.cloudflare.com/cloudflare-one/integrations/identity-providers/one-time-pin/)).
- **Cost.** The Free plan is $0, with a limit of 50 users
  ([plans](https://www.cloudflare.com/plans/zero-trust-services/)), and its
  setup still asks for payment details
  ([setup](https://developers.cloudflare.com/cloudflare-one/setup/)).
- **Sessions.** An application's session can last up to a month, and lasts 24
  hours unless it is set. Signing out ends the person's session in every
  Access application of the account, and tokens given before stop working
  within 20 to 30 seconds. Access itself answers a request whose session has
  ended, and with a 401 when the request carries the header
  `X-Requested-With: XMLHttpRequest`
  ([sessions](https://developers.cloudflare.com/cloudflare-one/access-controls/access-settings/session-management/)).
- **Cookies.** The sign-in cookie holds the address and the country
  ([token](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/application-token/)).
  Two settings limit it to the application's path and hide it from scripts.
  Hiding it is off for a new application. Access sets a further cookie on the
  site's domain, for 24 hours, and others on its own, one for 30 days
  ([cookies](https://developers.cloudflare.com/cloudflare-one/access-controls/applications/http-apps/authorization-cookie/)).
- **The person's ID.** It belongs to one address in one account, and is a new
  one when the person is removed and added again (the page on the token,
  above).
- **The list of people.** Everyone who signed in is on it, with their five
  latest attempts to sign in
  ([users](https://developers.cloudflare.com/cloudflare-one/team-and-resources/users/users/))
  and the identity last seen: the address, the country, the IP address, and a
  time
  ([last seen identity](https://developers.cloudflare.com/api/resources/zero_trust/subresources/access/subresources/users/subresources/last_seen_identity/methods/get/)).
  Neither page says for how long, so these can outlast the sign-in log.
- **Logs.** The sign-in log holds the address, the IP address, the country,
  and the time
  ([sign-ins](https://developers.cloudflare.com/cloudflare-one/insights/logs/dashboard-logs/access-authentication-logs/)),
  for 24 hours on the Free plan. The log of changes to the settings is kept
  for 18 months on every plan
  ([terms](https://developers.cloudflare.com/cloudflare-one/insights/logs/)),
  with the old value and the new
  ([settings](https://developers.cloudflare.com/cloudflare-one/insights/logs/dashboard-logs/admin-activity-logs/)).
- **Deleted rows.** A D1 database can be put back to any minute of the last 30
  days on Workers Paid, which this account is on (`RUNBOOK.md`). This is
  always on
  ([Time Travel](https://developers.cloudflare.com/d1/reference/time-travel/)).
- **Deleted databases.** One can be brought back for 7 days, under its old
  name, and then cannot be put back to any time before it was brought back
  ([`d1 undelete`](https://developers.cloudflare.com/d1/cli-commands/)). So the
  rows go before the database does.
- **A Worker's logs.** They are on for a new Worker, can hold IP addresses, and
  last up to 7 days
  ([Workers Logs](https://developers.cloudflare.com/workers/observability/logs/workers-logs/)).

## Not settled

The notice promises nothing that rests on these. #661 tests what a test can
show, with invented identities, before anyone is invited, and the notice is
read against what it finds.

- **Whether a person's record at Access can be deleted.** Cloudflare's pages
  disagree. One says that a user record cannot be deleted or archived, and
  stays when the person is removed
  ([seats](https://developers.cloudflare.com/cloudflare-one/team-and-resources/users/seat-management/)).
  The command reference has a command that deletes a user
  ([`zero-trust access users delete`](https://developers.cloudflare.com/cloudflare-one/access-controls/cli-commands/)).
  Until a test shows that it takes the address, the latest sign-ins, and the
  identity last seen with it, deleting the Access user, in rules 5 and 6, is
  what the owner does, and not what a tester is promised.
- **Whether the log of settings shows the addresses of a policy.** The notice
  assumes that it does.
- **How far the further cookie on the site's domain reaches.** Cloudflare's
  page does not say whether the setting for the path limits it too.
- **How long Cloudflare keeps deleted data itself**, past the times above. No
  page that was read says.
- **Whether this account already uses Access.** Signing out of the pilot would
  then sign a person out of those applications too.
- **How long an extension lasts.** The owner sets its end before any tester is
  asked to agree to one.

## Considered options

- **Anonymous totals.** With a few testers they would not be anonymous, and
  the owner's report needs to tell the testers apart (#665).
- **Explaining after sign-in.** A tester would have agreed to nothing by then.
- **The address, or the ID that Access gives, as the key of a like.** The first
  puts the address beside the likes. The second changes when a person is
  removed and added again.
- **Likes in the public query service.** It answers everyone, and never reads
  who is asking.
- **A sign-in of our own.** It would keep addresses out of Cloudflare Access,
  and make this project answer for sending and checking codes.
- **Keeping a removed tester's likes in case they return, or all likes while
  they are useful.** Neither has an end that a tester could be told.
- **Storing likes in the browser, for speed.** The next person on the device
  would see them.
- **Asking the service on every visit whether the reader is signed in.** It
  would hear of every reader.

## Confirmed by

`tests/test_testers_likes.py::TheHearts::test_a_visit_that_has_not_signed_in_asks_the_pilot_for_nothing_and_shows_no_heart`,
`tests/test_testers_likes.py::TheHearts::test_a_tester_asks_once_and_a_press_saves_one_like_and_opens_no_row`,
`tests/test_testers_likes.py::TheHearts::test_a_sign_in_that_ended_takes_the_likes_and_the_mark_away`, and
`tests/test_testers_likes.py::TheHearts::test_with_no_last_day_set_no_page_has_any_part_of_the_pilot`.
The pilot's own tests, in its repository, hold who may read and change a like,
and what leaving, removal and the last day delete. What Cloudflare Access does
is tested by hand, with invented people, before anyone is invited (#666).

## Reopen when

- The pilot is to include people who were not invited.
- A like is to be published, or to affect the ranking.
- Cloudflare changes how long it keeps an address.
