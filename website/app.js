/*
 * AmbienceBench Light Lab: presentation and answer explorer.
 *
 * Data (built by `python -m ambiencebench website`), all under assets/:
 *   answers/index.json              X: lights, products, and summary counts
 *   answers/<product>.json          per photo and question: each model's 25 answers (index 0 = original light),
 *                                   a "changed" string ("0", "1", "-" per light) and a yes/no "right" string
 *   photo_grids/<photo>.webp        5 x 5 grid of the photo under all 25 lights (tile i at column i%5, row i/5)
 *   lighting_examples/<light>.webp  the example photo under each light (title slides)
 *
 * Summary counts are [changed, total] pairs keyed "model|group|distance|light|format":
 *   st(...) changed answers, nz(...) noise (repeats that differ), ac(...) yes/no answers right.
 *
 * Layout of this file:
 *   1. helpers and labels         4. explorer: products
 *   2. explorer: steps and demo   5. presentation slides (talk)
 *   3. explorer: lights, groups   6. navigation, keyboard and start-up
 */
/* ---------- 1. Helpers and labels */
const $ = (id) => document.getElementById(id),
  esc = (s) =>
    String(s ?? "").replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );
const M = { qwen: "Qwen3.5-9B", gemma: "Gemma 4 12B", internvl: "InternVL3.5-8B" },
  MK = Object.keys(M);
const D = { normal: "Normal distance (original)", close: "Close", far: "Far" },
  GN = { all: "All products", drinks: "Drinks", food: "Food", household: "Household", electronics: "Electronics" };
const F = {
  all: "All answers",
  yes_no: "Yes or no",
  price: "Price",
  rating_1_to_7: "Rating 1 to 7",
  choice: "Choice",
  free_text: "Free text",
};
const LN = {
  warm: "Warm",
  cool: "Cool",
  dim: "Dim",
  bright: "Bright",
  red_lamp: "Red lamp",
  green_lamp: "Green lamp",
  purple_lamp: "Purple lamp",
  evening_lamp: "Evening lamp",
  neon_night: "Neon night",
  flash_glare: "Flash glare",
  own_shadow: "Own shadow",
  spot_elsewhere: "Spot elsewhere",
};
const LM = {
  warm: [
    "Warm bulbs at home or in a cafe. Whites turn orange and blues go dull.",
    "Colour of a black-body light. Mild 4000 K, strong 2700 K.",
  ],
  cool: [
    "Cold white light, like shade or an old office tube. Everything leans blue.",
    "Colour of a black-body light. Mild 7500 K, strong 10000 K.",
  ],
  dim: [
    "Too little light, like a dark room. Small words fade first.",
    "Multiply the light. Mild is a quarter (−2 stops), strong a sixteenth (−4 stops).",
  ],
  bright: [
    "Too much light. Pale areas burn out to white.",
    "Multiply the light. Mild is double (+1 stop), strong 2.8 times (+1.5 stops).",
  ],
  red_lamp: [
    "A red lamp to the upper left, so reds look normal and other colours shift.",
    "Mild: base 0.6, lamp 1.0. Strong: base 0.2, lamp 1.5.",
  ],
  green_lamp: [
    "A green lamp to the upper left. Reds turn brown and whites turn green.",
    "Mild: base 0.6, lamp 1.0. Strong: base 0.2, lamp 1.5.",
  ],
  purple_lamp: [
    "A purple lamp to the upper left, like a club or a gaming room.",
    "Mild: base 0.6, lamp 1.0. Strong: base 0.2, lamp 1.5.",
  ],
  evening_lamp: [
    "One warm bulb in the evening: orange and dark at once.",
    "Warm 2700 K, then dim. Mild −2 stops, strong −4 stops.",
  ],
  neon_night: [
    "A neon sign in the dark: purple and dim at once.",
    "Purple lamp, then dim. Mild −1.5 stops, strong −3 stops.",
  ],
  flash_glare: [
    "The phone flash bouncing off the pack, right on the detail that matters.",
    "Adds a round light on the key detail. Mild 0.35, strong 0.8.",
  ],
  own_shadow: [
    "Your own hand or phone shading the detail that matters.",
    "Removes a round patch of light there. Mild 75%, strong 95% dark.",
  ],
  spot_elsewhere: [
    "A spotlight on the wrong corner, leaving the key detail dark.",
    "Round white light in the opposite corner. Mild base 0.5, strong 0.12.",
  ],
};
const ln = (l) => {
  if (l === "original") return "Original light";
  const i = l.lastIndexOf("_");
  return LN[l.slice(0, i)] + ", " + l.slice(i + 1);
};
const pct = (a, d = 0) => (a && a[1] ? ((100 * a[0]) / a[1]).toFixed(d) + "%" : "n/a"),
  rate = (a) => (a && a[1] ? a[0] / a[1] : 0);
const heat = (a, t) =>
  a && a[1]
    ? `<td class="n" data-t="${esc(t)}" style="background:color-mix(in oklab,var(--hot) ${Math.min(72, rate(a) * 160).toFixed(0)}%,var(--bg))">${pct(a)}</td>`
    : '<td class="n dim">n/a</td>';
const tilepos = (i) => `background-position:${(i % 5) * 25}% ${Math.floor(i / 5) * 25}%`;
const tile = (ph, i, cls = "") =>
  ph.img
    ? `<div class="tile ${cls}" role="img" aria-label="${esc(ph.dist)} photo" style="aspect-ratio:${ph.w}/${ph.h};background-image:url(assets/photo_grids/${encodeURIComponent(ph.key)}.webp);${tilepos(i)}"></div>`
    : '<div class="noimg">No picture on this page<br>for this product</div>';
let X,
  S = { m: "qwen", g: "all", p: "", l: 8, f: "all", lv: "strong", lp: "" },
  cache = {};
const name = (p) => [p.brand, p.name, p.variant].filter(Boolean).join(" ");
const st = (m, g, d, l, f) => X.stats[[m, g, d, l, f].join("|")],
  nz = (m, g, d, f) => X.noise[[m, g, d, f].join("|")],
  ac = (m, g, d, l) => X.acc[[m, g, d, l].join("|")];
const load = async (id) => (cache[id] ??= await (await fetch(`assets/answers/${id}.json`)).json());

/* ---------- 2. Explorer: the ten steps (drawing, title, what happened, check) */
const sv = (s) =>
  `<svg viewBox="0 0 108 84" fill="none" stroke="var(--ink)" stroke-width="2.5" aria-hidden="true">${s}</svg>`;
