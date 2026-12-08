/* Guided layout for every tool page: choose a file, set what matters, download.
   It only shows, hides and labels things; each tool's own code does the work. */
(function () {
  'use strict';

  /* Per tool:
     go    - text of the main button
     pick  - text of the upload button
     fold  - optional settings, hidden behind "Aur options"
             ("^selector" means: the whole block inside the card that holds it) */
  var ADJUST = ['.section-title', '#livePreviewWrap', '.adj-grid', 'label.toggle-row', '#rsBody', '#tsBody'];
  var SIZE_MORE = ['.form-grid > .form-group:nth-child(n+4)', '^#bgRemove', '^#printPreset'];
  var TOOLS = {
    'merge-pdf': { go: 'PDF Jodein', pick: 'PDF Files Chunein' },
    'split-pdf': { go: 'PDF Alag Karein', pick: 'PDF Chunein' },
    'rotate-pdf': { go: 'Ghumayi Hui PDF Banayein', pick: 'PDF Chunein' },
    'reorder-pdf': { go: 'Nayi PDF Banayein', pick: 'PDF Chunein' },
    'compress-pdf': { go: 'PDF Chhoti Karein', pick: 'PDF Chunein', moreLast: true, fold: ['.card > .form-grid', '.target-size-block .info-box', '#target-size-slider', '.slider-range-labels'] },
    'pdf-to-word': { go: 'Word File Banayein', pick: 'PDF Chunein' },
    'pdf-to-any-format': { pick: 'File Chunein' },
    'any-file-to-pdf': { go: 'PDF Banayein', pick: 'File Chunein' },
    'add-watermark': { go: 'Watermark Lagayein', pick: 'PDF Chunein', fold: ['.form-grid > .form-group:nth-child(n+5)'] },
    'pdf-lock': { go: 'Password Lagayein', pick: 'PDF Chunein', fold: ['.form-grid > .form-group:nth-child(n+3)', '.card-title-sub', '.perm-grid'] },
    'pdf-unlock': { go: 'Password Hatayein', pick: 'PDF Chunein' },
    'sign-pdf': { go: 'Sign Wali PDF Banayein', pick: 'PDF Chunein', gate: false },  // signature pad measures itself on load
    'pdf-brightness': { pick: 'PDF Chunein' },
    'image-to-pdf': { go: 'PDF Banayein', pick: 'Photos Chunein' },
    'compress-image': { go: 'Photo Chhoti Karein', pick: 'Photo Chunein', fold: ['.card > .form-grid'] },
    'image-resizer': { go: 'Size Badlein', pick: 'Photo Chunein', fold: SIZE_MORE.concat(['.adj-panel']) },
    'signature-resizer': { go: 'Signature Taiyaar Karein', pick: 'Signature Ki Photo Chunein', fold: SIZE_MORE.concat(['#fineRotRow']) },
    'jpg-to-png': { go: 'PNG Banayein', pick: 'JPG Photo Chunein', fold: ADJUST },
    'png-to-jpg': { go: 'JPG Banayein', pick: 'PNG Photo Chunein', fold: ADJUST },
    'webp-to-jpg': { go: 'JPG Banayein', pick: 'WEBP Photo Chunein', fold: ADJUST },
    'heic-to-jpg': { go: 'JPG Banayein', pick: 'HEIC Photo Chunein', fold: ADJUST },
    'photo-editor': { go: 'Photo Taiyaar Karein', pick: 'Photo Chunein', sections: [
      ['🌟 Photo saaf karein (brightness, rang)', ['^#brightRange']],
      ['📝 Photo par naam aur date likhein', ['^#textBody']],
      ['📐 Photo ka size chunein', ['^#jobPreset', '^#printPreset']],
      ['📦 File size (KB) set karein', ['.kb-section']]] },
    'image-merge': { pick: null, sections: [
      ['✂️ Crop aur ghumane ke button', ['.crop-editor-actions']],
      ['✨ Rang aur brightness (zaroori nahi)', ['.output-adjust-grid > .card:nth-child(2)']]] },
    'bulk-image-resize': { go: 'Sab Photos Badlein', pick: 'Photos Chunein', fold: ['#adjust-card'] },
    'convert-any-format': { go: 'Format Badlein', pick: 'Photos Chunein', fold: ['#adjust-card'] },
    'background-remove': { go: 'Background Hatayein', pick: 'Photo Chunein' },
    'video-compress': { pick: 'Video Chunein' },
    'video-convert': { go: 'Video Badlein', pick: 'Video Chunein', fold: ['.form-grid > .form-group:nth-child(n+3)', 'details.advanced-opts'] },
    'video-to-mp3': { go: 'Audio Nikaalein', pick: 'Video Chunein', fold: ['.form-grid > .form-group:nth-child(n+2)'] },
    'video-trim': { go: 'Video Kaatein', pick: 'Video Chunein' },
    'video-editor': { go: 'Videos Jodein', pick: 'Videos Chunein' },
    'audio-convert': { go: 'Audio Badlein', pick: 'Audio Chunein', fold: ['.form-grid > .form-group:nth-child(n+3)', '^^.eq-wrap'] },
    'audio-merge': { pick: 'Audio Files Chunein' },
    'audio-trim': { pick: 'Audio Chunein' },
    'screen-recorder': { gate: false }
  };

  var slug = location.pathname.replace(/\/+$/, '').split('/').pop().replace(/\.html$/, '');
  var cfg = TOOLS[slug];
  var box = document.querySelector('.main-container');
  var each = function (list, fn) { Array.prototype.forEach.call(list, fn); };
  var make = function (tag, cls, text) {
    var el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text) el.textContent = text;
    return el;
  };

  function toggle(label, targets, before) {
    var btn = make('button', 'tsj-more', label);
    btn.type = 'button';
    btn.setAttribute('aria-expanded', 'false');
    btn.addEventListener('click', function () {
      var open = btn.getAttribute('aria-expanded') !== 'true';
      btn.setAttribute('aria-expanded', String(open));
      targets.forEach(function (t) { t.classList.toggle('tsj-open', open); });
      if (open) window.dispatchEvent(new Event('resize'));   // previews measure themselves again
    });
    before.parentNode.insertBefore(btn, before);
    return btn;
  }

  document.body.classList.add('tsj-page-' + slug);

  /* Audio Studio: only the upload box first, manual controls behind one button */
  if (slug === 'audio-studio') {
    var files = document.getElementById('file-input');
    var later = document.querySelectorAll('.app > div:first-child > .panel-card:nth-child(2), .app > div:nth-child(2)');
    var manual = Array.prototype.slice.call(document.querySelectorAll('.app .tabs, .app .tab-panel'));
    if (!files || !later.length || !manual.length) return;
    manual.forEach(function (el) { el.classList.add('tsj-adv'); });
    toggle('🎛️ Khud settings karein (zaroori nahi)', manual, manual[0]);
    each(later, function (el) { el.classList.add('tsj-gated'); });
    var show = function (list) {
      if (!list || !list.length) return;
      each(later, function (el) { el.classList.remove('tsj-gated'); });
      window.dispatchEvent(new Event('resize'));
    };
    document.addEventListener('change', function (e) { if (e.target === files) show(files.files); }, true);
    document.addEventListener('drop', function (e) { show(e.dataTransfer && e.dataTransfer.files); }, true);
    return;
  }

  if (!cfg || !box) return;   // other editors keep their own layout
  document.body.classList.add('tsj-ui');

  /* 1. fold the optional settings: one button per card, or one per named section */
  var sections = cfg.sections || (cfg.fold ? [['⚙️ Aur options (zaroori nahi)', cfg.fold]] : []);
  sections.forEach(function (section) {
    var folds = [];
    section[1].forEach(function (rule) {
      var wholeCard = rule.indexOf('^^') === 0;
      var holder = rule.charAt(0) === '^';
      each(box.querySelectorAll(rule.replace(/^\^+/, '')), function (el) {
        if (wholeCard) el = el.closest('.card') || el;
        else if (holder) while (el.parentElement && !el.parentElement.classList.contains('card')) el = el.parentElement;
        el.classList.add('tsj-adv');
        var host = el.classList.contains('card') ? el.parentElement : el.closest('.card') || el.parentElement;
        var group = folds.filter(function (f) { return f.host === host; })[0];
        if (!group) folds.push(group = { host: host, items: [] });
        group.items.push(el);
      });
    });
    folds.forEach(function (group) {
      group.items.sort(function (a, b) { return a.compareDocumentPosition(b) & 4 ? -1 : 1; });
      var first = group.items[0];
      while (first.parentElement !== group.host && first.parentElement.classList.contains('form-grid')) first = first.parentElement;
      var action = cfg && cfg.moreLast && group.host.querySelector('.action-row');   // main choice first
      toggle(section[0], group.items, action || first);
    });
  });

  /* 2. sort the page into: upload, work area, result, help */
  var blocks = Array.prototype.filter.call(box.children, function (el) { return !/^(SCRIPT|STYLE|LINK|INPUT)$/.test(el.tagName); });
  var isHelp = function (el) {
    return el.matches('.secure-note, .seo-copy') || el.querySelector('.how-steps, .features-grid, .faq-item, .related-grid') ||
      !el.querySelector('button, input, select, textarea, canvas, video, audio') && el.querySelector('h2, h3') && !el.id;
  };
  var upload = blocks.filter(function (el) { return el.querySelector('.upload-zone, input[type=file]') && !isHelp(el); })[0];
  var work = blocks.filter(function (el) {
    return el !== upload && !isHelp(el) && el.id !== 'result-card' && !el.matches('#alert, .upload-zone') && !el.querySelector('.upload-zone');
  });

  /* 3. long explanations go behind one button; FAQ and related tools stay */
  var about = blocks.filter(function (el) { return el.querySelector('.how-steps, .features-grid') || el.matches('.seo-copy') || isHelp(el) && el.matches('.card') && !el.querySelector('.faq-item, .related-grid'); });
  if (about.length) {
    about.forEach(function (el) { el.classList.add('tsj-about'); });
    toggle('📖 Is tool ke baare mein padhein', about, about[0]);
  }

  /* 4. upload button */
  if (cfg.pick !== null) {
    each(box.querySelectorAll('.upload-zone'), function (zone) {
      if (!zone.querySelector('.tsj-pick, button')) zone.appendChild(make('span', 'tsj-pick', '📁 ' + (cfg.pick || 'File Chunein')));
      var title = zone.querySelector('.upload-title');
      if (title) title.textContent = 'File yahan chhodein, ya button dabayein';
      var sub = zone.querySelector('.upload-sub');
      if (sub && !zone.querySelector('button')) sub.textContent = '🔒 File aapke phone/computer mein hi rehti hai';
    });
  }

  /* 5. main button says what it does */
  var go = document.getElementById('process-btn');
  if (go && cfg.go) go.textContent = cfg.go;

  /* 6. step bar and gating */
  if (cfg.gate === false || !upload) return;
  var steps = make('ol', 'tsj-steps');
  ['File chunein', 'Set karein', 'Download'].forEach(function (name, i) {
    var li = make('li', i ? '' : 'now');
    li.appendChild(make('b', '', String(i + 1)));
    li.appendChild(document.createTextNode(name));
    steps.appendChild(li);
  });
  box.insertBefore(steps, box.firstChild);

  var result = document.getElementById('result-card');
  function paint() {
    var has = document.body.classList.contains('tsj-has-file');
    var done = !!result && has && getComputedStyle(result).display !== 'none';
    var now = done ? 2 : has ? 1 : 0;
    each(steps.children, function (li, i) { li.className = i === now ? 'now' : i < now ? 'done' : ''; });
  }
  function setFile(has) {
    document.body.classList.toggle('tsj-has-file', has);
    work.forEach(function (el) { el.classList.toggle('tsj-gated', !has); });
    each(box.querySelectorAll('.upload-zone .tsj-pick'), function (p) {
      p.textContent = has ? '↻ Dusri file chunein' : '📁 ' + (cfg.pick || 'File Chunein');
    });
    paint();
  }
  setFile(false);

  /* capture phase: the settings are visible again before the tool's own code measures them */
  document.addEventListener('change', function (e) {
    if (e.target.type === 'file' && e.target.files && e.target.files.length) setFile(true);
  }, true);
  document.addEventListener('drop', function (e) {
    if (e.dataTransfer && e.dataTransfer.files.length) setFile(true);
  }, true);
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('#reset-btn, .file-remove')) setTimeout(function () { setFile(false); }, 0);
  });
  var preview = document.getElementById('file-preview');
  if (preview) new MutationObserver(function () {
    if (preview.classList.contains('show') && !document.body.classList.contains('tsj-has-file')) setFile(true);
  }).observe(preview, { attributes: true, attributeFilter: ['class'] });
  if (result) new MutationObserver(paint).observe(result, { attributes: true, attributeFilter: ['class', 'style'] });
})();

