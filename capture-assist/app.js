// Speaker Capture Assistant: work through a list of microphone positions, playing a burst of white noise for each and saving what the
// microphone hears as a WAV file. Based on Capture Assistant (same noise source, same 24-bit WAV writer, same averaged spectrum).

// ===== What gets captured =====
// Microphones in the order they are used. `id` is the prefix of the file name, matching the existing pack.
const MICS = [
  { id: 'SM57', label: 'Shure SM57', close: true },
  { id: 'SM58', label: 'Shure SM58', close: true },
  { id: 'AT2020', label: 'Audio-Technica AT2020' },
  { id: 'LCT440', label: 'Lewitt LCT 440 PURE' },
  { id: 'e906', label: 'Sennheiser e 906' },
  { id: 'SZ-R2', label: 'SubZero SZ-R2' },
];
const BASE_POSITIONS = ['Centre', 'CentreOffset', 'CapEdge', 'ConeMid', 'ConeEdge'];
const POSITIONS = [...BASE_POSITIONS, ...BASE_POSITIONS.map((p) => p + '45')];
const DISTANCES = ['Near', '-2cm', '0cm', '2cm', '5cm', '10cm']; // closest first
// Near and -2cm are only captured with the SM57 and SM58. In the existing pack they also stop short of the outer cone:
// Near at the centre, centre offset and cap edge; -2cm everywhere except the cone edge.
const NEAR_POSITIONS = new Set(['Centre', 'CentreOffset', 'CapEdge']);
const MINUS2_SKIP = new Set(['ConeEdge']);

const FADE_S = 0.25; // fade in and fade out
const HOLD_S = 3.0; // full level: the part that is saved
const TAIL_S = 0.6; // extra recording after the burst, to cover the delay through the interface and the air
const SAMPLE_RATE = 48000;
const FFT_SIZE = 16384;

const $ = (id) => document.getElementById(id);
const els = {
  status: $('status'), input: $('inputDevice'), channel: $('inputChannel'), channelField: $('channelField'), output: $('outputDevice'),
  outChannel: $('outputChannel'), outChannelField: $('outChannelField'),
  volume: $('volume'), volumeLabel: $('volumeLabel'), connect: $('connectBtn'), meterFill: $('meterFill'), meterLabel: $('meterLabel'),
  speaker: $('speakerName'), cab: $('cabSize'), mic: $('mic'), order: $('order'), folderBtn: $('folderBtn'), folderLabel: $('folderLabel'),
  voice: $('voice'), voiceState: $('voiceState'), next: $('next'), nextLabel: $('nextLabel'), nextCount: $('nextCount'), nextName: $('nextName'),
  nextFile: $('nextFile'), barFill: $('barFill'), list: $('list'), canvas: $('spectrum'), graphTitle: $('graphTitle'), graphInfo: $('graphInfo'),
};

// ===== State =====
let rows = []; // { pos, dist, file }
let selected = 0;
let done = new Set(); // file names already captured for the current speaker folder
let busy = false;
let rootDir = null; // FileSystemDirectoryHandle chosen by the user
let lastSpectrum = null;

const STORE_KEY = 'speaker-capture-ui';
function loadUi() {
  try { return JSON.parse(localStorage.getItem(STORE_KEY)) || {}; } catch { return {}; }
}
function saveUi() {
  const ui = {
    speaker: els.speaker.value, cab: els.cab.value, mic: els.mic.value, order: els.order.value, volume: els.volume.value,
    voice: els.voice.checked, input: els.input.value, output: els.output.value, channel: els.channel.value,
    outChannel: savedOutChannel,
  };
  try { localStorage.setItem(STORE_KEY, JSON.stringify(ui)); } catch { /* storage unavailable: nothing to do */ }
}

function setStatus(text, kind = '') {
  els.status.textContent = text;
  els.status.className = 'status' + (kind ? ' ' + kind : '');
}

// ===== The list =====
function allowed(mic, pos, dist) {
  if (dist !== 'Near' && dist !== '-2cm') return true;
  if (!mic.close) return false;
  const base = pos.replace(/45$/, '');
  return dist === 'Near' ? NEAR_POSITIONS.has(base) : !MINUS2_SKIP.has(base);
}

function buildRows() {
  const mic = MICS.find((m) => m.id === els.mic.value) || MICS[0];
  const out = [];
  const add = (pos, dist) => { if (allowed(mic, pos, dist)) out.push({ pos, dist, file: `${mic.id}-${pos}-${dist}.wav` }); };
  if (els.order.value === 'distance') for (const dist of DISTANCES) for (const pos of POSITIONS) add(pos, dist);
  else for (const pos of POSITIONS) for (const dist of DISTANCES) add(pos, dist);
  return out;
}

