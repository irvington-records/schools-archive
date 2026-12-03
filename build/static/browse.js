// Filter a browse page's records by title. Hides rows and groups that don't match.
(function () {
  var box = document.getElementById('bf'), count = document.getElementById('bfn');
  if (!box) return;
  var rows = Array.prototype.slice.call(document.querySelectorAll('.blist > li'));
  var groups = Array.prototype.slice.call(document.querySelectorAll('.grp'));
  rows.forEach(function (li) { li._t = li.textContent.toLowerCase(); });
  var timer;
  function apply() {
    var words = box.value.toLowerCase().split(/\s+/).filter(Boolean), shown = 0;
    rows.forEach(function (li) {
      var ok = words.every(function (w) { return li._t.indexOf(w) !== -1; });
      li.hidden = !ok; if (ok) shown++;
    });
    groups.forEach(function (g) {
      var any = g.querySelector('.blist > li:not([hidden])');
      // a meeting whose own name matches stays visible with all its items
      if (!any && words.length && g.querySelector('h2') &&
          words.every(function (w) { return g.querySelector('h2').textContent.toLowerCase().indexOf(w) !== -1; })) {
        g.querySelectorAll('.blist > li').forEach(function (li) { li.hidden = false; });
        any = true;
      }
      g.hidden = !any;
    });
    count.textContent = words.length ? shown.toLocaleString() + ' match' + (shown === 1 ? '' : 'es') : '';
  }
  box.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(apply, 120); });
})();
