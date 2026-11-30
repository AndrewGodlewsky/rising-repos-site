# Canvas 2D, OffscreenCanvas, WebGL, WebGPU and the small GPU libraries, for a page that carries its own one script

These notes were researched on 29 November 2026. Where a figure says **measured**, it was
measured for these notes, by the method given in that section, and has no other source. Sizes
were read from the published files named, and were never run. Gzipped sizes use Python's
`zlib` at level 6 with `wbits` 31, which is how the site measures its budget. The in-browser
measurements ran on one desktop, which is far faster than a phone. Read them as an upper bound
on what a phone can do, and as a guide to where each method's cost lies.

## Which surface suits each idea, judged against the site's rules

### Takeaway
For the ideas in play (a star field of about 700 points, a city of about 700 bars, an ambient
hero), hand-written WebGL 2 fits every rule: about 0.75 to 0.8 KB gzipped for the drawing, and
about 1.4 KB with what a well-behaved page needs around it. Canvas 2D is smaller still (about
0.3 KB) and fast enough for 700 moving objects. No library fits the root page's gzipped
budget. regl cannot run under the site's CSP at all. WebGPU and OffscreenCanvas in a worker
bring nothing at this size, and a worker cannot be created under the CSP.

### Cited Findings
- **How the in-browser figures were measured.** A test page was served from 127.0.0.1 with the
  site's policy sent as a real response header:
  `default-src 'none'; script-src 'sha256-…'; style-src 'unsafe-inline'; font-src data:; img-src data:; base-uri 'none'; form-action 'none'`.
  Its one inline script held the hand-written programs and a driver. The browser was Chrome
  158 on Windows 11, with an NVIDIA RTX 5080 through ANGLE/Direct3D 11, 24 threads, a device
  pixel ratio of 1, and a 144 Hz display (a median frame interval of 6.9 ms). The canvas was
  800 × 500 device pixels. The run was repeated with Chrome DevTools' 4× CPU throttling, the
  slowdown Lighthouse uses to stand for a mid-tier phone. The GPU was not throttled. —
  measured; Lighthouse's 4× CPU multiplier is "calibrated to represent a mid-tier mobile
  device (example: Moto G4)" — [Lighthouse throttling docs](https://github.com/GoogleChrome/lighthouse/blob/main/docs/throttling.md)
- WebGL 1, WebGL 2, WebGPU, `new OffscreenCanvas(…).getContext('webgl2')`, and
  `canvas.transferControlToOffscreen()` on the main thread all worked under the site's CSP,
  with no `securitypolicyviolation` event. — measured
- `new Worker()` from a `blob:` URL, a `data:` URL, and a same-origin file each failed under
  the site's CSP, each with a `worker-src` violation. — measured (detail in the CSP section)
