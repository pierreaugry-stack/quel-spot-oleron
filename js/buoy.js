"use strict";
/* Fiche d'une bouée houlographe dans l'onglet Direct (Candhis ou Météo-France Gascogne) :
   carte « derniers relevés », bascule Graphique / Tableau, onglets Vagues, Période, Énergie, Vent,
   lecture bouée / prévision sous le curseur et durées 6 h à 7 jours. */

const B = { view: "chart", v: "hs", cur: null, chart: null };
const B_RANGES = [[6, "6 h"], [12, "12 h"], [24, "24 h"], [48, "48 h"], [168, "7 j"]];
const RHO = 1025;

/* énergie d'une longueur d'onde par mètre de crête (kJ) : ρ g H² / 8 × g T² / 2π */
const waveEnergy = (h, t) => h == null || t == null ? null : RHO * G * G * h * h * t * t / (16 * Math.PI) / 1000;
/* classe de couleur de hauteur (0 à 6) */
const hsClass = h => h == null ? "" : "hs" + (h < 0.5 ? 0 : h < 1 ? 1 : h < 1.5 ? 2 : h < 2 ? 3 : h < 2.5 ? 4 : h < 3.5 ? 5 : 6);
const enClass = e => e == null ? "" : hsClass(Math.sqrt(e / 125.6));  // même échelle que la hauteur à 8 s
const kt = kmh => kmh == null ? null : kmh / 1.852;
const dayTime = t => new Date(t).toLocaleString("fr-FR", { weekday: "short", day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit", timeZone: "Europe/Paris" });
const dayKey = t => new Date(t).toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", timeZone: "Europe/Paris" });

/* série normalisée d'une bouée : hs, hmax, per (période moyenne ou H1/3), tp, dir, sst, ws (km/h), wd */
function buoySeries(b) {
  return b.series.filter(r => r.hs != null).map(r => ({ t: +new Date(r.t), hs: r.hs, hmax: r.hmax, per: r.tm ?? r.th ?? r.tp, tp: r.tp, dir: r.dir, sst: r.sst, ws: r.ws, wd: r.wd, air: r.air }));
}
function buoyFcSeries(fc) {
  return fc ? fc.time.map((t, k) => ({ t: +new Date(t + ":00Z"), hs: fc.wave_height[k], per: fc.wave_period?.[k], dir: fc.wave_direction?.[k] })).filter(r => r.hs != null) : [];
}
function near(arr, t, tol = 1.5 * H) {
  let b = null; for (const p of arr || []) if (!b || Math.abs(p.t - t) < Math.abs(b.t - t)) b = p;
  return b && Math.abs(b.t - t) <= tol ? b : null;
}
/* accord prévision / mesure sur 24 h, en % */
function fcAgreement(s) {
  const errs = s.series.filter(p => p.t > Date.now() - 24 * H).map(p => { const f = near(s.fc, p.t, 0.6 * H); return f ? Math.abs(p.hs - f.hs) / Math.max(0.5, p.hs) : null; }).filter(x => x != null);
  return errs.length >= 3 ? Math.round(clamp(100 * (1 - mean(errs)), 0, 100)) : null;
}

/* valeur affichée par onglet */
const B_VARS = {
  hs: { label: "Vagues", unit: "m", obs: p => p.hs, fc: p => p.hs, n: 1 },
  per: { label: "Période", unit: "s", obs: p => p.per, fc: p => p.per, n: 1 },
  en: { label: "Énergie", unit: "kJ", obs: p => waveEnergy(p.hs, p.per), fc: p => waveEnergy(p.hs, p.per), n: 0 },
  wind: { label: "Vent", unit: "nds", obs: p => kt(p.ws), fc: () => null, n: 0 }
};

function renderBuoy(s) {
  const hasWind = s.series.some(p => p.ws != null);
  if (B.v === "wind" && !hasWind) B.v = "hs";
  let r = D.range.houle; if (!B_RANGES.some(([x]) => x === r)) r = 24;
  const l = s.last;
  const dirOf = p => p?.dir != null ? { d: p.dir, model: false } : (() => { const f = near(s.fc, p?.t ?? Date.now()); return f?.dir != null ? { d: f.dir, model: true } : null; })();
  const ld = dirOf(l), en = waveEnergy(l?.hs, l?.per), agr = fcAgreement(s);
  const perLabel = s.net === "mf" ? "Période moy." : "Période H1/3";

  const hero = l && !s.off ? `
    <div class="bhero ${hsClass(l.hs)}">
      <div class="bhtop"><span class="m">${ago(s.age)}</span>
        <div class="bchips">
          ${l.ws != null ? `<span class="bchip" title="Vent mesuré à la bouée">${arrow(l.wd)} ${fmt(kt(l.ws), 0)} nds ${card(l.wd)}</span>` : ""}
          ${l.sst != null ? `<span class="bchip" title="Température de l'eau">${fmt(l.sst)} °C</span>` : ""}
          ${agr != null ? `<span class="bchip" title="Accord entre la prévision MFWAM et la mesure sur les dernières 24 h">Prév. ${agr} %</span>` : ""}
        </div></div>
      <div class="bbig"><div><span class="blab">Hauteur significative</span><b>${fmt(l.hs)}<small>m</small></b></div>
        <div><span class="blab">${perLabel}</span><b>${fmt(l.per)}<small>s</small></b></div></div>
      <div class="bsub">
        <div><span class="blab">Hauteur max.</span><b>${l.hmax != null ? fmt(l.hmax) + " m" : "—"}</b></div>
        <div><span class="blab">Direction</span><b>${ld ? card(ld.d) : "—"}</b>${ld ? `<small>${Math.round(ld.d)}°${ld.model ? " · prévue" : ""}</small>` : ""}</div>
        <div><span class="blab">Énergie</span><b>${en != null ? fmt(en, 0) + " kJ" : "—"}</b></div>
      </div>
    </div>` : `<p class="m">${s.key === "b01704" ? "La bouée la plus proche d'Oléron ne transmet plus depuis le 18 avril 2026. Elle reprendra ici automatiquement." : "Pas de mesure récente."}</p>`;

  const toggle = `<div class="seg" role="group" aria-label="Affichage">
      <button type="button" data-bview="chart" aria-pressed="${B.view === "chart"}">Graphique</button>
      <button type="button" data-bview="table" aria-pressed="${B.view === "table"}">Tableau</button></div>`;
  const ranges = `<div class="seg wide" role="group" aria-label="Période affichée">${B_RANGES.map(([x, t]) => `<button type="button" data-drange="${x}" aria-pressed="${x === r}">${t}</button>`).join("")}</div>`;
  let body = "";
  if (!s.off) {
    if (B.view === "chart") {
      const tabs = `<div class="seg wide" role="tablist" aria-label="Mesure">${Object.entries(B_VARS).filter(([k]) => k !== "wind" || hasWind).map(([k, v]) => `<button type="button" role="tab" data-bvar="${k}" aria-pressed="${k === B.v}">${v.label}</button>`).join("")}</div>`;
      body = tabs + `<div class="bread" id="bread"></div>` + buoyChart(s, r) + ranges
        + legend([["var(--obs)", B.v === "wind" ? "vent mesuré à la bouée" : "mesure de la bouée"], ...(B.v === "wind" ? [] : [["var(--fc)", "prévision MFWAM", true]])]);
    } else body = ranges + buoyTable(s, r, dirOf);
  }
  $("#ddetail").innerHTML = `<div class="dhead"><h2>${esc(s.name)}</h2><span class="tag">${s.off ? "muette" : "en direct"}</span></div>
    <div class="m">${esc(s.src)} · ${l ? "dernière mesure " + ago(s.age) : "aucune mesure"}</div>
    <h3 class="bh3">Derniers relevés</h3>${hero}${s.off ? "" : toggle}${body}`;
  if (B.view === "chart" && !s.off) readout(B.cur && B.cur >= B.chart?.x0 && B.cur <= B.chart?.x1 ? B.cur : l?.t);
}

/* ---------- graphe ---------- */
function buoyChart(s, r) {
  const V = B_VARS[B.v], w = 760, h = 250, L = 10, Rr = 44, T = 14, Bt = 26;
  const ahead = B.v === "wind" ? 0 : Math.min(24, r / 2) * H, x0 = Date.now() - r * H, x1 = Date.now() + ahead;
  const obs = s.series.filter(p => p.t >= x0).map(p => ({ x: p.t, y: V.obs(p), p })).filter(q => q.y != null);
  const fc = (s.fc || []).filter(p => p.t >= x0 && p.t <= x1).map(p => ({ x: p.t, y: V.fc(p), p })).filter(q => q.y != null);
  const ys = [...obs, ...fc].map(q => q.y);
  B.chart = null;
  if (ys.length < 2) return `<p class="m">Pas assez de mesures sur cette période.</p>`;
  const hi = Math.max(...ys), step = niceStep(hi / 4 || 1), y1 = Math.ceil(hi * 1.12 / step) * step || step;
  const X = x => L + (x - x0) / (x1 - x0) * (w - L - Rr), Y = y => T + (1 - y / y1) * (h - T - Bt);
  let svg = `<svg class="bc bchart" viewBox="0 0 ${w} ${h}" role="img" aria-label="${V.label} mesurées et prévues">`;
  for (let v = 0; v <= y1 + 1e-9; v += step) svg += `<line x1="${L}" x2="${w - Rr}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--grid)"/><text x="${w - Rr + 6}" y="${Y(v) + 4}" class="ax">${fmt(v, step < 1 ? 1 : 0)}${v === 0 ? "" : " " + V.unit}</text>`;
  const span = x1 - x0, tick = span <= 8 * H ? H : span <= 14 * H ? 2 * H : span <= 40 * H ? 4 * H : span <= 80 * H ? 12 * H : 24 * H;
  for (let t = Math.ceil(x0 / tick) * tick; t <= x1; t += tick) svg += `<text x="${X(t)}" y="${h - 8}" text-anchor="middle" class="ax">${tick >= 24 * H ? new Date(t).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", timeZone: "Europe/Paris" }) : hhmm(t)}</text>`;
  if (obs.length > 1) {
    const d = obs.map((q, i) => `${i ? "L" : "M"}${X(q.x).toFixed(1)},${Y(q.y).toFixed(1)}`).join("");
    svg += `<path d="${d}L${X(obs[obs.length - 1].x).toFixed(1)},${Y(0)}L${X(obs[0].x).toFixed(1)},${Y(0)}Z" fill="var(--obs)" opacity=".08"/>`;
    svg += `<path d="${d}" fill="none" stroke="var(--obs)" stroke-width="2.6" stroke-linejoin="round"/>`;
  }
  if (fc.length > 1) svg += `<path d="${fc.map((q, i) => `${i ? "L" : "M"}${X(q.x).toFixed(1)},${Y(q.y).toFixed(1)}`).join("")}" fill="none" stroke="var(--fc)" stroke-width="2" stroke-dasharray="7 5"/>`;
  const nx = X(Date.now()); if (ahead) svg += `<line x1="${nx}" x2="${nx}" y1="${T}" y2="${h - Bt}" stroke="var(--muted)" stroke-dasharray="2 3"/>`;
  svg += `<g class="bcur" visibility="hidden"><line y1="${T}" y2="${h - Bt}" stroke="var(--accent)" stroke-width="2"/><circle r="5" fill="var(--accent)" stroke="var(--panel)" stroke-width="2"/></g>`;
  svg += `<rect class="hit" x="${L}" y="0" width="${w - L - Rr}" height="${h}" fill="transparent"/></svg>`;
  B.chart = { obs, fc, X, Y, x0, x1, L, Rr, w, s };
  return svg;
}
function readout(t) {
  const c = B.chart, el = $("#bread"); if (!c || !el || t == null) return;
  t = clamp(t, c.x0, c.x1); B.cur = t;
  const V = B_VARS[B.v], o = near(c.obs.map(q => ({ ...q, t: q.x })), t, 0.75 * H), f = near(c.fc.map(q => ({ ...q, t: q.x })), t, 0.75 * H);
  const val = (q, isObs) => {
    if (!q) return `<b class="none">—</b>`;
    const d = B.v === "hs" ? (isObs ? q.p.dir ?? near(c.s.fc, q.x)?.dir : q.p.dir) : B.v === "wind" ? q.p.wd : null;
    return `<b>${fmt(q.y, V.n)} ${V.unit}${d != null ? ` · ${Math.round(d)}° ${arrow(d)}` : ""}</b>`;
  };
  el.innerHTML = `<div class="m">${dayTime(o?.x ?? f?.x ?? t)}</div>
    <div class="bcols"><div><span class="blab"><i class="dot"></i>Bouée</span>${val(o, true)}</div>
    ${B.v === "wind" ? "" : `<div><span class="blab"><i class="dot fc"></i>Prévision</span>${val(f, false)}</div>`}</div>`;
  const svg = $(".bchart"), g = svg?.querySelector(".bcur"); if (!g) return;
  const q = o || f, x = c.X(q ? q.x : t);
  g.setAttribute("visibility", "visible");
  g.querySelector("line").setAttribute("x1", x); g.querySelector("line").setAttribute("x2", x);
  const ci = g.querySelector("circle"); if (q) { ci.setAttribute("cx", x); ci.setAttribute("cy", c.Y(q.y)); ci.setAttribute("visibility", "visible"); } else ci.setAttribute("visibility", "hidden");
}
function chartPointer(e) {
  const svg = e.target.closest?.(".bchart"); if (!svg || !B.chart) return;
  const c = B.chart, r = svg.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * c.w;
  readout(c.x0 + (x - c.L) / (c.w - c.L - c.Rr) * (c.x1 - c.x0));
}
document.addEventListener("pointermove", chartPointer);
document.addEventListener("pointerdown", chartPointer);

/* ---------- tableau ---------- */
function buoyTable(s, r, dirOf) {
  const from = Date.now() - r * H;
  const rows = s.series.filter(p => p.t >= from && new Date(p.t).getUTCMinutes() === 0).reverse();
  if (!rows.length) return `<p class="m">Pas de mesure sur cette période.</p>`;
  const hasMax = rows.some(p => p.hmax != null), hasWind = rows.some(p => p.ws != null);
  let day = null, html = "";
  rows.forEach(p => {
    const k = dayKey(p.t);
    if (k !== day) { day = k; html += `<tr class="bday"><th colspan="9" scope="rowgroup">${esc(k)}</th></tr>`; }
    const e = waveEnergy(p.hs, p.per), d = dirOf(p), f = near(s.fc, p.t, 0.6 * H);
    html += `<tr><th scope="row">${hhmm(p.t)}</th><td class="hs ${hsClass(p.hs)}">${fmt(p.hs)}</td>${hasMax ? `<td>${fmt(p.hmax)}</td>` : ""}<td>${fmt(p.per)}</td>
      <td><i class="edot ${enClass(e)}"></i>${fmt(e, 0)}</td>
      <td class="dir${d?.model ? " model" : ""}" ${d?.model ? 'title="Direction prévue par le modèle : la mesure arrive avec un jour de retard"' : ""}>${d ? `${Math.round(d.d)}°<small>${card(d.d)}${d.model ? "*" : ""}</small>` : "–"}</td>
      ${hasWind ? `<td>${p.ws != null ? `${fmt(kt(p.ws), 0)}<small>${card(p.wd)}</small>` : "–"}</td>` : ""}
      <td class="fc">${f ? fmt(f.hs) : "–"}</td></tr>`;
  });
  return `<div class="btable" tabindex="0" role="region" aria-label="Mesures heure par heure"><table>
    <thead><tr><th scope="col">Heure</th><th scope="col">Hs<small>m</small></th>${hasMax ? `<th scope="col">Hmax<small>m</small></th>` : ""}<th scope="col">Pér.<small>s</small></th><th scope="col">Éner.<small>kJ</small></th><th scope="col">Dir.</th>${hasWind ? `<th scope="col">Vent<small>nds</small></th>` : ""}<th scope="col" title="Hauteur prévue par le modèle MFWAM">Prév.<small>m</small></th></tr></thead>
    <tbody>${html}</tbody></table></div>${rows.some(p => dirOf(p)?.model) ? `<p class="m">* direction prévue par le modèle : la direction mesurée n'est publiée qu'une fois par jour par Météo-France.</p>` : ""}`;
}

document.addEventListener("click", e => {
  const v = e.target.closest("[data-bview]"); if (v) { B.view = v.dataset.bview; renderDirect(); return; }
  const k = e.target.closest("[data-bvar]"); if (k) { B.v = k.dataset.bvar; renderDirect(); return; }
  if (e.target.closest("[data-drange],[data-dst],[data-dcat]")) B.cur = null;  // curseur remis sur la dernière mesure
});
