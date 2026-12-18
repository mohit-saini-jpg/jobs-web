/* daily-updates-live.js — homepage manual sections, live from Supabase.
   Cards: "Govt Scheme & Yojna", "ImportantCSC PDF", "ImportantCSC link",
   "Today Updates". generate_all.py pre-renders them from dailyupdates.json
   (SEO / no-JS). This script re-renders those 4 cards with the owner's
   edits from /vle/admin/ (table daily_updates, see
   supabase/daily_updates_migration.sql) so they show without a rebuild:
     - active row not in dailyupdates.json -> new item on top (external link,
       its /jobs/<slug>/ page is built on the next pipeline run)
     - inactive row -> that item is hidden
   Any failure (no table yet, network, config) leaves the static cards as-is.
   Uses the PostgREST endpoint with the public anon key from /config.json,
   no supabase-js download on the homepage. Keep the key/merge rules in sync
   with scripts/sync_daily_updates.py. */
(function () {
  'use strict';
  var SECTIONS = ['Govt Scheme & Yojna', 'ImportantCSC PDF', 'ImportantCSC link', 'Today Updates'];
  var MAX_ITEMS = 5;

  function normUrl(u) { return String(u || '').trim().toLowerCase().replace(/\/+$/, ''); }
  function key(sec, url) { return sec + '|' + normUrl(url); }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function getJSON(url, opts) {
    return fetch(url, opts).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
  }

  function findList(label) {
    var grid = document.getElementById('sr-sections-grid');
    if (!grid) return null;
    var heads = grid.querySelectorAll('.sr-section-title');
    for (var i = 0; i < heads.length; i++) {
      if (heads[i].textContent.trim() === label) {
        var card = heads[i].closest('.sr-card');
        return card ? card.querySelector('.sr-job-list') : null;
      }
    }
    return null;
  }

  // Same markup as generate_all.py _render_homepage_sr_cards()
  function itemHtml(it, n) {
    var href = it.slug ? '/jobs/' + it.slug + '/' : it.url;
    if (!href) return '';
    var ext = /^https?:/i.test(href) && href.indexOf('topsarkarijobs.com') === -1;
    var nm = it.name.length <= 80 ? it.name : it.name.slice(0, 80).replace(/\s+\S*$/, '') + '…';
    return '<li><a href="' + esc(href) + '"' + (ext ? ' target="_blank" rel="noopener noreferrer"' : '') +
      ' class="sr-job-link"><span class="sr-num">' + n + '</span>' +
      '<span class="sr-job-title">' + esc(nm) + '</span>' +
      (it.isNew ? '<span style="margin-left:4px;font-size:.6rem;font-weight:800;color:#dc2626;">NEW</span>' : '') +
      (ext ? '<span style="margin-left:3px;font-size:.58rem;color:#7c3aed;">↗</span>' : '') +
      '</a></li>';
  }

  function render(daily, rows) {
    var byTitle = {};
    ((daily && daily.sections) || []).forEach(function (s) { byTitle[s.title] = s.items || []; });
    var hidden = {}, inJson = {};
    rows.forEach(function (r) { if (!r.is_active) hidden[key(r.section, r.url)] = 1; });

    SECTIONS.forEach(function (sec) {
      var ul = findList(sec);
      if (!ul) return;
      var base = (byTitle[sec] || []).filter(function (it) {
        if (!it || !it.name) return false;
        inJson[key(sec, it.url)] = 1;
        return !it.hidden && !hidden[key(sec, it.url)];
      });
      var fresh = rows.filter(function (r) {
        return r.is_active && r.section === sec && !inJson[key(sec, r.url)];
      }).map(function (r) { return { name: r.name, url: r.url, isNew: true }; });
      var list = fresh.concat(base).slice(0, MAX_ITEMS);
      if (!list.length) return;
      ul.innerHTML = list.map(function (it, i) { return itemHtml(it, i + 1); }).join('');
    });
  }

  function run() {
    if (!document.getElementById('sr-sections-grid')) return;
    getJSON('/config.json').then(function (cfg) {
      var sb = cfg && cfg.supabase;
      if (!sb || !sb.url || !sb.anonKey) return;
      var api = sb.url.replace(/\/+$/, '') + '/rest/v1/daily_updates' +
        '?select=section,name,url,is_active&order=created_at.desc&limit=500';
      return Promise.all([
        getJSON('/dailyupdates.json').catch(function () { return null; }),
        getJSON(api, { headers: { apikey: sb.anonKey, Authorization: 'Bearer ' + sb.anonKey } })
      ]).then(function (res) {
        if (Array.isArray(res[1]) && res[1].length) render(res[0], res[1]);
      });
    }).catch(function () { /* static cards stay */ });
  }

  if ('requestIdleCallback' in window) requestIdleCallback(run, { timeout: 2500 });
  else setTimeout(run, 800);
})();
