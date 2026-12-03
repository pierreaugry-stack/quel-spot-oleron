"use strict";
/* Fiche d'une station de vent dans l'onglet Direct (anémomètres Météo-France, balises OpenWindMap),
   sur le modèle de la fiche bouée : carte « derniers relevés » avec rose des vents (aiguille rouge
   sur la direction d'où vient le vent), Graphique / Tableau, onglets Vent, Rafales, Direction,
   lecture mesure / prévision AROME sous le curseur, durées 3 h à 24 h. Unité au choix : nœuds ou km/h. */

const W = { view: "chart", v: "wind", unit: (() => { try { return localStorage.getItem("windUnit") || "kt"; } catch (e) { return "kt"; } })() };
const W_RANGES = [[3, "3 h"], [6, "6 h"], [12, "12 h"], [24, "24 h"]];
const W_LAB = ["Mesure", "AROME"];
/* vitesse (km/h dans les données) dans l'unité choisie */
const wv = kmh => kmh == null ? null : W.unit === "kmh" ? kmh : kmh / 1.852;
const wu = () => W.unit === "kmh" ? "km/h" : "nds";
const wAlt = kmh => kmh == null ? "" : W.unit === "kmh" ? `${fmt(kmh / 1.852, 0)} nds` : `${fmt(kmh, 0)} km/h`;
function windVars() {
  const u = wu();
  return {
    wind: { label: "Vent", unit: u, n: 0, labels: W_LAB, obs: p => wv(p.v), obs2: p => wv(p.g), fc: p => wv(p.v), dirObs: p => p.d, dirFc: p => p.d },
    gust: { label: "Rafales", unit: u, n: 0, labels: W_LAB, obs: p => wv(p.g), fc: p => wv(p.g) },
    dir: { label: "Direction", unit: "°", n: 0, labels: W_LAB, dir: true, obs: p => p.d, fc: p => p.d }
  };
}
/* couleur selon la force du vent en nœuds : mêmes teintes que la houle */
const windClass = k => k == null ? "" : "hs" + (k < 5 ? 0 : k < 10 ? 1 : k < 15 ? 2 : k < 20 ? 3 : k < 25 ? 4 : k < 35 ? 5 : 6);
const BEAUFORT = [1, 3, 6, 10, 16, 21, 27, 33, 40, 47, 55, 63];
const beaufort = k => k == null ? null : BEAUFORT.findIndex(x => k < x) === -1 ? 12 : BEAUFORT.findIndex(x => k < x);

/* accord prévision / mesure du vent moyen sur 24 h, en % */
function windAgreement(s) {
  const errs = s.series.filter(p => p.t > Date.now() - 24 * H && p.v != null).map(p => { const f = near(s.fc, p.t, 0.2 * H); return f?.v != null ? Math.abs(p.v - f.v) / Math.max(10, p.v) : null; }).filter(x => x != null);
  return errs.length >= 3 ? Math.round(clamp(100 * (1 - mean(errs)), 0, 100)) : null;
}

/* rose des vents : couronne graduée (degrés en rouge tous les 45°), points cardinaux,
   aiguille rouge posée sur la direction d'où vient le vent, vitesse et angle au centre */