/* Big files can freeze a phone, because all the work happens on the device.
   Say so as soon as the file is picked, so it does not look like a hang. */
(function () {
  if (!window.matchMedia || !window.matchMedia('(pointer: coarse)').matches) return;
  var timer;
  function check(files) {
    var total = 0;
    for (var i = 0; files && i < files.length; i++) total += files[i].size;
    var video = files && files.length && /^video\//.test(files[0].type);
    var limit = (video ? 80 : 25) * 1024 * 1024;
    var note = document.getElementById('tsj-big-file');
    if (total <= limit) { if (note) note.remove(); return; }
    if (!note) {
      note = document.createElement('div');
      note.id = 'tsj-big-file';
      note.setAttribute('role', 'status');
      note.style.cssText = 'position:fixed;left:10px;right:10px;top:10px;z-index:100000;background:#fff7ed;' +
        'border:1px solid #fdba74;border-radius:10px;padding:12px 14px;color:#7c2d12;font:600 14px/1.5 sans-serif;' +
        'box-shadow:0 6px 20px rgba(0,0,0,.18)';
      note.addEventListener('click', function () { note.remove(); });
      document.body.appendChild(note);
    }
    note.textContent = '⏳ Badi file (' + Math.round(total / 1048576) + ' MB). Kaam hone mein samay lagega aur phone ' +
      'thodi der ruk sakta hai. Screen band na karein. (Band karne ke liye yahan dabayein)';
    clearTimeout(timer);
    timer = setTimeout(function () { note.remove(); }, 15000);
  }
  document.addEventListener('change', function (e) {
    if (e.target.type === 'file') check(e.target.files);
  }, true);
  document.addEventListener('drop', function (e) {
    if (e.dataTransfer) check(e.dataTransfer.files);
  }, true);
})();