function speakerFolder() {
  const name = els.speaker.value.replace(/[\\/:*?"<>|]/g, ' ').replace(/\s+/g, ' ').trim();
  return name ? `${name} ${els.cab.value}` : '';
}

function renderList() {
  const groupKey = els.order.value === 'distance' ? 'dist' : 'pos';
  els.list.textContent = '';
  rows.forEach((row, i) => {
    const el = document.createElement('div');
    el.className = 'row' + (i === selected ? ' sel' : '') + (done.has(row.file) ? ' done' : '') + (i > 0 && rows[i - 1][groupKey] !== row[groupKey] ? ' group-start' : '');
    el.setAttribute('role', 'option');
    el.setAttribute('aria-selected', String(i === selected));
    el.dataset.index = String(i);
    const num = document.createElement('span'); num.className = 'num'; num.textContent = String(i + 1);
    const pos = document.createElement('span'); pos.className = 'pos'; pos.textContent = row.pos;
    const dist = document.createElement('span'); dist.className = 'dist'; dist.textContent = row.dist;
    const act = document.createElement('span'); act.className = 'act';
    if (i === selected) {
      const b = document.createElement('button');
      b.type = 'button'; b.className = 'go'; b.textContent = 'Go'; b.disabled = busy;
      b.addEventListener('click', (ev) => { ev.stopPropagation(); go(); });
      act.appendChild(b);
    } else if (done.has(row.file)) act.textContent = 'saved';
    el.append(num, pos, dist, act);
    el.addEventListener('click', () => select(i));
    els.list.appendChild(el);
  });
  renderNext();
}

function renderNext() {
  const row = rows[selected];
  els.next.classList.toggle('rec', busy);
  els.nextLabel.textContent = busy ? 'Capturing' : row && done.has(row.file) ? 'Next (already saved, will be replaced)' : 'Next';
  els.nextCount.textContent = rows.length ? `${selected + 1}/${rows.length}` : '';
  els.nextName.textContent = row ? `${row.pos} · ${row.dist}` : '–';
  const folder = speakerFolder();
  els.nextFile.textContent = row ? (folder ? folder + ' / ' : '') + row.file : '';
}

function select(i, scroll = true) {
  if (busy || !rows.length) return;
  selected = Math.max(0, Math.min(rows.length - 1, i));
  renderList();
  if (scroll) els.list.querySelector('.row.sel')?.scrollIntoView({ block: 'nearest' });
}

// Rebuilds run one after another, so two quick changes cannot interleave while the folder is being read.
let refreshQueue = Promise.resolve();
function refreshList(keepSelection = false) {
  refreshQueue = refreshQueue.then(() => rebuildList(keepSelection)).catch(() => {});
  return refreshQueue;
}

async function rebuildList(keepSelection) {
  const current = keepSelection && rows[selected] ? rows[selected].file : null;
  rows = buildRows();
  await scanDone();
  let i = current ? rows.findIndex((r) => r.file === current) : -1;
  if (i < 0) i = rows.findIndex((r) => !done.has(r.file));
  selected = Math.max(0, i);
  renderList();
  els.list.querySelector('.row.sel')?.scrollIntoView({ block: 'nearest' });
}

// ===== Saving: a folder chosen once, then every file goes into "<speaker> <cabinet>" inside it =====
const FS_OK = typeof window.showDirectoryPicker === 'function';

function idb(mode, fn) {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open('speaker-capture', 1);
    open.onupgradeneeded = () => open.result.createObjectStore('kv');
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const tx = open.result.transaction('kv', mode);
      const req = fn(tx.objectStore('kv'));
      tx.oncomplete = () => resolve(req && req.result);
      tx.onerror = () => reject(tx.error);
    };
  });
}

async function hasFolderAccess(ask) {
  if (!rootDir) return false;
  const opts = { mode: 'readwrite' };
  try {
    if ((await rootDir.queryPermission(opts)) === 'granted') return true;
    if (ask) return (await rootDir.requestPermission(opts)) === 'granted'; // needs a click or key press
  } catch { /* permission could not be asked for right now */ }
  return false;
}

async function updateFolderLabel() {
  if (!FS_OK) {
    els.folderBtn.disabled = true;
    els.folderLabel.textContent = 'This browser cannot write to a folder; files will arrive as downloads';
    return;
  }
  if (!rootDir) { els.folderLabel.textContent = 'No folder chosen'; return; }
  els.folderLabel.textContent = (await hasFolderAccess(false)) ? `Saving in “${rootDir.name}”` : `“${rootDir.name}” needs permission again: click Choose folder or Go`;
}

async function chooseFolder() {
  if (!FS_OK) return;
  try {
    if (rootDir && !(await hasFolderAccess(false)) && (await hasFolderAccess(true))) {
      // the remembered folder was simply re-allowed
    } else {
      rootDir = await window.showDirectoryPicker({ mode: 'readwrite', id: 'speaker-capture' });
      await idb('readwrite', (s) => s.put(rootDir, 'root')).catch(() => {});
    }
  } catch (err) {
    if (err && err.name !== 'AbortError') setStatus('Could not open the folder: ' + err.message, 'err');
  }
  await updateFolderLabel();
  await refreshList(true);
}

