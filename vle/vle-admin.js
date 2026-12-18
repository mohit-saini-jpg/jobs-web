/* /vle/admin/ — pending-VLE approval queue.
   Gate: must be logged in via Supabase Auth AND present in the
   admin_users allow-list (see supabase/vle_signup_approval_migration.sql
   for how to add yourself as an admin).
   Approve sets is_approved=true. Reject deletes the profile row (frees
   the slot for someone else) — it does NOT delete the underlying auth
   account, since that needs a service-role key this static site never
   exposes client-side; the admin can remove the auth user separately via
   the Supabase Dashboard if needed. */
(function () {
  function $(id) { return document.getElementById(id); }
  function escapeHtml(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function fmtDate(iso) {
    try { return new Date(iso).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }); }
    catch (e) { return ''; }
  }

  var client = null;

  function showMsg(el, text, ok) {
    el.textContent = text;
    el.className = 'vle-msg show ' + (ok ? 'ok' : 'err');
  }

  function renderPending(list) {
    var mount = $('vlePendingList');
    $('vlePendingCount').textContent = list.length;
    if (!list.length) {
      mount.innerHTML = '<div class="vle-empty">Abhi koi naya VLE approval ke liye pending nahi hai.</div>';
      return;
    }
    mount.innerHTML = list.map(function (p) {
      return '<div class="vle-post-item" data-id="' + p.id + '">' +
        '<div class="body">' +
        '<h3>' + escapeHtml(p.center_name) + '</h3>' +
        '<p>' + escapeHtml(p.district) + ', ' + escapeHtml(p.state) + ' — Slot ' + p.slot + '</p>' +
        '<div class="meta">' +
        (p.owner_name ? '<span>' + escapeHtml(p.owner_name) + '</span>' : '') +
        (p.contact_phone ? '<span><i class="fa-solid fa-phone"></i> ' + escapeHtml(p.contact_phone) + '</span>' : '') +
        (p.whatsapp_number ? '<span><i class="fa-brands fa-whatsapp"></i> ' + escapeHtml(p.whatsapp_number) + '</span>' : '') +
        '<span>' + fmtDate(p.created_at) + '</span>' +
        '</div>' +
        (p.shop_address ? '<p style="margin-top:4px">' + escapeHtml(p.shop_address) + '</p>' : '') +
        '</div>' +
        '<div class="vle-post-actions" style="flex-direction:column">' +
        '<button class="vle-icon-btn vle-approve-btn" title="Approve"><i class="fa-solid fa-check" style="color:#16a34a"></i></button>' +
        '<button class="vle-icon-btn danger vle-reject-btn" title="Reject"><i class="fa-solid fa-xmark"></i></button>' +
        '</div>' +
        '</div>';
    }).join('');

    mount.querySelectorAll('.vle-approve-btn').forEach(function (btn) {
      btn.addEventListener('click', function () { setStatus(btn.closest('.vle-post-item'), true); });
    });
    mount.querySelectorAll('.vle-reject-btn').forEach(function (btn) {
      btn.addEventListener('click', function () { setStatus(btn.closest('.vle-post-item'), false); });
    });
  }

  async function loadPending() {
    var res = await client.from('vle_profiles').select('*').eq('is_approved', false).order('created_at', { ascending: true });
    renderPending(res.data || []);
  }

  // ── Site Settings: Form Filling Requests on/off switch ──────────────────
  // Backed by site_settings (supabase/site_settings_migration.sql). Reads
  // once on boot, then writes straight through on every flip -- no separate
  // "Save" button, since a toggle that visually shows "on" but silently
  // hasn't saved yet is exactly the kind of surprise this control shouldn't
  // have (a request slipping through after the admin thought it was off).
  async function loadJfwToggle() {
    var toggle = $('jfwToggle');
    var res = await client.from('site_settings').select('value_bool').eq('key', 'jfw_enabled').maybeSingle();
    toggle.checked = !res.data || res.data.value_bool !== false;
    toggle.disabled = false;
  }

  async function onJfwToggleChange() {
    var toggle = $('jfwToggle');
    var msg = $('jfwToggleMsg');
    var next = toggle.checked;
    toggle.disabled = true;
    var res = await client.from('site_settings').update({ value_bool: next }).eq('key', 'jfw_enabled');
    toggle.disabled = false;
    if (res.error) {
      toggle.checked = !next; // revert the visual switch to match reality
      showMsg(msg, 'Save nahi hua: ' + res.error.message, false);
      return;
    }
    showMsg(msg, next ? 'Form Filling Requests ON kar diye gaye.' : 'Form Filling Requests OFF kar diye gaye.', true);
  }

  // ── Homepage Sections: daily_updates (supabase/daily_updates_migration.sql) ──
  // A row is an override on dailyupdates.json: active = show (new item on top),
  // inactive = hide. "Hatao" never deletes a row: an item already merged into
  // dailyupdates.json by scripts/sync_daily_updates.py needs the inactive row
  // to stay hidden. Same key as daily-updates-live.js: section + url.
  var duRows = [];      // all daily_updates rows
  var duJson = null;    // dailyupdates.json (build list)

  function duNorm(u) { return String(u || '').trim().toLowerCase().replace(/\/+$/, ''); }
  function duRowFor(sec, url) {
    var k = duNorm(url);
    for (var i = 0; i < duRows.length; i++) {
      if (duRows[i].section === sec && duNorm(duRows[i].url) === k) return duRows[i];
    }
    return null;
  }

  async function loadDailyUpdates() {
    var res = await client.from('daily_updates').select('*').order('created_at', { ascending: false });
    if (res.error) {
      $('duList').innerHTML = '<div class="vle-empty">Table nahi mili: pehle supabase/daily_updates_migration.sql chalao. (' + escapeHtml(res.error.message) + ')</div>';
      return;
    }
    duRows = res.data || [];
    if (!duJson) {
      try { duJson = await (await fetch('/dailyupdates.json', { cache: 'no-store' })).json(); }
      catch (e) { duJson = { sections: [] }; }
    }
    renderDailyUpdates();
  }

  function renderDailyUpdates() {
    var sec = $('duSection').value;
    var list = [], seen = {};
    duRows.forEach(function (r) {
      if (r.section !== sec) return;
      seen[duNorm(r.url)] = 1;
      list.push({ name: r.name, url: r.url, active: r.is_active, admin: true });
    });
    ((duJson.sections || []).filter(function (s) { return s.title === sec; })[0] || { items: [] }).items.forEach(function (it) {
      if (!it || !it.url || seen[duNorm(it.url)]) return;
      seen[duNorm(it.url)] = 1;
      list.push({ name: it.name, url: it.url, active: !it.hidden, admin: false });
    });
    // shown first, hidden at the end
    list.sort(function (a, b) { return (b.active ? 1 : 0) - (a.active ? 1 : 0); });
    $('duCount').textContent = list.filter(function (x) { return x.active; }).length;
    if (!list.length) { $('duList').innerHTML = '<div class="vle-empty">Koi item nahi.</div>'; return; }
    $('duList').innerHTML = list.map(function (x) {
      return '<div class="vle-post-item" data-url="' + escapeHtml(x.url) + '" data-name="' + escapeHtml(x.name) + '"' +
        (x.active ? '' : ' style="opacity:.55"') + '>' +
        '<div class="body"><h3>' + escapeHtml(x.name) + (x.admin && x.active ? ' <small style="color:#dc2626">(admin)</small>' : '') +
        (x.active ? '' : ' <small>(chhupa)</small>') + '</h3>' +
        '<p style="word-break:break-all"><a href="' + escapeHtml(x.url) + '" target="_blank" rel="noopener">' + escapeHtml(x.url) + '</a></p></div>' +
        '<div class="vle-post-actions">' +
        (x.active
          ? '<button class="vle-icon-btn danger du-hide-btn" title="Homepage se hatao"><i class="fa-solid fa-eye-slash"></i></button>'
          : '<button class="vle-icon-btn du-show-btn" title="Wapas dikhao"><i class="fa-solid fa-eye" style="color:#16a34a"></i></button>') +
        '</div></div>';
    }).join('');
    $('duList').querySelectorAll('.du-hide-btn,.du-show-btn').forEach(function (btn) {
      btn.addEventListener('click', function () {
        var el = btn.closest('.vle-post-item');
        setDailyUpdate(el.getAttribute('data-name'), el.getAttribute('data-url'), btn.classList.contains('du-show-btn'));
      });
    });
  }

  // Insert or flip is_active for (section, url).
  async function setDailyUpdate(name, url, active) {
    var sec = $('duSection').value;
    var msg = $('duMsg');
    if (!active && !confirm('Ye item homepage se hata dein?\n' + name)) return;
    var row = duRowFor(sec, url);
    var res = row
      ? await client.from('daily_updates').update({ is_active: active, name: name, updated_at: new Date().toISOString() }).eq('id', row.id)
      : await client.from('daily_updates').insert({ section: sec, name: name, url: url, is_active: active });
    if (res.error) { showMsg(msg, 'Save nahi hua: ' + res.error.message, false); return; }
    showMsg(msg, active ? 'Homepage par dikh raha hai.' : 'Homepage se hata diya.', true);
    loadDailyUpdates();
  }

  async function onDuSubmit(e) {
    e.preventDefault();
    var name = $('duName').value.trim().replace(/\s+/g, ' ');
    var url = $('duUrl').value.trim();
    if (name.length < 3) { showMsg($('duMsg'), 'Naam kam se kam 3 akshar.', false); return; }
    if (!/^https?:\/\//i.test(url)) { showMsg($('duMsg'), 'Link https:// se shuru ho.', false); return; }
    $('duAddBtn').disabled = true;
    await setDailyUpdate(name, url, true);
    $('duAddBtn').disabled = false;
    if ($('duMsg').classList.contains('ok')) { $('duName').value = ''; $('duUrl').value = ''; }
  }

  async function setStatus(itemEl, approve) {
    var id = itemEl.getAttribute('data-id');
    if (!approve && !confirm('Ye VLE signup reject/remove kar dein?')) return;
    itemEl.style.opacity = '.5';
    if (approve) await client.from('vle_profiles').update({ is_approved: true }).eq('id', id);
    else await client.from('vle_profiles').delete().eq('id', id);
    loadPending();
  }

  async function checkAdmin(session) {
    var chk = await client.from('admin_users').select('id').eq('id', session.user.id).maybeSingle();
    return !!(chk.data && chk.data.id);
  }

  function showApp() {
    $('vleAdminLoadingScreen').style.display = 'none';
    $('vleAdminLoginScreen').style.display = 'none';
    $('vleAdminApp').style.display = '';
    loadPending();
    loadJfwToggle();
    loadDailyUpdates();
  }

  async function boot() {
    client = await window.TsjVleAuth.ensureClient();
    if (!client) { $('vleAdminLoadingScreen').innerHTML = 'Auth service unavailable.'; return; }
    var session = await window.TsjVleAuth.getSession();
    if (session && await checkAdmin(session)) { showApp(); return; }
    if (session) {
      // Logged in but not an admin — sign out so the login form is clean.
      await client.auth.signOut();
    }
    $('vleAdminLoadingScreen').style.display = 'none';
    $('vleAdminLoginScreen').style.display = '';
  }

  document.getElementById('vleAdminLoginForm').addEventListener('submit', async function (e) {
    e.preventDefault();
    var email = $('vleAdminEmail').value.trim();
    var password = $('vleAdminPassword').value;
    var msg = $('vleAdminLoginMsg');
    var res = await window.TsjVleAuth.signIn(email, password);
    if (res.error) { showMsg(msg, res.error.message, false); return; }
    if (!(await checkAdmin(res.data.session))) {
      showMsg(msg, 'Ye account admin list mein nahi hai.', false);
      await client.auth.signOut();
      return;
    }
    showApp();
  });

  document.getElementById('vleAdminLogoutBtn').addEventListener('click', async function () {
    if (client) await client.auth.signOut();
    location.href = '/vle/admin/';
  });

  // Recovery email -> /vle/reset-password/ (must be in Supabase Auth -> URL
  // Configuration -> Redirect URLs). Same message whether or not the email
  // exists, so this can't be used to probe accounts.
  $('vleAdminForgot').addEventListener('click', async function (e) {
    e.preventDefault();
    var email = $('vleAdminEmail').value.trim();
    var msg = $('vleAdminLoginMsg');
    if (!email) { showMsg(msg, 'Pehle upar email likho.', false); return; }
    var c = await window.TsjVleAuth.ensureClient();
    if (!c) { showMsg(msg, 'Auth service unavailable.', false); return; }
    var res = await c.auth.resetPasswordForEmail(email, { redirectTo: location.origin + '/vle/reset-password/' });
    if (res.error) { showMsg(msg, res.error.message, false); return; }
    showMsg(msg, 'Agar ye email registered hai to reset link bhej diya. Gmail (Spam bhi) dekho.', true);
  });

  $('jfwToggle').addEventListener('change', onJfwToggleChange);
  $('duForm').addEventListener('submit', onDuSubmit);
  $('duSection').addEventListener('change', function () { if (duJson) renderDailyUpdates(); });

  boot();
})();