function windDial(d, speed, unit) {
  const C = 100, pol = (a, r) => [C + r * Math.sin(a * Math.PI / 180), C - r * Math.cos(a * Math.PI / 180)];
  let s = `<svg class="wdial" viewBox="0 0 200 200" role="img" aria-label="${d != null ? `Vent de ${card(d)}, ${Math.round(d)} degrés` : "Direction inconnue"}, ${fmt(speed, 0)} ${unit}">
    <circle cx="${C}" cy="${C}" r="97" class="wd-ring"/><circle cx="${C}" cy="${C}" r="75" class="wd-in"/>`;
  for (let a = 0; a < 360; a += 11.25) {
    if (a % 45 === 0) {
      const [x, y] = pol(a, 86);
      s += `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" class="wd-deg" transform="rotate(${a} ${x.toFixed(1)} ${y.toFixed(1)})">${a}</text>`;
    } else {
      const [x1, y1] = pol(a, 92), [x2, y2] = pol(a, 81);
      s += `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" class="wd-tick"/>`;
    }
  }
  ["N", "NE", "E", "SE", "S", "SO", "O", "NO"].forEach((t, i) => {
    const a = i * 45, [x, y] = pol(a, 64);
    s += `<text x="${x.toFixed(1)}" y="${y.toFixed(1)}" class="wd-card" transform="rotate(${a} ${x.toFixed(1)} ${y.toFixed(1)})">${t}</text>`;
  });
  if (d != null) s += `<path class="wd-needle" d="M${C - 10},${C - 77} L${C + 10},${C - 77} L${C},${C - 57} Z" transform="rotate(${Math.round(d)} ${C} ${C})"/>`;
  s += `<text x="${C}" y="${C - 4}" class="wd-speed">${fmt(speed, 0)}<tspan class="wd-unit" dx="3">${unit}</tspan></text>
    <line x1="${C - 36}" x2="${C + 36}" y1="${C + 6}" y2="${C + 6}" class="wd-bar"/>
    <text x="${C}" y="${C + 33}" class="wd-angle">${d != null ? Math.round(d) + "°" : "–"}</text></svg>`;
  return s;
}

function renderWind(s) {
  const VARS = windVars(); if (!VARS[W.v]) W.v = "wind";
  let r = D.range.vent; if (!W_RANGES.some(([x]) => x === r)) r = 12;
  const l = s.last, f = near(s.fc, Date.now()), agr = windAgreement(s), u = wu();
  const lastH = s.series.filter(p => p.t > Date.now() - H);
  const gmax = Math.max(...lastH.map(p => p.g ?? p.v).filter(x => x != null)), avgH = mean(lastH.map(p => p.v));
  const mf = s.key.startsWith("mf");
  const units = `<div class="seg mini" role="group" aria-label="Unité du vent"><button type="button" data-wunit="kt" aria-pressed="${W.unit === "kt"}">nds</button><button type="button" data-wunit="kmh" aria-pressed="${W.unit === "kmh"}">km/h</button></div>`;
  const hero = l && !s.off ? `
    <div class="bhero ${windClass(kt(l.v))}">
      <div class="bhtop"><span class="m">${ago(s.age)}</span>
        <div class="bchips">
          <span class="bchip" title="Échelle de Beaufort">Force ${beaufort(kt(l.v))}</span>
          ${l.temp != null ? `<span class="bchip" title="Température de l'air">${fmt(l.temp)} °C</span>` : ""}
          ${agr != null ? `<span class="bchip" title="Accord entre la prévision AROME et le vent mesuré sur les dernières 24 h">Prév. ${agr} %</span>` : ""}
          ${units}
        </div></div>
      <div class="wgrid">
        <div class="wstats">
          <div><span class="blab">Vitesse max</span><b>${fmt(wv(l.g), 0)}<small>${u}</small></b><span class="m">rafale · ${wAlt(l.g)}</span></div>
          <div><span class="blab">Vitesse moyenne</span><b>${fmt(wv(avgH ?? l.v), 0)}<small>${u}</small></b><span class="m">sur la dernière heure</span></div>
          <p class="m wnote">${mf ? "Météo-France, toutes les 6 min · moyenne et rafale sur 10 min" : "Dernière mesure de la balise"}</p>
        </div>
        ${windDial(l.d, wv(l.v), u)}
      </div>
      <div class="bsub">
        <div><span class="blab">Direction</span><b>${l.d != null ? card(l.d) : "—"}</b>${l.d != null ? `<small>${Math.round(l.d)}°</small>` : ""}</div>
        <div><span class="blab">Raf. max</span><b>${isFinite(gmax) ? fmt(wv(gmax), 0) + " " + u : "—"}</b><small>sur 1 h</small></div>
        <div><span class="blab">AROME</span><b>${f?.v != null ? fmt(wv(f.v), 0) + " " + u : "—"}</b>${f?.d != null ? `<small>${card(f.d)} · raf. ${fmt(wv(f.g), 0)}</small>` : ""}</div>
      </div>
    </div>` : `<p class="m">${l ? "Station muette depuis " + ago(s.age).replace("il y a ", "") + "." : "Aucune mesure."}</p>`;

  let body = "";
  if (!s.off) {
    if (W.view === "chart") {
      const ahead = Math.min(12, r / 2) * H, V = VARS[W.v];
      body = segTabs("wvar", VARS, W.v) + `<div class="bread" id="bread"></div>` + liveChart(s, V, Date.now() - r * H, Date.now() + ahead) + segRanges(W_RANGES, r)
        + legend(W.v === "wind" ? [["var(--obs)", "vent moyen mesuré"], ["var(--obs2)", "rafales mesurées"], ["var(--fc)", "vent moyen AROME HD", true]]
          : [["var(--obs)", W.v === "gust" ? "rafales mesurées" : "direction mesurée"], ["var(--fc)", W.v === "gust" ? "rafales AROME HD" : "direction AROME HD", true]]);
    } else body = segRanges(W_RANGES, r) + windTable(s, r);
  }
  $("#ddetail").innerHTML = `<div class="dhead"><h2>${esc(s.name)}</h2><span class="tag">${s.off ? "muette" : "en direct"}</span></div>
    <div class="m">${esc(s.src)} · ${l ? "dernière mesure " + ago(s.age) : "aucune mesure"}</div>
    <h3 class="bh3">Derniers relevés</h3>${hero}${s.off ? "" : segToggle("wview", W.view)}${body}`;
  if (W.view === "chart" && !s.off) readout(B.cur && B.cur >= B.chart?.x0 && B.cur <= B.chart?.x1 ? B.cur : l?.t);
}