// Which files already exist for this speaker, so they show as saved.
async function scanDone() {
  done = new Set();
  const folder = speakerFolder();
  if (!folder || !(await hasFolderAccess(false))) return;
  try {
    const dir = await rootDir.getDirectoryHandle(folder);
    for await (const name of dir.keys()) done.add(name);
  } catch { /* the speaker folder does not exist yet */ }
}

async function saveWav(name, blob) {
  if (FS_OK && rootDir && (await hasFolderAccess(false))) {
    const dir = await rootDir.getDirectoryHandle(speakerFolder(), { create: true });
    const file = await dir.getFileHandle(name, { create: true });
    const writable = await file.createWritable();
    await writable.write(blob);
    await writable.close();
    return `${rootDir.name}/${speakerFolder()}/${name}`;
  }
  // Fallback for browsers without folder access: an ordinary download, as Capture Assistant does.
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
  return `Downloads/${name}`;
}

// ===== Audio =====
let ctx = null, stream = null, sourceNode = null, splitter = null, channelNode = null, analyser = null, workletNode = null, speechDest = null;
let outMerger = null;
let pendingBurst = null;
let savedOutChannel = '0'; // the output channel last chosen, kept even while the current device has fewer channels

async function listDevices() {
  if (!navigator.mediaDevices?.enumerateDevices) return;
  const devices = await navigator.mediaDevices.enumerateDevices();
  const fill = (sel, kind, fallback) => {
    const keep = sel.value;
    sel.textContent = '';
    sel.appendChild(new Option(fallback, ''));
    devices.filter((d) => d.kind === kind && d.deviceId && d.deviceId !== 'default' && d.deviceId !== 'communications')
      .forEach((d, i) => sel.appendChild(new Option(d.label || `${kind === 'audioinput' ? 'Input' : 'Output'} ${i + 1}`, d.deviceId)));
    if ([...sel.options].some((o) => o.value === keep)) sel.value = keep;
  };
  fill(els.input, 'audioinput', 'Default input');
  fill(els.output, 'audiooutput', 'Default output');
}

async function applyOutput() {
  if (!ctx) return;
  if (typeof ctx.setSinkId === 'function') {
    try { await ctx.setSinkId(els.output.value || ''); }
    catch (err) { setStatus('Could not switch the output: ' + err.message, 'err'); }
  } else if (els.output.value) {
    setStatus('This browser cannot choose the output device; the noise plays through the system default output.', 'warn');
  }
  routeOutput();
}

// Sends the mono noise to one output channel of the device. The destination is opened with all of the device's channels
// (e.g. 4 on a MOTU M4) and read as discrete channels, so nothing is up- or down-mixed into the others.
function routeOutput() {
  if (!ctx || !workletNode) return;
  const dest = ctx.destination;
  const n = Math.max(1, dest.maxChannelCount || 2);
  try { dest.channelCount = n; dest.channelCountMode = 'explicit'; dest.channelInterpretation = 'discrete'; }
  catch { /* the device refused this channel count: keep what it has */ }
  const count = dest.channelCount;
  els.outChannel.textContent = '';
  for (let c = 0; c < count; c++) els.outChannel.appendChild(new Option(count === 2 ? `${c + 1} (${c ? 'right' : 'left'})` : String(c + 1), String(c)));
  const ch = Math.min(Number(savedOutChannel) || 0, count - 1);
  els.outChannel.value = String(ch);
  els.outChannelField.hidden = count < 2;
  try { workletNode.disconnect(); } catch { /* not connected yet */ }
  if (outMerger) { try { outMerger.disconnect(); } catch { /* not connected */ } }
  outMerger = ctx.createChannelMerger(count);
  workletNode.connect(outMerger, 0, ch);
  outMerger.connect(dest);
}

function routeChannel() {
  if (!splitter || !channelNode) return;
  try { splitter.disconnect(); } catch { /* not connected yet */ }
  const channels = stream?.getAudioTracks()[0]?.getSettings().channelCount || 1;
  els.channelField.hidden = channels < 2;
  splitter.connect(channelNode, channels >= 2 ? Number(els.channel.value) : 0);
}

