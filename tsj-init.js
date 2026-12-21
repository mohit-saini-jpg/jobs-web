// tsj-init.js — Header injection
// Audit Fix R6: Extracted from inline scripts to enable CSP without unsafe-inline
(function(){
  var h=document.getElementById('headerPlaceholder');
  if(!h) return;
  // Hand-written pages (tools, policy pages) do not ship these; the shared header needs both.
  if(!document.querySelector('link[href*="/fonts/fa/"]')){
    var l=document.createElement('link'); l.rel='stylesheet'; l.href='/fonts/fa/all.min.css';
    document.head.appendChild(l);
  }
  if(!document.querySelector('script[src*="tsj-menu.js"]')){
    var m=document.createElement('script'); m.src='/tsj-menu.js'; m.defer=true;
    document.head.appendChild(m);
  }
  // The browser keeps header.html for the hour that vercel.json allows, so an edited
  // header reaches returning visitors within an hour. Asking every time cost a request per page.
  fetch('/header.html')
    .then(function(r){return r.ok?r.text():null})
    .catch(function(){return null})
    .then(function(t){
      if(t&&h){
        h.outerHTML=t;
        // tsj-menu.js (deferred) may not have defined __TSJ_INIT_HEADER yet,
        // so retry a few times until it's available. The delegated dropdown
        // handler in tsj-menu.js also works independently of this.
        var tries=0;
        (function callInit(){
          if(window.__TSJ_INIT_HEADER){ window.__TSJ_INIT_HEADER(); return; }
          if(tries++ < 40){ setTimeout(callInit, 50); }
        })();
      }
    });
})();

// TSJ AI floating assistant — loaded on every page that includes this file.
// Deferred script tag (not a fetch+eval) so it behaves like a normal script
// include: cached by the browser, executes after parse, doesn't block render.
(function(){
  if(document.querySelector('script[src^="/tsj-chat.js"]')) return;
  var s = document.createElement('script');
  s.src = '/tsj-chat.js';
  s.defer = true;
  document.head.appendChild(s);
})();