/* tableau au pas de 30 min (la mesure la plus proche de chaque demi-heure) */
function windTable(s, r) {
  const step = r <= 3 ? H / 6 : H / 2, rows = [], u = wu();
  for (let t = Math.floor(Date.now() / step) * step; t >= Date.now() - r * H; t -= step) { const p = near(s.series, t, step / 2); if (p && rows[rows.length - 1] !== p) rows.push(p); }
  if (!rows.length) return `<p class="m">Pas de mesure sur cette période.</p>`;
  const hasT = rows.some(p => p.temp != null);
  let day = null, html = "";
  rows.forEach(p => {
    const k = dayKey(p.t);
    if (k !== day) { day = k; html += `<tr class="bday"><th colspan="7" scope="rowgroup">${esc(k)}</th></tr>`; }
    const f = near(s.fc, p.t, 0.6 * H);
    html += `<tr><th scope="row">${hhmm(p.t)}</th><td class="hs ${windClass(kt(p.v))}">${fmt(wv(p.v), 0)}</td><td>${fmt(wv(p.g), 0)}</td>
      <td class="dir">${p.d != null ? `${arrow(p.d)} ${Math.round(p.d)}°<small>${card(p.d)}</small>` : "–"}</td>
      ${hasT ? `<td>${fmt(p.temp)}</td>` : ""}
      <td class="fc">${f?.v != null ? `${fmt(wv(f.v), 0)}<small>${card(f.d)} · ${fmt(wv(f.g), 0)}</small>` : "–"}</td></tr>`;
  });
  return `<div class="btable" tabindex="0" role="region" aria-label="Mesures de vent"><table>
    <thead><tr><th scope="col">Heure</th><th scope="col">Moy.<small>${u}</small></th><th scope="col">Raf.<small>${u}</small></th><th scope="col">Dir.</th>${hasT ? `<th scope="col">Air<small>°C</small></th>` : ""}<th scope="col" title="Vent moyen, direction et rafales prévus par AROME HD">AROME<small>${u}</small></th></tr></thead>
    <tbody>${html}</tbody></table></div>`;
}

document.addEventListener("click", e => {
  const v = e.target.closest("[data-wview]"); if (v) { W.view = v.dataset.wview; renderDirect(); return; }
  const k = e.target.closest("[data-wvar]"); if (k) { W.v = k.dataset.wvar; renderDirect(); return; }
  const u = e.target.closest("[data-wunit]"); if (u) { W.unit = u.dataset.wunit; try { localStorage.setItem("windUnit", W.unit); } catch (err) {} renderDirect(); }
});