async function connectAudio() {
  if (!navigator.mediaDevices?.getUserMedia) throw new Error('This browser has no microphone access. Open the page from http://localhost in Chrome or Edge.');
  if (stream) stream.getTracks().forEach((t) => t.stop());
  const audio = { echoCancellation: false, noiseSuppression: false, autoGainControl: false, channelCount: { ideal: 2 } };
  if (els.input.value) audio.deviceId = { exact: els.input.value };
  stream = await navigator.mediaDevices.getUserMedia({ audio });
  const wantedIn = els.input.value, wantedOut = els.output.value;
  await listDevices();
  if (wantedIn) els.input.value = wantedIn;
  if (wantedOut) els.output.value = wantedOut;

  if (!ctx) {
    ctx = new AudioContext({ sampleRate: SAMPLE_RATE, latencyHint: 'interactive' });
    await ctx.audioWorklet.addModule('./worklet.js');
    workletNode = new AudioWorkletNode(ctx, 'capture-processor', { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1], channelCount: 1, channelCountMode: 'explicit' });
    workletNode.port.onmessage = (ev) => {
      if (ev.data?.type === 'done' && pendingBurst) { const p = pendingBurst; pendingBurst = null; p.resolve(new Float32Array(ev.data.buffer)); }
    };
    // mono out, routed to the chosen channel by routeOutput(); the worklet is silent between bursts and never passes the input through
    channelNode = ctx.createGain();
    channelNode.channelCount = 1; channelNode.channelCountMode = 'explicit';
    analyser = ctx.createAnalyser(); analyser.fftSize = 2048;
    speechDest = ctx.createMediaStreamDestination(); // the same mono input, for the voice trigger
    channelNode.connect(workletNode); channelNode.connect(analyser); channelNode.connect(speechDest);
  }
  await ctx.resume();
  await applyOutput();
  if (sourceNode) sourceNode.disconnect();
  sourceNode = ctx.createMediaStreamSource(stream);
  splitter = ctx.createChannelSplitter(2);
  sourceNode.connect(splitter);
  routeChannel();
  els.connect.textContent = 'Reconnect audio';
  saveUi();
  await hasFolderAccess(true); // a click got us here, so the remembered folder can be re-allowed now
  await updateFolderLabel();
  await refreshList(true);
  setStatus(`Audio connected at ${ctx.sampleRate} Hz. Ready.`);
  restartVoice();
}

function playBurst() {
  const sr = ctx.sampleRate;
  const fade = Math.round(FADE_S * sr), hold = Math.round(HOLD_S * sr), tail = Math.round(TAIL_S * sr);
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => { pendingBurst = null; workletNode.port.postMessage({ type: 'cancel' }); reject(new Error('The audio engine did not answer. Reconnect the audio and try again.')); },
      (2 * FADE_S + HOLD_S + TAIL_S) * 1000 + 3000);
    pendingBurst = { resolve: (rec) => { clearTimeout(timer); resolve({ rec, fade, hold }); } };
    workletNode.port.postMessage({ type: 'start', fade, hold, tail, volume: Number(els.volume.value) });
  });
}

// Where the burst sits in the recording. The burst reaches the microphone late (interface latency plus the time through the
// air), so the recording's loudness in 5 ms blocks is matched against the shape that was played: fade, 3 s, fade.
function findBurst(rec, sr, fade, hold) {
  const block = Math.round(sr * 0.005);
  const count = Math.floor(rec.length / block);
  const level = new Float64Array(count);
  for (let b = 0; b < count; b++) {
    let sum = 0;
    for (let i = b * block; i < (b + 1) * block; i++) sum += rec[i] * rec[i];
    level[b] = Math.sqrt(sum / block);
  }
  const shape = new Float64Array(Math.ceil((2 * fade + hold) / block));
  for (let b = 0; b < shape.length; b++) {
    const n = (b + 0.5) * block;
    shape[b] = n < fade ? 0.5 - 0.5 * Math.cos((Math.PI * n) / fade) : n < fade + hold ? 1 : 0.5 + 0.5 * Math.cos((Math.PI * (n - fade - hold)) / fade);
  }
  let best = 0, bestScore = -1;
  for (let d = 0; d + shape.length <= count; d++) {
    let score = 0;
    for (let b = 0; b < shape.length; b++) score += level[d + b] * shape[b];
    if (score > bestScore) { bestScore = score; best = d; }
  }
  // how far the burst stands out from what was recorded around it
  const b0 = best + Math.ceil(fade / block), b1 = b0 + Math.floor(hold / block);
  let inside = 0, outside = 0, nOut = 0;
  for (let b = b0; b < b1; b++) inside += level[b];
  for (let b = 0; b < count; b++) if (b < best || b >= best + shape.length) { outside += level[b]; nOut++; }
  inside /= Math.max(1, b1 - b0);
  outside = nOut ? outside / nOut : 0;
  return { delay: best * block, contrastDb: 20 * Math.log10((inside + 1e-9) / (outside + 1e-9)) };
}

