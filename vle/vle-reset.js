/* /vle/reset-password/ — set a new password after a Supabase recovery link.
   The email link (redirectTo /vle/reset-password/) carries #access_token...;
   supabase-js (detectSessionInUrl) turns it into a session on client init.
   Then auth.updateUser({ password }). The token is removed from the address
   bar right away so it is not left in history or shared by copy-paste. */
(function () {
  function $(id) { return document.getElementById(id); }
  function showMsg(text, ok) {
    var el = $('rpMsg');
    el.textContent = text;
    el.className = 'vle-msg show ' + (ok ? 'ok' : 'err');
  }

  async function boot() {
    var hadToken = /access_token=|type=recovery|code=/.test(location.hash + location.search);
    var client = await window.TsjVleAuth.ensureClient();
    if (!client) { $('rpInfo').textContent = 'Auth service unavailable.'; return; }
    // give supabase-js a moment to read the URL hash
    var session = await window.TsjVleAuth.getSession();
    if (!session && hadToken) {
      await new Promise(function (r) { setTimeout(r, 800); });
      session = await window.TsjVleAuth.getSession();
    }
    if (hadToken) history.replaceState(null, '', location.pathname);
    if (!session) {
      $('rpInfo').textContent = 'Link purana ya galat hai. Admin/VLE login page par "Password bhool gaye?" se naya link mangao.';
      return;
    }
    $('rpInfo').textContent = 'Account: ' + (session.user && session.user.email || '');
    $('rpForm').style.display = '';

    $('rpForm').addEventListener('submit', async function (e) {
      e.preventDefault();
      var p1 = $('rpPass').value, p2 = $('rpPass2').value;
      if (p1.length < 8) { showMsg('Password kam se kam 8 akshar ka ho.', false); return; }
      if (p1 !== p2) { showMsg('Dono password alag hain.', false); return; }
      $('rpBtn').disabled = true;
      var res = await client.auth.updateUser({ password: p1 });
      $('rpBtn').disabled = false;
      if (res.error) { showMsg('Save nahi hua: ' + res.error.message, false); return; }
      $('rpForm').style.display = 'none';
      // end every session (also the one from the emailed link), then log in fresh
      await client.auth.signOut({ scope: 'global' });
      showMsg('Password badal gaya. Ab naye password se login karo.', true);
      $('rpInfo').innerHTML = '<a href="/vle/admin/">Admin login</a> · <a href="/vle/login/">VLE login</a>';
    });
  }
  boot();
})();
