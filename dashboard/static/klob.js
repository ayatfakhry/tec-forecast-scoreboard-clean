/* Port of src/klobuchar.py (vertical TEC from the GPS broadcast model). tests/test_dashboard.py runs it in
 * Node and compares it with the Python code. */
(function (root) {
  "use strict";
  var C = 299792458.0, NIGHT = 5e-9;
  function vtec(alpha, beta, lat, lon, sec, mPerTecu) {
    var phi = Math.min(Math.max(lat / 180, -0.416), 0.416), lam = lon / 180;
    var phim = phi + 0.064 * Math.cos((lam - 1.617) * Math.PI);
    var t = (((43200 * lam + sec) % 86400) + 86400) % 86400;
    var amp = 0, per = 0;
    for (var n = 0; n < 4; n++) { amp += alpha[n] * Math.pow(phim, n); per += beta[n] * Math.pow(phim, n); }
    amp = Math.max(0, amp); per = Math.max(72000, per);
    var x = 2 * Math.PI * (t - 50400) / per;
    var d = Math.abs(x) < 1.57 ? NIGHT + amp * (1 - x * x / 2 + Math.pow(x, 4) / 24) : NIGHT;
    return d * C / mPerTecu;
  }
  var api = { vtec: vtec };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Klob = api;
})(this);