// ===== WAV and spectrum (as Capture Assistant) =====
function encodeWav24(samples, sampleRate) {
  const bytes = 3, dataSize = samples.length * bytes;
  const view = new DataView(new ArrayBuffer(44 + dataSize));
  const text = (o, s) => { for (let i = 0; i < s.length; i++) view.setUint8(o + i, s.charCodeAt(i)); };
  text(0, 'RIFF'); view.setUint32(4, 36 + dataSize, true); text(8, 'WAVE');
  text(12, 'fmt '); view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true);
  view.setUint32(24, sampleRate, true); view.setUint32(28, sampleRate * bytes, true); view.setUint16(32, bytes, true); view.setUint16(34, 24, true);
  text(36, 'data'); view.setUint32(40, dataSize, true);
  let o = 44;
  for (let i = 0; i < samples.length; i++) {
    const s = Math.max(-1, Math.min(1, samples[i]));
    const v = s < 0 ? Math.round(s * 0x800000) : Math.round(s * 0x7fffff);
    view.setUint8(o++, v & 0xff); view.setUint8(o++, (v >> 8) & 0xff); view.setUint8(o++, (v >> 16) & 0xff);
  }
  return new Blob([view], { type: 'audio/wav' });
}

function fft(re, im) {
  const n = re.length;
  for (let i = 1, j = 0; i < n; i++) {
    let bit = n >> 1;
    for (; j & bit; bit >>= 1) j ^= bit;
    j ^= bit;
    if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; }
  }
  for (let len = 2; len <= n; len <<= 1) {
    const ang = (-2 * Math.PI) / len, wr = Math.cos(ang), wi = Math.sin(ang);
    for (let i = 0; i < n; i += len) {
      let cr = 1, ci = 0;
      for (let k = 0; k < len / 2; k++) {
        const a = i + k, b = a + len / 2;
        const xr = re[b] * cr - im[b] * ci, xi = re[b] * ci + im[b] * cr;
        re[b] = re[a] - xr; im[b] = im[a] - xi; re[a] += xr; im[a] += xi;
        const t = cr * wr - ci * wi; ci = cr * wi + ci * wr; cr = t;
      }
    }
  }
}

// Average magnitude over Hamming-windowed frames that overlap by half.
function averageSpectrum(samples, size) {
  const hop = size / 2, half = size / 2;
  const window = new Float64Array(size);
  for (let n = 0; n < size; n++) window[n] = 0.54 - 0.46 * Math.cos((2 * Math.PI * n) / (size - 1));
  const frames = Math.max(1, Math.floor((samples.length - size) / hop) + 1);
  const mag = new Float64Array(half), re = new Float64Array(size), im = new Float64Array(size);
  for (let f = 0; f < frames; f++) {
    for (let n = 0; n < size; n++) { re[n] = (samples[f * hop + n] || 0) * window[n]; im[n] = 0; }
    fft(re, im);
    for (let k = 1; k < half; k++) mag[k] += Math.hypot(re[k], im[k]) / half;
  }
  for (let k = 1; k < half; k++) mag[k] /= frames;
  return mag;
}

