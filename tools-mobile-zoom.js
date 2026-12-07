/* Shared usability layer for every tool page (the file name is kept because
   all tool pages already load it).
   It used to force a 650-800px desktop layout on phones, which made text and
   buttons very small. Phones now get the normal responsive layout, plus
   bigger tap targets, keyboard access to upload boxes and auto-scroll to the
   result. */
(function () {
  'use strict';

  var CSS =
    '.upload-zone:focus-visible,button:focus-visible,select:focus-visible,input:focus-visible{outline:3px solid #2563eb;outline-offset:2px}' +
    '.result-card{scroll-margin-top:70px}' +
    '@media (max-width:640px){' +
    'body{-webkit-text-size-adjust:100%;text-size-adjust:100%}' +
    '.main-container{padding-left:12px!important;padding-right:12px!important}' +
    '.main-container .card{padding:16px 14px!important}' +
    '.upload-zone{padding:28px 14px!important}' +
    '.form-grid{grid-template-columns:minmax(0,1fr)!important}' +
    'select,textarea,input[type=text],input[type=number],input[type=password]{font-size:16px!important;max-width:100%}' +
    'select,input[type=text],input[type=number],input[type=password]{min-height:44px}' +
    '.action-row{flex-direction:column;align-items:stretch!important}' +
    '.action-row>button,.btn-primary,.btn-secondary,.btn-dl{min-height:48px;font-size:1rem}' +
    '.action-row>button,.btn-dl{width:100%;justify-content:center}' +
    '.faq-q{min-height:44px}' +
    '.adj-preset,.tkb-p{min-height:36px!important;padding-left:12px!important;padding-right:12px!important}' +
    '}' +
    '@media (max-width:480px){.features-grid{grid-template-columns:minmax(0,1fr)!important}}';

  function ready() {
    var style = document.createElement('style');
    style.textContent = CSS;
    document.body.appendChild(style);   // last in the page, so it wins over page styles

    document.querySelectorAll('.upload-zone').forEach(function (zone) {
      if (zone.hasAttribute('tabindex')) return;
      zone.tabIndex = 0;
      zone.setAttribute('role', 'button');
      zone.addEventListener('keydown', function (e) {
        if (e.target === zone && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault();
          zone.click();
        }
      });
    });

    document.querySelectorAll('.result-card').forEach(function (card) {
      var shown = card.classList.contains('show');
      new MutationObserver(function () {
        var now = card.classList.contains('show');
        if (now && !shown) card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        shown = now;
      }).observe(card, { attributes: true, attributeFilter: ['class'] });
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', ready);
  else ready();
})();
