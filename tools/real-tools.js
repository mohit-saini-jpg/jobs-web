/* Working implementations for: image-to-pdf, pdf-to-word, video-to-mp3, video-trim, screen-recorder.
   Everything runs in the browser; no file is uploaded. */
(function () {
  'use strict';
  var tool = document.currentScript.getAttribute('data-tool');
  var $ = function (id) { return document.getElementById(id); };
  var input = $('main-file'), zone = $('dropzone') || document.querySelector('.upload-zone'), preview = $('file-preview');
  var btn = $('process-btn'), reset = $('reset-btn'), card = $('result-card');
  var files = [], resultUrl = null, recorder = null;

  function size(b) { return b < 1024 ? b + ' B' : b < 1048576 ? (b / 1024).toFixed(1) + ' KB' : (b / 1048576).toFixed(1) + ' MB'; }
  function progress(pct, msg) {
    $('progress-wrap').style.display = 'block';
    $('pbar').style.width = pct + '%';
    $('pmsg').textContent = msg;
  }
  function fail(msg) { progress(0, '⚠️ ' + msg); }
  function opt(name) { var el = document.querySelector('[data-opt="' + name + '"]'); return el ? el.value.trim() : ''; }
  function loadScript(src) {
    return new Promise(function (resolve, reject) {
      var s = document.createElement('script');
      s.src = src;
      s.onload = resolve;
      s.onerror = function () { s.remove(); reject(new Error('Internet check karein, zaroori library load nahi hui.')); };
      document.head.appendChild(s);
    });
  }
  function seconds(text, fallback) {
    if (!text) return fallback;
    var parts = text.split(':').map(Number);
    if (parts.some(isNaN)) throw new Error('Time is tarah likhein: 00:01:30');
    return parts.reduce(function (total, n) { return total * 60 + n; }, 0);
  }
  function baseName(f) { return f.name.replace(/\.[^.]+$/, ''); }

  function showResult(blob, name, stats) {
    if (resultUrl) URL.revokeObjectURL(resultUrl);
    resultUrl = URL.createObjectURL(blob);
    $('stat-row').innerHTML = '';
    stats.concat([['Output Size', size(blob.size)]]).forEach(function (s) {
      var box = document.createElement('div');
      box.className = 'stat-box';
      box.innerHTML = '<div class="stat-val"></div><div class="stat-lbl"></div>';
      box.firstChild.textContent = s[1];
      box.lastChild.textContent = s[0];
      $('stat-row').appendChild(box);
    });
    var old = card.querySelector('.rt-preview');
    if (old) old.remove();
    var kind = blob.type.split('/')[0];
    if (kind === 'video' || kind === 'audio') {
      var player = document.createElement(kind);
      player.className = 'rt-preview';
      player.controls = true;
      player.src = resultUrl;
      player.style.cssText = 'width:100%;max-height:320px;margin:10px 0';
      card.insertBefore(player, $('dl-btn'));
    }
    $('dl-btn').onclick = function () {
      var a = document.createElement('a');
      a.href = resultUrl;
      a.download = name;
      document.body.appendChild(a);
      a.click();
      a.remove();
    };
    card.classList.add('show');
    progress(100, 'Ho gaya! Niche se download karein.');
    card.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }

  function pick(list) {
    files = Array.prototype.slice.call(list, 0, input.multiple ? 50 : 1);
    card.classList.remove('show');
    $('progress-wrap').style.display = 'none';
    if (!files.length) { preview.classList.remove('show'); return; }
    preview.classList.add('show');
    preview.querySelector('.file-name').textContent = files.length > 1 ? files.length + ' files selected' : files[0].name;
    preview.querySelector('.file-size').textContent = size(files.reduce(function (n, f) { return n + f.size; }, 0));
  }
  function clearAll() {
    input.value = '';
    pick([]);
    card.classList.remove('show');
  }

  if (tool !== 'screen-recorder') {
    zone.setAttribute('role', 'button');
    zone.tabIndex = 0;
    zone.addEventListener('click', function () { input.click(); });
    zone.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); } });
    zone.addEventListener('dragover', function (e) { e.preventDefault(); });
    zone.addEventListener('drop', function (e) { e.preventDefault(); if (e.dataTransfer.files.length) pick(e.dataTransfer.files); });
    input.addEventListener('change', function () { pick(input.files); });
    preview.querySelector('.file-remove').addEventListener('click', clearAll);
  }
  reset.addEventListener('click', clearAll);
  document.querySelectorAll('.faq-q').forEach(function (b) {
    b.addEventListener('click', function () {
      b.classList.toggle('open');
      b.nextElementSibling.classList.toggle('open');
    });
  });

  var run = {
    'image-to-pdf': async function () {
      progress(10, 'Library load ho rahi hai...');
      if (!window.jspdf) await loadScript('https://cdnjs.cloudflare.com/ajax/libs/jspdf/2.5.1/jspdf.umd.min.js');
      var sizeChoice = opt('page'), margin = Number(opt('margin') || 0), pdf = null;
      for (var i = 0; i < files.length; i++) {
        progress(10 + 80 * i / files.length, 'Image ' + (i + 1) + ' / ' + files.length);
        var bmp = await createImageBitmap(files[i]).catch(function () { throw new Error(files[i].name + ' image nahi khul rahi.'); });
        var canvas = document.createElement('canvas');
        canvas.width = bmp.width;
        canvas.height = bmp.height;
        var g = canvas.getContext('2d');
        g.fillStyle = '#fff';
        g.fillRect(0, 0, canvas.width, canvas.height);
        g.drawImage(bmp, 0, 0);
        var data = canvas.toDataURL('image/jpeg', 0.92);
        var landscape = bmp.width > bmp.height;
        var format = sizeChoice === 'image' ? [bmp.width * 0.75, bmp.height * 0.75] : sizeChoice || 'a4';
        var orientation = landscape ? 'l' : 'p';
        if (!pdf) pdf = new window.jspdf.jsPDF({ unit: 'pt', format: format, orientation: orientation });
        else pdf.addPage(format, orientation);
        var W = pdf.internal.pageSize.getWidth(), H = pdf.internal.pageSize.getHeight();
        var m = sizeChoice === 'image' ? 0 : margin;
        var k = Math.min((W - 2 * m) / bmp.width, (H - 2 * m) / bmp.height);
        pdf.addImage(data, 'JPEG', (W - bmp.width * k) / 2, (H - bmp.height * k) / 2, bmp.width * k, bmp.height * k);
        bmp.close();
      }
      showResult(pdf.output('blob'), baseName(files[0]) + '.pdf', [['Pages', files.length]]);
    },

    'pdf-to-word': async function () {
      progress(10, 'Library load ho rahi hai...');
      if (!window.pdfjsLib) await loadScript('https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.min.js');
      if (!window.JSZip) await loadScript('https://cdnjs.cloudflare.com/ajax/libs/jszip/3.10.1/jszip.min.js');
      window.pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
      var doc = await window.pdfjsLib.getDocument({ data: await files[0].arrayBuffer() }).promise.catch(function (e) {
        throw new Error(e && e.name === 'PasswordException' ? 'PDF locked hai. Pehle PDF Unlock tool use karein.' : 'Ye PDF khul nahi rahi.');
      });
      var esc = function (t) {
        return t.replace(/[\x00-\x08\x0B\x0C\x0E-\x1F]/g, '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
      };
      var body = '', chars = 0;
      for (var n = 1; n <= doc.numPages; n++) {
        progress(10 + 80 * n / doc.numPages, 'Page ' + n + ' / ' + doc.numPages);
        var content = await (await doc.getPage(n)).getTextContent();
        var lines = [], line = '', y = null;
        content.items.forEach(function (item) {
          var iy = Math.round(item.transform[5]);
          if (y !== null && Math.abs(iy - y) > 2) { lines.push(line); line = ''; }
          y = iy;
          line += item.str;
        });
        lines.push(line);
        lines.forEach(function (l) {
          chars += l.trim().length;
          body += '<w:p><w:r><w:t xml:space="preserve">' + esc(l) + '</w:t></w:r></w:p>';
        });
        if (n < doc.numPages) body += '<w:p><w:r><w:br w:type="page"/></w:r></w:p>';
      }
      if (!chars) throw new Error('Is PDF mein text nahi hai (scanned photo hai). Iska Word text nahi ban sakta.');
      var zip = new window.JSZip();
      zip.file('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>');
      zip.file('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>');
      zip.file('word/document.xml', '<?xml version="1.0" encoding="UTF-8"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>' + body + '</w:body></w:document>');
      var blob = await zip.generateAsync({ type: 'blob', mimeType: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
      showResult(blob, baseName(files[0]) + '.docx', [['Pages', doc.numPages]]);
    },

    'video-to-mp3': async function () {
      var format = opt('format'), kbps = Number(opt('kbps') || 128);
      progress(10, 'Audio nikala ja raha hai...');
      var ctx = new (window.AudioContext || window.webkitAudioContext)();
      var audio;
      try { audio = await ctx.decodeAudioData(await files[0].arrayBuffer()); }
      catch (e) { throw new Error('Is video ki audio nahi mili ya format support nahi hai. MP4 ya WebM try karein.'); }
      finally { ctx.close(); }
      var rate = audio.sampleRate;
      var from = Math.floor(seconds(opt('start'), 0) * rate);
      var to = Math.min(audio.length, Math.floor(seconds(opt('end'), audio.duration) * rate));
      if (to <= from) throw new Error('End time, start time se baad ka hona chahiye.');
      var channels = Math.min(2, audio.numberOfChannels), pcm = [];
      for (var c = 0; c < channels; c++) {
        var src = audio.getChannelData(c), out = new Int16Array(to - from);
        for (var i = from; i < to; i++) out[i - from] = Math.max(-1, Math.min(1, src[i])) * 32767;
        pcm.push(out);
      }
      var stats = [['Duration', Math.round((to - from) / rate) + ' sec']];
      if (format === 'wav') {
        var n = pcm[0].length, buf = new ArrayBuffer(44 + n * channels * 2), v = new DataView(buf);
        var str = function (o, s) { for (var j = 0; j < s.length; j++) v.setUint8(o + j, s.charCodeAt(j)); };
        str(0, 'RIFF'); v.setUint32(4, 36 + n * channels * 2, true); str(8, 'WAVEfmt '); v.setUint32(16, 16, true);
        v.setUint16(20, 1, true); v.setUint16(22, channels, true); v.setUint32(24, rate, true);
        v.setUint32(28, rate * channels * 2, true); v.setUint16(32, channels * 2, true); v.setUint16(34, 16, true);
        str(36, 'data'); v.setUint32(40, n * channels * 2, true);
        for (var s = 0, at = 44; s < n; s++) for (var ch = 0; ch < channels; ch++, at += 2) v.setInt16(at, pcm[ch][s], true);
        showResult(new Blob([buf], { type: 'audio/wav' }), baseName(files[0]) + '.wav', stats);
        return;
      }
      if (!window.lamejs) await loadScript('https://cdn.jsdelivr.net/npm/lamejs@1.2.1/lame.min.js');
      var enc = new window.lamejs.Mp3Encoder(channels, rate, kbps), parts = [];
      for (var p = 0; p < pcm[0].length; p += 1152) {
        var chunk = enc.encodeBuffer(pcm[0].subarray(p, p + 1152), channels > 1 ? pcm[1].subarray(p, p + 1152) : undefined);
        if (chunk.length) parts.push(chunk);
        if (p % (1152 * 300) === 0) {
          progress(20 + 75 * p / pcm[0].length, 'MP3 ban rahi hai...');
          await new Promise(function (r) { setTimeout(r, 0); });
        }
      }
      parts.push(enc.flush());
      showResult(new Blob(parts, { type: 'audio/mpeg' }), baseName(files[0]) + '.mp3', stats);
    },

    'video-trim': async function () {
      var video = document.createElement('video');
      if (!window.MediaRecorder || !(video.captureStream || video.mozCaptureStream)) {
        throw new Error('Is browser mein video trim nahi hota. Chrome use karein.');
      }
      var url = URL.createObjectURL(files[0]);
      var ctx = new (window.AudioContext || window.webkitAudioContext)();
      try {
        video.src = url;
        video.playsInline = true;
        await new Promise(function (resolve, reject) {
          video.onloadedmetadata = resolve;
          video.onerror = function () { reject(new Error('Ye video format browser mein nahi chalta. MP4 ya WebM try karein.')); };
        });
        if (!isFinite(video.duration)) {
          video.currentTime = 1e7;
          await new Promise(function (r) { video.ontimeupdate = r; });
          video.ontimeupdate = null;
        }
        var start = seconds(opt('start'), 0), end = Math.min(video.duration, seconds(opt('end'), video.duration));
        if (end <= start) throw new Error('End time, start time se baad ka hona chahiye.');
        video.currentTime = start;
        await new Promise(function (r) { video.onseeked = r; });
        var dest = ctx.createMediaStreamDestination();
        ctx.createMediaElementSource(video).connect(dest);   // sound goes to the file, not the speaker
        await ctx.resume();
        var picture = video.captureStream ? video.captureStream() : video.mozCaptureStream();
        await video.play();
        var stream = new MediaStream(picture.getVideoTracks().concat(dest.stream.getAudioTracks()));
        var type = ['video/mp4', 'video/webm'].filter(function (t) { return MediaRecorder.isTypeSupported(t); })[0];
        var rec = new MediaRecorder(stream, type ? { mimeType: type } : undefined), parts = [];
        rec.ondataavailable = function (e) { if (e.data.size) parts.push(e.data); };
        var stopped = new Promise(function (r) { rec.onstop = r; });
        rec.start(500);
        await new Promise(function (resolve) {
          var timer = setInterval(function () {
            progress(Math.min(99, 100 * (video.currentTime - start) / (end - start)), 'Trim ho raha hai, page khula rakhein...');
            if (video.currentTime >= end || video.ended) { clearInterval(timer); resolve(); }
          }, 100);
        });
        rec.stop();
        video.pause();
        await stopped;
        var mime = (rec.mimeType || type || 'video/webm').split(';')[0];
        showResult(new Blob(parts, { type: mime }), baseName(files[0]) + '-trim.' + (mime === 'video/mp4' ? 'mp4' : 'webm'),
          [['Duration', Math.round(end - start) + ' sec']]);
      } finally {
        ctx.close();
        URL.revokeObjectURL(url);
      }
    },

    'screen-recorder': async function () {
      if (recorder) { recorder.stop(); return; }
      var source = opt('source'), md = navigator.mediaDevices;
      if (!md || !window.MediaRecorder || (source === 'screen' && !md.getDisplayMedia)) {
        throw new Error('Is phone/browser mein screen record nahi hoti. Computer par Chrome use karein, ya "Camera" chunein.');
      }
      var height = Number(opt('quality') || 720), stream;
      var wantMic = opt('mic') === 'yes';
      try {
        if (source === 'screen') {
          stream = await md.getDisplayMedia({ video: { height: { ideal: height } }, audio: true });
          if (wantMic) {
            var mic = await md.getUserMedia({ audio: true });
            // microphone replaces tab audio so one clear track is recorded
            stream.getAudioTracks().forEach(function (t) { stream.removeTrack(t); t.stop(); });
            mic.getAudioTracks().forEach(function (t) { stream.addTrack(t); });
          }
        } else {
          stream = await md.getUserMedia({ video: source === 'camera' ? { height: { ideal: height } } : false, audio: source === 'audio' || wantMic });
        }
      } catch (e) {
        throw new Error('Permission nahi mili. Dobara button dabakar "Allow" chunein.');
      }
      var parts = [], began = Date.now();
      var rec = new MediaRecorder(stream);
      recorder = rec;
      var timer = setInterval(function () {
        progress(100, '🔴 Recording... ' + Math.round((Date.now() - began) / 1000) + ' sec');
      }, 500);
      rec.ondataavailable = function (e) { if (e.data.size) parts.push(e.data); };
      rec.onstop = function () {
        clearInterval(timer);
        stream.getTracks().forEach(function (t) { t.stop(); });
        recorder = null;
        btn.textContent = '⏺️ Recording Shuru Karein';
        var mime = (rec.mimeType || 'video/webm').split(';')[0];
        showResult(new Blob(parts, { type: mime }), 'recording.' + (mime.indexOf('mp4') > 0 ? 'mp4' : 'webm'),
          [['Duration', Math.round((Date.now() - began) / 1000) + ' sec']]);
      };
      var video = stream.getVideoTracks()[0];
      if (video) video.onended = function () { if (rec.state !== 'inactive') rec.stop(); };
      rec.start(500);
      btn.textContent = '⏹️ Recording Band Karein';
    }
  }[tool];

  btn.addEventListener('click', async function () {
    if (tool !== 'screen-recorder' && !files.length) { fail('Pehle file select karein.'); return; }
    card.classList.remove('show');
    if (tool !== 'screen-recorder') btn.disabled = true;
    try { await run(); }
    catch (e) { fail(e && e.message ? e.message : 'Kuch galat ho gaya. Dobara try karein.'); }
    finally { btn.disabled = false; }
  });
})();