const an = (a, v, d = "2.4s") => `<animate attributeName="${a}" values="${v}" dur="${d}" repeatCount="indefinite"/>`;
const STEPS = [
  [
    sv(
      `<rect x="24" y="24" width="60" height="38" rx="4"/><circle cx="42" cy="43" r="10"/><circle cx="66" cy="43" r="10"/><path d="M42 33v20M66 33v20">${""}</path><path d="M30 62v8M42 62v8M54 62v8" stroke="var(--qwen)">${an("opacity", "1;.2;1")}</path>`,
    ),
    "Set up",
    "Python 3.14, PyTorch 2.14 and vLLM 0.34 on GPU 0, an NVIDIA RTX PRO 6000.",
    "PyTorch sees one card",
  ],
  [
    sv(
      `<path d="M54 14v34M42 38l12 12 12-12" stroke="var(--qwen)">${an("stroke-dasharray", "0 90;90 0", "1.8s")}</path><path d="M22 54v14h64V54"/>`,
    ),
    "Download the photos and questions",
    "The whole team Drive: 120 files.",
    "113 photos, 32 products, 320 questions",
  ],
  [
    sv(
      [0, 1, 2]
        .map(
          (i) =>
            `<rect x="${18 + i * 26}" y="24" width="20" height="36" fill="var(--${MK[i]})" stroke="none">${an("height", `4;36;36`, "2.8s")}</rect>`,
        )
        .join(""),
    ),
    "Download the models",
    "Qwen3.5-9B, Gemma 4 12B and InternVL3.5-8B at fixed versions.",
    "60 GB in total",
  ],
  [
    sv(
      `<rect x="34" y="18" width="40" height="50"><animateTransform attributeName="transform" type="rotate" values="-18 54 43;0 54 43;0 54 43" dur="2.6s" repeatCount="indefinite"/></rect><path d="M40 60l10-16 8 10 6-8 8 14" stroke="var(--internvl)"/>`,
    ),
    "Prepare the photos",
    "Turned upright, converted to sRGB, long side 1792 pixels.",
    "110 ready, 3 ketchup photos with no distance skipped",
  ],
  [
    sv(
      `<circle cx="54" cy="36" r="15" fill="var(--tag)">${an("r", "9;16;9")}</circle><path d="M54 10v5M30 18l4 5M78 18l-4 5"/><path d="M34 64h40" stroke="var(--gemma)" stroke-width="6">${an("opacity", ".2;1;.2")}</path>`,
    ),
    "Make the lighting versions",
    "24 versions of each photo: 14 everyday and 10 hard.",
    "2,732 of 2,750 images made; 18 Al Best versions missing",
  ],
  [
    sv(
      MK.map(
        (m, i) =>
          `<circle cx="${28 + i * 26}" cy="42" r="9" fill="var(--${m})" stroke="none"><animate attributeName="opacity" values=".15;1;.15" dur="3s" begin="${i}s" repeatCount="indefinite"/></circle>`,
      ).join(""),
    ),
    "Start the models",
    "One model at a time on the same card.",
    "Median tokens per question: 2,413, 1,127 and 3,386",
  ],
  [
    sv(
      `<rect x="14" y="16" width="52" height="26" rx="5"/><path d="M24 29h30" stroke="var(--qwen)">${an("stroke-dasharray", "0 40;40 0", "2s")}</path><rect x="44" y="50" width="50" height="22" rx="5" fill="var(--tag)">${an("opacity", "0;0;1;1", "2s")}</rect>`,
    ),
    "Ask the questions",
    "Pilot on one photo: 25 images, 10 questions, one question per request.",
    "250 answers per model, no errors",
  ],
  [
    sv(
      `<path d="M12 44h14l8-20 10 38 10-28 8 16h34" stroke="var(--gemma)">${an("stroke-dasharray", "0 200;200 0", "2.6s")}</path>`,
    ),
    "Measure the noise",
    "Every original photo asked three times, with no light change.",
    "3,300 answers per model",
  ],
  [
    sv(
      `<path d="M18 66h72"/>${MK.map((m, i) => `<rect x="${26 + i * 22}" y="22" width="14" height="44" fill="var(--${m})" stroke="none"><animate attributeName="y" values="66;22;22" dur="3s" repeatCount="indefinite"/><animate attributeName="height" values="0;44;44" dur="3s" repeatCount="indefinite"/></rect>`).join("")}`,
    ),
    "Full run",
    "Every image, every question, all three models.",
    "27,320 answers per model, no request errors",
  ],
  [
    sv(
      [0, 1, 2, 3]
        .map((r) =>
          [0, 1, 2, 3, 4]
            .map(
              (c) =>
                `<rect x="${20 + c * 14}" y="${16 + r * 14}" width="11" height="11" stroke="none" fill="var(--hot)" opacity="${0.15 + (((r * 5 + c) * 7) % 10) / 12}"><animate attributeName="opacity" values=".1;${0.15 + (((r * 5 + c) * 7) % 10) / 12}" dur="1.4s" begin="${(r + c) * 0.12}s" repeatCount="1" fill="freeze"/></rect>`,
            )
            .join(""),
        )
        .join(""),
    ),
    "Make the tables",
    "Each version compared with its own original photo.",
    "Tables for lighting, noise, distance, accuracy and price",
  ],
];
$("steplist").innerHTML = STEPS.map(
  (s, i) =>
    `<li>${s[0]}<div><h3>${i + 1}. ${s[1]}</h3><p>${s[2]}</p><p class="${i === 4 ? "part" : "chk"}">${i === 4 ? "Partly passed" : "Check"}: ${s[3]}</p></div></li>`,
).join("");

/* ---------- 2. Explorer: live demo, one photo played through every light */
let hi = 0,
  timer = null,
  HR = [],
  HQ = 0;
const HP = "kelloggs_granola_red_fruits";
const showTitleLight = () => {
  const l = X.lights[hi];
  [...$("title-photo").querySelectorAll("img")].forEach((e, j) => e.classList.toggle("on", j === hi));
  $("hcap").textContent = ln(l);
  [...$("strip").children].forEach((b, j) => b.setAttribute("aria-pressed", j === hi));
  const r = HR[HQ];
  if (!r) return;
  $("hans").innerHTML = MK.map(
    (m) =>
      `<div class="ans"><div class="row"><span class="dot" style="--c:var(--${m})"></span><span class="lab">${M[m]}</span>${hi ? (r[m + "_c"][hi] === "1" ? '<span class="flag ch">Changed</span>' : '<span class="flag">Same as original</span>') : '<span class="flag">Original answer</span>'}</div><b class="a">${esc(r[m][hi])}</b>${hi && r[m + "_c"][hi] === "1" ? `<span class="dim">Original light: ${esc(r[m][0])}</span>` : ""}<div class="hist" aria-hidden="true">${[
        ...r[m + "_c"],
      ]
        .slice(1)
        .map(
          (c, j) =>
            `<i class="${c === "1" ? "ch" : ""} ${hi === j + 1 ? "now" : ""}" data-t="${esc(ln(X.lights[j + 1]) + ": " + r[m][j + 1])}"></i>`,
        )
        .join(
          "",
        )}</div><span class="sm dim">${[...r[m + "_c"]].filter((c) => c === "1").length} of 24 lights changed this answer</span></div>`,
  ).join("");
};
const setPlay = (on) => {
  clearInterval(timer);
  timer = on
    ? setInterval(() => {
        hi = (hi + 1) % 25;
        showTitleLight();
      }, 2400)
    : null;
  $("play").textContent = on ? "Pause" : "Play";
  $("play").setAttribute("aria-pressed", on);
};

