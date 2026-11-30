# Compiled languages through WebAssembly for page animation: Rust, Go, Zig, C/C++, AssemblyScript, and WebAssembly animation runtimes

State as of 29–30 November 2026. "Own measurement" means a published artefact downloaded on 30 November 2026 (UTC) and measured without running it: raw bytes, gzip with Python's `zlib` at level 6 and wbits 31 (the site's budget method), the length of its base64 text, and that base64 text gzipped the same way. "Stripped" means the module with its custom sections (names, debug info, source-map URL) removed by parsing the section headers, which is what `wasm-strip` does. Nothing was compiled or installed. One browser check was run on a test page written for it, holding an 8-byte empty module written by hand.

## Does compiling or instantiating WebAssembly under a hash-only CSP need 'wasm-unsafe-eval' (or 'unsafe-eval'), and does instantiating base64-decoded bytes from the hashed script work?

### Takeaway
Yes, it needs one of them. Under the site's present policy, any WebAssembly compile is refused in every major browser, however the bytes arrive. The hash lets the script run but does not let it compile WebAssembly. Adding `'wasm-unsafe-eval'` to `script-src` is the smallest change that permits it: it does not permit JavaScript `eval`. It is a change to the policy, so it is the owner's decision.

### Cited Findings
- CSP Level 3 (W3C Working Draft, 27 October 2026) lists `'wasm-unsafe-eval'` among the keyword sources. Its WebAssembly integration (§4.5, `EnsureCSPDoesNotBlockWasmByteCompilation`, the host hook `HostEnsureCanCompileWasmBytes`) checks `script-src`, falls back to `default-src`, and reports a violation (resource "wasm-eval") unless the list holds `'unsafe-eval'` or `'wasm-unsafe-eval'`. An enforced policy then throws `WebAssembly.CompileError`. A hash or nonce source plays no part in the check. — [W3C CSP3](https://www.w3.org/TR/CSP3/)
- The WebAssembly CSP proposal says `wasm-unsafe-eval` turns on `HostEnsureCanCompileWasmBytes` for "the inline APIs (`WebAssembly.compile` etc.) and the streaming APIs". It has no effect on loading or evaluating JavaScript, or on JavaScript `eval`, and `unsafe-eval` overrides it. `instantiate` given bytes "will first perform the steps of `WebAssembly.compile`". — [WebAssembly/content-security-policy, CSP.md](https://github.com/WebAssembly/content-security-policy/blob/main/proposals/CSP.md)
- MDN: "If a page has a CSP header and `'wasm-unsafe-eval'` isn't specified in the `script-src` directive, WebAssembly is blocked from loading and executing on the page." `'unsafe-eval'` permits WebAssembly as well as `eval()`, `Function()` and the string forms of `setTimeout`/`setInterval`. — [MDN script-src](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/script-src)
- Browser support for the keyword (MDN browser-compat-data, read from its JSON on 29 November 2026): Chrome 97, Firefox 102, Safari 16. Edge, Opera, Samsung Internet, Chrome Android and iOS Safari mirror their engines. Not experimental, standards track. — [mdn/browser-compat-data, Content-Security-Policy.json](https://raw.githubusercontent.com/mdn/browser-compat-data/main/http/headers/Content-Security-Policy.json)
- Firefox 102 (28 June 2022): "A document with a CSP that restricts scripts will no longer load and execute WebAssembly unless the CSP uses `'wasm-unsafe-eval'` or the existing `'unsafe-eval'` keyword" (bug 1740263). — [MDN Firefox 102 release notes](https://developer.mozilla.org/docs/Mozilla/Firefox/Releases/102); [Bugzilla 1740263](https://bugzilla.mozilla.org/show_bug.cgi?id=1740263)
- **Own browser check, 30 November 2026, Chrome 158 (Playwright's browser, by its user-agent string).** The test page carried `default-src 'none'; script-src 'sha256-<hash of its one inline script>'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'` in a `<meta>` CSP. Its script decoded the base64 of an empty module (`AGFzbQEAAAA=`) with `atob` and tried both compile paths:
  - The script ran, so the hash held.
  - `WebAssembly.instantiate(bytes)` threw `CompileError: WebAssembly.instantiate(): Compiling or instantiating WebAssembly module violates the following Content Security policy directive because 'unsafe-eval' is not an allowed source of script…`.
  - `new WebAssembly.Module(bytes)` threw the same error.
  - With `'wasm-unsafe-eval'` added to `script-src` and nothing else changed, both succeeded.
  - Firefox and Safari were not tested in a browser. Their behaviour above rests on the spec, MDN, and the Firefox 102 notes.

### Inferences
- Under the present policy, inlining a `.wasm` as base64 in the hashed script does not get round the block. The bytes' origin does not matter, because the check is on compilation, not on fetching.
- The policy change for any route here is `script-src 'sha256-…' 'wasm-unsafe-eval'`. It lets the page's own script compile WebAssembly. An attacker would already need to be running script on the page to use it, since the hash still decides which script runs. That makes it a narrow change, but it does reopen the site's choice of what a page may run, which is the owner's to make.
- `fetch('data:application/wasm;base64,…')`, the usual way to feed `instantiateStreaming`, would be a request governed by `connect-src`, which falls back to `default-src 'none'`. So the bytes should be decoded in script (`atob`, or `Uint8Array.fromBase64`) and passed to `WebAssembly.instantiate`. This is inferred from CSP3's fetch directives and was not tested here.
- WebAssembly's other main gain, moving work to a worker, would need `new Worker(blob:…)` or a second script file. The first needs a `worker-src`/`script-src` allowance and the second breaks the single-file rule. Unverified: the `worker-src` fallback chain was not re-read in this session.
- A route that compiles to JavaScript instead of WebAssembly (Emscripten's or Binaryen's `wasm2js`) needs no CSP change, but it is then ordinary JavaScript. Unverified: no benchmark of wasm2js speed was read.

### Gaps
- No in-browser test in Firefox or Safari. How Chrome and Safari behaved before they shipped the keyword was not established, and does not matter for November 2026.
- The proposal document has no per-browser table, so the claim that `WebAssembly.validate` is not gated was not confirmed.

## What is the smallest realistic size of each toolchain's output plus its JavaScript glue?

### Takeaway
The routes fall into three size classes, an order of magnitude or more apart.
- **Under ~2 KB gzipped, wasm and glue together:** hand-glued freestanding modules: Zig, AssemblyScript, TinyGo with every size flag, and Emscripten's minimal hello world.
- **About 8–20 KB gzipped:** Rust with wasm-bindgen tuned for size, Emscripten's minimal WebGL, and TinyGo drawing on a canvas.
- **Hundreds of KB to many MB:** engines and runtimes: macroquad about 150 KB, Rive about 0.5 MB, dotLottie about 0.5 MB, egui, Bevy, standard Go and Ebitengine at about 2–9 MB.

### Cited Findings

**Own measurements of published artefacts** (raw / gzip-6; the base64 columns are the next question's):

| Artefact (version where known) | Kind | wasm raw | wasm gz6 | glue JS raw / gz6 | Source |
|---|---|---|---|---|---|
| Zig `minimal-zig-wasm-canvas` checkerboard (README: Zig 0.15.2, `wc -c` 577) | animated canvas via `putImageData`, redrawn on a `setInterval` | 577 | 264 | 1,900 / 688 (hand-written `script.js`) | [demo](https://daneelsan.github.io/minimal-zig-wasm-canvas/), [README](https://raw.githubusercontent.com/daneelsan/minimal-zig-wasm-canvas/master/README.md) |
| AssemblyScript Game of Life (`build/release.wasm`) | animated canvas, pixel buffer | 890 (852 stripped) | 515 (478) | 3,481 / 1,537 (the page's whole inline script, app logic included) | [demo](https://assemblyscript.github.io/examples/game-of-life/) |
| wasm-bindgen + web-sys "2d-canvas" example (draws a static smiley with arcs) | static drawing | 280,398, of which a 130,641-byte `name` section (149,475 stripped) | 47,800 (35,142 stripped) | 18,322 / 4,175 (a webpack development chunk) | [example](https://wasm-bindgen.github.io/wasm-bindgen/exbuild/canvas/), [guide page](https://wasm-bindgen.github.io/wasm-bindgen/examples/2d-canvas.html) |
| macroquad `basic_shapes` | animated WebGL shapes | 448,674 (code 338,193, data 106,868) | 139,403 | `mq_js_bundle.js` 0.1.24: 34,808 / 9,947 | [page](https://macroquad.rs/gen_examples/basic_shapes.html) |
| Ebitengine "flappy" (standard Go) | game | 23,051,844 | 5,522,086 | `wasm_exec.js` 16,992 / 4,378 | [example](https://ebitengine.org/en/examples/flappy.html) |
| Bevy "2d-shapes" (served as `.wasm.gz`) | static 2D shapes | 27,465,166 | 9,042,415 | 116,728 / 17,976 | [example](https://bevy.org/examples/2d-rendering/2d-shapes/) |
| egui demo app (full demo, not minimal) | UI on canvas | 12,072,243 | 4,649,365 | 177,359 / 25,533 | [egui.rs](https://www.egui.rs/) |
| wgpu examples, WebGL2 build (all examples in one module) | 3D/2D demos | 26,573,198, of which a 13.6 MB `name` section (12,985,227 stripped) | 5,663,336 (4,301,630 stripped) | 105,224 / 15,440 | [wgpu.rs/examples](https://wgpu.rs/examples/) |
| Rive `@rive-app/canvas-lite` 2.55.1 `rive.wasm` | animation runtime | 906,400 | 381,469 | `rive.js` 574,035 / 130,503 | [npm](https://www.npmjs.com/package/@rive-app/canvas-lite) |
| Rive `@rive-app/canvas` 2.55.1 | animation runtime | 2,356,144 | 1,002,393 | 721,326 / 162,184 | [npm](https://www.npmjs.com/package/@rive-app/canvas) |
| Rive `@rive-app/webgl2` 2.55.1 | animation runtime | 2,542,044 | 1,075,957 | 709,565 / 157,595 | [npm](https://www.npmjs.com/package/@rive-app/webgl2) |
| Rive `@rive-app/canvas-single` 2.55.1 (wasm inlined in the JS) | animation runtime | (inside JS) | — | 3,909,805 / 1,477,273 | [npm](https://www.npmjs.com/package/@rive-app/canvas-single) |
| dotLottie `@lottiefiles/dotlottie-web` 0.83.2 `dotlottie-player.wasm` | animation runtime | 1,225,695 | 500,050 | `index.js` 161,008 / 31,454 | [npm](https://www.npmjs.com/package/@lottiefiles/dotlottie-web) |
| Go `wasm_exec.js` (Go master, `lib/wasm/`) | glue only | — | — | 16,992 / 4,378, byte-identical to Ebitengine's served copy | [golang/go](https://raw.githubusercontent.com/golang/go/master/lib/wasm/wasm_exec.js) |
| TinyGo `wasm_exec.js` (release branch) | glue only | — | — | 18,002 / 5,003 | [tinygo-org/tinygo](https://raw.githubusercontent.com/tinygo-org/tinygo/release/targets/wasm_exec.js) |

Further points from the same measurements:
- Rive's packages each also ship a `rive_fallback.wasm` of about the same size (canvas-lite: 910,405 raw).
- The wasm-bindgen 2d-canvas example's glue imports 6 distinct `__wbg_` functions.

**Published figures:**
- **Emscripten**, its own code-size test with `-sMINIMAL_RUNTIME=2 -Oz --closure=1 -sENVIRONMENT=web -sNO_FILESYSTEM -sMALLOC=emmalloc` and the GL feature switches off. The gzipped sizes are Emscripten's own, so their method may differ from level-6 zlib. — [test_codesize.py](https://raw.githubusercontent.com/emscripten-core/emscripten/main/test/test_codesize.py), [codesize records](https://github.com/emscripten-core/emscripten/tree/main/test/codesize)
  - hello world: JS 284 B, wasm 95 B, HTML 540 B; total 919 B, 708 B gzipped.
  - `hello_webgl`: JS 3,954 B (2,106 gz), wasm 8,388 B (5,707 gz); total 12,786 B, 8,128 B gzipped.
  - `hello_webgl2`: JS 4,406 B (2,264 gz), wasm 8,388 B; total 13,238 B, 8,286 B gzipped.
  - `hello_webgl2` as `SINGLE_FILE` (wasm embedded in the HTML): 15,125 B, 9,080 B gzipped.
  - `hello_webgl2` as wasm2js, all JavaScript: 18,185 B JS, 9,910 B gzipped.
- **Rust with wasm-bindgen**, Rust and WebAssembly book, Game of Life `.wasm`: 29,410 B for the default release build, then 17,317 B with LTO, `opt-level="z"` and `wasm-opt -Oz`, and 9,045 B with `gzip -9`. The glue is not sized. The book is archived ("no longer maintained", after the July 2025 sunset of the rustwasm organisation), and the chapter predates that. — [RWB: Shrinking .wasm size](https://rustwasm.github.io/book/game-of-life/code-size.html), [RWB code-size reference](https://rustwasm.github.io/docs/book/reference/code-size.html)
- **Rust size advice** from the same reference:
  - `wasm-opt` saves "roughly 15-20%" more.
  - The default `dlmalloc` allocator is about 10 KB.
  - `format!`/`to_string` and panicking paths add bloat.
  - `opt-level="s"` is sometimes smaller than `"z"`.
  - min-sized-rust adds `codegen-units=1`, `panic="abort"`, `strip`, `build-std` with `panic_immediate_abort` (nightly), and `no_std`/`no_main`. Its figures are for native binaries; it gives no wasm figure.
  - Sources: [RWB code-size reference](https://rustwasm.github.io/docs/book/reference/code-size.html), [min-sized-rust](https://github.com/johnthagen/min-sized-rust).
- **Surma (13 April 2021), the same binary-heap code in each language, gzipped:** JavaScript 449 B; AssemblyScript 959 B with the `stub` runtime and 2.6 KB with `incremental`; Rust 7.2 KB of wasm; C++ (Emscripten) 6.6 KB of wasm plus 6.2 KB of JS. — [surma.dev](https://surma.dev/things/js-to-asc/)
- **TinyGo**, its `examples/serial`: 93K by default, 30K with `-no-debug` (debug info is about ⅔), and "1,6K" with `-no-debug -panic=trap -scheduler=none -gc=leaking`. `-opt=z` is the default. `fmt` is "very large". — [TinyGo: optimizing binaries](https://tinygo.org/docs/guides/optimizing-binaries/)
- **Go wiki:**
  - Standard Go: "the smallest possible size being around ~2MB", "10MB+ is common", and gzip takes the ~2 MB down to about 500 kB.
  - TinyGo: "~10kB isn't unusual". Its hello world is 575 B (408 B gzipped), its canvas example 19.37 kB compressed, and its rotating cube about 23 kB compressed, "4% of the mainline Go version".
  - `wasm_exec.js` must come from the same Go version that built the module. It lives in `lib/wasm` (in `misc/wasm` up to Go 1.23).
  - Source: [Go wiki: WebAssembly](https://go.dev/wiki/WebAssembly).
- **Ebitengine with TinyGo** (discussion of 9 December 2020):
  - Standard Go built a ~9 MB module, ~7.5 MB with flags, ~1.6 MB with Brotli.
  - TinyGo built ~2.1 MB, ~449 KB compressed, but failed at runtime on `reflect.Value.MethodByName`.
  - The maintainer said then: "Ebiten cannot be built with TinyGo yet." No later statement was found.
  - Source: [ebiten discussion #1433](https://github.com/hajimehoshi/ebiten/discussions/1433).
- **Current versions:**
  - crates.io: wasm-bindgen 0.2.130, web-sys 0.3.107 and wasm-pack 0.15.1, all updated 30 October 2026 and all now in the `github.com/wasm-bindgen` organisation; macroquad 0.4.16 (30 July 2026); Bevy 0.20.1 (28 October 2026).
  - Ebitengine v2.10.6 (3 November 2026). Go 1.27.4 is current. TinyGo v0.44.0 (28 October 2026). AssemblyScript 0.28.21 on npm.
  - Sources: [crates.io wasm-bindgen](https://crates.io/crates/wasm-bindgen), [crates.io wasm-pack](https://crates.io/crates/wasm-pack), [crates.io bevy](https://crates.io/crates/bevy), [crates.io macroquad](https://crates.io/crates/macroquad), [proxy.golang.org ebiten](https://proxy.golang.org/github.com/hajimehoshi/ebiten/v2/@latest), [go.dev/dl](https://go.dev/dl/), [TinyGo releases](https://github.com/tinygo-org/tinygo/releases), [npm assemblyscript](https://www.npmjs.com/package/assemblyscript)
- **The rustwasm organisation** was sunset on 21 July 2025 and archived in September 2025. wasm-bindgen moved to a new `wasm-bindgen` organisation with new maintainers. The post lists the other repositories for archiving, but crates.io now gives wasm-pack's repository as `github.com/wasm-bindgen/wasm-pack`, so it was carried over. — [Inside Rust blog](https://blog.rust-lang.org/inside-rust/2025/07/21/sunsetting-the-rustwasm-github-org/); [crates.io wasm-pack](https://crates.io/crates/wasm-pack)

### Inferences
- **Realistic floor for each route**, glue included, with the hand-written glue folded into the site's one script:
  - Zig freestanding: under 1 KB gzipped (own measurement: 264 B of wasm and 688 B of glue).
  - AssemblyScript: about 0.5–2.6 KB of wasm gzipped, by runtime (own measurement 515 B; Surma's 959 B and 2.6 KB).
  - Emscripten MINIMAL_RUNTIME: 0.7 KB for a hello world and about 8 KB for WebGL drawing.
  - TinyGo: 1.6 KB of wasm plus about 5 KB of `wasm_exec.js` gzipped, unless the glue is hand-trimmed; about 19 kB for a canvas drawing.
  - Rust with wasm-bindgen and web-sys tuned for size: about 9 KB of wasm gzipped for a small program (the book's figure), plus glue that grows with each web-sys API used.
  - Raw Rust with no wasm-bindgen (`no_std`, `extern "C"` imports, no allocator, no panic formatting) should land in Zig's range. Unverified: no published measurement was found.
- The published wasm-bindgen 2d-canvas example (35 KB gzipped stripped) is not a floor. It is served from a webpack development bundle whose build profile is not stated. The book's 9 KB is the better guide.
- For engines and runtimes, the floor is the engine itself: macroquad about 140 KB gzipped, Rive canvas-lite about 381 KB of wasm plus 131 KB of JS, dotLottie about 500 KB of wasm plus 31 KB of JS, egui and Bevy several MB, standard Go and Ebitengine at least about 500 KB to 5.5 MB.
- Rust builds can embed the build machine's paths (own check, by pattern search of the bytes):
  - The macroquad and egui modules each hold `…/.cargo/registry/src/…` strings under a home directory (33 and 487 matches).
  - The wasm-bindgen example holds `/rustc/<commit>/…` paths (26 matches).
  - The Zig, AssemblyScript and Rive modules showed none.
  - These are panic-location strings, so a Rust build for a public repository needs path remapping (`--remap-path-prefix`, or Cargo's `trim-paths`) and a check of its bytes. Unverified: which of these is stable on the current toolchain.

### Gaps
- No own measurement of an optimised wasm-bindgen + web-sys "hello, animated canvas" (that would need a compile), nor of a raw no-bindgen Rust module, miniquad, a minimal egui, a minimal Bevy, or a minimal wgpu app. miniquad's samples page returned an empty body.
- No current Emscripten figure without MINIMAL_RUNTIME. The 2018 figure of about 2.4 KB of wasm for a `printf` hello world is old ([Mozilla Hacks, 2018](https://hacks.mozilla.org/2018/01/shrinking-webassembly-and-javascript-code-sizes-in-emscripten/)).
- The TinyGo canvas example's raw size was not given, only its compressed one.
- The build date of the macroquad example module is unknown. Its paths name the pre-sparse crates.io index, which suggests a build from before 2023 (inference).

## What does an inlined .wasm cost against the page's byte limits, uncompressed and gzipped?

### Takeaway
Base64 makes the bytes exactly 4/3 as large. Gzipped, the base64 costs 1.23–1.56 times the gzipped binary in these measurements, typically about 1.3–1.4 times. Only the tiny hand-glued class fits the root page's ~7,900 gzipped bytes of room. Rust with wasm-bindgen and Emscripten's minimal WebGL fit the heaviest page's ~39,000 raw bytes but not the root. No engine or runtime fits the 550,000-byte page limit at all.

### Cited Findings
- Own measurements (raw → base64 raw; gzip-6 of the binary → gzip-6 of the base64; ratio):

| Module | raw | base64 | gz6 binary | gz6 base64 | gz ratio |
|---|---|---|---|---|---|
| Zig checkerboard | 577 | 772 | 264 | 325 | 1.23 |
| AssemblyScript Game of Life | 890 | 1,188 | 515 | 669 | 1.30 |
| wasm-bindgen 2d-canvas (stripped) | 149,475 | 199,300 | 35,142 | 54,702 | 1.56 |
| macroquad basic_shapes | 448,674 | 598,232 | 139,403 | 194,329 | 1.39 |
| Rive canvas-lite rive.wasm | 906,400 | 1,208,536 | 381,469 | 492,467 | 1.29 |
| Rive canvas rive.wasm | 2,356,144 | 3,141,528 | 1,002,393 | 1,295,178 | 1.29 |
| dotLottie player wasm | 1,225,695 | 1,634,260 | 500,050 | 670,557 | 1.34 |
| egui demo | 12,072,243 | 16,096,324 | 4,649,365 | 6,313,463 | 1.36 |
| Ebitengine flappy | 23,051,844 | 30,735,792 | 5,522,086 | 7,518,525 | 1.36 |
| Bevy 2d-shapes | 27,465,166 | 36,620,224 | 9,042,415 | 12,405,199 | 1.37 |

  Sources: the artefacts in the previous section's table.
- Emscripten's own `SINGLE_FILE` build of `hello_webgl2` (wasm embedded in the HTML) is 15,125 B (9,080 B gzipped), against 13,238 B (8,286 B gzipped) as separate files: 1.14 times raw and 1.10 times gzipped. — [Emscripten codesize records](https://github.com/emscripten-core/emscripten/tree/main/test/codesize)
- Rive already ships a base64-inlined build: `@rive-app/canvas-single` 2.55.1 `rive.js` is 3,909,805 B (1,477,273 B gzipped), own measurement. — [npm](https://www.npmjs.com/package/@rive-app/canvas-single)
- `Uint8Array.fromBase64` decodes base64 natively in Chrome 140, Firefox 133 and Safari 18.2. Older browsers need `atob` and a loop. — [mdn/browser-compat-data, Uint8Array.json](https://raw.githubusercontent.com/mdn/browser-compat-data/main/javascript/builtins/Uint8Array.json)

### Inferences
- **Against the site's room** (base64 raw against the heaviest page's ~39,000 B; gzipped base64 against the root page's ~7,900 B; a dedicated page has about 410,000–500,000 raw bytes free, so it holds at most about 300–375 KB of raw wasm):
  - **Zig checkerboard and AssemblyScript Game of Life:** fit everywhere (0.8–1.2 KB raw, 325–669 B gzipped, plus a few hundred bytes to 1.5 KB of gzipped glue).
  - **TinyGo, every size flag on (about 1.6 KB):** about 2.2 KB as base64. TinyGo's `wasm_exec.js` (18,002 raw, 5,003 gz) uses most of the root's room unless trimmed by hand.
  - **Rust with wasm-bindgen, book-sized (17,317 B):** 23,092 B as base64, which fits the heaviest page with its glue. Gzipped it is about 11–12 KB (9,045 × about 1.3; estimate), which does not fit the root.
  - **Emscripten MINIMAL_RUNTIME WebGL single file:** about 15 KB raw fits the heaviest page. 9,080 B gzipped does not fit the root.
  - **macroquad:** 598,232 B as base64, over the 550,000 B limit by itself.
  - **Rive canvas-lite:** 1.21 MB, over the limit.
  - **dotLottie:** 1.63 MB, over the limit.
  - **Standard Go (≥ about 2 MB raw):** about 2.7 MB as base64, over the limit.
  - **Ebitengine, Bevy, egui, wgpu:** 16–37 MB as base64, far over the limit.
- Base64 costs more gzipped than raw because it breaks the byte alignment that gzip's LZ77 matching relies on. Its 64-symbol alphabet is still coded at about 6 bits a character, so the loss is about 30%, not 33%. The gzipped cost of the base64 inside the page should be close to its standalone figure, since it shares no repeated strings with the page's HTML and CSS (inference).
- A multi-hundred-KB base64 string in the one hashed script also makes the JavaScript parser scan it and the decoder copy it before compilation starts, all on the main thread. Unverified: no timing was found or made.

### Gaps
- No measurement of decode, parse or compile time for a large inlined module on a phone, nor of its effect on Lighthouse's Total Blocking Time.

## For animation, where has WebAssembly been measured faster than JavaScript, and where are the boundary, startup, or DOM the bottleneck?

### Takeaway
WebAssembly speeds up the per-frame arithmetic of large simulations, by roughly 1.5–3 times at tens of thousands of elements and more. It gives steady speed without JIT warm-up. It does not speed up drawing: Canvas 2D, WebGL and the DOM are the same browser code whichever language calls them, and WebAssembly reaches them only through JavaScript. At the sizes a page animation has (tens to hundreds of drawn shapes), well-written JavaScript is as fast or faster. A 2026 study found a 1.5–1.6 times faster simulation kernel that did not raise the frame rate, while moving work to a worker did.

### Cited Findings
- **Asadi**, "Decomposing Browser Pipeline Architectures for DOM-Sourced Particle Effects: Worker Offload, WebGL, and WebAssembly" (arXiv:2608.23609, submitted 21 August 2026; only the abstract was read). — [arXiv](https://arxiv.org/abs/2608.23609)
  - AssemblyScript "speeds the Chrome update kernel by about 1.5-1.6x on the primary host" (about 1.85 times on a Colab T4, simulation only).
  - Under about 250k WebGL particles, the kernel win "need not raise product FPS". The full WebAssembly pipeline was no faster than the JavaScript one, or about equal to it.
  - Worker offload improved interactive pacing to about 144 FPS against about 52.
  - Renderer rankings varied with browser, GPU and host.
- **Surma**, "Is WebAssembly magic performance pixie dust?" (13 April 2021). V8 on an M1 MacBook Air, `d8`. — [surma.dev](https://surma.dev/things/js-to-asc/)
  - Image blur: JavaScript under TurboFan 104.35 ms; naive AssemblyScript 298.13 ms (2.9×); hand-optimised AssemblyScript (`unchecked()`, `StaticArray`) 162.63 ms; with `-O3` instead of the default `-O3s`, 89.60 ms (0.9×).
  - Bubblesort: optimised AssemblyScript 65.42 ms against 103.85 ms for JavaScript.
  - Binary heap: Rust 284.60 ms optimised and 442.88 ms idiomatic; C++ 226.18 ms; JavaScript 233.68 ms.
  - Before TurboFan warms up, JavaScript runs 15–42 times slower (Ignition, Sparkplug), while WebAssembly's Liftoff tier is fast at once.
  - Conclusion: use WebAssembly "when you need performance without warmup", expect to hand-optimise to beat tuned JavaScript, and reuse existing C/C++/Rust libraries.
- **Jangda et al.**, USENIX ATC 2019: SPEC CPU programs compiled to WebAssembly ran on average 45% (Firefox) and 55% (Chrome) slower than native, with peaks of 2.08× and 2.5×. — [USENIX](https://www.usenix.org/conference/atc19/presentation/jangda), [arXiv 1901.09056](https://arxiv.org/abs/1901.09056)
- **Lin Clark, Mozilla Hacks (8 October 2018).** Firefox made JS↔wasm calls faster than non-inlined JS→JS calls (100 million monomorphic JS→wasm calls fell from about 5,250 ms to about 250 ms). Fast paths into built-ins covered Math only. DOM calls "still go through JavaScript", as wasm-bindgen does them, because WebAssembly then had only number types. — [Mozilla Hacks](https://hacks.mozilla.org/2018/10/calls-between-javascript-and-webassembly-are-finally-fast-%F0%9F%8E%89/)
- **V8 compile tiers.**
  - Liftoff compiles "tens of megabytes per second", one pass.
  - By default, functions are compiled lazily on first call. Hot functions are recompiled by TurboFan in the background, with no on-stack replacement.
  - Streaming-compiled modules have their TurboFan code cached. Liftoff code is not cached, being nearly as fast to recompile.
  - The page carries no dates or version numbers.
  - Source: [V8: WebAssembly compilation pipeline](https://v8.dev/docs/wasm-compilation-pipeline).
- **debugdiary.dev, "We Benchmarked JS vs Wasm for WebGL" (25 October 2025).** Its WebAssembly figures are *estimates drawn from other published benchmarks*, not measurements made in the same setup, so they are weak evidence. — [debugdiary.dev](https://www.debugdiary.dev/log/webgl-and-webassembly-high-performance-graphics)
  - JavaScript won at 1K particles (0.007 ms against about 0.015 ms) and at 1K 4×4 matrices.
  - The estimated crossover is at about 5K–10K elements, with about 2.1–2.7 times at 100K–1M.
  - It puts a JS→wasm call at about 50–100 ns, and says copying data through JavaScript "negates the speed gain", so it recommends one coarse call per frame and zero-copy typed-array views.
  - Cold start: JavaScript 2 ms against WebAssembly 45 ms (8–18 ms cached or streamed).
- **Reports seen only as search snippets**, not read in full: a January 2025 Rust forum thread in which the JavaScript particle version was faster than Rust+wasm ([users.rust-lang.org](https://users.rust-lang.org/t/how-to-make-this-wasm-rust-code-faster-than-just-pure-js/123942)), and a GitHub comparison where both ran at about 60 FPS because the GPU was the limit, while physics was 1.7–2.8 times faster in wasm ([Chankse/JavaScript-vs-WebAssembly-Comparative-Analysis](https://github.com/Chankse/JavaScript-vs-WebAssembly-Comparative-Analysis)).
- **DOM access.** No reproducible benchmark of web-sys DOM calls against plain JavaScript was found. The wasm-bindgen benchmark suite compares wasm-bindgen with itself, not with JavaScript. The `sledgehammer` crate claims about half of wasm-bindgen's overhead on the js-framework-benchmark (search snippet). — [docs.rs sledgehammer](https://docs.rs/crate/sledgehammer/0.0.1)

### Inferences
- A page animation on this site would be easing, a chart drawing itself, or a few hundred moving marks. Its per-frame cost is the browser's drawing, compositing and layout, which WebAssembly calls through the same JavaScript APIs. The arithmetic is microseconds, below the ~5K–10K-element crossover. So WebAssembly buys nothing measurable there, and pays start-up and glue costs.
- WebAssembly can draw without crossing the boundary on every shape by rasterising into its own linear memory and handing JavaScript one `ImageData` per frame, as the Zig and AssemblyScript demos do. This trades the browser's GPU-accelerated canvas paths for CPU pixel work, and scales with pixel count. That is a poor trade on a phone at device-pixel-ratio 3 (inference).
- The structural gain the 2026 study found, a worker, is closed off under the current CSP and single-file rule, as noted in the first section.
- Start-up is small for modules of a few KB (Liftoff at tens of MB/s, lazy compilation). For a runtime like Rive or dotLottie (0.9–2.5 MB raw), compilation, the base64 decode and the parse of the string literal all land at page load. Unverified: not measured.

### Gaps
- No dated, rigorous benchmark of WebAssembly against JavaScript for Canvas 2D animation of a few hundred shapes, the case that matters here, was found.
- The full text of arXiv:2608.23609 (its per-pipeline tables and copy costs) was not read.
- No measurement of Go `syscall/js` call cost was found. A golang-nuts thread exists but was not read ([golang-nuts](https://groups.google.com/g/golang-nuts/c/k8p6i01UtwA/m/S9whxnJ0CgAJ)).
- No battery or thermal comparison was found.

## How does each route handle accessibility, and what would building it add to a Python-built static site?

### Takeaway
No WebAssembly route makes a canvas accessible by itself. egui renders to a canvas, and AccessKit's web adapter is still only planned. Bevy, macroquad, Ebitengine, wgpu and nannou give a canvas with nothing exposed to a screen reader. On this site, the words for a drawing, the figures, and the scripts-off page must come from the Python build's HTML whatever language paints the pixels. The script must also read `prefers-reduced-motion` and `forced-colors` and act on them itself. Every route also adds a second toolchain to the build. Rust and Go also embed build paths and need pinning beyond what uv gives.

### Cited Findings
- AccessKit's README lists "web (for applications that render their own UI elements to a canvas)" as a planned adapter. Available adapters are Android, iOS, macOS, Unix (AT-SPI) and Windows (UI Automation). — [AccessKit](https://github.com/AccessKit/accesskit)
- egui's accessibility document says "When using `eframe`, AccessKit support is enabled by default on native platforms where an adapter is available". It says nothing of the web. — [egui docs/accessibility.md](https://raw.githubusercontent.com/emilk/egui/main/docs/accessibility.md)
- eframe 0.34.2 carries a feature-gated `web_screen_reader` module. Unverified: how it works (it was seen only in a search listing). — [docs.rs eframe source](https://docs.rs/crate/eframe/0.34.2/source/src/web/mod.rs)
- Other canvas products keep a hidden semantic DOM for assistive technology: Flutter on the web, and Figma's mirror DOM, where the canvas selection focuses the matching DOM element (both seen as search snippets). — [Flutter blog](https://flutter.dev/blog/accessibility-in-flutter-on-the-web), [Figma blog](https://www.figma.com/blog/building-accessibility-into-a-canvas-based-product/)
- Forced-colours mode overrides only listed CSS properties (`color`, `background-color`, `border-color`, `outline-color`…, plus SVG `fill` and `stroke`), and scripts detect it with the `(forced-colors: active)` media query. — [MDN forced-colors](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/forced-colors)
- nannou: maintainers said in 2020–2021 that it did not run in a browser, and a 2021 PR aimed only to make it compile to wasm. No current statement was found. — [nannou PR #715](https://github.com/nannou-org/nannou/pull/715)
- **wgpu on the web needs WebGPU, or its WebGL2 back end.** WebGPU's `GPU` interface (MDN data, November 2026) — [mdn/browser-compat-data, GPU.json](https://raw.githubusercontent.com/mdn/browser-compat-data/main/api/GPU.json):
  - Chrome: 113 on ChromeOS, macOS and Windows; Linux from 144 (Intel Gen12+ only).
  - Chrome Android: 121.
  - Firefox: 141, partial (Windows; macOS on Apple silicon from 145–147; not Linux; not Android).
  - Safari: 26.

  wgpu's examples site offers both `webgpu` and `webgl2` builds. — [wgpu.rs/examples](https://wgpu.rs/examples/)
- Go requires the `wasm_exec.js` of the same Go version as the compiler. — [Go wiki](https://go.dev/wiki/WebAssembly)
- TinyGo's standard library support is incomplete for reflection-heavy packages (a DEV Community article, weak source). Ebitengine did not build with TinyGo as of 2020. — [DEV](https://dev.to/alanwest/why-your-go-binary-is-too-fat-for-webassembly-and-how-tinygo-fixes-it-24l), [ebiten #1433](https://github.com/hajimehoshi/ebiten/discussions/1433)
- Own check: published Rust modules carry the builder's home-directory cargo-registry paths and `/rustc/<commit>` paths. The Zig, AssemblyScript and Rive modules showed none (see the second section).

### Inferences
- **Accessibility is the same for every route:** the canvas is decoration over HTML the Python build already writes. The figures in words, and the page whole with scripts off, are untouched by the choice of language. The cost is that forced colours do not reach canvas pixels (they are not among the overridden properties), so the script must pass system colours, or a high-contrast palette, to the module when `(forced-colors: active)` matches. Under `prefers-reduced-motion: reduce` it must not start the frame loop. A full engine (Bevy, macroquad, Ebitengine) owns the loop and the colours inside the module, which makes both harder than with a thin module that draws what JavaScript tells it.
- **What each route adds to the build:**
  - **AssemblyScript:** an npm package (0.28.21) and Node at build time. Its source is TypeScript-like, and it was the smallest output measured.
  - **Zig:** one self-contained compiler download; glue written by hand.
  - **Rust:** rustup with the `wasm32-unknown-unknown` target, plus `wasm-bindgen-cli` pinned to the exact `wasm-bindgen` crate version, plus Binaryen's `wasm-opt`. The project is now maintained in its own organisation after the 2025 sunset. Builds need path remapping to keep machine paths out of a public artefact.
  - **Go:** the Go toolchain, or TinyGo with its bundled LLVM, plus a version-matched `wasm_exec.js`.
  - **Emscripten:** the emsdk, which bundles LLVM, Binaryen and Node. Unverified: whether its `emcc` driver is itself Python.
  - **Any route:** the choice between building in CI (pinned toolchain, slower builds) and committing the `.wasm` as a built artefact (fast, but a binary the reviewer cannot read). Each needs `'wasm-unsafe-eval'` in the CSP.
  - **Rive, dotLottie, macroquad, Go:** their JavaScript glue (`rive.js`, the dotLottie `index.js`, `mq_js_bundle.js`, `wasm_exec.js`) is third-party code that would have to be pasted into the one hashed script. That breaks the "only the site's own script" rule, so the owner would have to reopen it.

### Gaps
- Bevy's and Ebitengine's current web accessibility support was not checked. Bevy's AccessKit integration on the web is unverified.
- Toolchain install sizes and clean-build times were not measured, since no toolchain was installed.
- Whether Rust's `trim-paths` is stable on the current toolchain is unverified.

## How does each route measure up against the site's rules, and does WebAssembly make sense for page animation at all?

### Takeaway
Rust and Go can animate a page, but not with any performance gain a reader would see on this site. Every route needs a CSP change. Only the tiny hand-glued routes (Zig, AssemblyScript, raw Rust, TinyGo with every flag, Emscripten MINIMAL_RUNTIME) fit the byte limits. At that size they do nothing JavaScript cannot do in about the same bytes, since Surma's JavaScript heap was 449 B gzipped against AssemblyScript's 959 B. WebAssembly earns its place only for a heavy simulation of tens of thousands of elements or more, on a dedicated page, with the owner's agreement to `'wasm-unsafe-eval'`.

### Cited Findings
The figures behind each judgement are cited in the sections above; this section adds no new sources.
- **Hand-written JavaScript (baseline).** No CSP change, no toolchain. Surma's heap was 449 B gzipped, and TurboFan JavaScript matched hand-optimised AssemblyScript ([surma.dev](https://surma.dev/things/js-to-asc/)).
- **Zig freestanding.** 577 B of wasm and 1,900 B of glue (own measurement). Fits the root, the heaviest page and a dedicated page. Needs `'wasm-unsafe-eval'`. Every canvas call or pixel buffer is wired by hand.
- **AssemblyScript.** 890 B of wasm and 3,481 B of glue covering the whole app (own measurement). Fits everywhere. Needs `'wasm-unsafe-eval'`. Matching tuned JavaScript took hand-optimisation and `-O3` ([surma.dev](https://surma.dev/things/js-to-asc/)).
- **Raw Rust, no wasm-bindgen.** Size unverified, expected to be Zig-class if `no_std` with no allocator or panic formatting. Fits the heaviest page; the root only if kept to a few KB. Needs path remapping ([RWB code size](https://rustwasm.github.io/docs/book/reference/code-size.html)).
- **Rust with wasm-bindgen and web-sys.** About 17 KB raw and 9 KB gzipped for a small app ([RWB](https://rustwasm.github.io/book/game-of-life/code-size.html)), plus generated glue. Fits the heaviest page; does not fit the root's gzipped room. Pleasant typed DOM and canvas bindings, but every call is a JavaScript shim.
- **macroquad, miniquad.** 449 KB raw and 139 KB gzipped plus 35 KB of glue (own measurement). As base64 it is over the 550,000 B limit. Does not fit.
- **Bevy, egui, wgpu, nannou.** Many MB (own measurements); nannou has no confirmed web support. Do not fit.
- **Standard Go, Ebitengine.** At least about 2 MB raw ([Go wiki](https://go.dev/wiki/WebAssembly)); Ebitengine's flappy is 23 MB raw and 5.5 MB gzipped (own measurement). Do not fit.
- **TinyGo.** 575 B for a hello world, about 19 kB compressed for a canvas drawing ([Go wiki](https://go.dev/wiki/WebAssembly)), plus 18 KB of glue. Fits a dedicated page; the heaviest page only with trimmed glue; the root no. Ebitengine does not run on it ([ebiten #1433](https://github.com/hajimehoshi/ebiten/discussions/1433)).
- **Emscripten MINIMAL_RUNTIME (C/C++).** About 15 KB raw and 9 KB gzipped as a single file for WebGL ([codesize records](https://github.com/emscripten-core/emscripten/tree/main/test/codesize)). Fits the heaviest page and a dedicated page, but not the root (9,080 > 7,900).
- **Rive (canvas-lite) and dotLottie.** WebAssembly side 906 KB and 1.23 MB raw (own measurement), over the limit as base64, with third-party glue. Do not fit.

### Inferences
- **On the owner's question.** Rust or Go would not make the site's animation perform better, because its animation is not limited by arithmetic. At that scale per-frame cost is the browser's drawing, which every language calls the same way.
  - Of the Go routes, only TinyGo is small enough.
  - Of the Rust routes, raw or size-tuned wasm-bindgen builds fit a page. The engines (Bevy, macroquad, egui) are 10 to 1,000 times over the budgets.
- **Where WebAssembly would make sense here.** A dedicated page with a real simulation, such as tens of thousands of particles or a physics or flow field over the board's data.
  - Costs: `'wasm-unsafe-eval'`, a second pinned toolchain, and a committed or CI-built binary.
  - The canvas stays decorative over the HTML the build already writes.
  - Even then, the 2026 study suggests the frame-rate win comes from a worker, which the single-file CSP does not allow, more than from WebAssembly.
- **The candid answer.** For the root and board pages, WebAssembly does not make sense. The rules cost it a CSP relaxation, and it buys no measurable speed. Its byte cost ranges from trivial (Zig, AssemblyScript) to impossible (every engine and runtime). The routes that fit are the ones where JavaScript would be just as small and just as fast.

### Gaps
- Not measured: the Lighthouse phone score of a page carrying an inlined module of a few KB, or of a few hundred KB. The effect on the 90 threshold is unverified.
- Not measured: the toolchain size, clean-build time and reproducibility of a pinned build for each route (no toolchain was installed, as instructed).
