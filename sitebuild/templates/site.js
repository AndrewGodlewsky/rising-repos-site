{# The page's one script: written in the page and allowed by the hash of its text, which
   page.html works out. It runs in the head, so the reader's theme is set before the first paint. Each page carries
   only the parts it uses: every page the theme and the link of a person who signed in to the pilot (#665); the pages with the notice of an old board, the notice; a board's
   page, the position of its sections, its filters, and a tester's likes (#663); History, its choice of count (#721); Baseline, its readout; Languages, its sorts and its filter
   (#652); How it works, its examples (#214); For agents, the copying of its prompt (#826); and the not-found page, its message for a board day's address that
   holds no page (#411). #}
{% include "theme.js" %}
{% if pilot_ends %}
{% include "pilot.js" %}
{% endif %}
{% if notice %}
{% include "old-board.js" %}
{% endif %}
{% if beside %}
{% include "sections.js" %}
{% endif %}
{% if filtering and board.rows %}
{% include "filters.js" %}
{% endif %}
{% if filtering and board.rows and pilot_ends %}
{% include "likes.js" %}
{% endif %}
{% if template == "days.html" %}
{% include "days.js" %}
{% endif %}
{% if template == "baseline.html" and chart %}
{% include "baseline.js" %}
{% endif %}
{% if template == "languages.html" and counted.lines|length > 1 %}
{% include "languages.js" %}
{% endif %}
{% if template == "how-it-works.html" %}
{% include "how-it-works.js" %}
{% endif %}
{% if template == "for-agents.html" %}
{% include "for-agents.js" %}
{% endif %}
{% if template == "search.html" %}
{% include "search.js" %}
{% endif %}
{% if template == "readme-card.html" %}
{% include "readme-card.js" %}
{% endif %}
{% if template == "not-found.html" %}
{% include "not-found.js" %}
{% endif %}