function drawSpectrum() {
  const canvas = els.canvas, css = getComputedStyle(document.documentElement);
  const color = (name) => css.getPropertyValue(name).trim();
  const dpr = window.devicePixelRatio || 1;
  const w = Math.round(canvas.clientWidth * dpr), h = Math.round(canvas.clientHeight * dpr);
  if (!w || !h) return;
  if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
  const g = canvas.getContext('2d');
  g.fillStyle = color('--bg'); g.fillRect(0, 0, w, h);
  const L = 46 * dpr, R = 12 * dpr, T = 10 * dpr, B = 26 * dpr;
  const f0 = 20, f1 = 20000;
  const X = (f) => L + ((w - L - R) * Math.log(f / f0)) / Math.log(f1 / f0);
  g.font = `${12 * dpr}px ${color('--sans') || 'sans-serif'}`;
  g.lineWidth = 1; g.strokeStyle = color('--line'); g.fillStyle = color('--muted');
  g.textAlign = 'center'; g.textBaseline = 'top';
  for (const [f, label] of [[20, '20'], [50, '50'], [100, '100'], [200, '200'], [500, '500'], [1000, '1k'], [2000, '2k'], [5000, '5k'], [10000, '10k'], [20000, '20k']]) {
    g.beginPath(); g.moveTo(X(f), T); g.lineTo(X(f), h - B); g.stroke();
    g.fillText(label, X(f), h - B + 6 * dpr);
  }
  if (!lastSpectrum) {
    g.textBaseline = 'middle';
    g.fillText('The spectrum of each capture appears here', (L + w - R) / 2, (T + h - B) / 2);
    return;
  }
  const { mag, sampleRate } = lastSpectrum;
  // one value per pixel column: the mean power of the bins that fall in it (so the trace thins out evenly on a log axis)
  const cols = Math.max(2, Math.floor(w - L - R));
  const db = new Float64Array(cols).fill(NaN);
  const binHz = sampleRate / (2 * mag.length);
  for (let c = 0; c < cols; c++) {
    const fa = f0 * Math.pow(f1 / f0, c / cols), fb = f0 * Math.pow(f1 / f0, (c + 1) / cols);
    let k0 = Math.max(1, Math.round(fa / binHz)), k1 = Math.min(mag.length - 1, Math.round(fb / binHz));
    if (k1 < k0) k1 = k0;
    let sum = 0;
    for (let k = k0; k <= k1; k++) sum += mag[k] * mag[k];
    db[c] = 10 * Math.log10(sum / (k1 - k0 + 1) + 1e-20);
  }
  let top = -Infinity;
  for (const v of db) if (v > top) top = v;
  top = Math.ceil((top + 3) / 10) * 10;
  const range = 70, Y = (v) => T + ((h - T - B) * (top - v)) / range;
  g.textAlign = 'right'; g.textBaseline = 'middle';
  for (let v = top; v >= top - range; v -= 10) {
    g.beginPath(); g.moveTo(L, Y(v)); g.lineTo(w - R, Y(v)); g.stroke();
    g.fillText(`${v} dB`, L - 6 * dpr, Y(v));
  }
  g.beginPath();
  for (let c = 0; c < cols; c++) {
    const y = Math.min(h - B, Math.max(T, Y(db[c])));
    if (c === 0) g.moveTo(L + c, y); else g.lineTo(L + c, y);
  }
  g.strokeStyle = color('--accent'); g.lineWidth = 2 * dpr; g.lineJoin = 'round'; g.stroke();
  if (lastSpectrum.name) {
    // which capture this is, in the top right corner of the plot
    g.font = `600 ${15 * dpr}px ${color('--sans') || 'sans-serif'}`;
    g.textAlign = 'right'; g.textBaseline = 'top';
    const x = w - R - 10 * dpr, y = T + 8 * dpr, tw = g.measureText(lastSpectrum.name).width, pad = 6 * dpr;
    g.fillStyle = color('--bg'); g.globalAlpha = 0.85;
    g.fillRect(x - tw - pad, y - pad, tw + 2 * pad, 15 * dpr + 2 * pad);
    g.globalAlpha = 1; g.fillStyle = color('--fg');
    g.fillText(lastSpectrum.name, x, y);
  }
}

