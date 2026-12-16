/* Quick View for listing cards (section, category, state, qualification and
   state-wise landing pages). A "Quick View" button on each card opens a popup
   with the key facts of the linked page, read from that page itself:
   - detail page: hero stats + Important Dates, Fee, Age Limit, Vacancy,
     Eligibility, Important Links cards
   - listing page (state-wise landing): its first 10 records
   Nothing is added to the listing HTML; the page is fetched on click and cached. */
(function () {
  'use strict';
  var cache = {};
  // Older pages have long headings ("<Title> Important Dates"), so match anywhere.
  var KEEP = /(important dates|application fee|age limit|vacanc|eligibility|qualification|important links|useful links|selection process|salary|pay scale)/i;
  var SKIP = /(faq|frequently asked|related|expert|tips|strategy|who should)/i;

  function css() {
    if (document.getElementById('qv-css')) return;
    var s = document.createElement('style');
    s.id = 'qv-css';
    s.textContent =
      '.jc-qv{display:inline-flex;align-items:center;gap:5px;border:1px solid #c7d2fe;background:#eef2ff;color:#1e3a8a;font:600 .8rem/1 inherit;padding:6px 10px;border-radius:8px;cursor:pointer}' +
      '.jc-qv:hover{background:#e0e7ff}' +
      '.qv-bg{position:fixed;inset:0;background:rgba(15,23,42,.55);z-index:2147483000;display:flex;align-items:flex-end;justify-content:center}' +
      '@media(min-width:700px){.qv-bg{align-items:center}}' +
      '.qv-box{background:#fff;width:100%;max-width:640px;max-height:85vh;display:flex;flex-direction:column;border-radius:16px 16px 0 0;overflow:hidden}' +
      '@media(min-width:700px){.qv-box{border-radius:16px}}' +
      '.qv-head{display:flex;gap:10px;align-items:flex-start;padding:14px 16px;background:#0f1f4b;color:#fff}' +
      '.qv-head h3{margin:0;font-size:1rem;line-height:1.35;flex:1}' +
      '.qv-x{background:none;border:0;color:#fff;font-size:1.4rem;line-height:1;cursor:pointer}' +
      '.qv-body{overflow:auto;padding:12px 16px;font-size:.9rem}' +
      '.qv-body h4{margin:14px 0 6px;font-size:.92rem;color:#0f1f4b}' +
      '.qv-body table{width:100%;border-collapse:collapse}' +
      '.qv-body th,.qv-body td{border:1px solid #e2e8f0;padding:6px 8px;text-align:left;vertical-align:top}' +
      '.qv-body th{background:#f8fafc;width:42%}' +
      '.qv-stats{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}' +
      '.qv-stats div{background:#f1f5f9;border-radius:8px;padding:8px}' +
      '.qv-stats b{display:block}.qv-stats span{font-size:.72rem;color:#64748b;text-transform:uppercase}' +
      '.qv-body ul{margin:0;padding-left:18px}.qv-body li{margin:4px 0}' +
      '.qv-foot{padding:12px 16px;border-top:1px solid #e2e8f0;display:flex;gap:8px}' +
      '.qv-open{flex:1;text-align:center;background:#1d4ed8;color:#fff;padding:10px;border-radius:10px;font-weight:700;text-decoration:none}' +
      '.qv-load{padding:30px;text-align:center;color:#64748b}';
    document.head.appendChild(s);
  }

  function clean(node) {
    node.querySelectorAll('script,style,iframe,ins,.ad,.ads,[class*="adsbygoogle"]').forEach(function (n) { n.remove(); });
    node.querySelectorAll('[onclick]').forEach(function (n) { n.removeAttribute('onclick'); });
    node.querySelectorAll('[id]').forEach(function (n) { n.removeAttribute('id'); });
    return node;
  }

  function pick(html, url) {
    var doc = new DOMParser().parseFromString(html, 'text/html');
    var out = document.createElement('div');

    var stats = doc.querySelectorAll('.stat');
    if (stats.length) {
      var g = document.createElement('div');
      g.className = 'qv-stats';
      stats.forEach(function (st) {
        var v = st.querySelector('.stat-val'), l = st.querySelector('.stat-lbl');
        if (!v || !l || /^\s*[—-]?\s*$/.test(v.textContent)) return;
        var d = document.createElement('div');
        d.innerHTML = '<b></b><span></span>';
        d.firstChild.textContent = v.textContent.trim();
        d.lastChild.textContent = l.textContent.trim();
        g.appendChild(d);
      });
      if (g.children.length) out.appendChild(g);
    }

    doc.querySelectorAll('.sec-card').forEach(function (card) {
      var h = card.querySelector('h2');
      var body = card.querySelector('.sec-body');
      var ht = h ? h.textContent.trim() : '';
      if (!body || !KEEP.test(ht) || SKIP.test(ht)) return;
      var h4 = document.createElement('h4');
      h4.textContent = ht;
      out.appendChild(h4);
      out.appendChild(clean(body.cloneNode(true)));
    });

    if (!out.querySelector('h4')) {
      var cards = doc.querySelectorAll('.job-card');
      if (cards.length) {
        var ul = document.createElement('ul');
        for (var i = 0; i < cards.length && i < 10; i++) {
          var a = cards[i].querySelector('h2 a');
          if (!a) continue;
          var li = document.createElement('li');
          var link = document.createElement('a');
          link.href = a.getAttribute('href');
          link.textContent = a.textContent.trim();
          li.appendChild(link);
          var ld = cards[i].querySelector('.jc-date');
          if (ld) li.appendChild(document.createTextNode(' — Last Date: ' + ld.textContent.trim()));
          ul.appendChild(li);
        }
        if (ul.children.length) {
          var h = document.createElement('h4');
          h.textContent = 'Latest ' + ul.children.length + ' of ' + cards.length;
          out.appendChild(h);
          out.appendChild(ul);
        }
      }
    }
    out.querySelectorAll('a[href]').forEach(function (a) {
      try { a.href = new URL(a.getAttribute('href'), new URL(url, location.href)).href; } catch (e) {}
      if (a.host !== location.host) { a.target = '_blank'; a.rel = 'noopener nofollow'; }
    });
    return out.children.length ? out.innerHTML : '';
  }

  function close() {
    var m = document.querySelector('.qv-bg');
    if (m) m.remove();
    document.body.style.overflow = '';
    document.removeEventListener('keydown', onKey);
  }
  function onKey(ev) { if (ev.key === 'Escape') close(); }

  function open(btn) {
    css();
    close();
    var url = btn.getAttribute('data-u');
    var card = btn.closest('.job-card');
    var t = card && card.querySelector('h2');
    var bg = document.createElement('div');
    bg.className = 'qv-bg';
    bg.innerHTML = '<div class="qv-box" role="dialog" aria-modal="true"><div class="qv-head"><h3></h3>' +
      '<button class="qv-x" aria-label="Close">&times;</button></div>' +
      '<div class="qv-body"><div class="qv-load">Loading…</div></div>' +
      '<div class="qv-foot"><a class="qv-open">Open Full Page →</a></div></div>';
    bg.querySelector('h3').textContent = t ? t.textContent.trim() : '';
    bg.querySelector('.qv-open').href = url;
    bg.addEventListener('click', function (ev) {
      if (ev.target === bg || ev.target.classList.contains('qv-x')) close();
    });
    document.body.appendChild(bg);
    document.body.style.overflow = 'hidden';
    document.addEventListener('keydown', onKey);
    var body = bg.querySelector('.qv-body');
    var p = cache[url] || (cache[url] = fetch(url, { credentials: 'same-origin' })
      .then(function (r) { if (!r.ok) throw 0; return r.text(); })
      .then(function (h) { return pick(h, url); }));
    p.then(function (h) {
      body.innerHTML = h || '<div class="qv-load">Details are on the full page.</div>';
    }, function () {
      delete cache[url];
      body.innerHTML = '<div class="qv-load">Could not load. Open the full page.</div>';
    });
  }

  document.addEventListener('click', function (ev) {
    var b = ev.target.closest && ev.target.closest('.jc-qv');
    if (!b) return;
    ev.preventDefault();
    ev.stopPropagation();
    open(b);
  }, true);
})();