/* Photo editors on phones: one row of tabs shows one group of options at a time. */
(function () {
  if (document.querySelector('.adjust-layout, #controlsCol')) document.body.classList.add('tsj-editor');
  function setTop() {
    var height = 0, bars = document.querySelectorAll('.navbar, .step-tabs');
    for (var i = 0; i < bars.length; i++) {
      if (/sticky|fixed/.test(getComputedStyle(bars[i]).position)) height += bars[i].offsetHeight;
    }
    document.documentElement.style.setProperty('--tsj-top', height + 'px');
  }
  setTop();
  window.addEventListener('resize', setTop);
  window.addEventListener('load', setTop);

  var column = document.querySelector('.adjust-controls-col');
  var preview = document.querySelector('.adjust-preview-col');
  if (!column || !preview) return;
  /* every direct .card-title starts a group; the first group (Auto Enhance) always stays */
  var groups = [];
  Array.prototype.forEach.call(column.children, function (el) {
    if (el.classList.contains('card-title')) groups.push({ name: el.textContent, items: [] });
    if (groups.length) groups[groups.length - 1].items.push(el);
  });
  if (groups.length < 4) return;
  groups.shift();

  var tabs = document.createElement('div');
  tabs.className = 'tsj-tabs';
  function show(chosen) {
    groups.forEach(function (group, i) {
      group.items.forEach(function (el) { el.classList.toggle('tsj-off', i !== chosen); });
      tabs.children[i].setAttribute('aria-pressed', i === chosen ? 'true' : 'false');
    });
  }
  function button(label, action) {
    var el = document.createElement('button');
    el.type = 'button';
    el.textContent = label;
    el.addEventListener('click', action);
    tabs.appendChild(el);
  }
  var start = 0;
  groups.forEach(function (group, i) {
    if (/filter/i.test(group.name)) start = i;
    button(group.name.replace(/\s*(\(Advanced\)|Karein|Adjust(ments?)?)\s*$/i, '').trim(), function () {
      show(i);
      /* bring the chosen options up to just under the preview */
      var gap = column.getBoundingClientRect().top - preview.getBoundingClientRect().bottom;
      if (gap < 0) window.scrollBy(0, gap);
    });
  });
  var reset = preview.querySelector(':scope > [onclick^="resetAdj"]');
  if (reset) button('↺ Reset', function () { reset.click(); });
  preview.appendChild(tabs);
  show(start);
})();
