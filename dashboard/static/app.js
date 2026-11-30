/* Static dashboard. Numbers from window.DATA (dashboard/build_static.py, from results/ through
 * dashboard/data.py); Klobuchar curve from dashboard/static/klob.js (checked against Python). */
(function () {
  "use strict";
  var D = window.DATA, K = window.Klob;
  var COL = { persistence: "#257de0", climatology: "#00b894", klobuchar: "#f47230", blend: "#6a4ce2" };
  var ORDER = ["persistence", "climatology", "klobuchar", "blend"];
  function $(s) { return document.querySelector(s); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function md(s) { return esc(s).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>"); }
  function f2(v) { return Number(v).toFixed(2); }
  function pct(v) { return (v > 0 ? "+" : "") + Math.round(100 * v) + "%"; }
  function src() {
    var seen = [];
    Array.prototype.forEach.call(arguments, function (it) {
      var l = typeof it === "string" ? "<code>" + esc(it) + "</code>" : "<code>" + esc(it.source) + "</code> &rarr; <code>" + esc(it.path) + "</code>";
      if (seen.indexOf(l) < 0) seen.push(l);
    });
    return '<div class="src">Source: ' + seen.join("; ") + "</div>";
  }
  function legend(items) {
    return '<div class="legend">' + items.map(function (i) { return '<span><i style="background:' + i[1] + '"></i>' + esc(i[0]) + "</span>"; }).join("") + "</div>";
  }
  document.querySelectorAll("nav.tabs button").forEach(function (b) {
    b.addEventListener("click", function () {
      document.querySelectorAll("nav.tabs button").forEach(function (x) { x.setAttribute("aria-selected", x === b); });
      document.querySelectorAll("section.panel").forEach(function (p) { p.classList.toggle("active", p.id === b.dataset.tab); });
    });
  });

  // ------------------------------------------------------------ scoreboard
  var T = D.periods.test, V = D.periods.dev, cur = "test";
  (function kpis() {
    var b = T.models.blend, k = T.models.klobuchar, p = T.models.persistence;
    var items = [
      [pct(b.skill.value), "blend skill vs yesterday (95%: " + pct(b.skill_ci.value[0]) + " to " + pct(b.skill_ci.value[1]) + ")"],
      [f2(p.rmse.value) + " TECU", "persistence RMSE, the reference"],
      [(k.rmse.value / p.rmse.value).toFixed(1) + "x", "Klobuchar RMSE relative to persistence"],
      [String(T.days.value), "days in the frozen test (" + T.start + " to " + T.end + ")"]
    ];
    $("#kpis").innerHTML = items.map(function (i) { return '<div class="card kpi"><b>' + esc(i[0]) + "</b><span>" + esc(i[1]) + "</span></div>"; }).join("");
    $("#kpi-src").innerHTML = src(b.skill, b.skill_ci, p.rmse, k.rmse, T.days);
  })();
  function rmseChart() {
    var P = D.periods[cur], W = 720, H = 300, m = { l: 56, r: 16, t: 16, b: 40 };
    var ymax = Math.ceil(Math.max.apply(null, ORDER.map(function (k) { return P.models[k].ci.value[1]; })) / 2) * 2 + 2;
    var bw = (W - m.l - m.r) / ORDER.length, y = function (v) { return H - m.b - v / ymax * (H - m.t - m.b); };
    var g = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="RMSE per model with 95% intervals">';
    for (var v = 0; v <= ymax; v += 2) g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="#e7edf4"/><text x="' + (m.l - 6) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + v + "</text>";
    ORDER.forEach(function (k, i) {
      var r = P.models[k], x0 = m.l + i * bw + bw * 0.22, w = bw * 0.56, cx = x0 + w / 2;
      g += '<rect x="' + x0 + '" y="' + y(r.rmse.value) + '" width="' + w + '" height="' + (y(0) - y(r.rmse.value)) + '" rx="4" fill="' + COL[k] + '"><title>' + esc(r.label) + ": " + f2(r.rmse.value) + " TECU (95%: " + f2(r.ci.value[0]) + " to " + f2(r.ci.value[1]) + ")</title></rect>";
      g += '<line x1="' + cx + '" x2="' + cx + '" y1="' + y(r.ci.value[0]) + '" y2="' + y(r.ci.value[1]) + '" stroke="#1b2430" stroke-width="1.6"/>';
      [r.ci.value[0], r.ci.value[1]].forEach(function (c) { g += '<line x1="' + (cx - 7) + '" x2="' + (cx + 7) + '" y1="' + y(c) + '" y2="' + y(c) + '" stroke="#1b2430" stroke-width="1.6"/>'; });
      g += '<text x="' + cx + '" y="' + (y(r.ci.value[1]) - 6) + '" text-anchor="middle" fill="#1b2430">' + f2(r.rmse.value) + "</text>";
      g += '<text x="' + cx + '" y="' + (H - m.b + 18) + '" text-anchor="middle">' + esc(r.label) + "</text>";
    });
    g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(0) + '" y2="' + y(0) + '" stroke="#9aa6b5"/>';
    g += '<text transform="translate(14 ' + (H / 2) + ') rotate(-90)" text-anchor="middle">RMSE (TECU)</text></svg>';
    $("#rmse-chart").innerHTML = g + src(P.models.blend.rmse, P.models.blend.ci);
    $("#rmse-table").innerHTML = "<table><thead><tr><th>Model</th><th>RMSE (TECU)</th><th>95% interval</th><th>MAE</th><th>Bias</th><th>Skill vs persistence</th><th>95% interval</th></tr></thead><tbody>" +
      ORDER.map(function (k) {
        var r = P.models[k];
        return "<tr><td style=\"text-align:left\">" + esc(r.label) + "</td><td>" + f2(r.rmse.value) + "</td><td>" + f2(r.ci.value[0]) + " to " + f2(r.ci.value[1]) + "</td><td>" + f2(r.mae.value) + "</td><td>" + f2(r.bias.value) + "</td><td>" + (k === "persistence" ? "reference" : pct(r.skill.value)) + "</td><td>" + (k === "persistence" ? "" : pct(r.skill_ci.value[0]) + " to " + pct(r.skill_ci.value[1])) + "</td></tr>";
      }).join("") + "</tbody></table>";
    $("#period-note").textContent = (cur === "test" ? "Frozen test" : "Development period") + ", " + P.start + " to " + P.end + ", " + P.days.value + " days. Stored by version " + P.version.value + ".";
  }
  document.querySelectorAll("#period button").forEach(function (b) {
    b.addEventListener("click", function () {
      cur = b.dataset.p;
      document.querySelectorAll("#period button").forEach(function (x) { x.setAttribute("aria-checked", x === b); });
      rmseChart(); bandChart();
    });
  });
  rmseChart();

  // ------------------------------------------------------------ skill forest
  (function forest() {
    var W = 720, H = 220, m = { l: 120, r: 20, t: 14, b: 40 }, ms = ["climatology", "klobuchar", "blend"];
    var lo = -2, hi = 0.4, x = function (v) { return m.l + (v - lo) / (hi - lo) * (W - m.l - m.r); };
    var row = (H - m.t - m.b) / ms.length;
    var g = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Skill against persistence with 95% intervals, development and test">';
    [-2, -1.5, -1, -0.5, 0, 0.25].forEach(function (v) {
      g += '<line x1="' + x(v) + '" x2="' + x(v) + '" y1="' + m.t + '" y2="' + (H - m.b) + '" stroke="' + (v === 0 ? "#9aa6b5" : "#e7edf4") + '"/><text x="' + x(v) + '" y="' + (H - m.b + 16) + '" text-anchor="middle">' + pct(v) + "</text>";
    });
    ms.forEach(function (k, i) {
      var yc = m.t + row * (i + 0.5);
      g += '<text x="' + (m.l - 10) + '" y="' + (yc + 4) + '" text-anchor="end" fill="#1b2430">' + esc(T.models[k].label) + "</text>";
      [["dev", -7, "#7a8696", "square"], ["test", 7, COL[k], "circle"]].forEach(function (s) {
        var r = D.periods[s[0]].models[k], yy = yc + s[1];
        g += '<line x1="' + x(r.skill_ci.value[0]) + '" x2="' + x(r.skill_ci.value[1]) + '" y1="' + yy + '" y2="' + yy + '" stroke="' + s[2] + '" stroke-width="2"/>';
        g += s[3] === "circle" ? '<circle cx="' + x(r.skill.value) + '" cy="' + yy + '" r="5" fill="' + s[2] + '" stroke="#fff" stroke-width="2">' : '<rect x="' + (x(r.skill.value) - 4.5) + '" y="' + (yy - 4.5) + '" width="9" height="9" fill="' + s[2] + '" stroke="#fff" stroke-width="2">';
        g += "<title>" + esc(r.label) + " (" + (s[0] === "dev" ? "development 2024" : "frozen test 2025") + "): " + pct(r.skill.value) + ", 95% " + pct(r.skill_ci.value[0]) + " to " + pct(r.skill_ci.value[1]) + "</title>" + (s[3] === "circle" ? "</circle>" : "</rect>");
      });
    });
    g += '<text x="' + ((m.l + W - m.r) / 2) + '" y="' + (H - 4) + '" text-anchor="middle">skill = 1 - RMSE / RMSE of persistence (right of the grey line: better than yesterday)</text></svg>';
    $("#forest").innerHTML = g + '<div class="legend"><span><svg width="14" height="14" aria-hidden="true"><rect x="2" y="2" width="10" height="10" fill="#7a8696"/></svg>&nbsp;development 2024</span>' +
      '<span><svg width="14" height="14" aria-hidden="true"><circle cx="7" cy="7" r="5" fill="#1b2430"/></svg>&nbsp;frozen test 2025 (in the model colour)</span></div>' +
      src(T.models.blend.skill_ci, V.models.blend.skill_ci);
  })();

  // ------------------------------------------------------------ bands
  function bandChart() {
    var P = D.periods[cur], bands = Object.keys(P.models.persistence.bands.value);
    var W = 720, H = 300, m = { l: 56, r: 16, t: 16, b: 40 };
    var vals = []; ORDER.forEach(function (k) { bands.forEach(function (b) { vals.push(P.models[k].bands.value[b]); }); });
    var ymax = Math.ceil(Math.max.apply(null, vals) / 5) * 5, y = function (v) { return H - m.b - v / ymax * (H - m.t - m.b); };
    var gw = (W - m.l - m.r) / bands.length, bw = gw * 0.8 / ORDER.length;
    var g = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="RMSE by latitude band and model">';
    for (var v = 0; v <= ymax; v += 5) g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="#e7edf4"/><text x="' + (m.l - 6) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + v + "</text>";
    bands.forEach(function (b, i) {
      ORDER.forEach(function (k, j) {
        var val = P.models[k].bands.value[b], x0 = m.l + i * gw + gw * 0.1 + j * bw;
        g += '<rect x="' + (x0 + 1) + '" y="' + y(val) + '" width="' + (bw - 2) + '" height="' + (y(0) - y(val)) + '" rx="3" fill="' + COL[k] + '"><title>' + esc(P.models[k].label) + ", " + esc(b) + ": " + f2(val) + " TECU</title></rect>";
      });
      g += '<text x="' + (m.l + i * gw + gw / 2) + '" y="' + (H - m.b + 18) + '" text-anchor="middle">' + esc(b) + "</text>";
    });
    g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(0) + '" y2="' + y(0) + '" stroke="#9aa6b5"/><text transform="translate(14 ' + (H / 2) + ') rotate(-90)" text-anchor="middle">RMSE (TECU)</text></svg>';
    $("#band-chart").innerHTML = g + legend(ORDER.map(function (k) { return [P.models[k].label, COL[k]]; })) + src(P.models.blend.bands);
    $("#band-note").innerHTML = P.band_grouping === "v0.1.0" ?
      "<b>Grouping of the stored file (v0.1.0):</b> the low band includes the 30S point by mistake. Run <code>scripts/reproduce.sh</code> to get the corrected bands." :
      "Bands by absolute latitude (v0.2.0).";
    $("#band-table").innerHTML = "<table><thead><tr><th>Model</th>" + bands.map(function (b) { return "<th>" + esc(b) + "</th>"; }).join("") + "</tr></thead><tbody>" +
      ORDER.map(function (k) { return '<tr><td style="text-align:left">' + esc(P.models[k].label) + "</td>" + bands.map(function (b) { return "<td>" + f2(P.models[k].bands.value[b]) + "</td>"; }).join("") + "</tr>"; }).join("") + "</tbody></table>";
  }
  bandChart();

  // ------------------------------------------------------------ Klobuchar demo
  (function klob() {
    var E = D.klob, sel = $("#kl-point");
    sel.innerHTML = D.points.map(function (p, i) { return '<option value="' + i + '">' + esc(p.name) + "</option>"; }).join("");
    sel.value = "2";
    $("#kl-src").innerHTML = src(E.alpha, E.beta, E.m_per_tecu);
    function draw() {
      var p = D.points[+sel.value], W = 720, H = 280, m = { l: 50, r: 16, t: 14, b: 40 };
      var hrs = [], vals = [];
      for (var s = 0; s <= 86400; s += 900) { hrs.push(s / 3600); vals.push(K.vtec(E.alpha.value, E.beta.value, p.lat, p.lon, s, E.m_per_tecu.value)); }
      var ymax = Math.ceil(Math.max.apply(null, vals) / 5) * 5 + 5;
      var x = function (h) { return m.l + h / 24 * (W - m.l - m.r); }, y = function (v) { return H - m.b - v / ymax * (H - m.t - m.b); };
      var g = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Klobuchar vertical TEC over one day at ' + esc(p.name) + '">';
      for (var v = 0; v <= ymax; v += 5) g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="#e7edf4"/><text x="' + (m.l - 6) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + v + "</text>";
      [0, 4, 8, 12, 16, 20, 24].forEach(function (h) { g += '<text x="' + x(h) + '" y="' + (H - m.b + 18) + '" text-anchor="middle">' + h + ":00</text>"; });
      g += '<polyline fill="none" stroke="#f47230" stroke-width="2.2" points="' + hrs.map(function (h, i) { return x(h).toFixed(1) + "," + y(vals[i]).toFixed(1); }).join(" ") + '"/>';
      for (var e = 0; e < 24; e += 2) { var vv = K.vtec(E.alpha.value, E.beta.value, p.lat, p.lon, e * 3600, E.m_per_tecu.value); g += '<circle cx="' + x(e) + '" cy="' + y(vv) + '" r="3.5" fill="#f47230" stroke="#fff" stroke-width="1.5"><title>' + e + ":00 UTC: " + vv.toFixed(2) + " TECU</title></circle>"; }
      g += '<text x="' + ((m.l + W - m.r) / 2) + '" y="' + (H - 4) + '" text-anchor="middle">UTC (dots: the 12 scored epochs)</text></svg>';
      $("#kl-chart").innerHTML = g;
      var mx = Math.max.apply(null, vals), mn = Math.min.apply(null, vals);
      $("#kl-out").textContent = p.name + ": " + mn.toFixed(1) + " TECU at night (the model's constant 5 ns term) up to " + mx.toFixed(1) + " TECU in the afternoon.";
    }
    sel.addEventListener("input", draw); draw();
  })();

  $("#lim-readme").innerHTML = D.limits.map(function (s) { return "<li>" + md(s) + "</li>"; }).join("");
  $("#lim-notes").innerHTML = D.notes.map(function (s) { return "<li>" + md(s) + "</li>"; }).join("");
})();

/* Post-hoc tab */
(function () {
  "use strict";
  var D = window.DATA, PH = D.posthoc;
  var COL = { persistence: "#257de0", climatology: "#00b894", klobuchar: "#f47230", blend: "#6a4ce2", mean3: "#1b2430", recurrence27: "#7a8696" };
  var SHOW = ["persistence", "blend", "mean3", "klobuchar"];
  function $(s) { return document.querySelector(s); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function f2(v) { return Number(v).toFixed(2); }
  function pct(v) { return (v > 0 ? "+" : "") + Math.round(100 * v) + "%"; }
  function src(it) { return '<div class="src">Source: <code>' + esc(it.source) + "</code> &rarr; <code>" + esc(it.path) + "</code></div>"; }
  if (!PH.test) { $("#act-chart").textContent = "Run scripts/reproduce.sh extra to create the post-hoc results."; return; }
  var cur = "test";
  function act() {
    var P = PH[cur], A = P.activity, W = 720, H = 300, m = { l: 56, r: 16, t: 16, b: 40 };
    var vals = []; A.forEach(function (c) { SHOW.forEach(function (k) { vals.push(c.rmse.value[k]); }); });
    var ymax = Math.ceil(Math.max.apply(null, vals) / 5) * 5, y = function (v) { return H - m.b - v / ymax * (H - m.t - m.b); };
    var gw = (W - m.l - m.r) / A.length, bw = gw * 0.8 / SHOW.length;
    var g = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="RMSE by geomagnetic activity">';
    for (var v = 0; v <= ymax; v += 5) g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="#e7edf4"/><text x="' + (m.l - 6) + '" y="' + (y(v) + 4) + '" text-anchor="end">' + v + "</text>";
    A.forEach(function (c, i) {
      SHOW.forEach(function (k, j) {
        var val = c.rmse.value[k], x0 = m.l + i * gw + gw * 0.1 + j * bw;
        g += '<rect x="' + (x0 + 1) + '" y="' + y(val) + '" width="' + (bw - 2) + '" height="' + (y(0) - y(val)) + '" rx="3" fill="' + COL[k] + '"><title>' + esc(P.models[k].label) + ", " + esc(c.name) + ": " + f2(val) + " TECU</title></rect>";
      });
      g += '<text x="' + (m.l + i * gw + gw / 2) + '" y="' + (H - m.b + 18) + '" text-anchor="middle">' + esc(c.name) + " (" + c.days.value + " days)</text>";
    });
    g += '<line x1="' + m.l + '" x2="' + (W - m.r) + '" y1="' + y(0) + '" y2="' + y(0) + '" stroke="#9aa6b5"/><text transform="translate(14 ' + (H / 2) + ') rotate(-90)" text-anchor="middle">RMSE (TECU)</text></svg>';
    $("#act-chart").innerHTML = g + '<div class="legend">' + SHOW.map(function (k) { return '<span><i style="background:' + COL[k] + '"></i>' + esc(P.models[k].label) + "</span>"; }).join("") + "</div>" + src(A[0].rmse);
    $("#act-table").innerHTML = "<table><thead><tr><th>Activity</th><th>Days</th>" + SHOW.map(function (k) { return "<th>" + esc(P.models[k].label) + "</th>"; }).join("") + "</tr></thead><tbody>" +
      A.map(function (c) { return '<tr><td style="text-align:left">' + esc(c.name) + "</td><td>" + c.days.value + "</td>" + SHOW.map(function (k) { return "<td>" + f2(c.rmse.value[k]) + "</td>"; }).join("") + "</tr>"; }).join("") + "</tbody></table>";
  }
  document.querySelectorAll("#act-period button").forEach(function (b) {
    b.addEventListener("click", function () {
      cur = b.dataset.p;
      document.querySelectorAll("#act-period button").forEach(function (x) { x.setAttribute("aria-checked", x === b); });
      act();
    });
  });
  act();
  var rows = [["dev", "2024, final maps"], ["test", "2025, final maps"], ["rapid", "2025, forecasts from rapid maps"]];
  var names = ["climatology", "klobuchar", "blend", "recurrence27", "mean3"];
  $("#ph-table").innerHTML = "<table><thead><tr><th>Model</th>" + rows.map(function (r) { return "<th>" + esc(r[1]) + "</th>"; }).join("") + "</tr></thead><tbody>" +
    names.map(function (k) {
      return '<tr><td style="text-align:left">' + esc(PH.test.models[k].label) + (PH.test.models[k].post_hoc ? " (post-hoc)" : "") + "</td>" + rows.map(function (r) {
        var P = PH[r[0]], x = P && P.models[k];
        return "<td>" + (x ? pct(x.skill.value) + " (" + pct(x.skill_ci.value[0]) + " to " + pct(x.skill_ci.value[1]) + ")" : "not run") + "</td>";
      }).join("") + "</tr>";
    }).join("") + "</tbody></table>" + src(PH.test.models.mean3.skill_ci);
  var V = D.v2;
  $("#v2-box").innerHTML = V.run ?
    "<table><thead><tr><th>Hypothesis</th><th>Verdict</th><th>Skill (95%)</th></tr></thead><tbody>" + Object.keys(V.hypotheses.value).map(function (h) {
      var x = V.hypotheses.value[h];
      return '<tr><td style="text-align:left">' + esc(h) + '</td><td class="' + (x.verdict === "confirmed" ? "good" : "bad") + '">' + esc(x.verdict) + "</td><td>" + pct(x.skill) + " (" + pct(x.skill_ci95[0]) + " to " + pct(x.skill_ci95[1]) + ")</td></tr>";
    }).join("") + "</tbody></table>" + src(V.hypotheses) :
    "<b>Not run yet.</b> <code>" + esc(V.protocol) + "</code> fixes the test on 1 November 2025 to 31 October 2026 before it is scored: does the three-day mean beat persistence (H1), does the blend still beat persistence (H2), and does the three-day mean beat the blend (H3)? <code>scripts/run_v2.sh</code> runs it once from a committed protocol.";
})();
