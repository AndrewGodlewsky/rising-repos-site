# Browser-native web animation without a library (state at 29 November 2026)

Scope: CSS transitions and keyframes, the Web Animations API (WAAPI), View Transitions (same-document and cross-document), scroll-driven animations, `@starting-style`, `transition-behavior: allow-discrete`, `linear()` easing, animating to `height: auto` (`interpolate-size`, `calc-size()`), FLIP, SVG animation (CSS on SVG, SMIL, `stroke-dashoffset` line drawing), and CSS Houdini (`@property`, Paint Worklet). Each is judged against the site's constraints: one self-contained page, a hash-only script CSP, no requests, tight byte budgets, whole with scripts off, CLS at most 0.01, movement of 120 to 160 ms in answer to the reader's own input, forced colours and reduced motion honoured, Lighthouse phone performance of at least 90.

Evidence comes in three kinds, and each finding says which it is:
- **Baseline and versions** come from the web-features data package, version 3.48.0, published 2026-11-26 ([npm registry](https://registry.npmjs.org/web-features), [data file](https://unpkg.com/web-features@3.48.0/data.json)). That data is the source of Baseline status on MDN and webstatus.dev. That webstatus.dev shows exactly this version is unverified.
- **Specs** were read from the CSSWG and WebAppSec Editor's Drafts, fetched on 2026-11-29.
- **Measurements** were run in this session: snippet byte counts, and timings in a synthetic page in Chrome 158 under DevTools' 4x CPU slowdown. Each measured finding is labelled "measured", with its method.

## What each technique is, how it performs, what it costs, and how it fits the site (the catalogue)

### Takeaway
Most of what the four ideas need is available with zero library bytes and passes the CSP as it stands. A sort or filter glide is best done as FLIP with `element.animate()`, applied to the rows in view only. A day-to-day transition is best done as a CSS-only cross-document view transition, which works in Chrome, Edge and Safari but not Firefox, and costs about 60 gzipped bytes. A sparkline can draw itself through `stroke-dashoffset`, and chart dots can ease through WAAPI transforms. Two techniques fall outside the constraints: the Houdini Paint API (Chromium only, and its worklet is a fetched script the CSP blocks) and SMIL (main thread, and outside both CSS reduced-motion resets). Two others are Chromium-only enhancements: `interpolate-size` and `calc-size()`.

### Cited Findings

**Baseline status and first versions (web-features 3.48.0, [data](https://unpkg.com/web-features@3.48.0/data.json)).** Edge versions equal Chrome's for every feature below, and iOS Safari's equal desktop Safari's.

| Feature (web-features id) | Baseline | Chrome / Edge | Firefox | Safari (macOS and iOS) |
| --- | --- | --- | --- | --- |
| CSS transitions (`transitions`) | widely, since 2018-03-30 | 26 | 16 | 9 |
| CSS animations (`animations-css`) | widely, since 2018-03-30 | 43 | 16 | 9 |
| Web Animations (`web-animations`) | widely, since 2023-03-16 (newly 2020-09-16) | 84 | 75 | 14 |
| Same-document view transitions (`view-transitions`) | newly, since 2025-10-14 | 111 | 144 | 18 |
| `view-transition-class` | newly, since 2025-10-14 | 125 | 144 | 18.2 |
| Active view transition (`document.activeViewTransition`) | newly, since 2026-01-13 | 125 | 147 | 18.2 |
| Cross-document view transitions | **not Baseline** | 126 | none | 18.2 |
| Element-scoped view transitions | not Baseline | 147 | none | none |
| Scroll-driven animations | newly, since 2026-10-27 | 115 | 159 | 26 |
| Scroll-triggered animations | not Baseline | 146 | none | none |
| `@starting-style` | newly, since 2024-08-06 | 117 | 129 | 17.5 |
| `transition-behavior` | newly, since 2024-08-06 | 117 | 129 | 17.4 |
| Animating `display` (`display-animation`) | not Baseline | 117 | none | 18 |
| `linear()` easing | widely, since 2026-06-11 (newly 2023-12-11) | 113 | 112 | 17.2 |
| `interpolate-size` | not Baseline | 129 | none | none |
| `calc-size()` | not Baseline | 129 | none | none |
| `::details-content` (`details-content`) | newly | 131 | 143 | 18.4 |
| Registered custom properties (`@property`) | newly, since 2024-07-09 | 85 | 128 | 16.4 |
| Houdini `paint()` | not Baseline | 65 | none | none |
| SMIL SVG animations | widely, since 2022-07-15 | 19 | 4 | 6 |
| Individual transforms (`translate`, `scale`, `rotate`) | widely, since 2025-02-05 | 104 | 72 | 14.1 / iOS 14.5 |
| `content-visibility` | newly, since 2025-09-15 | 108 | 130 | 26 |
| `prefers-reduced-motion` | widely, since 2022-07-15 | 74 | 63 | 10.1 / iOS 10.3 |
| Forced colours | widely, since 2025-03-12 | 89 | 89 | 16 |

**Release confirmations.**
- Firefox 159 was released on 27 October 2026 and made scroll-driven animations on by default — [MDN Firefox 159 release notes](https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/159).
- Mozilla's cross-document tracker, "[Meta] Implement CSS View Transitions 2" (bug 1860854), is still NEW with no target milestone. Its only related flag is "behind-pref", and no comment says it shipped — [Bugzilla 1860854](https://bugzilla.mozilla.org/show_bug.cgi?id=1860854). A Mozilla comment found through search says SPA view transitions work in Firefox but MPA (cross-document) ones are not supported yet — [Bugzilla 2001878](https://bugzilla.mozilla.org/show_bug.cgi?id=2001878). That comment was seen only as a search snippet.
- Chrome's own page gives cross-document support as Chrome 126, Edge 126 and Safari 18.2, with Firefox unsupported. It gives `pageswap`/`pagereveal` and render blocking as Chrome 124 and Safari 18.2 — [developer.chrome.com, cross-document view transitions](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document).
- web.dev announced same-document view transitions as Baseline Newly available on 16 October 2025 — [web.dev](https://web.dev/blog/same-document-view-transitions-are-now-baseline-newly-available). Only the title and date were seen.

**CSS transitions and keyframe animations.**
- For smooth animation, keep to `opacity` and `transform` "to keep animations on the compositing stage", and avoid "any property that triggers layout or paint unless it's absolutely necessary" — [web.dev animations guide](https://web.dev/articles/animations-guide) (undated).
- Chrome hardware-accelerates `opacity`, `filter` and `transform` by default. Such animations are "not affected by the main thread" and so "bypass the crust of other active scripts". From Chromium 89, SVG animations are hardware-accelerated too, as in Firefox. `background-color` and `clip-path` "will soon join the list" — [Chrome blog, hardware-accelerated animations](https://developer.chrome.com/blog/hardware-accelerated-animations) (undated; it refers to Chromium 89, released in 2021). No shipped Chrome version was found for composited `background-color` or `clip-path`. A Chromium change adds a fallback that runs a `clip-path` animation on the main thread when it cannot be composited — [WPT change](https://chromium.googlesource.com/external/w3c/web-platform-tests/+/refs/tags/merge_pr_30279%5E%21/).
- When both run on the main thread, CSS animations and `requestAnimationFrame` perform about the same. Firefox's off-main-thread animation (OMTA) moves `transform` sampling off the main thread — [MDN, CSS and JavaScript animation performance](https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/CSS_JavaScript_animation_performance) (last modified 7 November 2025).
- `transform` moves things without triggering layout shifts. web.dev advises against animating `top`/`left` or `height`/`width` and towards `translate()` and `scale()` — [web.dev CLS](https://web.dev/articles/cls).
- The site already uses one keyframe animation, `rr-wait`, an opacity pulse while `history.json` loads — `sitebuild/templates/css/board.css:146-149` in this repository.

**Web Animations API (`element.animate()`).**
- FLIP's own write-up shows `el.animate(...)` as the easier way to play the inverted transform — [aerotwist, FLIP your animations](https://aerotwist.com/blog/flip-your-animations/) (11 February 2015, updated 17 May 2022).
- A motion-library vendor's docs say CSS, WAAPI and Motion all run `opacity` and `transform` off the main thread through the GPU, "while the same SMIL animations will stutter when the main thread is busy" — [motion.dev SVG animation](https://motion.dev/docs/svg-animation). This is a vendor source, seen only as a search summary.
- Measured: a WAAPI animation started under `*,*::before,*::after{transition:none!important;animation:none!important}` stayed in `playState: "running"` with its full 2000 ms duration (Chrome 158, synthetic page). This matches the spec: a CSS animation's owning element is the element "to which the animation-name property was applied that generated the animation" — [css-animations-2](https://drafts.csswg.org/css-animations-2/). Script-made animations are not generated by `animation-name`.

**Same-document view transitions (`document.startViewTransition()`).**
- The browser captures snapshots of the elements that carry a `view-transition-name`. The old view fades from `opacity: 1` to `0`, and the new view from `0` to `1`. While an async update callback is pending, "the page is frozen, so delays here should be kept to a minimum". Only one transition runs at a time, and a new one skips the old one to its end — [developer.chrome.com, same-document view transitions](https://developer.chrome.com/docs/web-platform/view-transitions/same-document) (last updated 25 September 2024).
- The UA stylesheet sets `:root::view-transition-group(*) { animation-duration: 0.25s; animation-fill-mode: both; }`. While a transition animates, captured elements "are not painted (as if they had opacity: 0) and do not respond to hit-testing (as if they had pointer-events: none)". Also: "there is no change in how these elements are accessed by assistive technologies or the accessibility tree" — [css-view-transitions-1, Editor's Draft 16 February 2025](https://drafts.csswg.org/css-view-transitions-1/).
- The old snapshot is a static image and cannot be interacted with. The new one is live and interactive. A transition is skipped if the page is hidden, and also if two rendered elements share a `view-transition-name` — [MDN, Using the View Transition API](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API/Using).
- The new snapshot is "a live representation of the node", and "the data for the snapshots is taken directly from the compositor" — [Chrome blog, view transition misconceptions](https://developer.chrome.com/blog/view-transitions-misconceptions) (undated).
- Measured, Chrome 158 under 4x CPU slowdown, synthetic table of 713 rows: from `startViewTransition()` to `ready` took 500 to 683 ms with only the root captured, a span that includes the reorder and its layout. With 80 rows given their own names it took 1,755 ms and produced 405 pseudo-element animations. `CSS.supports('view-transition-name', 'match-element')` returned true in Chrome 158.

**Cross-document view transitions (`@view-transition { navigation: auto }`).**
- They work only between same-origin pages, and both pages must opt in. They cover `traverse`, `push` and `replace` navigations that the user did not start from browser UI. Typing in the address bar or opening a bookmark is excluded. If a navigation takes "more than four seconds in Chrome's case", the transition is skipped. Pages can delay their first render with `<link rel="expect" blocking="render">`, but Chrome advises against it "unless you can actively measure and gauge the impact" — [developer.chrome.com, cross-document](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document).
- The design keeps "the content required for First Contentful Paint" unaltered. `pageswap` costs "two stale frames at most" — [Chrome blog, misconceptions](https://developer.chrome.com/blog/view-transitions-misconceptions).
- "The @view-transition rule can be nested inside a conditional group rule such as @media or @supports" — [css-view-transitions-2, Editor's Draft 31 August 2026](https://drafts.csswg.org/css-view-transitions-2/).
- For cross-document transitions, the pseudo-element tree exists in the destination document only — [MDN, Using](https://developer.mozilla.org/en-US/docs/Web/API/View_Transition_API/Using).

**Scroll-driven animations (`animation-timeline: scroll()` / `view()`).**
- Baseline Newly available since 27 October 2026, when Firefox 159 shipped them — [web-features data](https://unpkg.com/web-features@3.48.0/data.json), [MDN Firefox 159](https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/159). A Mozilla intent to ship, dated 25 September 2026 according to a search summary, names Chrome 115 and Safari 26 as already shipping — [dev-platform](https://groups.google.com/a/mozilla.org/g/dev-platform/c/uLZPrpA5Ic0).
- Safari's move of scroll-driven animations off the main thread ("Threaded Scroll-driven Animations") was still in progress behind a flag in late 2025. A 2026 WebKit bug places the threaded path in Safari 26.4. Later bugs report a main-thread stall in style resolution and continuous rendering while idle. All of this comes from WebKit Bugzilla search results, not release notes, so it is unverified (for example [WebKit bug 290671](https://bugs.webkit.org/show_bug.cgi?id=290671)).
- Measured: `CSS.supports('animation-timeline', 'scroll()')` returned true in Chrome 158.

**`@starting-style` and `transition-behavior: allow-discrete`.**
- Support and Baseline are in the table above. `transition-behavior` is Baseline. The separate `display-animation` feature (animating `display`) has no Firefox entry in web-features 3.48.0 — [web-features data](https://unpkg.com/web-features@3.48.0/data.json).
- A CSS animation ends when an element's `display` computes to `none` without counting the animation origins. An animation that runs to `display: none` does not end itself — [css-animations-2](https://drafts.csswg.org/css-animations-2/).

**`linear()` easing.**
- Baseline Widely available since 11 June 2026, first shipped in Chrome 113, Firefox 112 and Safari 17.2 — [web-features data](https://unpkg.com/web-features@3.48.0/data.json). Measured: `CSS.supports` returned true in Chrome 158.

**Animating to `height: auto`.**
- `interpolate-size: allow-keywords`, often set on `:root`, opts in to interpolating keywords such as `auto`. It is an opt-in because "many style sheets assume that intrinsic sizing keywords ... cannot be animated". `calc-size()` "allows mathematics to be performed on intrinsic sizes in a safe, well-defined way". Both arrived in Chrome and Edge 129, with no Firefox or Safari support. Browsers without `interpolate-size` "fall back to using no transitions" — [developer.chrome.com, animate to height: auto](https://developer.chrome.com/docs/css-ui/animate-to-height-auto) (17 September 2024). web-features 3.48.0 still lists both as Chromium only.
- `::details-content` is Baseline Newly available: Chrome 131, Firefox 143, Safari 18.4 — [web-features data](https://unpkg.com/web-features@3.48.0/data.json).
- Chrome's view transition docs note that animating `width` or `height` "runs layout per frame" — [developer.chrome.com, same-document](https://developer.chrome.com/docs/web-platform/view-transitions/same-document).

**FLIP.**
- First, Last, Invert, Play: measure, change, invert with `transform`/`opacity`, then release. There is "a window of 100ms after someone interacts with your site where you're able to do work without them noticing", so the costly precalculation belongs right after input. The layout read "forces a sync layout, so be careful", and scaling can distort content — [aerotwist](https://aerotwist.com/blog/flip-your-animations/) (2015, updated 2022).
- For many elements, batch every rect read before any change. Interleaved reads and writes cause repeated forced reflows — summarised from [CSS-Tricks](https://css-tricks.com/?p=262801) and other search results. No source benchmarks FLIP on table rows.

**SVG animation.**
- Chrome has hardware-accelerated SVG animations since Chromium 89 — [Chrome blog](https://developer.chrome.com/blog/hardware-accelerated-animations).
- SMIL: a Chrome engineer wrote in 2014 that SMIL's extra requirements, such as animating the `class` attribute, "pretty much require" the main thread — [www-svg list, June 2014](https://lists.w3.org/Archives/Public/www-svg/2014Jun/0041.html) (dated, and seen as a search summary).
- `stroke-dashoffset`: a 2022 WebKit bug reports one path animated through `stroke-dashoffset` driving Safari's GPU use to about 15% — [WebKit bug 247241](https://bugs.webkit.org/show_bug.cgi?id=247241) (seen as a search summary).
- Measured: `CSS.supports('cx', '10px')` returned true in Chrome 158, so circle positions are CSS properties there.

**Houdini.**
- `@property`: registering a property is cheap. web.dev's benchmark found a registered `inherits: true` property ran at about 98% of the speed of an unregistered one, an absolute overhead of about 0.06 ms — [web.dev, at-property performance](https://web.dev/blog/at-property-performance) (seen as a search summary).
- Animating a registered custom property does not run on the compositor: "custom properties don't animate on the compositor". Each frame re-resolves style and repaints the properties that depend on it — [Bramus, the gotcha with @property](https://www.bram.us/2023/02/01/the-gotcha-with-property/) (1 February 2023, updated 11 August 2023, so possibly out of date).
- The Paint API (`paint()`) is Chromium only (Chrome 65), per [web-features data](https://unpkg.com/web-features@3.48.0/data.json). Firefox 159 only lists, as an experimental feature, CSS numeric factory functions exposed in paint worklets — [MDN Firefox 159](https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/159).

**Measured byte cost of minimal hand-written versions.** Method: each snippet was written by hand with a 140 to 160 ms duration and a `prefers-reduced-motion` check, then measured three ways:
- **raw**: the file as written;
- **collapsed**: whitespace removed around punctuation;
- **gz marginal**: the gzip -9 growth when the collapsed snippet is appended to the site's own concatenated `sitebuild/templates/css/*.css` (67,923 B, 17,175 B gzipped) or `sitebuild/templates/js/*.js` plus `baseline.js` (51,294 B, 15,828 B gzipped).

The real page is assembled by templates, so treat these as close estimates, not as the weigh tool's figures.

| Snippet | What it does | raw B | collapsed B | gz marginal B |
| --- | --- | --- | --- | --- |
| FLIP rows (JS, WAAPI) | glide the rows in view after a sort or filter | 725 | 588 | 287 |
| Same-document VT wrapper (JS) | feature check, reduced-motion check, `startViewTransition` | 203 | 178 | 76 |
| Same-document VT duration (CSS) | `::view-transition-group(*){animation-duration:140ms}` | 58 | 53 | 29 |
| Cross-document VT (CSS) | `@view-transition` inside `@media (prefers-reduced-motion: no-preference)`, root at 150 ms | 153 | 136 | 61 |
| Line drawing (CSS, needs `pathLength="1"`) | dash-offset keyframes on an opened row's path | 213 | 184 | 93 |
| Line drawing (JS, `getTotalLength()` + WAAPI) | same, with no markup change | 328 | 266 | 135 |
| Move a chart dot (JS, WAAPI) | set `cx`/`cy`, play the inverse translate | 384 | 329 | 167 |
| `@starting-style` entry (CSS) | fade and slide a detail panel in | 211 | 185 | 76 |
| `height: auto` via `interpolate-size` (CSS) | open `<details>` smoothly, Chromium only | 334 | 298 | 120 |
| Reduced-motion reset that also reaches VT (CSS) | explicit `::view-transition-*` selectors | 220 | 189 | 71 |
| `pathLength="1"` on each of 713 sparkline paths (markup) | the attribute the CSS variant needs | 10,695 | — | unknown (see Gaps) |

### Inferences
- **CSS transitions and keyframes** fit well. They are free, Baseline Widely available, work with scripts off, and are already allowed by `style-src 'unsafe-inline'`. Keep them to `transform`, `opacity` and `translate`. Colour animations would sit oddly with forced colours and with the three-hue rule; that is unverified, and the safe course is not to animate colour.
- **WAAPI** is the right engine for the script-driven ideas: rows gliding, dots easing, a line drawing on open. It adds no request, the CSP has no directive that governs it (see the CSP question), and it starts hundreds of animations far more cheaply than the CSS-transition way of FLIP (measured). Its catch is reduced motion: the site's CSS reset does not reach it, so every call site needs `matchMedia('(prefers-reduced-motion: reduce)')`.
- **Same-document view transitions** fit a filter or a sort less well than FLIP on a 713-row board:
  - The page freezes until `ready` (500 to 683 ms under 4x slowdown, measured).
  - Captured elements are not hit-testable while the transition animates.
  - Each moving row needs its own name. 80 names took the time to `ready` to about 1.75 s (measured).
  - The 250 ms default must be cut to 120 to 160 ms.

  They suit a single small change, such as swapping one chart panel, better than a reorder of hundreds of rows.
- **Cross-document view transitions** are the best fit for "a transition between one day's board page and the next".
  - The cost is CSS only: about 61 gzipped bytes in every page that carries the rule.
  - They work with scripts off, request nothing, and need no change to the CSP.
  - They degrade to a normal navigation in Firefox.
  - A Lighthouse run loads the page with no same-origin page before it, and the navigation is not one a reader started from a link. Both conditions that `navigation: auto` requires are missing, so the transition should never run during a Lighthouse load and should not touch the score (inferred from Chrome's rules; not tested in Lighthouse).
  - Wrapping `@view-transition` in `@media (prefers-reduced-motion: no-preference)` is better than `animation: none` on the pseudo-elements, because the browser then does not opt in, capture, or freeze at all.
  - Set `::view-transition-group(root)` to 120 to 160 ms to meet the style guide.
- **Scroll-driven animations** are not needed by any idea in play, and motion tied to scrolling sits awkwardly with "movement answers the reader's own pointer or key". Firefox only reached them in October 2026, and Safari's off-main-thread path is young and has bugs. Low fit.
- **`@starting-style` and `allow-discrete`** fit an opened row's detail panel: CSS only, Baseline, about 76 gzipped bytes. Scope the selector to a state the reader's click creates, such as the open-row class, so that nothing can animate as the page is first drawn.
- **`linear()`** costs nothing at run time and is Baseline Widely available. It is only worth having if a spring-like ease is wanted. Within 160 ms a plain `ease-out` is hard to tell apart.
- **`interpolate-size` and `calc-size()`** are a Chromium-only enhancement. Firefox and Safari simply open without motion, which is acceptable. But a height animation runs layout every frame, and inside a 713-row table that layout is the expensive part (see the FLIP measurements). Prefer a fade or translate of the detail panel over animating its height on the board.
- **FLIP on rows** fits, if it animates only the rows in or near the viewport (see the next question).
- **SVG line drawing** fits, if the JS form (`getTotalLength()`) is used or the attribute is set from the script when a row opens. Writing `pathLength="1"` into every row's markup adds 10,695 raw bytes to a 713-row board, which the heaviest page's roughly 39,000 bytes of room can ill afford. `stroke-dashoffset` is a paint property, so each frame repaints the path on the main thread. For one 60 px sparkline that is a tiny cost.
- **Chart dots** fit, as WAAPI `transform` animations on `<circle>`: compositor-eligible in Chrome 89 and later, at about 167 gzipped bytes. Animating `cx`/`cy` as CSS properties would run layout and paint each frame instead.
- **SMIL** fits poorly. It runs on the main thread, and neither the CSS `animation` reset nor any CSS media query stops it: SMIL is not a CSS animation, per the "owning element" definition. An animation with `begin="0"` would move as the page is drawn, against the CLS and motion rules. Only `begin="indefinite"` with `beginElement()` from the script would answer input. So it offers nothing that WAAPI does not.
- **Houdini `@property`** is harmless and Baseline Newly available. But animating through a custom property moves the animation onto the main thread, so for the ideas in play animate `transform` directly. The **Paint API** does not fit: it is Chromium only, and it is blocked by the CSP and the no-request rule (see the CSP question).

### Gaps
- Whether webstatus.dev shows exactly web-features 3.48.0 was not checked. Its pages were not fetched.
- No shipped Chrome version was found for composited `background-color` or `clip-path` animations.
- Safari's threaded scroll-driven animation release (26.4) rests on a single bug report seen as a search summary.
- Firefox's support for `view-transition-name: match-element`, and Safari's, were not checked. It was confirmed only in Chrome 158, through `CSS.supports`.
- Whether `@starting-style` applies to elements present at first page load was not confirmed from a source, which is why the advice above is to scope it to a state the reader's click creates.
- Whether CSS geometry properties (`cx`, `cy`) transition in Safari was not checked.

## Which properties run on the compositor thread, so that main-thread work cannot make them stutter? What happens on a low-end phone?

### Takeaway
In every engine, `transform` and `opacity` are the compositor-safe pair. Chrome adds `filter`, and SVG animations since Chromium 89. Layout properties (`height`, `top`), paint properties (`stroke-dashoffset`, colours) and animated custom properties run on the main thread. On a slow phone the real risk for a 713-row board is not the animation but the layout of the reordered table, which lands before the first animated frame. Animating every row adds hundreds of layers and delayed the first frame by about 0.6 s under 4x slowdown, so the animation was invisible. Animating only the rows in view kept the cost small.

### Cited Findings
- Compositor-only properties: "Today there are only two properties for which that is true - `transform`s and `opacity`". Each layer "requires memory and management", and "on devices with limited memory the impact on performance can far outweigh any benefit of creating a layer. Do not promote elements unnecessarily" — [web.dev, stick to compositor-only properties and manage layer count](https://web.dev/articles/stick-to-compositor-only-properties-and-manage-layer-count) (undated).
- Chrome accelerates `opacity`, `filter` and `transform` by default. Accelerated animations are "not affected by the main thread". Percentage transforms can still be composited "as long as the layout size is not changing every frame". SVG animations are accelerated from Chromium 89 — [Chrome blog](https://developer.chrome.com/blog/hardware-accelerated-animations).
- Use `will-change` "sparingly, and only if you encounter a performance issue", because layer creation "can cause other performance issues" — [web.dev animations guide](https://web.dev/articles/animations-guide).
- Custom-property animations stay on the main thread — [Bramus 2023](https://www.bram.us/2023/02/01/the-gotcha-with-property/). SMIL is main-thread-bound — [www-svg 2014](https://lists.w3.org/Archives/Public/www-svg/2014Jun/0041.html), and [motion.dev](https://motion.dev/docs/svg-animation) (vendor).
- Firefox once failed to send a transform animation on a `<table>` element to the compositor within two frames, and called it "an expensive task". It was fixed in Firefox 62 (2018) — [Bugzilla 1320608](https://bugzilla.mozilla.org/show_bug.cgi?id=1320608).
- Measured (Chrome 158, Windows desktop, DevTools 4x CPU slowdown, mobile emulation without a viewport meta, so a 980 x 1958 CSS-pixel layout viewport with about 73 rows visible; a synthetic table of 713 rows of five cells, one an inline SVG path; one or two runs each):
  - Reordering the rows with a forced layout and no animation took 288 to 632 ms in script. The first frame then came 104 to 150 ms later, and frames after that came every 7 ms.
  - With FLIP on the 73 rows in view, the script took 303 to 616 ms. In the next 400 ms there were 8 frames, with a median gap of 33 to 38 ms and a largest gap of 166 to 173 ms.
  - With FLIP on all 713 rows, the script took 638 to 845 ms. There was 1 frame in the next 400 ms, after a gap of 590 to 619 ms, so the 140 ms animation had finished before anything was drawn.
- Measured, same set-up: `translateY(50px)` on a `<tr>` moved its `getBoundingClientRect()` by 50 px, so transforms apply to table rows in Chrome 158.

### Inferences
- On a low-end phone the main thread's cost is the reorder's own table layout. FLIP adds about 7 to 10 ms of reads, plus the start-up of the animations. Once started, `transform` animations on rows survive main-thread jank. Hundreds of promoted rows, though, cost memory and raster time, and on a phone that can delay the first frame beyond the animation's whole 140 ms.
- So animate only the rows that end up within the viewport. Let rows arriving from off-screen simply appear, or clamp their offset to the viewport edge.
- `rAF` gaps measure the main thread's frames, not the compositor's, so the "8 frames, median 33 to 38 ms" figure probably overstates the jank of a composited glide. The single frame in the 713-row case is not in doubt, because nothing can be composited before the first commit.

### Gaps
- No test ran on a real low-end Android phone or on iOS Safari. The 4x slowdown of a desktop CPU only stands in for one, and the synthetic rows are lighter than the site's real rows.
- Which properties Safari and Firefox composite today (beyond `transform` and `opacity`) was not confirmed from their own documentation.

## Browser support as of November 2026, with Baseline status and first versions

### Takeaway
The support table in the catalogue above is the answer: web-features 3.48.0, published 26 November 2026. In short:
- **Baseline Widely available:** CSS transitions and animations, WAAPI, `linear()`, SMIL.
- **Baseline Newly available:** same-document view transitions (14 October 2025), `@starting-style`, `transition-behavior`, `@property`, `::details-content`, and scroll-driven animations (27 October 2026, Firefox 159).
- **Not Baseline:** cross-document view transitions (Chrome and Edge 126, Safari 18.2, no Firefox), `interpolate-size` and `calc-size()` (Chromium 129 only), the Paint API (Chromium only), and animating `display` (no Firefox).

### Cited Findings
- All versions and dates: [web-features 3.48.0 data](https://unpkg.com/web-features@3.48.0/data.json), [publish date from the npm registry](https://registry.npmjs.org/web-features). Cross-checked against [developer.chrome.com, cross-document](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document), [Chrome's height: auto article](https://developer.chrome.com/docs/css-ui/animate-to-height-auto), [MDN Firefox 159](https://developer.mozilla.org/en-US/docs/Mozilla/Firefox/Releases/159) and [Bugzilla 1860854](https://bugzilla.mozilla.org/show_bug.cgi?id=1860854).
- Measured: Chrome 158 reports support for `interpolate-size`, `calc-size()`, `animation-timeline: scroll()`, `linear()`, `view-transition-name: match-element` and `cx` as a CSS property, through `CSS.supports`.

### Inferences
- For the site, every technique in play except cross-document transitions works in all three engines. The cross-document transition and `interpolate-size` are pure enhancements, whose absence leaves a normal navigation or an instant open.

### Gaps
- caniuse.com was not consulted. Its figures could differ from web-features at the edges, for example in partial-support notes.
- Firefox Android's first versions match desktop Firefox for every feature above except a few older ones (for example `individual-transforms` at 79), per the data. They are not listed separately.

## View Transitions: behaviour between static pages, rendering cost, `prefers-reduced-motion`, and whether `* { animation: none }` reaches `::view-transition-*`

### Takeaway
Between two static same-origin pages, a cross-document transition needs only `@view-transition { navigation: auto; }` in both pages' CSS. It does not alter first contentful paint, and it is skipped after four seconds in Chrome. No browser applies reduced motion to view transitions by itself: the specs hold no reduced-motion rule. And `* { animation: none }` does **not** reach the `::view-transition-*` pseudo-elements. Selectors 4 makes pseudo-elements featureless, and the test in Chrome 158 confirmed it. So the site's present reset in `cards.css` would leave a view transition running at its 250 ms default.

### Cited Findings
- Opt-in, same-origin only, excluded navigation types, the four-second skip, and `blocking="render"`: as listed in the catalogue — [developer.chrome.com, cross-document](https://developer.chrome.com/docs/web-platform/view-transitions/cross-document).
- First contentful paint is unaltered, a delay comes only if `blocking="render"` is opted in, and `pageswap` costs at most two stale frames — [Chrome blog, misconceptions](https://developer.chrome.com/blog/view-transitions-misconceptions). That article also gives a reduced-motion snippet whose query reads `(prefers-reduced-motion: no-reduce)`, which is not a valid value; copy it with care.
- Chrome's recommended reduced-motion CSS: `@media (prefers-reduced-motion) { ::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*) { animation: none !important; } }`. It also notes that "a preference for 'reduced motion' doesn't mean the user wants *no motion*" — [developer.chrome.com, same-document](https://developer.chrome.com/docs/web-platform/view-transitions/same-document).
- "Pseudo-elements are featureless, and so can't be matched by any other selector." A pseudo-element "immediately follows the compound selector representing its originating element. If this compound selector is omitted, it is assumed to be the universal selector *" — [Selectors Level 4](https://drafts.csswg.org/selectors-4/).
- The UA stylesheet gives `::view-transition-group(*)` 0.25 s, and the old and new images inherit it. A grep of css-view-transitions-1 (16 February 2025) and css-view-transitions-2 (31 August 2026) finds no `prefers-reduced-motion` rule — [css-view-transitions-1](https://drafts.csswg.org/css-view-transitions-1/), [css-view-transitions-2](https://drafts.csswg.org/css-view-transitions-2/).
- `@view-transition` may sit inside `@media` — [css-view-transitions-2](https://drafts.csswg.org/css-view-transitions-2/).
- The site's reset is `@media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition: none !important; animation: none !important; } }` — `sitebuild/templates/css/cards.css:72-74` in this repository.
- Measured (Chrome 158): a same-document transition with no reset made 5 pseudo-element animations of 250 ms. With the site's form of reset present it still made 5 of 250 ms. With the explicit `::view-transition-*` reset it made 0.
- In the cascade, important author declarations outrank animation declarations — [css-cascade-5](https://drafts.csswg.org/css-cascade-5/). So `animation: none !important` on the pseudo-elements wins.

### Inferences
- For the day-to-day transition, put `@view-transition` inside `@media (prefers-reduced-motion: no-preference)`. Also extend the site's reset with the three `::view-transition-*` selectors, about 71 gzipped bytes, as a belt-and-braces guard for any same-document use.
- Rendering cost between static pages: the old page's snapshot is captured as it unloads, and the new page renders normally and is then animated as live content. For a root-only cross-fade that is about one extra capture, and the pseudo-elements animate only `opacity` and `transform`. A forced-colours page is captured as drawn, so its snapshot should already carry the forced colours (unverified).
- CLS: the transition's pseudo-elements sit in a separate layer above the page, and the new page's layout is final before they animate. A root cross-fade should therefore add no layout shift (unverified; not measured).

### Gaps
- No source or test showed how a cross-document transition affects LCP as the field measures it (CrUX), as opposed to FCP.
- Safari's handling of reduced motion for view transitions (whether it applies any by itself) was not checked.
- No cross-document transition was tested in this session, because the test page was a single `about:blank` document.

## FLIP reorder of hundreds of table rows: WAAPI vs CSS, and known limits

### Takeaway
No published limit exists on row counts, or on `<tr>` specifically. But measured in Chrome 158 under 4x slowdown, starting 712 row animations took 49 to 74 ms with WAAPI and about 1.5 s with the CSS-transition method. Either way, all 713 rows produced no visible animation, because the first frame came after it had ended. Animating only the 73 to 78 rows in view cost 7 to 10 ms with WAAPI and 31 ms with CSS. WAAPI, applied to the rows in view, is the clear choice.

### Cited Findings
- FLIP's method and its 100 ms budget after input — [aerotwist](https://aerotwist.com/blog/flip-your-animations/).
- Batch reads before writes — [CSS-Tricks](https://css-tricks.com/?p=262801) (summary).
- Layer memory on limited devices — [web.dev](https://web.dev/articles/stick-to-compositor-only-properties-and-manage-layer-count).
- Layout shifts within 500 ms of a discrete input (tap, click, keypress) are flagged `hadRecentInput` and left out of CLS. Scrolls and drags do not count — [web.dev CLS](https://web.dev/articles/cls).
- Measured (method as in the compositor question):
  - Reading all 713 rows' `getBoundingClientRect().top` before the change, with layout clean: 6.8 to 9.6 ms.
  - Starting 712 WAAPI animations: 49 to 74 ms. Starting 73 to 78: 6.6 to 10.1 ms.
  - The CSS way (inline `transform` with `transition: none`, a forced style flush, then a `transition` and the `transform` cleared): 1,514.5 ms to start 712 (one run), and 30.8 ms for 73.
  - Frames after start: see the compositor question (1 frame in 400 ms for 713 rows, 8 for 73).
  - Transforms move a `<tr>` in Chrome 158.
- Historic `<table>` issue in Firefox, fixed in 62 (2018) — [Bugzilla 1320608](https://bugzilla.mozilla.org/show_bug.cgi?id=1320608).

### Inferences
- The reorder's shifts follow the reader's click or keypress, and the glide is a `transform`, so neither should count towards CLS.
- The search box's keystrokes count as discrete input. A filter that runs on each keystroke would still be within the 500 ms window.
- The FLIP snippet measured above, about 287 gzipped bytes, already does the right things: it keeps to the rows in view, uses WAAPI, runs for 140 ms, and checks reduced motion.

### Gaps
- No Firefox or Safari timings were taken.
- No source covers `<tr>` transform quirks in today's Safari and Firefox. A Chromium intent seen only in search said Blink did not make transformed rows a containing block for fixed-position descendants, as the spec asks. That does not matter for FLIP, but it is unverified.

## Do any of these techniques conflict with the strict CSP?

### Takeaway
Only the Houdini Paint API conflicts. Its worklet is a script module fetched by URL under `script-src-elem`, which falls back to the page's hash-only `script-src`, and a hash cannot admit a fetched module. It also breaks the no-request rule. Everything else fits the CSP as it stands:
- `element.animate()`, which no CSP directive governs;
- view transitions;
- `@view-transition`, `@property`, `@starting-style` and `@keyframes` in the inline `<style>`;
- `CSS.registerProperty()`;
- SMIL.

### Cited Findings
- CSP3's "get the effective directive for request" returns `script-src-elem` for destinations "script", "xslt", "audioworklet" and "paintworklet". `script-src-elem` falls back to `script-src`, then to `default-src` — [CSP3 Editor's Draft](https://w3c.github.io/webappsec-csp/) (fetched 2026-11-29).
- A hash source may match an external script only "if the script element" that triggers the request specifies integrity metadata listed in the policy — [CSP3](https://w3c.github.io/webappsec-csp/) (Level 2 changes).
- Under style-src, CSP3 gates "insert a CSS rule", "parse a CSS rule", "parse a CSS declaration block" and "parse a group of selectors" on `unsafe-eval`, "for example, all invocations of CSSOM's various cssText setters and insertRule methods". The spec adds that "This needs to be better explained" (issue #212) — [CSP3](https://w3c.github.io/webappsec-csp/).
- The site's script already sets per-property inline styles under this CSP, for example `mark.style.transform = "none"` (`sitebuild/templates/baseline.js:77`) and `tag.style.left` (`sitebuild/templates/js/opened-row.js:134`).

### Inferences
- `element.animate()` takes keyframes as JavaScript objects and is not a fetch or an inline element. No CSP3 directive names it, so the script hash is all it needs.
- To stay clear of the unsettled CSSOM rule, set styles per property (`el.style.transform = …`) or through `animate()`. Avoid `el.style.cssText = …` and `sheet.insertRule()` in shipped code. Whether any browser enforces that rule today was not verified.
- Paint worklets: `CSS.paintWorklet.addModule(url)` cannot load under `default-src 'none'; script-src 'sha256-…'`. Not a `data:` URL, not a `blob:` URL, and not a same-origin file would load without adding a source to `script-src`, and the last would break "requests nothing beyond itself". Using the Paint API would therefore reopen two of the owner's decisions, for a Chromium-only feature.
- `connect-src 'self'` is irrelevant to all of these. None of them fetches.

### Gaps
- Whether `animate()`'s keyframe parsing could ever fall under the gated "parse a CSS declaration block" was not confirmed from a source. Chrome 158 ran `animate()` without trouble, but on a page with no CSP, so the test does not settle it.
- The Paint API's secure-context requirement was not confirmed from its spec. `CSS.paintWorklet` was absent on the non-secure test page, which is consistent with such a requirement but proves nothing.

## What does a minimal hand-written implementation of each idea weigh?

### Takeaway
Measured as gzipped growth against the site's own CSS and JS:
- rows gliding with FLIP: about 290 B;
- the day-to-day cross-document transition: about 60 B;
- a sparkline drawing itself: about 135 B (JS) or about 93 B (CSS, which needs a markup attribute);
- chart dots easing: about 170 B;
- a detail panel entry with `@starting-style`: about 76 B;
- a reduced-motion reset that also reaches view transitions: about 71 B.

The set for the root board page comes to about 630 B gzipped, under a tenth of its remaining 7,900 B, and about 1.3 KB uncompressed against the heaviest page's 39,000 B of room. The one thing to keep out is a per-row markup attribute: `pathLength="1"` on 713 paths is 10,695 raw bytes.

### Cited Findings
- Measured byte table: see the catalogue. Method: gzip level 9 through Python's `zlib`, with each snippet appended to the concatenated `sitebuild/templates/css/*.css` or to `sitebuild/templates/js/*.js` plus `baseline.js`.
- Uncompressed (collapsed) sizes: FLIP 588 B, cross-document CSS 136 B, line drawing in JS 266 B, dot easing 329 B, `@starting-style` 185 B, reset 189 B.

### Inferences
- The root-page set (FLIP, cross-document, line drawing in JS, `@starting-style`, reset) sums to 287 + 61 + 135 + 76 + 71 = 630 B, measured one snippet at a time. Together they should compress a little better, since they share strings such as `matchMedia("(prefers-reduced-motion: reduce)")` and `ease-out`.
- Dot easing belongs to the chart page, which has far more room.
- Confirm the figures with the repository's own weigh command once a change is drafted. The figures above come from template sources, not from built pages, and gzip on Windows reads about 2% lower than in the workflow.

### Gaps
- The gzip growth of `pathLength="1"` across 713 real rows was not measured. The stand-in test used identical rows, which gave a meaningless floor of 52 B. The real figure lies somewhere between that and the raw 10,695 B.
- No figure was measured for a same-document view transition that names each moving row, because the script that sets the names depends on the board's row identity.