- regl 2.1.1 builds each command as JavaScript source and compiles it with the Function
  constructor: `var proc = Function.apply(null, linkedNames.concat(src))`, at line 6015 of
  `dist/regl.js`. One such call is in `regl.min.js` too. — [regl 2.1.1 dist/regl.js](https://cdn.jsdelivr.net/npm/regl@2.1.1/dist/regl.js) (read for these notes)
- Library sizes, measured from the published files (raw / gzipped bytes):

  | Library | Version, published | File measured | Raw | Gzipped |
  | --- | --- | --- | ---: | ---: |
  | three.js | 0.187.0, 2026-10-30 | three.core + three.module (the brief's figure) | 814,239 | 197,624 |
  | three.js | 0.187.0 | `build/three.webgpu.min.js` alone. It imports `three.core.js` and `three.tsl.js`, so the whole is larger | 491,842 | 124,851 |
  | OGL | 1.0.11, 2025-01-27 | whole bundle, jsDelivr `+esm` | 133,629 | 39,873 |
  | OGL | 1.0.11 | tree-shaken by esm.sh to `Renderer, Program, Mesh, Triangle` | 49,546 | 14,636 |
  | OGL | 1.0.11 | tree-shaken to `Renderer, Camera, Program, Geometry, Mesh, Transform` | 52,144 | 15,301 |
  | regl | 2.1.1, 2024-11-12 | `dist/regl.min.js` | 86,652 | 28,898 |
  | twgl.js | 7.0.3, 2026-11-29 | `dist/7.x/twgl.min.js` (minified by jsDelivr; the package ships no minified 7.x file) | 80,423 | 21,795 |
  | twgl.js | 7.0.3 | `twgl-full.min.js` (minified by jsDelivr) | 105,909 | 29,831 |
  | twgl.js | 7.0.3 | tree-shaken by esm.sh to six functions | 76,837 | 23,826 |
  | PicoGL.js | 0.17.9, 2022-01-11 | `build/picogl.min.js` | 67,825 | 16,386 |
  | Phenomenon | 1.6.0, 2019-09-19 | `dist/phenomenon.mjs` | 5,414 | 1,944 |
  | glslCanvas | 0.2.6, 2022-11-23 | `dist/GlslCanvas.min.js` | 28,168 | 9,060 |
  | webgpu-utils | 2.1.1, 2026-06-04 | `dist/2.x/webgpu-utils.module.min.js` | 235,186 | 48,028 |
  | TypeGPU | 0.12.12, 2026-11-26 | jsDelivr `+esm` | 318,528 | 91,138 |

  — measured from the [npm registry](https://registry.npmjs.org/) tarballs (for example
  [ogl-1.0.11.tgz](https://registry.npmjs.org/ogl/-/ogl-1.0.11.tgz)), from
  [jsDelivr](https://cdn.jsdelivr.net/npm/ogl@1.0.11/+esm), and from esm.sh's `?exports=`
  builds (for example
  [OGL, four exports](https://esm.sh/ogl@1.0.11/es2022/ogl.mjs?exports=Mesh,Program,Renderer,Triangle)).
  Dates come from the registry's `time` field. The OGL whole-bundle and regl figures match
  the brief's earlier measurement to the byte.
- nanogl 2.3.2 (2022-09-20) is licensed GPL-2.0, according to its npm metadata. Its size was
  not measured. — [npm registry: nanogl](https://registry.npmjs.org/nanogl)
- Hand-written programs, measured with comments and indentation stripped. Nothing was renamed,
  so a real minifier would make them smaller:

  | Program | Stripped raw | Gzipped |
  | --- | ---: | ---: |
  | Canvas 2D, n discs in three hues | 440 | 312 |
  | WebGL 2, n points in one `gl.POINTS` call | 1,317 | 747 |
  | WebGL 2, n instanced quads (discs) | 1,473 | 803 |
  | WebGL 2, full-screen fragment shader (no buffer) | 1,069 | 616 |
  | WebGPU, n instanced quads | 2,222 | 1,205 |
  | The wrapper every option needs: resize, draw on demand, pause, reduced motion, forced colours, context loss | 1,597 | 720 |
  | WebGL 2 points + wrapper | 2,915 | 1,363 |
  | WebGL 2 instanced + wrapper | 3,071 | 1,424 |
  | Full-screen shader + wrapper | 2,667 | 1,246 |
  | WebGPU + wrapper | 3,820 | 1,818 |
  | Canvas 2D + wrapper | 2,038 | 949 |

  — measured

### Inferences
Each option, judged against the site's rules:

- **Canvas 2D.**
  - *For:* the smallest code (about 0.3 KB gzipped). Its context was ready in 0.4 ms
    (1.0 ms throttled). It held the full frame rate with 5,000 moving discs on a 4×-throttled
    CPU, which is seven times the board's 700 rows. It needs no shaders, no context loss
    handling beyond a redraw, and nothing from the CSP.
  - *Against:* its cost grows with the object count on the CPU: 4.6 ms of script for 5,000
    discs, throttled. It has no 3D, so a city or a perspective star field would need its own
    projection maths. Like any canvas, it is blank with scripts off, opaque to screen readers,
    and untouched by forced colours.
  - *Verdict:* the first choice for a 2D star field or a scatter chart that reacts to the
    pointer.
- **OffscreenCanvas.**
  - *For:* on the main thread it works under the CSP, and caniuse puts its support at 96.48%.
  - *Against:* in a worker, which is its point, it is blocked (see the CSP section). The drawing
    here costs 0.2 ms of script a frame, so there is nothing worth moving off the main thread.
  - *Verdict:* not needed.
- **Raw WebGL 2.**
  - *For:* about 0.75 to 0.8 KB gzipped for the drawing. The CPU cost per frame is flat (0.2 ms
    throttled at any count up to 100,000), because one uniform moves every point. It gives 3D
    for free in the vertex shader, and per-pixel effects. caniuse puts it at 97.29%.
  - *Against:* about 9 to 13 ms of setup (a context, a shader compile, and a link). It needs
    context loss handling. It is still opaque and blank with scripts off. The page's three
    hues have to reach the shader as numbers.
  - *Verdict:* the choice for a 3D star field, a city of bars, or a shader hero, and it fits
    even the root page's 7,900-byte gzipped room.
- **Raw WebGL 1.** It reaches 97.57% against WebGL 2's 97.29%, almost the same. It lacks
  `gl_VertexID`, core instancing, and `flat` varyings, so the same drawing takes more code.
  Choose WebGL 2.
- **WebGPU.** About 1.2 KB gzipped. The setup is asynchronous and took 165 to 310 ms here.
  Coverage still has gaps (see its section), so a page needs a WebGL fallback, which means
  writing the drawing twice. It brings no gain at 700 objects. Not now.
- **Fragment-shader-only (full-screen quad).** About 0.6 KB gzipped, the smallest GPU option.
  It costs the GPU for every pixel, every frame, which on a phone at a pixel ratio of 3 is
  millions of pixels: see the battery section. An ambient loop also breaks the style guide's
  rule that movement answers the reader. It fits only as a still image drawn once, or redrawn
  under the pointer.
- **Instanced drawing of about 700 points.** `gl.POINTS` is the smallest. Instanced quads cost
  about 56 more gzipped bytes. They are not capped by the device's point size limit, and a
  disc whose centre leaves the canvas is not dropped (see the minimal program section).
  Choose quads for discs larger than a few pixels.
- **OGL** (about 14.6 to 15.3 KB gzipped once tree-shaken). It is third-party code, which the
  rules forbid. It is about 19 times the hand-written program's gzipped size, and needs nearly
  twice the root page's 7,900-byte gzipped room. Its loaders (`DracoManager`, `BasisManager`, `GLTFLoader`,
  `TextureLoader`) use `new Worker` or `fetch`, which the CSP blocks. The tree-shaken builds
  contain neither. It is worth it only on a dedicated page, and only if the owner reopens the
  third-party rule.
- **twgl.js** (about 21.8 KB gzipped). Tree-shaking six functions saved only about 5% (76,837
  against 80,656 raw from esm.sh), so for this use it does not shrink. It does not fit the root.
- **regl.** It cannot run under `script-src 'sha256-…'` without adding `'unsafe-eval'`, a
  security cost that no feature here justifies. Ruled out.
- **PicoGL.js** (16.4 KB gzipped). WebGL 2 only. Its last release was January 2022. It does not
  fit the root.
- **Phenomenon** (about 1.9 KB gzipped). Instanced particles, tiny. Its last release was 2019.
  Its size is close to the hand-written program's, so it offers little over writing your own,
  and it is third-party.
- **glslCanvas** (9 KB gzipped). It carries an XMLHttpRequest loader for shader files.
  Hand-written code does the same job in about 0.6 KB.
- **TypeGPU and webgpu-utils** (48 to 91 KB gzipped). Far too large for this use. TypeGPU tests
  whether `new Function` works and falls back when it does not. Under this CSP the test would
  be refused, and Chrome would report the refusal as a violation. That is unverified for this
  site.
- **three.js.** Too large for any page here (197 KB gzipped).

A canvas is blank with scripts off, so on every page the existing SVG chart, or the board's
own table, stays in the HTML as the whole page. The canvas is an enhancement drawn into a box
of fixed size, reserved in the CSS before the script runs, so that adding it moves nothing
(CLS at most 0.01).

### Gaps
- No measurement was made on a real phone. The GPU figures come from a desktop RTX 5080, and
  only the CPU was throttled. A mid- or low-end phone's GPU, and its fill rate at a pixel
  ratio of 3, are not represented.
- The hand-written code was not run through a real minifier, since no downloaded tool was
  run. Its minified size is smaller than the stripped figure by an unmeasured amount.
- The tree-shaken library sizes come from esm.sh's esbuild builds. A Rollup or Terser build
  might differ slightly. This was not measured.

## At what number of animated objects does SVG, then Canvas 2D, then WebGL become the better choice?

### Takeaway
It depends on what moves. When every object moves on every frame, SVG on a mid-tier phone CPU
(4× throttle) already misses 60 Hz at 700 circles. Canvas 2D keeps 60 Hz to about 10,000 discs.
WebGL's CPU cost stays flat past 100,000, and a GPU limit takes over instead. A static SVG of 700
circles, with one element changing under the pointer, is a different and much cheaper case.

### Cited Findings
- **Measured, unthrottled** (Chrome 158, RTX 5080, 144 Hz). Each test moved every object on
  every frame. Figures are the median frame interval, then the median script time per frame,
  in ms:

  | Objects | SVG `<circle>` (set `cx`) | Canvas 2D (arcs, 3 fills) | WebGL 2 points | WebGL 2 instanced | WebGPU instanced |
  | ---: | --- | --- | --- | --- | --- |
  | 700 | 6.9 / 0.9 | 6.9 / 0.2 | 7.0 / 0.0 | 7.0 / 0.1 | 6.9 / 0.1 |
  | 2,000 | 7.0 / 2.2 | 6.9 / 0.4 | 7.0 / 0.0 | 7.0 / 0.0 | 6.9 / 0.2 |
  | 5,000 | 13.9 / 6.5 | 7.0 / 1.0 | 6.9 / 0.0 | 6.9 / 0.0 | 6.9 / 0.1 |
  | 10,000 | 62.5 / 16.9 | 7.0 / 2.0 | 6.9 / 0.0 | 6.9 / 0.0 | 6.9 / 0.1 |
  | 20,000 | 132 / 33.1 | 6.9 / 4.0 | 6.9 / 0.0 | 6.9 / 0.0 | 7.0 / 0.1 |
  | 50,000 | not run | 13.9 / 11.9 | 7.0 / 0.0 | 6.9 / 0.0 | 6.9 / 0.2 |
  | 100,000 | not run | 27.8 / 22.8 | 6.9 / 0.0 | 6.9 / 0.1 | 6.9 / 0.1 |

  — measured
- **Measured, with 4× CPU throttling** (same machine, GPU not throttled):

  | Objects | SVG | Canvas 2D | WebGL 2 points | WebGL 2 instanced | WebGPU instanced |
  | ---: | --- | --- | --- | --- | --- |
  | 700 | **20.8** / 6.6 | 6.9 / 0.9 | 6.9 / 0.2 | 6.9 / 0.2 | 7.0 / 0.9 |
  | 2,000 | 48.6 / 19.6 | 7.0 / 1.9 | 7.0 / 0.2 | 6.9 / 0.2 | 6.9 / 0.8 |
  | 5,000 | 111 / 46.5 | 7.0 / 4.6 | 6.9 / 0.1 | 6.9 / 0.2 | 6.9 / 0.9 |
  | 10,000 | 236 / 99.3 | 12.5 / 8.5 | 12.4 / 0.2 | 12.6 / 0.2 | 7.0 / 0.8 |
  | 20,000 | 812 / 225 | **27.8** / 19.0 | 6.9 / 0.2 | 6.9 / 0.2 | 6.9 / 0.8 |
  | 50,000 | not run | 62.5 / 52.5 | 7.0 / 0.2 | 6.9 / 0.2 | 7.0 / 0.8 |
  | 100,000 | not run | 111 / 101 | 6.9 / 0.2 | 6.9 / 0.2 | 6.9 / 0.8 |

  The WebGL readings at 10,000 (12.4 and 12.6 ms) did not recur at higher counts, so they are
  read here as noise. A 60 Hz frame is 16.7 ms. — measured
- yWorks, writing on 28 March 2018, benchmarked graphs of nodes and edges on a 2016 desktop
  (Core i7-6700) and a 2013 iPad Air. On the desktop, simple SVG fell from 60 fps at 1k to
  50 fps at 2k, 23 fps at 5k, and 10 fps at 10k. Simple Canvas held 53 fps at 2k, then fell to
  23 fps at 5k and 11 fps at 10k. Simple WebGL held 60 fps through 2k, then fell to 46 fps at
  5k and 20 fps at 10k. Optimised static WebGL held 60 fps at 10k on both devices. On the iPad
  Air, simple SVG gave 17 fps at 1k, simple Canvas 24 fps at 1k, and simple WebGL 10 fps at
  5k. yWorks advised filtering a graph down to a low three-digit number of elements, where SVG
  stays the best choice. — [yWorks, "SVG, Canvas, WebGL? Visualization options for the web" (2018)](https://www.yworks.com/blog/svg-canvas-webgl)
- Boris Smus (19 January 2009, Firefox and Safari) found that SVG's render time "degrades
  quickly" as the object count rises, while Canvas stays "at a near-constant low". Canvas time
  instead grows roughly linearly with the drawing area in pixels, which leaves SVG
  "completely unaffected". — [Smus, Canvas vs SVG performance (2009)](https://smus.com/canvas-vs-svg-performance/)
- Highcharts documents `boostThreshold` as "the point threshold for when a series should enter
  boost mode". Its example sets 5000. The page states no default and does not name WebGL. —
  [Highcharts API](https://api.highcharts.com/highcharts/plotOptions.series.boostThreshold)

### Inferences
- For the site's 700 rows: if every object moves on every frame, as in a pan, a zoom, or a
  transition, Canvas 2D is enough. On a 4×-throttled CPU it spends 0.9 ms a frame, against
  SVG's 6.6 ms of script and 20.8 ms per frame. WebGL becomes the better choice at about 10,000
  to 20,000 objects moving together, or as soon as the drawing needs 3D projection or
  per-pixel shading, whatever the count.
- SVG's cost here came from changing 700 elements a frame: style, layout, and paint for each.
  A hover that changes one circle does not pay that. So the existing static SVG chart is not
  outgrown by 700 points, and it is the right fallback with scripts off.
- The 2018 desktop figures are lower than this machine's because the hardware is eight years
  older and the scenes were more complex (graphs with edges). The order of SVG, then Canvas,
  then WebGL agrees.

### Gaps
- A 2018 TU Dresden poster (Horak et al.) and a 2025 MDPI *Journal of Imaging* study of
  animated circles (vol. 12, no. 1, article 45) turned up in search. The poster's PDF could not
  be read, and MDPI refused the fetch (HTTP 403). Their figures, including a reported
  slowdown at "about 400 nodes, about 8,000 elements" for the poster, are therefore
  **unverified**: [poster](https://mt.inf.tu-dresden.de/cnt/uploads/Horak-2018-Graph-Performance-Poster.pdf),
  [MDPI](https://www.mdpi.com/2313-433X/12/1/45).
- No 2025–2026 benchmark measured on an Android phone was found.

## What does a minimal hand-written WebGL program weigh, and how far do OGL or twgl tree-shake?

### Takeaway
Measured: a WebGL 2 program that draws 700 points in three hues in one draw call is 1,317 bytes
(747 gzipped) before minification. A full-screen shader is 1,069 (616). With the wrapper that
pauses, resizes, honours reduced motion and forced colours, and survives context loss, they
come to about 2.7 to 3.1 KB raw and 1.25 to 1.42 KB gzipped. OGL tree-shakes to about 50 KB raw
and 14.6 KB gzipped, which is 19 times as much. twgl barely tree-shakes (about 5%).

### Cited Findings
- The measured WebGL 2 points program, given in full because its size is the finding (1,586
  bytes as written, 1,317 stripped, 747 gzipped): — measured

  ```js
  function webgl2Points(c, pts, n, rgb) {
    const gl = c.getContext('webgl2');
    if (!gl) return null;
    const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; };
    const p = gl.createProgram();
    gl.attachShader(p, sh(gl.VERTEX_SHADER, `#version 300 es
  in vec3 a;uniform float d,s;flat out int h;
  void main(){gl_Position=vec4(fract(a.x+d)*2.-1.,1.-a.y*2.,0,1);gl_PointSize=s;h=int(a.z);}`));
    gl.attachShader(p, sh(gl.FRAGMENT_SHADER, `#version 300 es
  precision mediump float;flat in int h;uniform vec3 k[3];out vec4 o;
  void main(){vec2 q=gl_PointCoord-.5;if(dot(q,q)>.25)discard;o=vec4(k[h],1);}`));
    gl.bindAttribLocation(p, 0, 'a');
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
    gl.useProgram(p);
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, pts, gl.STATIC_DRAW);   // x, y in [0, 1] and a hue index, per point
    gl.enableVertexAttribArray(0);
    gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
    const u = (name) => gl.getUniformLocation(p, name), D = u('d'), S = u('s');
    gl.uniform3fv(u('k'), rgb);                            // the three hues, as nine floats
    return function draw(dx) {
      gl.viewport(0, 0, c.width, c.height);
      gl.clear(gl.COLOR_BUFFER_BIT);
      gl.uniform1f(D, dx);
      gl.uniform1f(S, 6 * devicePixelRatio);
      gl.drawArrays(gl.POINTS, 0, n);
    };
  }
  ```

- The instanced-quad version replaces `gl.POINTS` with a four-vertex triangle strip built
  from `gl_VertexID`, and adds `vertexAttribDivisor(0, 1)` and `drawArraysInstanced`: 1,473
  bytes stripped, 803 gzipped. The full-screen shader builds one triangle from `gl_VertexID`
  with no buffer at all: 1,069 bytes stripped, 616 gzipped. — measured
- The size of a WebGL point is implementation-dependent: "The maximum (and minimum) size that
  square can be is implementation dependent", and is read from `ALIASED_POINT_SIZE_RANGE`. —
  [WebGL2Fundamentals, points, lines and triangles](https://webgl2fundamentals.org/webgl/lessons/webgl-points-lines-triangles.html).
  On the test machine the range was [1, 1024]. — measured
- With points, "If the center of the point is off the canvas nothing is drawn" on some drivers,
  and the advice is to "draw your own quads with `gl.TRIANGLES` instead of using `gl.POINTS`"
  when that matters. — [WebGL2Fundamentals, drawing without data](https://webgl2fundamentals.org/webgl/lessons/webgl-drawing-without-data.html)
- OGL's minimal uses import 17 source files. `Mesh` imports `Transform`, which pulls in `Mat3`,
  `Mat4`, `Quat`, `Euler`, `Vec3` and their function modules. So the full-screen set
  (`Renderer, Program, Mesh, Triangle`) and the points set (`Renderer, Camera, Program,
  Geometry, Mesh, Transform`) reach the same maths:
  - The 17 files, each minified by jsDelivr and joined: 55,899 raw / 15,763 gzipped for the
    full-screen set, and 58,661 / 16,398 for the points set.
  - esm.sh's export-level tree-shaking: 49,546 / 14,636 and 52,144 / 15,301.
  - The whole bundle: 133,629 / 39,873.

  — measured from [OGL 1.0.11 src](https://cdn.jsdelivr.net/npm/ogl@1.0.11/src/core/Mesh.js) and
  [esm.sh](https://esm.sh/ogl@1.0.11/es2022/ogl.mjs?exports=Mesh,Program,Renderer,Triangle)
- twgl.js 7.0.3, tree-shaken by esm.sh to `createProgramInfo, createBufferInfoFromArrays,
  setBuffersAndAttributes, setUniforms, drawBufferInfo, resizeCanvasToDisplaySize`, is 76,837
  raw / 23,826 gzipped, against 80,656 / 25,002 for esm.sh's build of the package's entry. —
  measured from [esm.sh](https://esm.sh/twgl.js@7.0.3/es2022/twgl.mjs?exports=createBufferInfoFromArrays,createProgramInfo,drawBufferInfo,resizeCanvasToDisplaySize,setBuffersAndAttributes,setUniforms)

### Inferences
- The hand-written WebGL 2 program plus its wrapper (about 1.4 KB gzipped) fits inside the root
  page's 7,900-byte gzipped room, and the heaviest page's 39,000 raw bytes, with room to spare.
  A gzipped figure measured alone overstates the cost slightly: inside a page, gzip shares its
  dictionary with the rest of the script.
- Most of OGL's tree-shaken weight is its general maths (matrices, quaternions, Euler angles).
  A 2D star field needs none of it, and a 3D one needs a single perspective matrix, about ten
  lines.
- twgl's helpers depend on one another (programs, attributes, typed arrays), so asking for six
  functions still brings nearly the whole library.

### Gaps
- The figures above are stripped, not minified. A minifier that renames would make the raw
  size smaller, but the amount was not measured.

## What is WebGPU's real availability in November 2026, and is there any reason to choose it over WebGL 2 for this kind of small drawing?

### Takeaway
WebGPU is on by default in Chrome and Edge on desktop, in Chrome for Android 12+ on ARM,
Qualcomm, and Intel GPUs, in Safari 26 on macOS, iOS, iPadOS and visionOS, and in Firefox on
Windows and on Apple-silicon Macs. It is still missing in Firefox for Android, Firefox on Linux
and Intel Macs, on iOS before 26, and on some Android GPUs. caniuse puts it at 86.83% of users,
against 97.29% for WebGL 2. For 700 points it has no advantage, and it costs more code, a slow
asynchronous start, and a WebGL fallback.

### Cited Findings
- The gpuweb implementation status page (last edited 2 October 2026) says:
  - **Chromium:** shipped in 113 on Windows, macOS and ChromeOS. On Android it shipped in 121
    for ARM, Qualcomm and Intel GPUs on Android 12+, and in 139 for Imagination GPUs on Android
    16+. Samsung Xclipse and other Android GPUs are "TBD". On Linux it shipped in 144 for Intel
    Gen12+, and in 147 for NVIDIA on Wayland. Windows ARM64 is behind a flag.
  - **Firefox:** shipped in 141 on Windows (July 2025). On Apple-silicon macOS it shipped in 145
    for macOS 26+, and in 147 for all macOS versions. Intel Macs and Linux are Nightly only. On
    Android it is behind a flag, and Mozilla expects Linux and Android work in 2026.
  - **Safari:** "Supported and enabled by default in macOS, iOS, iPadOS, and visionOS 26."

  — [gpuweb wiki, Implementation Status](https://github.com/gpuweb/gpuweb/wiki/Implementation-Status)
- caniuse's data (its `webgpu.json` last updated 28 November 2026) gives:
  - **Global:** 86.83% full support plus 3.32% partial.
  - **iOS Safari:** supported from 26.0.
  - **Safari on macOS:** partial, "only enabled by default on macOS 26 Tahoe or later".
  - **Firefox (to 164):** partial, "Only enabled by default on Windows as well as macOS 26
    Tahoe or later on Apple Silicon".
  - **Firefox for Android 161:** not supported (a flag).
  - **Chrome for Android 158:** supported.
  - **Samsung Internet:** supported from 24.
  - **Linux:** "Support on Linux depends on hardware and drivers".

  — [caniuse features-json/webgpu.json](https://github.com/Fyrd/caniuse/blob/main/features-json/webgpu.json), [caniuse.com/webgpu](https://caniuse.com/webgpu)
- **Conflicts:** caniuse marks Chrome for Android simply "supported", but the gpuweb wiki limits
  it to Android 12+ with particular GPUs. caniuse's Firefox note omits the wiki's "147 on all
  macOS versions".
- For comparison, caniuse puts WebGL at 97.57%, WebGL 2 at 97.29%, and OffscreenCanvas at
  96.48% (plus 0.47% partial). WebGL 2 has been in iOS Safari since 15. —
  [caniuse data, webgl2.json](https://github.com/Fyrd/caniuse/blob/main/features-json/webgl2.json), read 29 November 2026
- Chrome 146 (post of 25 February 2026) shipped an opt-in compatibility mode, `requestAdapter({
  featureLevel: "compatibility" })`, which "lets you run WebGPU on older graphics APIs like
  OpenGL ES 3.1", "starting with Android". ChromeOS (OpenGL ES 3.1) and Windows (Direct3D 11)
  are only being explored. — [Chrome, What's New in WebGPU 146](https://developer.chrome.com/blog/new-in-webgpu-146)
- **Measured startup:** WebGPU adapter, device, pipeline and buffer upload took 310 ms on the
  first run in the browser session, and 165 ms on a reload under 4× throttling. The WebGL 2
  equivalents took 6 to 13 ms. WebGPU spent 0.8 to 0.9 ms of script a frame (throttled), against
  WebGL's 0.2 ms, because it builds a command encoder and a render pass every frame. — measured

### Inferences
- WebGPU's strengths, compute shaders and lower driver overhead across many draw calls, do not
  apply to one draw call of 700 instances. That draw is GPU- and fill-bound, not bound by the
  API's overhead.
- Since about one user in eight still lacks WebGPU, a page that uses it must also ship WebGL:
  two versions of the drawing to write and test.
- WebGPU's slower, asynchronous start does not block the main thread (it waits on promises),
  so it would not raise TBT much. It would make the drawing appear later.
- WebGPU becomes worth a look only if a page needs compute (for example, a physics layout of
  thousands of nodes), and only once Firefox for Android ships it.

### Gaps
- The share of iOS devices still on iOS 25 or earlier in November 2026, which lack WebGPU, was
  not found.
- Whether compatibility mode reaches Android devices that have no Vulkan driver was not
  confirmed: the Chrome post does not say so outright.

## Do WebGL or WebGPU need anything from the Content-Security-Policy, and can a worker (for OffscreenCanvas) be created under default-src 'none' with a hash-only script-src?

### Takeaway
WebGL and WebGPU need nothing from the CSP: no `blob:`, no `'wasm-unsafe-eval'`, no
`worker-src` (measured). A worker cannot run under the site's policy. `blob:`, `data:` and
same-origin worker scripts were all refused under `worker-src`, which falls back to `script-src`
and so to the hash. OffscreenCanvas in a worker would need the policy changed, at least to
`worker-src blob:`, which is the owner's decision.

### Cited Findings
- **Measured** in Chrome 158, under the site's policy sent as a response header:
  - `new Worker(URL.createObjectURL(new Blob([...])))`, `new Worker('data:text/javascript,…')`
    and `new Worker('w.js')` (same origin) each returned a Worker object without throwing.
  - Each then fired an `error` event, and the worker never ran.
  - Each raised a `securitypolicyviolation` event with `effectiveDirective` `worker-src`. The
    blocked URIs were `blob`, `data`, and `http://127.0.0.1:8765/w.js`.
  - In the same page, WebGL 1, WebGL 2, WebGPU (adapter, device, `createShaderModule`,
    `createRenderPipelineAsync`) and OffscreenCanvas on the main thread raised no violation.
  - The same page also found `KHR_parallel_shader_compile` available.

  — measured
- `worker-src` governs `Worker`, `SharedWorker` and `ServiceWorker` scripts. "If this directive
  is absent, the user agent will first look for the `child-src` directive, then the
  `script-src` directive, then finally for the `default-src` directive." Its allowed source
  values are `<host-source>`, `<scheme-source>` and `'self'`. The page names no hash or nonce
  source for workers. — [MDN, CSP worker-src](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/worker-src)
- A worker generally does not inherit its creator's CSP, but "if the worker script's origin is a
  globally unique identifier (for example, if its URL has a scheme of data or blob). In this
  case, the worker does inherit the CSP of the document or worker that created it." —
  [MDN, Using Web Workers: CSP](https://developer.mozilla.org/en-US/docs/Web/API/Web_Workers_API/Using_web_workers#content_security_policy)
- regl calls the Function constructor at run time (`regl.js` 2.1.1, line 6015), which a policy
  without `'unsafe-eval'` refuses. TypeGPU 0.12.12 probes `new Function("return true")` inside a
  `try` and records whether it worked. OGL 1.0.11's `DracoManager`, `BasisManager`, `GLTFLoader`
  and `TextureLoader` use `new Worker` or `fetch`. Its tree-shaken core builds contain neither. —
  read in [regl.js](https://cdn.jsdelivr.net/npm/regl@2.1.1/dist/regl.js),
  [TypeGPU +esm](https://cdn.jsdelivr.net/npm/typegpu@0.12.12/+esm), and
  [OGL src/extras](https://cdn.jsdelivr.net/npm/ogl@1.0.11/src/extras/DracoManager.js)

### Inferences
- The hand-written WebGL or WebGPU program needs no change to the policy. Its shader source is a
  string handed to the GPU driver, not script, so `script-src` does not govern it.
- OffscreenCanvas in a worker would need one of two changes:
  - `worker-src blob:`, with the worker's code held as a string in the one inline script. The
    blob worker inherits the page's policy, so it could load nothing else.
  - `worker-src 'self'` and a second file, which breaks the rule that a page requests nothing
    beyond itself.

  Neither is justified by drawings that cost 0.2 ms of script a frame.
- `connect-src` is not needed by any surface. A page that fetches `history.json` already has
  `connect-src 'self'` for that, and a drawing can reuse data the script already holds.

### Gaps
- Firefox and Safari were not tested. The worker fallback order is standard CSP (MDN), but
  their exact failure (a thrown exception or an `error` event) was not observed.
- MDN does not say outright whether a hash source in `script-src` can ever allow a worker. The
  Chrome test shows it does not for these three URL kinds.

## What does WebGL usage do to Lighthouse metrics (TBT, LCP) and to battery on mid- and low-end Android phones, and how should a canvas animation pause?

### Takeaway
A canvas is not an LCP candidate, so the page's text stays the LCP element. A WebGL 2 setup of
about 9 to 13 ms (desktop GPU, CPU throttled 4×) is well under the 50 ms long-task threshold if
it runs in a task of its own. Battery cost comes from drawing frames. A drawing that redraws only
in answer to the pointer, and stops when hidden, off screen, or asked for less motion, costs
nothing when idle. No published measurement of WebGL battery drain on mid- or low-end Android
phones was found.

### Cited Findings
- The elements LCP considers are `<img>`, `<image>` inside `<svg>`, `<video>`, an element with a
  `url()` background image, and "Block-level elements containing text nodes or other
  inline-level text element children". `<canvas>` is not among them, and "`<svg>` elements are
  not considered LCP candidates at this time". Chromium also excludes "Elements that cover the
  full viewport, that are likely considered as background". — [web.dev, LCP (updated 4 Sep 2025)](https://web.dev/articles/lcp)
- A long task is one that runs "on the main thread for more than 50 milliseconds". TBT sums each
  long task's "duration in excess of 50 milliseconds" after FCP. The target is "less than 200
  milliseconds when tested on average mobile hardware". — [web.dev, TBT](https://web.dev/articles/tbt)
- **Measured startup**, unthrottled and then 4× throttled:

  | Step | Unthrottled (ms) | 4× throttled (ms) |
  | --- | ---: | ---: |
  | WebGL 2 `getContext` | 2.7 | 8.2 |
  | WebGL 1 `getContext` | 3.2 | 8.1 |
  | Points program: context, compile, link, upload | 9.1 | 12.9 |
  | Points program: first draw to readable pixels | 7.9 | 3.9 |
  | Instanced program: context, compile, link, upload | 6.1 | 9.5 |
  | Full-screen shader: context, compile, link | 8.0 | 8.9 |
  | Canvas 2D context | 0.4 | 1.0 |
  | Canvas 2D first draw read back by `getImageData` | 34.8 | 11.4 |
  | WebGPU setup (asynchronous) | 310 | 165 |

  The Canvas 2D read-back figure is mostly the cost of reading pixels back from the GPU, which a
  real page never does. — measured
- `requestAnimationFrame()` "calls are paused in most browsers when running in background tabs
  or hidden `<iframe>`s, in order to improve performance and battery life". Its rate "will
  generally match the display refresh rate", whether 60, 75, 120 or 144 Hz, so an animation must
  advance by the time stamp it is given. — [MDN, requestAnimationFrame](https://developer.mozilla.org/en-US/docs/Web/API/Window/requestAnimationFrame)
- WebKit (Poulain and Fraser, 27 August 2019):
  - "Don't call into the `<canvas>` APIs if the canvas content isn't changing."
  - The GPU does "both 2D canvas and WebGL/WebGPU" rendering.
  - Ask for the discrete GPU with `powerPreference` only when "you can justify the power cost".
  - Use IntersectionObserver to run animations only while they are visible, and the Page
    Visibility API for the background.
  - "paints that are not visible in the viewport can still be doing work".

  — [WebKit, How Web Content Can Affect Power Usage](https://webkit.org/blog/8970/how-web-content-can-affect-power-usage/)
- Lighthouse's default mobile run simulates a 4× CPU slowdown and Slow 4G (150 ms RTT,
  1,638.4 kbps), calibrated to a mid-tier phone. — [Lighthouse throttling docs](https://github.com/GoogleChrome/lighthouse/blob/main/docs/throttling.md)

### Inferences
- **TBT.** Under Lighthouse's model, the measured 9 to 13 ms of WebGL setup grows to tens of
  milliseconds. It stays under 50 ms only if it is not added to the rest of the page's start-up
  script in one task. Run the setup in its own task (`setTimeout` or `requestIdleCallback`),
  or only once the canvas scrolls into view or the reader first points at it. The page's
  Lighthouse score would then not move. `KHR_parallel_shader_compile` (available in Chrome 158)
  lets a page avoid waiting on the link status at all.
- **LCP.** It is unchanged by a canvas. A canvas-only hero would not become the LCP element: the
  LCP would fall to the next text block, or be excluded if the canvas covered the viewport.
- **Battery and heat.** The cost is per frame, and for a full-screen shader per pixel. A phone at
  a pixel ratio of 3 has about 2.6 million pixels (1080 × 2400) for the GPU to shade each frame,
  at 60 to 120 Hz. The style guide's rule, movement only in answer to the reader, is also the
  battery rule.
- **How to pause** (the measured wrapper does all of this in 720 gzipped bytes):
  - Draw once, then draw again only in a `requestAnimationFrame` asked for by a pointer or key
    event.
  - Never run a loop while `document.hidden` is true, while IntersectionObserver reports the
    canvas off screen, or while `prefers-reduced-motion: reduce` matches. Listen for the
    `change` events of both media queries.
  - Leave `powerPreference` at its default.
- **Canvas size on iOS.** MDN says iOS caps a canvas at 4,096 × 4,096 pixels. A full-width canvas
  at a pixel ratio of 3 on a wide iPad could exceed this, so cap the backing store's size. —
  [MDN, canvas](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/canvas)

### Gaps
- No peer-reviewed or vendor measurement of WebGL's battery or heat cost on mid- or low-end
  Android phones was found. The closest was the general WebKit guidance above.
- The startup figures are from a desktop GPU driver. A phone driver's shader compile time, and
  context creation on a cold GPU process, were not measured and were not found in any source.
- Whether Chrome throttles `requestAnimationFrame` for a canvas scrolled off screen in the main
  frame (as opposed to a hidden tab or iframe) was not confirmed. **Unverified:** it does not, so
  the IntersectionObserver check is needed.

## How do accessible canvas charts work in practice, and how does a canvas honour forced colours, reduced motion, and context loss?

### Takeaway
A canvas exposes nothing to assistive technology. Its fallback content, the children of
`<canvas>`, is what non-visual media and a page with scripts off get, and it can hold focusable
elements mapped one to one to the drawing's interactive regions. Forced colours leave a canvas's
pixels untouched (measured), so the script must read the system colours from CSS and redraw.
Context loss needs `preventDefault()` on `webglcontextlost` and a rebuild on
`webglcontextrestored`. WebGPU reports loss through the `device.lost` promise.

### Cited Findings
- "Canvas content is not exposed to accessibility tools as semantic HTML is. In general, you
  should avoid using canvas in an accessible website or app." MDN says to put alternate content
  inside the `<canvas>`, which is shown "in browsers with JavaScript disabled". A canvas's
  content model allows interactive descendants only among `<a>`, `<button>`, and checkbox, radio
  and button inputs. Any ARIA role is permitted. iOS caps a canvas at 4,096 × 4,096 pixels. —
  [MDN, canvas](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/canvas)
- From the HTML Standard:
  - "When authors use the `canvas` element, they must also provide content that, when presented
    to the user, conveys essentially the same function or purpose."
  - "the user can still focus descendants of the `canvas` element (in the fallback content)".
  - "authors should have a one-to-one mapping of interactive regions to focusable areas in the
    fallback content".
  - "Authors should not use the `canvas` element in a document when a more suitable element is
    available."
  - The standard also defines `drawFocusIfNeeded(element)` for drawing a focus ring tied to a
    fallback element.

  — [HTML Standard, canvas](https://html.spec.whatwg.org/multipage/canvas.html)
- MDN lists the properties forced colours override: `color`, `background-color`,
  `text-decoration-color`, `text-emphasis-color`, `border-color`, `outline-color`,
  `column-rule-color`, `-webkit-tap-highlight-color`, the SVG `fill` attribute, and the SVG
  `stroke` attribute. It also lists `box-shadow` and `text-shadow` forced to `none`. It says
  nothing about canvas. — [MDN, forced-colors](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/forced-colors)
- **Measured** in Chrome 158 with DevTools' forced-colours emulation (`active`, dark):
  - `matchMedia('(forced-colors: active)')` matched.
  - A Canvas 2D fill of `#b5179e` read back as exactly [181, 23, 158, 255], unchanged.
  - An author colour of `#b5179e` on an HTML element was computed as `rgb(255, 255, 255)`,
    that is, forced.
  - The system colours could be read through `getComputedStyle`: `CanvasText` gave white,
    `Canvas` black, `Highlight` rgb(26, 235, 255), `LinkText` rgb(255, 255, 0), and `GrayText`
    rgb(63, 242, 63).
  - An SVG `<circle fill="#b5179e">` kept a computed `fill` of rgb(181, 23, 158), that is, not
    forced.

  — measured
- **Conflict:** MDN says the SVG `fill` attribute is forced, but Chrome 158's emulation left it
  alone. Either the emulation differs from a real Windows contrast theme, or Chromium does not
  force `fill`. This was not resolved. — [MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/At-rules/@media/forced-colors); measured
- `webglcontextlost` "is fired if the user agent detects that the drawing buffer associated with
  a `WebGLRenderingContext` object has been lost". The `WEBGL_lose_context` extension simulates
  it, and was present in Chrome 158. — [MDN, webglcontextlost](https://developer.mozilla.org/en-US/docs/Web/API/HTMLCanvasElement/webglcontextlost_event); measured
- `GPUDevice.lost` is "a `Promise` that remains pending throughout the device's lifetime and
  resolves with a `GPUDeviceLostInfo` object when the device is lost". Devices "can be lost at
  any time after creation for a variety of reasons (such as browser resource management or
  driver updates)". The advice is to request a new device unless the reason is `"destroyed"`,
  and to re-create every buffer and texture. — [MDN, GPUDevice.lost](https://developer.mozilla.org/en-US/docs/Web/API/GPUDevice/lost)

### Inferences
- **Words for screen readers.** On a board page, the board's own rows already are the accessible
  table of every figure a star field or city would draw. The canvas can be `aria-hidden="true"`
  with a short visible or `aria-describedby` summary in words: how many repositories, the
  range of stars and gains, and the top few by name. On a dedicated page, put a `<table>` of
  the figures, or the existing SVG chart with its words, as the fallback content inside the
  `<canvas>`. With scripts off it is the page, and in a canvas-capable browser screen readers
  can still reach it as fallback content.
- **Interaction.** If points can be chosen, each point the reader can reach is a link or button
  in the fallback content, and the drawing highlights the one that has focus
  (`drawFocusIfNeeded` in Canvas 2D, a uniform in WebGL). Movement then answers the reader's
  key as well as the pointer.
- **Forced colours.** Read `CanvasText`, `Canvas`, `Highlight` and `LinkText` from a probe
  element when `(forced-colors: active)` matches, and pass them to the shader as uniforms in
  place of the three hues. Redraw on the media query's `change` event. The measured wrapper does
  this. The same path lets the three hues come from the page's CSS custom properties, so the
  palette has one source.
- **Reduced motion.** Draw the final state at once, with no transition, while `(prefers-reduced-motion:
  reduce)` matches.
- **Context loss.** Keep the data in a typed array the script owns. On loss, stop drawing; on
  restore, run setup again and redraw. Test it with `WEBGL_lose_context.loseContext()` and
  `restoreContext()`.

### Gaps
- The Khronos wiki's page on handling a lost context refused the fetch (HTTP 403). So the rule
  that a page must call `event.preventDefault()` on `webglcontextlost`, or the context will
  never be restored, is **unverified** in these notes, although it is the WebGL spec's rule as
  remembered (section 5.15.2): [Khronos wiki](https://wikis.khronos.org/webgl/HandlingContextLost).
- How screen readers (NVDA, JAWS, VoiceOver, TalkBack) actually announce fallback content inside
  a script-drawn canvas was not tested.
- The limit on live WebGL contexts per page (often said to be 16 on desktop Chrome, and fewer on
  phones) is **unverified**. It matters only if a page makes several canvases.
- Real Windows contrast themes and macOS or iOS "Increase contrast" were not tested. Only
  Chrome's emulation was.