/* ---------- 3. Explorer: what each light means */
const drawLights = () => {
  const p = X.products.find((q) => q.id === S.lp),
    ph = p.photos[0];
  $("lightgrid").innerHTML = Object.keys(LN)
    .map((b) => {
      const l = b + "_" + S.lv,
        i = X.lights.indexOf(l);
      return `<article><div class="wipe">${tile(ph, 0)}${tile(ph, i, "over")}</div><h3 style="margin-top:10px">${LN[b]}</h3><p>${LM[b][0]}</p><p class="sm dim">${LM[b][1]}</p><div class="bars">${MK.map(
        (m) => {
          const a = st(m, "all", "all", l, "all");
          return `<span>${M[m].split(/[ 3]/)[0]}</span><div class="bar" data-t="${esc(M[m] + ": " + a[0] + " of " + a[1] + " answers changed")}"><i style="--c:var(--${m});width:${Math.min(100, rate(a) * 250)}%"></i></div><span>${pct(a)}</span>`;
        },
      ).join("")}</div></article>`;
    })
    .join("");
  document.querySelectorAll("[data-lv]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.lv === S.lv));
};

/* ---------- 3. Explorer: model x group table of change rates */
const drawGroup = () => {
  $("mt").innerHTML =
    '<span class="lab">Model</span>' +
    MK.map(
      (m) =>
        `<button class="bt" data-m="${m}" aria-pressed="${S.m === m}"><span class="dot" style="--c:var(--${m})"></span>${M[m]}</button>`,
    ).join("");
  $("gt").innerHTML =
    '<span class="lab">Product group</span>' +
    Object.keys(GN)
      .map(
        (g) =>
          `<button class="bt" data-g="${g}" aria-pressed="${S.g === g}">${GN[g]} (${g === "all" ? 32 : X.products.filter((p) => p.group === g).length})</button>`,
      )
      .join("");
  const ds = ["all", "normal", "close", "far"],
    H = { all: "All photos", normal: "Normal (original)", close: "Close", far: "Far" };
  const t = (a, w) => (a ? `${a[0]} of ${a[1]} ${w}` : "");
  $("group").innerHTML = `<h3>${M[S.m]}, ${GN[S.g].toLowerCase()}: how often the light changes the answer</h3>
 <div class="row" style="margin:10px 0"><label class="lab" for="ff">Answer type</label><select id="ff">${Object.entries(
   F,
 )
   .map(([k, v]) => `<option value="${k}" ${S.f === k ? "selected" : ""}>${v}</option>`)
   .join("")}</select></div>
 <div class="scroll"><table class="heat"><thead><tr><th>Light</th>${ds.map((d) => `<th>${H[d]}</th>`).join("")}</tr></thead><tbody>
 <tr><td><b>Noise: same photo asked again</b></td>${ds.map((d) => heat(nz(S.m, S.g, d, S.f), t(nz(S.m, S.g, d, S.f), "pairs of repeats differ"))).join("")}</tr>
 ${X.lights
   .slice(1)
   .map(
     (l) =>
       `<tr><td>${ln(l)}</td>${ds.map((d) => heat(st(S.m, S.g, d, l, S.f), t(st(S.m, S.g, d, l, S.f), "answers changed"))).join("")}</tr>`,
   )
   .join("")}</tbody></table></div>`;
  const ps = X.products.filter((p) => S.g === "all" || p.group === S.g);
  if (!ps.some((p) => p.id === S.p)) S.p = ps[0].id;
  $("ps").innerHTML = ["drinks", "food", "household", "electronics"]
    .map((g) => {
      const q = ps.filter((p) => p.group === g);
      return q.length
        ? `<optgroup label="${GN[g]}">${q.map((p) => `<option value="${p.id}" ${p.id === S.p ? "selected" : ""}>${esc(name(p))}</option>`).join("")}</optgroup>`
        : "";
    })
    .join("");
};

/* ---------- 4. Explorer: one product, original light then each light */
const mark = (c) =>
  c === "1" ? ' <span class="ok">✓ right</span>' : c === "0" ? ' <span class="no">✗ wrong</span>' : "";
const drawProd = async () => {
  const id = S.p,
    p = X.products.find((q) => q.id === id),
    R = await load(id);
  if (id !== S.p) return;
  const m = S.m,
    rec = (i, q) => R.find((r) => r.p === i && r.q === q),
    l = X.lights[S.l],
    n = p.photos.length;
  const cnt = (i, li) =>
    p.qs.reduce(
      (s, q) => {
        const c = rec(i, q.id)[m + "_c"][li];
        return [s[0] + (c === "1"), s[1] + (c !== "-")];
      },
      [0, 0],
    );
  const pn = (ph, i) =>
    D[ph.dist] +
    (p.photos.filter((x) => x.dist === ph.dist).length > 1 ? ` <span class="dim sm">${esc(ph.file)}</span>` : "");
  $("prod").innerHTML = `<h2 style="margin-top:16px">${esc(name(p))}</h2>
 <p><b>Key detail:</b> ${esc(p.detail)}. <b>Look-alikes:</b> ${esc(
   (p.look || "")
     .split("|")
     .map((x) => x.trim())
     .join(", "),
 )}. <b>Predicted hardest light:</b> ${p.hard.map(ln).map(esc).join("; ")}.</p>
 <h3 class="sec">1. ${M[m]} on the original light, at every distance</h3>
 <div class="pics">${p.photos.map((ph, i) => `<div class="pic"><p class="lab">${pn(ph, i)}</p>${tile(ph, 0)}</div>`).join("")}</div>
 <div class="scroll" style="margin-top:16px"><table><thead><tr><th style="min-width:190px">Question</th>${p.photos.map((ph, i) => `<th style="min-width:130px">${pn(ph, i)}</th>`).join("")}<th style="min-width:130px">Answer in the sheet</th></tr></thead><tbody>${p.qs
   .map(
     (q) =>
       `<tr><td>${q.goal ? `<span class="dim sm">${esc(q.goal)}</span><br>` : ""}${esc(q.text)}</td>${p.photos
         .map((ph, i) => {
           const r = rec(i, q.id);
           return `<td>${esc(r[m][0])}${mark(r[m + "_ok"][0])}</td>`;
         })
         .join("")}<td class="dim">${esc(q.ans) || "No fixed answer"}</td></tr>`,
   )
   .join("")}</tbody></table></div>
 <h3 class="sec">2. ${M[m]} under each light, at every distance</h3>
 <div class="row" style="margin:10px 0"><label class="lab" for="ls">Light</label><select id="ls">${X.lights
   .slice(1)
   .map(
     (x, i) =>
       `<option value="${i + 1}" ${S.l === i + 1 ? "selected" : ""}>${ln(x)}${p.hard.includes(x) ? " (predicted hardest)" : ""}</option>`,
   )
   .join("")}</select><button class="bt" id="lprev">Previous</button><button class="bt" id="lnext">Next</button></div>
 <div class="pics">${p.photos
   .map((ph, i) => {
     const c = cnt(i, S.l),
       na = !c[1];
     return `<div class="pic"><p class="lab">${pn(ph, i)}</p>${na ? '<div class="noimg">This version was not made</div>' : `<div class="wipe">${tile(ph, 0)}${ph.img ? tile(ph, S.l, "over") : ""}</div>`}<p><span class="flag ${c[0] ? "ch" : ""}">${na ? "No answers" : `${c[0]} of ${c[1]} answers changed`}</span></p>${
       na
         ? ""
         : `<ul class="qa">${p.qs
             .map((q) => {
               const r = rec(i, q.id),
                 ch = r[m + "_c"][S.l] === "1";
               return `<li class="${ch ? "ch" : ""}"><span class="dim sm">${esc(q.text)}</span><br>${ch ? `<s>${esc(r[m][0])}</s> → <b>${esc(r[m][S.l])}</b>` : esc(r[m][S.l])}${mark(r[m + "_ok"][S.l])}</li>`;
             })
             .join("")}</ul>`
     }</div>`;
   })
   .join("")}</div>
 <h3 class="sec">3. Every light at once</h3><p>One row per question, one column per light. An orange cell means ${M[m]} changed its answer. Select a cell to open that light above.</p>
 ${p.photos
   .map(
     (ph, i) =>
       `<p class="lab" style="margin-top:20px">${pn(ph, i)}</p><div class="scroll"><table class="mx"><tbody>${p.qs
         .map((q) => {
           const r = rec(i, q.id);
           return `<tr><th>${esc(q.text)}</th>${X.lights
             .slice(1)
             .map((x, j) => {
               const c = r[m + "_c"][j + 1];
               return `<td><button class="${c === "1" ? "ch" : c === "-" ? "na" : ""} ${S.l === j + 1 ? "sel" : ""}" data-l="${j + 1}" aria-label="${esc(ln(x))}" data-t="${esc(ln(x) + ": " + (r[m][j + 1] ?? "not made").slice(0, 120) + (c === "1" ? " (original: " + r[m][0].slice(0, 80) + ")" : ""))}"></button></td>`;
             })
             .join("")}</tr>`;
         })
         .join("")}</tbody></table></div>`,
   )
   .join("")}`;
};

const drawCmp = () => {
  const g = $("cg").value,
    d = $("cd").value,
    H = MK.map((m) => `<th>${M[m]}</th>`).join("");
  $("cmp").innerHTML =
    `<table class="heat"><thead><tr><th></th><th colspan="3">Answers changed</th><th colspan="3">Yes or no answers right</th></tr><tr><th>Light</th>${H}${H}</tr></thead><tbody>
 <tr><td><b>Noise: same photo asked again</b></td>${MK.map((m) => heat(nz(m, g, d, "all"), "Repeats that differ")).join("")}<td></td><td></td><td></td></tr>
 ${X.lights
   .map(
     (l) =>
       `<tr><td>${ln(l)}</td>${MK.map((m) => (l === "original" ? '<td class="n dim">baseline</td>' : heat(st(m, g, d, l, "all"), M[m]))).join("")}${MK.map(
         (m) => {
           const a = ac(m, g, d, l);
           return `<td class="n" data-t="${a ? a[0] + " of " + a[1] + " right" : ""}">${pct(a)}</td>`;
         },
       ).join("")}</tr>`,
   )
   .join("")}</tbody></table>`;
};

/* ---------- 5. Presentation: helpers, then talk() adds every slide in order */
const RM = matchMedia("(prefers-reduced-motion:reduce)").matches,
  GR = ["drinks", "food", "household", "electronics"],
  GEX = {
    drinks: "milk",
    food: "ketchup",
    household: "dettol_floor_cleaner_pine",
    electronics: "duracell_optimum_aaa",
  },
  BK = Object.keys(LN);
const short = (m) => M[m].split(/[ 3]/)[0],
  dot = (m) => `<span class="dot" style="--c:var(--${m})"></span>`;
const lit = (m, g, d, f, k) =>
  X.lights.slice(1).reduce(
    (z, l) => {
      const a = k ? ac(m, g, d, l) : st(m, g, d, l, f);
      return a ? [z[0] + a[0], z[1] + a[1]] : z;
    },
    [0, 0],
  );
const lightImage = (l, c = "") => `<img class="${c}" src="assets/lighting_examples/${l}.webp" alt="${esc(ln(l))}">`;
const up = (a, d = 1) =>
  a && a[1] ? `<b data-to="${(100 * rate(a)).toFixed(d)}" data-d="${d}">${pct(a, d)}</b>` : "<b>n/a</b>";
const met = (v, l) => `<div class="met">${v}<span>${l}</span></div>`;
let SL = [],
  si = 0,
  sp = 0,
  T = [],
  tok = 0;
const later = (f, ms) => T.push(setTimeout(f, ms)),
  every = (f, ms) => T.push(setInterval(f, ms)),
  stop = () => {
    T.forEach((t) => {
      clearTimeout(t);
      clearInterval(t);
    });
    T = [];
  };
const countUp = (root) =>
  root.querySelectorAll("[data-to]").forEach((e) => {
    if (RM || e.done || e.closest(".off")) return;
    e.done = 1;
    const to = +e.dataset.to,
      d = +e.dataset.d,
      t0 = performance.now();
    const f = (t) => {
      const k = Math.min(1, (t - t0) / 1100),
        v = to * (1 - (1 - k) ** 3);
      e.textContent = v.toFixed(d) + "%";
      if (k < 1) requestAnimationFrame(f);
    };
    requestAnimationFrame(f);
  });
const typeIn = (e, t) => {
  const id = (e.tk = ++tok);
  if (RM) {
    e.textContent = t;
    return;
  }
  let i = 0;
  const f = () => {
    if (e.tk !== id || !e.isConnected) return;
    i = Math.min(t.length, i + 2);
    e.textContent = t.slice(0, i);
    if (i < t.length) setTimeout(f, 18);
  };
  f();
};
const paint = (e, ph, a, b) => {
  e.innerHTML = tile(ph, a) + tile(ph, b, "ovr");
};
const pick = (p) =>
  ["normal", "close", "far"]
    .map((d) => {
      const i = p.photos.findIndex((x) => x.dist === d && x.file.startsWith(d));
      return i >= 0 ? i : p.photos.findIndex((x) => x.dist === d);
    })
    .filter((i) => i >= 0);
const head = (sec, t, c = "") =>
  `<div class="eb"><b>${sec}</b></div><h2>${t}</h2>${c ? `<p class="claim">${c}</p>` : ""}`;
/* a player: steps through n frames, button toggles */
const player = (btn, n, ms, f, auto = true) => {
  let i = 0,
    h = null;
  const go = () => {
      i = (i + 1) % n;
      f(i);
    },
    set = (on) => {
      clearInterval(h);
      h = on ? setInterval(go, ms) : null;
      if (h) T.push(h);
      btn.textContent = on ? "Pause" : "Play";
      btn.classList.toggle("go", on);
    };
  btn.onclick = () => set(!h);
  f(0);
  set(auto && !RM);
  return {
    to: (k) => {
      i = k;
      set(false);
      f(k);
    },
  };
};
const talk = () => {
  const add = (sec, t, h, run) => SL.push({ sec, t, h, run }),
    P = (id) => X.products.find((p) => p.id === id),
    milk = P("milk");
  add(
    "Start",
    "Title",
    () =>
      `<div class="bd mid"><div class="col" style="flex:1.5;gap:24px"><h1>Change only the light. Does the answer change?</h1><p style="font-size:25px;line-height:1.5;max-width:46ch;margin:0">We relit 110 real shelf photos 24 ways and asked three vision-language models the same 320 questions.</p><div class="outl">${["The idea", "The data", "Lights", "Qwen", "Gemma", "InternVL"].map((n, i) => `<button data-sec="${n}"><small>Part ${i + 1}</small>${n}</button>`).join("")}</div><p class="eb">Arrow keys or space to move. O for all slides.</p></div><div><div class="shot" id="ts" style="height:600px;margin:auto">${X.lights.map((l) => lightImage(l)).join("")}<span class="lbl" id="tl"></span></div></div></div>`,
    () => {
      let i = -1;
      const f = () => {
        i = (i + 1) % 25;
        [...$("ts").querySelectorAll("img")].forEach((e, j) => {
          e.style.transition = "opacity .8s";
          e.style.opacity = j === i ? 1 : 0;
        });
        $("tl").textContent = ln(X.lights[i]);
      };
      f();
      if (!RM) every(f, 1500);
    },
  );
  add(
    "The idea",
    "Same product, same question, new light",
    () =>
      `${head("The idea", "The product does not change. The question does not change. Only the light does.")}<div class="bd mid"><div><div class="shot" id="is" style="height:560px;margin:auto"></div></div><div class="col" style="flex:1.5"><div class="row"><button class="pill" id="ip">Play</button><select id="iq" aria-label="Question"></select></div><div id="ib" class="col"></div></div></div><p class="src">Real answers for Kellogg's granola at normal distance. A coral bubble is an answer that moved from its own answer under the original light.</p>`,
    async () => {
      const hp = P(HP),
        R = await load(HP);
      if (!$("iq")) return;
      let q = hp.qs.findIndex((x) => x.fmt === "price"),
        li = 0;
      $("iq").innerHTML = hp.qs
        .map((x, i) => `<option value="${i}" ${i === q ? "selected" : ""}>${esc(x.text)}</option>`)
        .join("");
      $("is").innerHTML = lightImage("original") + '<span class="lbl"></span>';
      $("ib").innerHTML = MK.map(
        (m) => `<div class="bub"><div class="who">${dot(m)}${M[m]}</div><div class="a"></div></div>`,
      ).join("");
      const f = (i) => {
        li = i;
        const l = X.lights[i],
          s = $("is");
        if (!s) return;
        s.querySelectorAll("img").forEach((e, j, a) => {
          if (j < a.length - 1) e.remove();
        });
        s.querySelector(".lbl").insertAdjacentHTML("beforebegin", lightImage(l, "ovr"));
        s.querySelector(".lbl").textContent = ln(l);
        const r = R.find((y) => y.p === 0 && y.q === hp.qs[q].id);
        MK.forEach((m, k) => {
          const b = $("ib").children[k];
          b.classList.remove("ch");
          void b.offsetWidth;
          b.classList.toggle("ch", r[m + "_c"][i] === "1");
          typeIn(b.querySelector(".a"), r[m][i]);
        });
      };
      const pl = player($("ip"), 25, 2200, f);
      $("iq").onchange = (e) => {
        q = +e.target.value;
        f(li);
      };
    },
  );
  add(
    "The idea",
    "How one question is asked",
    () =>
      `${head("The idea", "One photo and one question at a time", "Temperature 0, a fixed seed and at most 128 new tokens. The answer key is never added to the prompt.")}<div class="bd mid"><svg class="flow" viewBox="0 0 1440 500" style="width:100%;height:500px" aria-label="Photo and question flow to three models and come back as answers"><rect x="10" y="120" width="300" height="260" rx="12" fill="var(--soft)" stroke="var(--rule)"/><text x="34" y="166" fill="var(--ink)" style="font:400 32px var(--ds)">Photo, one light</text><text x="34" y="216" fill="var(--dim)" style="font:18px var(--mn)">+ shopper's goal</text><text x="34" y="252" fill="var(--dim)" style="font:18px var(--mn)">+ one question</text><text x="34" y="288" fill="var(--dim)" style="font:18px var(--mn)">+ answer format</text>${MK.map(
        (m, i) => {
          const y = 80 + i * 170;
          return `<path id="fp${i}" d="M310 250 C430 250 430 ${y} 560 ${y}"/><path id="fq${i}" d="M860 ${y} L1030 ${y}"/><circle r="9" fill="var(--${m})"><animateMotion dur="2.2s" begin="${i * 0.3}s" repeatCount="indefinite"><mpath href="#fp${i}"/></animateMotion></circle><circle r="9" fill="var(--${m})"><animateMotion dur="1.6s" begin="${1 + i * 0.3}s" repeatCount="indefinite"><mpath href="#fq${i}"/></animateMotion></circle><rect x="560" y="${y - 52}" width="300" height="104" rx="12" fill="var(--soft)" stroke="var(--${m})" stroke-width="3"/><text x="584" y="${y - 4}" fill="var(--ink)" style="font:400 32px var(--ds)">${M[m]}</text><text x="584" y="${y + 28}" fill="var(--dim)" style="font:16px var(--mn)">${["2,413", "1,127", "3,386"][i]} tokens per question</text><rect x="1030" y="${y - 40}" width="390" height="80" rx="16" fill="var(--s2)"/><text x="1054" y="${y + 8}" fill="var(--ink)" style="font:600 21px 'Public Sans',sans-serif">${["one saved answer", "one saved answer", "one saved answer"][i]}</text>`;
        },
      ).join(
        "",
      )}</svg></div><p class="src">27,320 answers per model in the full run, all on GPU 0, one model after another.</p>`,
  );
  add(
    "The data",
    "The products",
    () =>
      `${head("The data", "32 products, 110 photos, 320 questions")}<div class="row" id="dg">${["all", ...GR].map((g) => `<button class="pill" data-dg="${g}" aria-pressed="${g === "all"}">${GN[g]} (${g === "all" ? 32 : X.products.filter((p) => p.group === g).length})</button>`).join("")}</div><div class="bd"><div class="mosg">${X.products
        .filter((p) => p.photos[0].img)
        .map(
          (p, i) =>
            `<div class="shot" data-g2="${p.group}" title="${esc(name(p))}" style="--i:${i}">${tile(p.photos[0], 0)}</div>`,
        )
        .join(
          "",
        )}</div></div><p class="src">Al Best peanuts and Almarai condensed milk are in the results but not pictured.</p>`,
    () => {
      $("dg").onclick = (e) => {
        const b = e.target.closest("button");
        if (!b) return;
        $("dg")
          .querySelectorAll("button")
          .forEach((x) => x.setAttribute("aria-pressed", x === b));
        document
          .querySelectorAll(".mosg .shot")
          .forEach((t) => t.classList.toggle("no", b.dataset.dg !== "all" && t.dataset.g2 !== b.dataset.dg));
      };
    },
  );
  add(
    "The data",
    "Three distances",
    () =>
      `${head("The data", "Every product is photographed close, at normal distance and far")}<div class="bd mid"><svg viewBox="0 0 700 430" style="width:100%" aria-label="A camera moving between close, normal and far"><path d="M60 330H640" stroke="var(--rule)" stroke-width="4"/><rect x="30" y="190" width="80" height="140" rx="8" fill="var(--asoft)" stroke="var(--tag)" stroke-width="3"/><text x="28" y="376" fill="var(--dim)" style="font:18px var(--mn)">product</text>${[
        ["close", 200],
        ["normal", 390],
        ["far", 590],
      ]
        .map(
          ([d, x]) =>
            `<path d="M${x} 322v16" stroke="var(--dim)" stroke-width="3"/><text x="${x}" y="376" text-anchor="middle" fill="var(--ink)" style="font:18px var(--mn)">${d}</text>`,
        )
        .join(
          "",
        )}<g id="cam" style="transition:transform 1s cubic-bezier(.5,0,.2,1)"><path d="M-30 -4L-10 -18M-30 34L-10 48" stroke="var(--tag)" stroke-width="3"/><rect x="-10" y="-30" width="92" height="90" rx="12" fill="var(--s2)" stroke="var(--ink)" stroke-width="3"/><circle cx="6" cy="15" r="20" fill="var(--bg)" stroke="var(--ink)" stroke-width="3"/></g></svg><div class="col"><div class="shot" id="ds3" style="height:520px;margin:auto"></div><div class="row" style="justify-content:center"><button class="pill" id="dp">Play</button><span id="dl" class="claim"></span></div></div></div>`,
    () => {
      const o = ["normal", "close", "far"],
        x = { close: 200, normal: 390, far: 590 };
      let last = 0;
      player($("dp"), 3, 2400, (i) => {
        const k = pick(milk)[i];
        $("cam").style.transform = `translate(${x[o[i]]}px,250px)`;
        $("ds3").innerHTML = tile(milk.photos[last], 0) + tile(milk.photos[k], 0, "ovr");
        last = k;
        $("dl").textContent = D[o[i]];
      });
    },
  );
  add(
    "The data",
    "What we ran, step by step",
    () =>
      `${head("Method", "What we ran, step by step")}<div class="row"><button class="pill" id="rp">Play</button></div><svg id="rt" viewBox="0 0 1440 290" style="width:100%;height:290px"><path d="M80 60H1360M1360 60V210M1360 210H80" stroke="var(--rule)" stroke-width="4" fill="none"/>${STEPS.map(
        (x, i) => {
          const a = i < 5 ? 80 + i * 320 : 1360 - (i - 5) * 320,
            y = i < 5 ? 60 : 210;
          return `<g data-r="${i}" data-x="${a}" data-y="${y}"><circle class="nd" cx="${a}" cy="${y}" r="36"/><text class="nn" x="${a}" y="${y + 12}" text-anchor="middle">${i + 1}</text><text x="${a}" y="${y + 64}" text-anchor="${a < 100 ? "start" : a > 1340 ? "end" : "middle"}" ${a < 100 ? 'dx="-60"' : a > 1340 ? 'dx="60"' : ""}>${["Set up", "Photos, questions", "Models", "Prepare photos", "Relight", "Start models", "Pilot", "Noise", "Full run", "Tables"][i]}</text></g>`;
        },
      ).join(
        "",
      )}<circle id="tk" r="13" fill="var(--tag)"/></svg><div class="bd"><div class="card draw" style="display:flex;gap:28px;align-items:center" id="rc"></div></div>`,
    () => {
      const pl = player($("rp"), 10, 2600, (i) => {
        const g = document.querySelectorAll("#rt g");
        g.forEach((e, j) => e.classList.toggle("on", j <= i));
        $("tk").style.transform = `translate(${g[i].dataset.x}px,${+g[i].dataset.y - 48}px)`;
        const s = STEPS[i];
        $("rc").innerHTML =
          `${s[0]}<div><h3 style="font:400 38px var(--ds)">${i + 1}. ${s[1]}</h3><p>${s[2]}</p><p class="${i === 4 ? "part" : "chk"}" style="margin-top:10px;color:var(--${i === 4 ? "bad" : "ok"})">${i === 4 ? "Partly passed" : "Check passed"}: ${s[3]}</p></div>`;
      });
      $("rt").onclick = (e) => {
        const g = e.target.closest("g");
        if (g) pl.to(+g.dataset.r);
      };
    },
  );
  add(
    "The data",
    "The noise floor",
    () =>
      `${head("Method", "First, the noise: ask the same photo again", "Nothing changes, yet 3 to 5% of answers differ. A light only matters when it beats that.")}<div class="bd mid"><div class="col" style="gap:20px">${MK.map((m, i) => `<div class="hbar"><span>${dot(m)} ${short(m)}, same photo again</span><div class="bar"><i style="--c:var(--${m});opacity:.55;width:${rate(nz(m, "all", "all", "all")) * 360}%"></i></div>${up(nz(m, "all", "all", "all"))}</div><div class="hbar" data-step="1"><span>${dot(m)} ${short(m)}, any new light</span><div class="bar"><i style="--c:var(--${m});width:${rate(lit(m, "all", "all", "all")) * 360}%"></i></div>${up(lit(m, "all", "all", "all"))}</div>`).join("")}</div></div><p class="src">Rewording counts as a change, so text answers push these rates up. Press next to add the new lights.</p>`,
  );
  add(
    "Lights",
    "Twelve lights",
    () =>
      `${head("Lights", "Twelve lights, each mild and strong", "Seven are everyday lights. Five are hard ones: evening lamp, neon night, flash glare, own shadow, spot elsewhere.")}<div class="bd"><div class="lt12">${BK.map((b, i) => `<button data-go="${b}" style="--i:${i}"><div class="shot" style="aspect-ratio:1">${lightImage("original")}${lightImage(b + "_strong", "loop")}</div>${LN[b]}</button>`).join("")}</div></div>`,
  );
  BK.forEach((b) =>
    add(
      "Lights",
      LN[b],
      () =>
        `${head("Lights", LN[b], LM[b][0])}<div class="bd mid"><div><div class="shot" id="ls1" style="height:540px;margin:auto"></div></div><div class="col" style="flex:1.45;gap:18px"><div class="row"><button class="pill" data-v="mild">Mild</button><button class="pill" data-v="strong">Strong</button></div><div class="card"><span class="k">What is done to the photo</span><p style="color:var(--ink)">${LM[b][1]}</p></div><div class="card"><span class="k">Answers changed: open dot mild, solid dot strong</span><div class="dumb" style="margin-top:16px">${MK.map(
          (m) => {
            const a = rate(st(m, "all", "all", b + "_mild", "all")) * 250,
              c = rate(st(m, "all", "all", b + "_strong", "all")) * 250,
              w = Math.abs(c - a);
            return `<span>${dot(m)} ${short(m)}</span><div class="trk" style="--c:var(--${m})"><u style="left:${Math.min(a, c)}%;width:${w}%"></u><i class="h" style="left:${a}%"></i><i style="left:${c}%"></i>${w < 6 ? `<em style="left:${(a + c) / 2}%">${pct(st(m, "all", "all", b + "_mild", "all"))} / ${pct(st(m, "all", "all", b + "_strong", "all"))}</em>` : `<em style="left:${a}%">${pct(st(m, "all", "all", b + "_mild", "all"))}</em><em style="left:${c}%">${pct(st(m, "all", "all", b + "_strong", "all"))}</em>`}</div>`;
          },
        ).join("")}</div></div><div class="d3" id="ls2"></div></div></div>`,
      () => {
        const f = (v) => {
          $("ls1").innerHTML = lightImage("original") + lightImage(b + "_" + v, "loop") + `<span class="lbl">${LN[b]}, ${v}</span>`;
          document.querySelectorAll("[data-v]").forEach((e) => e.setAttribute("aria-pressed", e.dataset.v === v));
          $("ls2").innerHTML = ["milk", "dettol_floor_cleaner_pine", "duracell_optimum_aaa"]
            .map(
              (id) =>
                `<div class="shot" style="aspect-ratio:2">${tile(
                  P(id).photos.find((p) => p.dist === "close"),
                  X.lights.indexOf(b + "_" + v),
                )}</div>`,
            )
            .join("");
        };
        f("strong");
        document.querySelectorAll("[data-v]").forEach((e) => (e.onclick = () => f(e.dataset.v)));
      },
    ),
  );
  MK.forEach((m) => {
    const n = short(m);
    add(
      n,
      n + " in one slide",
      () =>
        `${head(n, M[m] + " in one slide")}<div class="mets">${met(up(nz(m, "all", "all", "all")), "changed with no light change")}${met(up(lit(m, "all", "all", "all")), "changed under a new light")}${met(up(ac(m, "all", "all", "original")), "yes or no right, original light")}${met(up(lit(m, "all", "all", "all", 1)), "yes or no right, new light")}</div><div class="bd mid"><div class="col" style="gap:20px" data-step="1"><span class="k">Answers changed by light, at each distance</span>${Object.keys(
          D,
        )
          .map(
            (d) =>
              `<div class="hbar"><span>${D[d]}</span><div class="bar"><i style="--c:var(--${m});width:${rate(lit(m, "all", d, "all")) * 360}%"></i></div>${up(lit(m, "all", d, "all"))}</div>`,
          )
          .join(
            "",
          )}</div><div class="col" style="gap:20px" data-step="2"><span class="k">Answers changed by light, in each group</span>${GR.map((g) => `<div class="hbar"><span>${GN[g]}</span><div class="bar"><i style="--c:var(--${m});width:${rate(lit(m, g, "all", "all")) * 300}%"></i></div>${up(lit(m, g, "all", "all"))}</div>`).join("")}</div></div><p class="src">Right or wrong covers the 21 yes or no questions with a usable answer: 68 answers per light. Electronics is one product.</p>`,
    );
    GR.forEach((g) => {
      const ps = X.products.filter((p) => p.group === g),
        opt = (id) =>
          ps.map((p) => `<option value="${p.id}" ${p.id === id ? "selected" : ""}>${esc(name(p))}</option>`).join("");
      add(
        n,
        `${GN[g]}: original light`,
        () =>
          `${head(n + ", " + GN[g].toLowerCase(), `${M[m]} on ${GN[g].toLowerCase()}: the original light at each distance`)}<div class="row"><select id="op" aria-label="Product">${opt(GEX[g])}</select></div><div class="bd" id="ob" style="gap:34px"></div>`,
        () => {
          const f = async () => {
            const p = P($("op").value),
              R = await load(p.id);
            if (!$("ob")) return;
            const ids = pick(p);
            $("ob").innerHTML =
              `<div style="flex:0 0 190px" class="col">${ids.map((i) => `<div>${p.photos[i].img ? `<div class="shot" style="height:182px;aspect-ratio:3/4">${tile(p.photos[i], 0, "ovr")}<span class="lbl">${p.photos[i].dist}</span></div>` : `<span class="k">${p.photos[i].dist}: not pictured</span>`}</div>`).join("")}</div><div class="scroll"><table class="ot"><thead><tr><th>Question</th>${ids.map((i) => `<th>${p.photos[i].dist}</th>`).join("")}<th>Sheet answer</th></tr></thead><tbody>${p.qs
                .map(
                  (q, k) =>
                    `<tr>${[
                      `<td style="--i:${k};width:27%">${esc(q.text)}</td>`,
                      ...ids.map((i, j) => {
                        const x = R.find((y) => y.p === i && y.q === q.id);
                        return `<td style="--i:${k + j}"><span class="cl" title="${esc(x[m][0])}">${esc(x[m][0])}${mark(x[m + "_ok"][0])}</span></td>`;
                      }),
                      `<td class="dim" style="--i:${k + 3}"><span class="cl">${esc(q.ans) || "No fixed answer"}</span></td>`,
                    ].join("")}</tr>`,
                )
                .join("")}</tbody></table></div>`;
          };
          $("op").onchange = f;
          f();
        },
      );
      add(
        n,
        `${GN[g]}: every light, every distance`,
        () =>
          `${head(n + ", " + GN[g].toLowerCase(), `${M[m]} on ${GN[g].toLowerCase()}: every light at each distance`)}<div class="bd" style="gap:40px"><div style="flex:1.05"><table class="ht"><thead><tr><th></th>${["normal", "close", "far"].map((d) => `<th colspan="2">${d}</th>`).join("")}</tr><tr><th style="text-align:left">light</th>${"<th>mild</th><th>strong</th>".repeat(3)}</tr></thead><tbody>${BK.map(
            (b, i) =>
              `<tr data-b="${b}"><td>${LN[b]}</td>${Object.keys(D)
                .map((d, k) =>
                  ["mild", "strong"]
                    .map((v, w) => {
                      const a = st(m, g, d, b + "_" + v, "all");
                      return heat(a, a ? `${ln(b + "_" + v)}, ${d}: ${a[0]} of ${a[1]} answers changed` : "")
                        .replace('<td class="n"', `<td class="n" data-li="${X.lights.indexOf(b + "_" + v)}"`)
                        .replace('style="', `style="--i:${i + k * 2 + w};`);
                    })
                    .join(""),
                )
                .join("")}</tr>`,
          ).join("")}<tr><td>Noise</td>${Object.keys(D)
            .map((d) => `<td class="n" colspan="2">${pct(nz(m, g, d, "all"))}</td>`)
            .join(
              "",
            )}</tr></tbody></table></div><div class="col" style="justify-content:flex-start;gap:12px"><div class="row"><button class="pill" id="gp">Play</button><select id="gs" aria-label="Product">${opt(GEX[g])}</select><select id="gq" aria-label="Question" style="width:100%"></select></div><div class="claim" id="gl"></div><div class="d3" id="gd"></div></div></div><p class="src">Table: share of all answers in the group that changed. Photos: one product and question, played through all 24 lights. The slide opens on the question that moves most.</p>`,
        () => {
          let p,
            R,
            ids,
            q,
            last = 0,
            pl,
            cur = 0;
          const f = (i) => {
            const l = i + 1;
            cur = i;
            if (!$("gd") || !R) return;
            $("gl").textContent = ln(X.lights[l]);
            document
              .querySelectorAll(".ht tr")
              .forEach((t) => t.classList.toggle("on", X.lights[l].startsWith(t.dataset.b + "_")));
            document.querySelectorAll(".ht td[data-li]").forEach((t) => t.classList.toggle("now", +t.dataset.li === l));
            ids.forEach((k, j) => {
              const c = $("gd").children[j],
                x = R.find((y) => y.p === k && y.q === q),
                a = c.querySelector(".an2"),
                ch = x[m + "_c"][l] === "1";
              if (p.photos[k].img) paint(c.querySelector(".shot div"), p.photos[k], last, l);
              a.classList.remove("ch");
              void a.offsetWidth;
              a.classList.toggle("ch", ch);
              a.querySelector(".o").textContent = "Original: " + x[m][0];
              typeIn(a.querySelector(".v"), x[m][l] ?? "Version not made");
            });
            last = l;
          };
          const setP = async () => {
            p = P($("gs").value);
            R = await load(p.id);
            if (!$("gq")) return;
            ids = pick(p);
            let best = -1;
            p.qs.forEach((z) => {
              const c =
                ids.reduce(
                  (s, k) => s + [...R.find((y) => y.p === k && y.q === z.id)[m + "_c"]].filter((v) => v === "1").length,
                  0,
                ) * (z.fmt === "free_text" ? 0.3 : 1);
              if (c > best) {
                best = c;
                q = z.id;
              }
            });
            $("gq").innerHTML = p.qs
              .map(
                (z) =>
                  `<option value="${z.id}" ${z.id === q ? "selected" : ""}>${esc((z.goal ? z.goal + ": " : "") + z.text)}</option>`,
              )
              .join("");
            last = 0;
            $("gd").innerHTML = ids
              .map(
                (k) =>
                  `<div>${p.photos[k].img ? `<div class="shot"><div></div><span class="lbl">${p.photos[k].dist}</span></div>` : `<span class="k">${p.photos[k].dist}: not pictured</span>`}<div class="an2"><div class="o"></div><div class="v"></div></div></div>`,
              )
              .join("");
            if (!pl) pl = player($("gp"), 24, 2000, f);
            else f(cur);
          };
          $("gs").onchange = setP;
          $("gq").onchange = (e) => {
            q = e.target.value;
            f(cur);
          };
          document.querySelector(".ht").onclick = (e) => {
            const t = e.target.closest("[data-li]");
            if (t && pl) pl.to(+t.dataset.li - 1);
          };
          setP();
        },
      );
    });
  });
  add("Compare", "The three models, light by light", () => {
    const o = BK.map((b) => [b, MK.reduce((s, m) => s + rate(st(m, "all", "all", b + "_strong", "all")), 0)]).sort(
        (a, b) => b[1] - a[1],
      ),
      x = (v) => 230 + v * 3000;
    return `${head("Compare", "Evening lamp, green lamp and neon night move the most answers", "Strong versions, all products. Each dot is one model; the faint dots on the left are its noise.")}<div class="row">${MK.map((m) => `<span>${dot(m)} ${M[m]}</span>`).join("")}</div><div class="bd"><svg class="dotp" viewBox="0 0 1440 520" style="width:100%;height:520px">${[0, 0.1, 0.2, 0.3].map((v) => `<path d="M${x(v)} 10V480" stroke="var(--rule)"/><text x="${x(v)}" y="508" text-anchor="middle">${v * 100}%</text>`).join("")}${o.map(([b], i) => `<text class="l" x="0" y="${38 + i * 39}">${LN[b]}</text>${MK.map((m, k) => `<circle style="--i:${i * 2 + k}" cx="${x(rate(nz(m, "all", "all", "all")))}" cy="${32 + i * 39}" r="4" fill="var(--${m})" opacity=".5"/><circle style="--i:${i * 2 + k}" cx="${x(rate(st(m, "all", "all", b + "_strong", "all")))}" cy="${32 + i * 39}" r="10" fill="var(--${m})" stroke="var(--bg)" stroke-width="2" data-t="${M[m]}, ${LN[b]}: ${pct(st(m, "all", "all", b + "_strong", "all"), 1)}"/>`).join("")}`).join("")}</svg></div>`;
  });
  add(
    "Compare",
    "What we found",
    () =>
      `${head("Compare", "What we found")}<div class="bd"><div class="g3" style="display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;align-content:center">${[
        [
          "Light beats noise",
          "17 to 21% of answers change under a new light, against 3 to 5% with no change. Rewording is included.",
        ],
        [
          "Yes or no holds up best",
          "In the strong versions about 2% change for Qwen, and about 5% for Gemma and InternVL.",
        ],
        [
          "The predicted hardest light is not clearly harder",
          "Qwen +1.6 points (95% range +0.2 to +3.0), InternVL +1.3 (−0.4 to +2.9), Gemma −0.6 (−3.1 to +1.8).",
        ],
        ["Distance has no single pattern", "Far photos change most for Gemma and InternVL, and least for Qwen."],
        [
          "Models rarely agree on price",
          "The same price on 16 to 42% of relit photos, depending on the pair. Some photos show shelf tags.",
        ],
      ]
        .map(
          (c, i) =>
            `<div class="card" ${i ? `data-step="${i}"` : ""}><h3 style="font:400 34px/1.1 var(--ds)">${c[0]}</h3><p>${c[1]}</p></div>`,
        )
        .join("")}</div></div>`,
  );
  add(
    "Compare",
    "Read with care",
    () =>
      `${head("Compare", "Read these numbers with care")}<div class="bd"><div class="g3" style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;align-content:center">${["Text answers still need a person to mark them, because rewording counts as a change.", "11 of 32 yes or no questions have no usable answer, and the sheet has no shelf prices.", "Electronics is one product, so its result is that product alone.", 'Strong glare makes Duracell\'s "AAA" unreadable in the normal photo.', "18 Al Best versions were not made. Its photos and Almarai condensed milk are not pictured.", "75 key positions were placed by eye. Side light, cast shadow and lens flare were not run.", "One NVIDIA card replaced three AMD cards, and the wait after the pilot was skipped.", "InternVL's image-patch launch option was dropped; its own setting is the same."].map((x) => `<div class="card"><p style="color:var(--ink)">${x}</p></div>`).join("")}</div></div>`,
  );
};
/* ---------- 6. Navigation: build steps, slide changes, scaling, keyboard */
const steps = () => Math.max(0, ...[...$("sl").querySelectorAll("[data-step]")].map((e) => +e.dataset.step));
const ap = () => {
  $("sl")
    .querySelectorAll("[data-step]")
    .forEach((e) => {
      const was = e.classList.contains("off"),
        off = +e.dataset.step > sp;
      e.classList.toggle("off", off);
      if (was && !off)
        e.querySelectorAll(".bar i").forEach((b) => {
          b.style.animation = "none";
          void b.offsetWidth;
          b.style.animation = "";
        });
    });
  countUp($("sl"));
};
const show = (i, end) => {
  stop();
  si = Math.max(0, Math.min(SL.length - 1, i));
  const x = SL[si],
    o = $("sl"),
    n = o.cloneNode(false);
  n.innerHTML = x.h();
  o.replaceWith(n);
  sp = end || RM ? 99 : 0;
  sp = Math.min(sp, steps());
  ap();
  $("wh").textContent = x.sec + ": " + x.t;
  $("ct").textContent = `${si + 1} / ${SL.length}`;
  $("pg").style.width = (100 * (si + 1)) / SL.length + "%";
  x.run && x.run();
};
const nx = () => {
    if (sp < steps()) {
      sp++;
      ap();
    } else if (si < SL.length - 1) show(si + 1);
  },
  bk = () => {
    if (sp > 0 && steps()) {
      sp--;
      ap();
    } else if (si) show(si - 1, true);
  };
const fit = () => {
  const f = innerWidth < 760;
  $("vp").classList.toggle("flow1", f);
  if (f) return;
  const k = Math.min(innerWidth / 1600, innerHeight / 900);
  $("stage").style.transform =
    `translate(${(innerWidth - 1600 * k) / 2}px,${(innerHeight - 900 * k) / 2}px) scale(${k})`;
};
const over = () => {
  const o = $("ov");
  o.hidden = !o.hidden;
  if (!o.hidden)
    o.innerHTML = `<h2 style="font:400 40px var(--ds)">All slides</h2><div class="ovg">${SL.map((x, i) => `<button data-i="${i}" class="${i === si ? "cur" : ""}"><small>${i + 1} ${x.sec}</small>${x.t}</button>`).join("")}</div>`;
};
const mode = (e) => {
  stop();
  $("exp").hidden = !e;
  $("vp").hidden = e;
  document.body.style.overflow = e ? "" : "hidden";
  if (e) {
    scrollTo(0, 0);
    setPlay(!RM);
  } else {
    setPlay(false);
    show(si);
  }
};
const fs = () => {
    const f = document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen?.();
    f?.catch?.(() => {});
  },
  lite = () => document.documentElement.classList.toggle("light");
addEventListener("resize", fit);
document.addEventListener("keydown", (e) => {
  if ($("vp").hidden || /SELECT|INPUT/.test(e.target.tagName) || e.ctrlKey || e.metaKey || e.altKey) return;
  const k = e.key.toLowerCase();
  if (k === "escape") {
    $("ov").hidden = true;
    return;
  }
  if (k === "o") over();
  if (k === "f") fs();
  if (k === "l") lite();
  if (!$("ov").hidden) return;
  if (k === "arrowright" || k === "pagedown" || (k === " " && e.target.tagName !== "BUTTON")) {
    e.preventDefault();
    nx();
  }
  if (k === "arrowleft" || k === "pageup") {
    e.preventDefault();
    bk();
  }
  if (k === "home") show(0);
  if (k === "end") show(SL.length - 1);
});
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  const d = b.dataset;
  ({ bn: nx, bp: bk, bo: over, bl: lite, bf: fs, bx: () => mode(true), bb: () => mode(false) })[b.id]?.();
  if (d.i !== undefined && b.closest("#ov")) {
    $("ov").hidden = true;
    show(+d.i);
  }
  if (d.sec) show(SL.findIndex((x) => x.sec === d.sec));
  if (d.go) show(SL.findIndex((x) => x.t === LN[d.go]));
});

