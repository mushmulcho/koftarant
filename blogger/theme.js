// Runs at the end of the page: theme menu, campaign list, search box.
(function () {
  var $ = function (s) { return document.querySelector(s); };

  // Theme menu (top right). The choice is saved in this browser only.
  var btn = $('#theme-btn'), list = $('#theme-list');
  function open(v) { list.hidden = !v; btn.setAttribute('aria-expanded', v); }
  function draw() {
    list.innerHTML = Object.keys(THEMES).map(function (k) {
      return '<li><button type="button" role="menuitemradio" aria-checked="' + (k === THEME) + '" data-t="' + k + '">' + THEMES[k] + '</button></li>';
    }).join('');
  }
  btn.onclick = function (e) { e.stopPropagation(); draw(); open(list.hidden); };
  list.onclick = function (e) {
    var b = e.target.closest('button');
    if (!b) return;
    setTheme(b.getAttribute('data-t'));
    try {
      if (THEME === DEFAULT_THEME) localStorage.removeItem('theme'); else localStorage.setItem('theme', THEME);
    } catch (err) {}
    open(false);
  };
  document.addEventListener('click', function (e) { if (!e.target.closest('.themes')) open(false); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') open(false); });

  // Campaigns: only these labels are campaigns, shown newest first.
  // A new campaign: add its label name at the top of this list (Theme -> Edit HTML).
  var CAMPAIGNS = /*CAMPAIGNS*/[];
  var box = $('.camp-list');
  if (box) {
    var here = decodeURIComponent(location.pathname);
    Array.prototype.slice.call(box.querySelectorAll('.camp')).forEach(function (a) {
      var i = CAMPAIGNS.indexOf(a.getAttribute('data-label'));
      if (i < 0) { a.hidden = true; return; }
      a.style.order = i;
      if (here === '/search/label/' + a.getAttribute('data-label')) a.className += ' on';
    });
    box.style.display = 'flex';
    box.style.flexDirection = 'column';
  }
  var all = $('.camp.all');
  if (all && location.pathname === '/' && !location.search) all.className += ' on';
  // Open on wide screens, unless it was closed on an earlier page (this browser tab only).
  var camps = $('.camps');
  if (camps) {
    var saved = null;
    try { saved = sessionStorage.getItem('camps'); } catch (err) {}
    camps.open = saved === null ? window.innerWidth >= 900 : saved === "open";
    camps.addEventListener('toggle', function () {
      try { sessionStorage.setItem('camps', camps.open ? 'open' : 'closed'); } catch (err) {}
    });
  }

  // Posts imported from the old blog all belong to the account that imported them;
  // show who really wrote them (from the archive, by title).
  var AUTHORS = /*AUTHORS*/{};
  var byTitle = {};
  Object.keys(AUTHORS).forEach(function (name) { AUTHORS[name].forEach(function (t) { byTitle[t] = name; }); });
  Array.prototype.slice.call(document.querySelectorAll('[data-title]')).forEach(function (el) {
    var who = byTitle[el.getAttribute('data-title').replace(/\s+/g, ' ').trim()];
    var by = el.querySelector('.by');
    if (who && by) by.textContent = who;
  });

  // Archive by year, then month, newest first (like the old blog). Read from the blog's feed the
  // first time it is opened; what is open stays open from page to page (this browser tab only).
  var arch = $('.archive');
  if (arch) {
    var opened = [];
    try { opened = JSON.parse(sessionStorage.getItem('arch') || '[]'); } catch (err) {}
    var save = function () { try { sessionStorage.setItem('arch', JSON.stringify(opened)); } catch (err) {} };
    var track = function (d) {
      d.addEventListener('toggle', function () {
        var k = d.getAttribute('data-k'), i = opened.indexOf(k);
        if (d.open && i < 0) opened.push(k);
        if (!d.open && i >= 0) opened.splice(i, 1);
        save();
        if (d === arch && d.open) fill();
      });
    };
    var esc = function (s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); };
    var filled = false;
    var fill = function () {
      if (filled) return;
      filled = true;
      var posts = [];
      var page = function (start) {
        fetch('/feeds/posts/summary?alt=json&max-results=150&start-index=' + start)
          .then(function (r) { return r.json(); })
          .then(function (j) {
            var es = j.feed.entry || [];
            es.forEach(function (e) {
              var link = (e.link || []).filter(function (l) { return l.rel === 'alternate'; })[0];
              if (link) posts.push({ t: e.title.$t || '(без заглавие)', d: e.published.$t, u: link.href });
            });
            if (es.length === 150) page(start + 150); else drawArchive(posts);
          })
          .catch(function () { arch.querySelector('.arch-list').innerHTML = '<p class="wait">Архивът не се зареди.</p>'; filled = false; });
      };
      page(1);
    };
    var drawArchive = function (posts) {
      var by = {};
      posts.forEach(function (p) {
        var y = p.d.slice(0, 4), m = p.d.slice(0, 7);
        by[y] = by[y] || {};
        (by[y][m] = by[y][m] || []).push(p);
      });
      var open = function (k) { return opened.indexOf(k) >= 0 ? ' open' : ''; };
      var month = function (m) { return new Date(m + '-15').toLocaleDateString('bg-BG', { month: 'long' }); };
      arch.querySelector('.arch-list').innerHTML = Object.keys(by).sort().reverse().map(function (y) {
        var ms = by[y], n = 0;
        Object.keys(ms).forEach(function (m) { n += ms[m].length; });
        return '<details class="yr" data-k="' + y + '"' + open(y) + '><summary class="camp"><span>' + y + '</span><small>' + n + '</small></summary>' +
          Object.keys(ms).sort().reverse().map(function (m) {
            return '<details class="mo" data-k="' + m + '"' + open(m) + '><summary>' + month(m) + ' <small>(' + ms[m].length + ')</small></summary>' +
              ms[m].sort(function (a, b) { return b.d < a.d ? -1 : 1; }).map(function (p) {
                return '<a class="ap" href="' + esc(p.u) + '">' + esc(p.t) + '</a>';
              }).join('') + '</details>';
          }).join('') + '</details>';
      }).join('');
      Array.prototype.slice.call(arch.querySelectorAll('details')).forEach(track);
    };
    track(arch);
    if (opened.indexOf('archive') >= 0) arch.open = true;
  }

  // Search box keeps what was searched; a search with no results says so.
  var q = new URLSearchParams(location.search).get('q');
  if (q) $('#q').value = q;
  var posts = $('.posts');
  if (posts && !posts.querySelector('.item, .one')) posts.innerHTML = '<p class="empty">Нищо не е намерено.</p>';
})();
