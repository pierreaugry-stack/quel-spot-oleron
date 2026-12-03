"use strict";
/* Fiche d'une station de vent dans l'onglet Direct (anémomètres Météo-France, balises OpenWindMap),
   sur le modèle de la fiche bouée : carte « derniers relevés », Graphique / Tableau, onglets
   Vent, Rafales, Direction, lecture mesure / prévision AROME sous le curseur, durées 3 h à 24 h. */

const W = { view: "chart", v: "wind" };
const W_RANGES = [[3, "3 h"], [6, "6 h"], [12, "12 h"], [24, "24 h"]];
const W_LAB = ["Mesure", "AROME"];
const W_VARS = {
  wind: { label: "Vent", unit: "nds", n: 0, labels: W_LAB, obs: p => kt(p.v), obs2: p => kt(p.g), fc: p => kt(p.v), dirObs: p => p.d, dirFc: p => p.d },
  gust: { label: "Rafales", unit: "nds", n: 0, labels: W_LAB, obs: p => kt(p.g), fc: p => kt(p.g) },
  dir: { label: "Direction", unit: "°", n: 0, labels: W_LAB, dir: true, obs: p => p.d, fc: p => p.d }
};
/* couleur selon la force du vent en nœuds : mêmes teintes que la houle */
const windClass = k => k == null ? "" : "hs" + (k < 5 ? 0 : k < 10 ? 1 : k < 15 ? 2 : k < 20 ? 3 : k < 25 ? 4 : k < 35 ? 5 : 6);
const BEAUFORT = [1, 3, 6, 10, 16, 21, 27, 33, 40, 47, 55, 63];
const beaufort = k => k == null ? null : BEAUFORT.findIndex(x => k < x) === -1 ? 12 : BEAUFORT.findIndex(x => k < x);

/* accord prévision / mesure du vent moyen sur 24 h, en % */
function windAgreement(s) {
  const errs = s.series.filter(p => p.t > Date.now() - 24 * H && p.v != null).map(p => { const f = near(s.fc, p.t, 0.2 * H); return f?.v != null ? Math.abs(p.v - f.v) / Math.max(10, p.v) : null; }).filter(x => x != null);
  return errs.length >= 3 ? Math.round(clamp(100 * (1 - mean(errs)), 0, 100)) : null;
}

function renderWind(s) {
  if (!W_VARS[W.v]) W.v = "wind";
  let r = D.range.vent; if (!W_RANGES.some(([x]) => x === r)) r = 12;
  const l = s.last, f = near(s.fc, Date.now()), agr = windAgreement(s);
  const lastH = s.series.filter(p => p.t > Date.now() - H);
  const gmax = Math.max(...lastH.map(p => p.g ?? p.v).filter(x => x != null));
  const hero = l && !s.off ? `
    <div class="bhero ${windClass(kt(l.v))}">
      <div class="bhtop"><span class="m">${ago(s.age)}</span>
        <div class="bchips">
          <span class="bchip" title="Échelle de Beaufort">Force ${beaufort(kt(l.v))}</span>
          ${l.temp != null ? `<span class="bchip" title="Température de l'air">${fmt(l.temp)} °C</span>` : ""}
          ${agr != null ? `<span class="bchip" title="Accord entre la prévision AROME et le vent mesuré sur les dernières 24 h">Prév. ${agr} %</span>` : ""}
        </div></div>
      <div class="bbig"><div><span class="blab">Vent moyen</span><b>${fmt(kt(l.v), 0)}<small>nds</small></b><span class="m">${fmt(l.v, 0)} km/h</span></div>
        <div><span class="blab">Rafales</span><b>${fmt(kt(l.g), 0)}<small>nds</small></b><span class="m">${fmt(l.g, 0)} km/h</span></div></div>
      <div class="bsub">
        <div><span class="blab">Direction</span><b>${l.d != null ? `${arrow(l.d)} ${card(l.d)}` : "—"}</b>${l.d != null ? `<small>${Math.round(l.d)}°</small>` : ""}</div>
        <div><span class="blab">Raf. max</span><b>${isFinite(gmax) ? fmt(kt(gmax), 0) + " nds" : "—"}</b><small>sur 1 h</small></div>
        <div><span class="blab">AROME</span><b>${f?.v != null ? fmt(kt(f.v), 0) + " nds" : "—"}</b>${f?.d != null ? `<small>${card(f.d)} · ${fmt(kt(f.g), 0)} raf.</small>` : ""}</div>
      </div>
    </div>` : `<p class="m">${l ? "Station muette depuis " + ago(s.age).replace("il y a ", "") + "." : "Aucune mesure."}</p>`;

  let body = "";
  if (!s.off) {
    if (W.view === "chart") {
      const ahead = Math.min(12, r / 2) * H, V = W_VARS[W.v];
      body = segTabs("wvar", W_VARS, W.v) + `<div class="bread" id="bread"></div>` + liveChart(s, V, Date.now() - r * H, Date.now() + ahead) + segRanges(W_RANGES, r)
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
  const step = r <= 3 ? H / 6 : H / 2, rows = [];
  for (let t = Math.floor(Date.now() / step) * step; t >= Date.now() - r * H; t -= step) { const p = near(s.series, t, step / 2); if (p && rows[rows.length - 1] !== p) rows.push(p); }
  if (!rows.length) return `<p class="m">Pas de mesure sur cette période.</p>`;
  const hasT = rows.some(p => p.temp != null);
  let day = null, html = "";
  rows.forEach(p => {
    const k = dayKey(p.t);
    if (k !== day) { day = k; html += `<tr class="bday"><th colspan="7" scope="rowgroup">${esc(k)}</th></tr>`; }
    const f = near(s.fc, p.t, 0.6 * H);
    html += `<tr><th scope="row">${hhmm(p.t)}</th><td class="hs ${windClass(kt(p.v))}">${fmt(kt(p.v), 0)}</td><td>${fmt(kt(p.g), 0)}</td>
      <td class="dir">${p.d != null ? `${arrow(p.d)} ${Math.round(p.d)}°<small>${card(p.d)}</small>` : "–"}</td>
      ${hasT ? `<td>${fmt(p.temp)}</td>` : ""}
      <td class="fc">${f?.v != null ? `${fmt(kt(f.v), 0)}<small>${card(f.d)} · ${fmt(kt(f.g), 0)}</small>` : "–"}</td></tr>`;
  });
  return `<div class="btable" tabindex="0" role="region" aria-label="Mesures de vent"><table>
    <thead><tr><th scope="col">Heure</th><th scope="col">Moy.<small>nds</small></th><th scope="col">Raf.<small>nds</small></th><th scope="col">Dir.</th>${hasT ? `<th scope="col">Air<small>°C</small></th>` : ""}<th scope="col" title="Vent moyen, direction et rafales prévus par AROME HD">AROME<small>nds</small></th></tr></thead>
    <tbody>${html}</tbody></table></div>`;
}

document.addEventListener("click", e => {
  const v = e.target.closest("[data-wview]"); if (v) { W.view = v.dataset.wview; renderDirect(); return; }
  const k = e.target.closest("[data-wvar]"); if (k) { W.v = k.dataset.wvar; renderDirect(); }
});