// ===== Capture =====
function animateBar(ms) {
  const start = performance.now();
  const step = (now) => {
    if (!busy) { els.barFill.style.width = '0%'; return; }
    els.barFill.style.width = Math.min(100, ((now - start) / ms) * 100) + '%';
    requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

let lastCapture = null; // { folder, file } of the capture made most recently, for "repeat"
let starting = false;   // true while go() is still checking audio and folder access, before the noise starts

// Captures the selected row. Resolves to true when the file was saved.
async function go() {
  if (busy || starting) return false;
  const row = rows[selected];
  if (!row) return false;
  if (!speakerFolder()) { setStatus('Type the name of the speaker first.', 'warn'); els.speaker.focus(); return false; }
  starting = true;
  try {
    if (!ctx || !stream) await connectAudio();
    if (FS_OK && !(await hasFolderAccess(true))) { setStatus(rootDir ? 'Click Go or Choose folder to allow saving into the folder again.' : 'Choose the folder to save into first.', 'warn'); return false; }
  } catch (err) { setStatus(err.message || String(err), 'err'); return false; }
  finally { starting = false; }

  let saved = false;
  busy = true;
  stopVoice();
  renderList();
  els.list.querySelector('.row.sel')?.classList.add('rec');
  animateBar((2 * FADE_S + HOLD_S + TAIL_S) * 1000);
  setStatus(`Capturing ${row.pos} at ${row.dist}…`);
  try {
    await ctx.resume();
    const { rec, fade, hold } = await playBurst();
    const sr = ctx.sampleRate;
    const { delay, contrastDb } = findBurst(rec, sr, fade, hold);
    const start = Math.min(delay + fade, rec.length - hold);
    const clip = rec.slice(start, start + hold); // only the full-level 3 seconds
    let peak = 0;
    for (let i = 0; i < clip.length; i++) { const a = Math.abs(clip[i]); if (a > peak) peak = a; }
    const peakDb = 20 * Math.log10(peak + 1e-9);
    const where = await saveWav(row.file, encodeWav24(clip, sr));
    done.add(row.file);
    lastSpectrum = { mag: averageSpectrum(clip, FFT_SIZE), sampleRate: sr, name: row.file.replace(/\.wav$/i, '') };
    els.graphTitle.textContent = `${row.pos} · ${row.dist}`;
    els.graphInfo.textContent = `${row.file} · peak ${peakDb.toFixed(1)} dBFS · delay ${Math.round((delay / sr) * 1000)} ms`;
    drawSpectrum();
    if (peak >= 0.999) setStatus(`Saved ${where}, but the input clipped. Lower the preamp gain or the noise level and capture it again.`, 'err');
    else if (contrastDb < 10) setStatus(`Saved ${where}, but the noise barely stood out from the background (${contrastDb.toFixed(0)} dB). Check the input, channel and levels.`, 'warn');
    else if (peakDb < -40) setStatus(`Saved ${where}. The level is low (peak ${peakDb.toFixed(0)} dBFS); consider more gain.`, 'warn');
    else setStatus(`Saved ${where}`);
    busy = false;
    saved = true;
    lastCapture = { folder: speakerFolder(), file: row.file };
    if (selected < rows.length - 1) selected += 1; // on to the next position in the list
  } catch (err) {
    busy = false;
    setStatus('Capture failed: ' + (err.message || err), 'err');
  }
  els.barFill.style.width = '0%';
  renderList();
  els.list.querySelector('.row.sel')?.scrollIntoView({ block: 'nearest' });
  setTimeout(restartVoice, 300); // let the room settle before listening again
  return saved;
}

// Captures the most recent capture again, then goes back to the row that was up next.
async function repeat() {
  if (busy || starting) return;
  const i = lastCapture && lastCapture.folder === speakerFolder() ? rows.findIndex((r) => r.file === lastCapture.file) : -1;
  if (i < 0) { setStatus('Nothing to repeat: no capture has been made yet for this speaker and microphone.', 'warn'); return; }
  const back = selected;
  select(i);
  if ((await go()) && back !== i) select(back);
}

// Moves on to the next row without capturing the selected one.
function skip() {
  if (busy || starting || !rows.length) return;
  const row = rows[selected];
  if (selected >= rows.length - 1) { setStatus(`${row.pos} at ${row.dist} is the last one in the list, so there is nothing to skip to.`, 'warn'); return; }
  select(selected + 1);
  setStatus(`Skipped ${row.pos} at ${row.dist}.`);
}

// ===== Voice commands: "go", "repeat" or "skip", each said on its own =====
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
const COMMANDS = { go, repeat, skip };
const isCommand = (s) => Object.hasOwn(COMMANDS, s);
let recog = null, recogStarted = 0, goTimer = null;

function setVoiceState(text, cls = '') {
  els.voiceState.textContent = text;
  els.voiceState.className = 'pill' + (cls ? ' ' + cls : '');
}

const spoken = (s) => s.toLowerCase().replace(/[^a-z ]/g, ' ').replace(/\s+/g, ' ').trim();

function stopVoice() {
  clearTimeout(goTimer);
  if (recog) { recog.onend = null; recog.onresult = null; recog.onerror = null; try { recog.abort(); } catch { /* already stopped */ } recog = null; }
  if (els.voice.checked && Recognition) setVoiceState(busy ? 'paused' : 'off');
}

function restartVoice() {
  stopVoice();
  if (!els.voice.checked) { setVoiceState('off'); return; }
  if (!Recognition) { setVoiceState('not supported in this browser'); return; }
  if (busy) return;
  const r = new Recognition();
  r.continuous = true; r.interimResults = true; r.lang = 'en-US'; r.maxAlternatives = 3;
  const handled = new Set(); // results that already ran a command, so the final version of the same phrase does not run it twice
  r.onresult = (ev) => {
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const res = ev.results[i];
      const said = spoken(res[0].transcript);
      let cmd = null;
      for (let a = 0; a < res.length && !cmd; a++) { const t = spoken(res[a].transcript); if (isCommand(t)) cmd = t; }
      if (said) setVoiceState(`heard “${said.slice(0, 24)}”`, cmd ? 'heard' : 'on');
      clearTimeout(goTimer);
      if (handled.has(i)) continue;
      const run = (c) => { handled.add(i); COMMANDS[c](); };
      if (res.isFinal) { if (cmd) run(cmd); }
      else if (isCommand(said)) goTimer = setTimeout(() => run(said), 350); // the command and nothing after it for a moment: no need to wait for the final result
    }
  };
  r.onerror = (ev) => {
    if (ev.error === 'not-allowed' || ev.error === 'service-not-allowed') { els.voice.checked = false; saveUi(); recog = null; setVoiceState('blocked: allow the microphone'); }
  };
  r.onend = () => {
    if (recog !== r) return;
    recog = null;
    if (els.voice.checked && !busy) setTimeout(restartVoice, performance.now() - recogStarted < 1000 ? 1000 : 150); // the browser ends a session after a while
  };
  recog = r; recogStarted = performance.now();
  const track = speechDest?.stream.getAudioTracks()[0];
  try { if (track) r.start(track); else r.start(); } // Chrome and Edge 135+ listen on the given track; older versions ignore it
  catch { try { r.start(); } catch { /* cannot start right now; onend will retry */ } }
  setVoiceState(ctx ? 'listening' : 'listening (connect audio to use the chosen input)', 'on');
}

// ===== Input meter =====
function meterLoop() {
  if (analyser) {
    const buf = meterLoop.buf || (meterLoop.buf = new Float32Array(analyser.fftSize));
    analyser.getFloatTimeDomainData(buf);
    let peak = 0;
    for (let i = 0; i < buf.length; i++) { const a = Math.abs(buf[i]); if (a > peak) peak = a; }
    const db = 20 * Math.log10(peak + 1e-9);
    els.meterFill.style.width = Math.max(0, Math.min(100, ((db + 60) / 60) * 100)) + '%';
    els.meterFill.classList.toggle('hot', db > -3);
    els.meterLabel.textContent = db < -90 ? '–∞ dB' : db.toFixed(0) + ' dB';
  }
  requestAnimationFrame(meterLoop);
}

// ===== Wiring =====
function init() {
  MICS.forEach((m) => els.mic.appendChild(new Option(`${m.id} · ${m.label}`, m.id)));
  const ui = loadUi();
  if (ui.speaker) els.speaker.value = ui.speaker;
  if (ui.cab) els.cab.value = ui.cab;
  if (ui.mic && MICS.some((m) => m.id === ui.mic)) els.mic.value = ui.mic;
  if (ui.order) els.order.value = ui.order;
  if (ui.volume) els.volume.value = ui.volume;
  if (ui.channel) els.channel.value = ui.channel;
  if (ui.outChannel) savedOutChannel = String(ui.outChannel);
  els.voice.checked = !!ui.voice;
  const showVolume = () => { els.volumeLabel.textContent = Math.round(Number(els.volume.value) * 100) + '%'; };
  showVolume();

  els.volume.addEventListener('input', () => { showVolume(); saveUi(); });
  els.connect.addEventListener('click', () => connectAudio().catch((err) => setStatus(err.message || String(err), 'err')));
  els.input.addEventListener('change', () => { saveUi(); if (ctx) connectAudio().catch((err) => setStatus(err.message || String(err), 'err')); });
  els.output.addEventListener('change', () => { saveUi(); applyOutput(); });
  els.channel.addEventListener('change', () => { saveUi(); routeChannel(); });
  els.outChannel.addEventListener('change', () => { savedOutChannel = els.outChannel.value; saveUi(); routeOutput(); });
  els.folderBtn.addEventListener('click', chooseFolder);
  for (const el of [els.cab, els.mic, els.order]) el.addEventListener('change', () => { saveUi(); refreshList(el === els.order); });
  let typing = null;
  els.speaker.addEventListener('input', () => { saveUi(); renderNext(); clearTimeout(typing); typing = setTimeout(() => refreshList(true), 400); });
  els.voice.addEventListener('change', () => { saveUi(); restartVoice(); });

  document.addEventListener('keydown', (ev) => {
    const tag = ev.target.tagName;
    const typingText = tag === 'TEXTAREA' || (tag === 'INPUT' && ev.target.type === 'text');
    if (ev.code === 'Space' && !typingText && !ev.ctrlKey && !ev.altKey && !ev.metaKey) { ev.preventDefault(); if (!ev.repeat) go(); }
    else if ((ev.key === 'ArrowDown' || ev.key === 'ArrowUp') && !typingText && tag !== 'SELECT' && tag !== 'INPUT') { ev.preventDefault(); select(selected + (ev.key === 'ArrowDown' ? 1 : -1)); }
  });
  if (window.ResizeObserver) new ResizeObserver(() => drawSpectrum()).observe(els.canvas); // its height follows the window
  else window.addEventListener('resize', drawSpectrum);
  navigator.mediaDevices?.addEventListener?.('devicechange', () => listDevices().catch(() => {}));

  listDevices().then(() => {
    if (ui.input && [...els.input.options].some((o) => o.value === ui.input)) els.input.value = ui.input;
    if (ui.output && [...els.output.options].some((o) => o.value === ui.output)) els.output.value = ui.output;
  }).catch(() => {});
  const restore = FS_OK ? idb('readonly', (s) => s.get('root')).then((h) => { rootDir = h || null; }).catch(() => {}) : Promise.resolve();
  restore.then(updateFolderLabel).then(() => refreshList()).then(drawSpectrum);
  if (!window.isSecureContext) setStatus('Open this page from http://localhost (not as a file) so the browser allows audio and folder access.', 'err');
  setVoiceState(els.voice.checked ? (Recognition ? 'starts when audio is connected' : 'not supported in this browser') : 'off');
  requestAnimationFrame(meterLoop);
}

init();

// Small hooks for checking the signal path without hardware (see the browser console): nothing in the page uses them.
window.captureAppInternals = { go, repeat, skip, buildRows, findBurst, encodeWav24, averageSpectrum, drawSpectrum, setSpectrum: (mag, sampleRate, name) => { lastSpectrum = { mag, sampleRate, name }; drawSpectrum(); } };
