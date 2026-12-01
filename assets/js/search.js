(function () {
  var q = document.getElementById('q'), out = document.getElementById('sr');
  if (!q) return;
  var idx = null, loading = false;
  var TYPE = ['해수욕장'];
  function load(cb) {
    if (idx) return cb();
    if (loading) return;
    loading = true;
    fetch('/assets/search.json').then(function (r) { return r.json(); }).then(function (j) { idx = j; cb(); });
  }
  function render() {
    var v = q.value.trim().toLowerCase();
    if (!v) { out.innerHTML = ''; return; }
    var toks = v.split(/\s+/), res = [];
    for (var i = 0; i < idx.length && res.length < 30; i++) {
      var t = idx[i][0].toLowerCase(), ok = true;
      for (var k = 0; k < toks.length; k++) { if (t.indexOf(toks[k]) < 0) { ok = false; break; } }
      if (ok) res.push(idx[i]);
    }
    out.innerHTML = res.length ? res.map(function (r) {
      return '<a href="' + encodeURI(r[1]) + '">' + r[0].replace(/</g, '&lt;') + '<small>' + TYPE[r[2]] + '</small></a>';
    }).join('') : '<a href="#" onclick="return false">검색 결과가 없습니다</a>';
  }
  q.addEventListener('input', function () { load(render); });
  q.addEventListener('focus', function () { load(function () {}); });
})();