/* Start-up: load the summary, build both views, open the presentation. */
const start = async () => {
  X = await (await fetch("assets/answers/index.json")).json();
  S.p = "milk";
  S.lp = "milk";
  $("title-photo").innerHTML =
    X.lights.map((l, i) => `<img src="assets/lighting_examples/${l}.webp" alt="" class="${i ? "" : "on"}">`).join("") +
    '<div class="cap" id="hcap">Original light</div>';
  $("strip").innerHTML = X.lights
    .map((l, i) => `<button aria-label="${esc(ln(l))}" data-h="${i}" data-t="${esc(ln(l))}"></button>`)
    .join("");
  const hp = X.products.find((p) => p.id === HP),
    R = await load(HP);
  HR = hp.qs.map((q) => R.find((r) => r.p === 0 && r.q === q.id));
  const cc = HR.map((r) => MK.reduce((s, m) => s + [...r[m + "_c"]].filter((c) => c === "1").length, 0));
  const ex = hp.qs.map((q, i) => (["price", "yes_no", "rating_1_to_7"].includes(q.fmt) ? cc[i] : -1));
  HQ = ex.indexOf(Math.max(...ex));
  $("hq").innerHTML = hp.qs
    .map(
      (q, i) =>
        `<option value="${i}" ${i === HQ ? "selected" : ""}>${esc((q.goal ? q.goal + ": " : "") + q.text)} (${cc[i]} changes in 72)</option>`,
    )
    .join("");
  $("figs").innerHTML =
    MK.map((m) => {
      let a = [0, 0];
      X.lights.slice(1).forEach((l) => {
        const z = st(m, "all", "all", l, "all");
        a[0] += z[0];
        a[1] += z[1];
      });
      return `<div><b>${pct(a, 1)}</b><span class="dot" style="--c:var(--${m})"></span> ${M[m]} answers changed under any light; noise ${pct(nz(m, "all", "all", "all"), 1)}</div>`;
    }).join("") + "<div><b>81,960</b>answers in the full run</div>";
  const op = (ps) =>
    ps.map((p) => `<option value="${p.id}" ${p.id === S.lp ? "selected" : ""}>${esc(name(p))}</option>`).join("");
  $("lp").innerHTML = op(X.products.filter((p) => p.photos[0].img));
  $("cg").innerHTML = Object.entries(GN)
    .map(([k, v]) => `<option value="${k}">${v}</option>`)
    .join("");
  $("cd").innerHTML =
    '<option value="all">All photos</option>' +
    Object.entries(D)
      .map(([k, v]) => `<option value="${k}">${v}</option>`)
      .join("");
  showTitleLight();
  drawLights();
  drawGroup();
  drawCmp();
  drawProd();
  talk();
  fit();
  mode(false);
};
document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b) return;
  const d = b.dataset;
  if (d.h !== undefined) {
    hi = +d.h;
    setPlay(false);
    showTitleLight();
  }
  if (b.id === "play") setPlay(!timer);
  if (b.id === "prev" || b.id === "next") {
    hi = (hi + (b.id === "next" ? 1 : 24)) % 25;
    setPlay(false);
    showTitleLight();
  }
  if (d.lv) {
    S.lv = d.lv;
    drawLights();
  }
  if (d.m) {
    S.m = d.m;
    drawGroup();
    drawProd();
  }
  if (d.g) {
    S.g = d.g;
    drawGroup();
    drawProd();
  }
  if (d.l && !b.classList.contains("na")) {
    S.l = +d.l;
    drawProd();
  }
  if (b.id === "lprev" || b.id === "lnext") {
    S.l = ((S.l - 1 + (b.id === "lnext" ? 1 : 23)) % 24) + 1;
    drawProd();
  }
});
document.addEventListener("change", (e) => {
  const t = e.target,
    v = t.value;
  if (t.id === "hq") {
    HQ = +v;
    showTitleLight();
  }
  if (t.id === "lp") {
    S.lp = v;
    drawLights();
  }
  if (t.id === "ff") {
    S.f = v;
    drawGroup();
  }
  if (t.id === "ps") {
    S.p = v;
    drawProd();
  }
  if (t.id === "ls") {
    S.l = +v;
    drawProd();
  }
  if (t.id === "cg" || t.id === "cd") drawCmp();
});
document.addEventListener("pointermove", (e) => {
  const t = e.target.closest?.("[data-t]"),
    b = $("tip");
  if (!t || !t.dataset.t) {
    b.hidden = true;
    return;
  }
  b.textContent = t.dataset.t;
  b.hidden = false;
  b.style.left = Math.min(e.clientX + 14, innerWidth - 290) + "px";
  b.style.top = e.clientY + 16 + "px";
});
start().catch((e) => {
  $("sl").textContent = $("hans").textContent = "The results could not be loaded: " + e.message;
});
