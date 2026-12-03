// Speaker Capture Assistant: work through a list of microphone positions, playing a burst of white noise for each and saving what the
// microphone hears: the recording, its spectrum and a minimum-phase impulse response. The spectrum, the IR and the WAV writer
// are Capture Assistant's own code (dsp.js is its file, unchanged), so the files match the ones it exported.
import { computeSpectrum, applyFrequencySmoothing, buildMinimumPhaseIRFromMag, truncateAndWindowIR, encodeWav24 } from './dsp.js';

// ===== What gets captured =====
// The microphones, positions and distances are the user's to change (Edit lists) and are kept in the browser. These are the
// lists a browser with nothing stored starts with: the ones the existing pack was captured with.
// A microphone's `id` is the prefix of the file name; `close` lists Near and the negative distances for it too.
const BASE_POSITIONS = ['Centre', 'CentreOffset', 'CapEdge', 'ConeMid', 'ConeEdge'];
const DEFAULT_LISTS = {
  mics: [
    { id: 'SM57', label: 'Shure SM57', close: true },
    { id: 'SM58', label: 'Shure SM58', close: true },
    { id: 'AT2020', label: 'Audio-Technica AT2020', close: false },
    { id: 'LCT440', label: 'Lewitt LCT 440 PURE', close: false },
    { id: 'e906', label: 'Sennheiser e 906', close: false },
    { id: 'SZ-R2', label: 'SubZero SZ-R2', close: false },
  ],
  positions: [...BASE_POSITIONS, ...BASE_POSITIONS.map((p) => p + '45')],
  distances: ['Near', '-2cm', '0cm', '2cm', '5cm', '10cm'], // closest first
  // Combinations that are never listed. In the pack Near and -2cm stop short of the outer cone: Near is captured at the
  // centre, centre offset and cap edge only, and -2cm everywhere except the cone edge.
  skip: ['ConeMid Near', 'ConeEdge Near', 'ConeMid45 Near', 'ConeEdge45 Near', 'ConeEdge -2cm', 'ConeEdge45 -2cm'],
};
// "Near" and anything that starts with a minus: the distances only some microphones can be placed at.
const isCloseDistance = (dist) => /^(near$|[-−–])/i.test(dist);

const FADE_S = 0.25; // fade in and fade out
const HOLD_S = 3.0; // full level: the part that is saved
const TAIL_S = 0.6; // extra recording after the burst, to cover the delay through the interface and the air
const SAMPLE_RATE = 48000;
const FFT_SIZE = 16384;

// What can be saved for each capture. With a folder chosen, each kind goes in its own folder, then the speaker's:
// "<chosen folder>/IR/<speaker> <cabinet>/SM57-Centre-0cm.wav". As downloads they share one folder, so the names differ, using
// Capture Assistant's: the IR is "name.wav" and the recording "name.audio.wav".
const OUTPUTS = [
  { id: 'recording', box: 'saveRecording', word: 'recording', dir: 'Recording', ext: '.wav', download: '.audio.wav' },
  { id: 'spectrum', box: 'saveSpectrum', word: 'spectrum', dir: 'Spectrum', ext: '.spectrum', download: '.spectrum' },
  { id: 'ir', box: 'saveIr', word: 'IR', dir: 'IR', ext: '.wav', download: '.wav' },
];
const IR_LENGTHS = [1024, 2048, 4096, 8192]; // samples, as Capture Assistant's IR Size
const IR_LENGTH_DEFAULT = 2048; // the length of the IRs in the pack

const $ = (id) => document.getElementById(id);
const els = {
  status: $('status'), input: $('inputDevice'), channel: $('inputChannel'), channelField: $('channelField'), output: $('outputDevice'),
  outChannel: $('outputChannel'), outChannelField: $('outChannelField'),
  volume: $('volume'), volumeLabel: $('volumeLabel'), connect: $('connectBtn'), meterFill: $('meterFill'), meterLabel: $('meterLabel'),
  speaker: $('speakerName'), cab: $('cabSize'), mic: $('mic'), order: $('order'), folderBtn: $('folderBtn'), folderLabel: $('folderLabel'),
  voice: $('voice'), voiceState: $('voiceState'), next: $('next'), nextLabel: $('nextLabel'), nextCount: $('nextCount'), nextName: $('nextName'),
  saveRecording: $('saveRecording'), saveSpectrum: $('saveSpectrum'), saveIr: $('saveIr'), irLength: $('irLength'), smoothing: $('smoothing'), processBtn: $('processBtn'),
  nextFile: $('nextFile'), barFill: $('barFill'), list: $('list'), canvas: $('spectrum'), graphTitle: $('graphTitle'), graphInfo: $('graphInfo'),
  listsBtn: $('listsBtn'), listsDialog: $('listsDialog'), listsForm: $('listsForm'), micRows: $('micRows'), addMic: $('addMic'),
  positionsText: $('positionsText'), distancesText: $('distancesText'), skipText: $('skipText'), listsError: $('listsError'),
  listsDefaults: $('listsDefaults'), listsCancel: $('listsCancel'),
};

// ===== State =====
let rows = []; // { pos, dist, base }: base is the file name without its extension
let selected = 0;
let done = new Set(); // "<output id>/<base>" for every file that exists for the current speaker
let busy = false;
let processing = false; // true while spectrum files and IRs are being made from recordings; no capture starts meanwhile
let rootDir = null; // FileSystemDirectoryHandle chosen by the user
let lastSpectrum = null;

const STORE_KEY = 'speaker-capture-ui';
const SETTINGS_VERSION = 2; // 2: the smoothing default became 10 %, so a smoothing value stored before that is dropped
function loadUi() {
  try { return JSON.parse(localStorage.getItem(STORE_KEY)) || {}; } catch { return {}; }
}
function saveUi() {
  const ui = {
    speaker: els.speaker.value, cab: els.cab.value, mic: els.mic.value, order: els.order.value, volume: els.volume.value,
    voice: els.voice.checked, input: els.input.value, output: els.output.value, channel: els.channel.value,
    outChannel: savedOutChannel,
    saveRecording: els.saveRecording.checked, saveSpectrum: els.saveSpectrum.checked, saveIr: els.saveIr.checked,
    irLength: els.irLength.value, smoothing: els.smoothing.value, v: SETTINGS_VERSION,
  };
  try { localStorage.setItem(STORE_KEY, JSON.stringify(ui)); } catch { /* storage unavailable: nothing to do */ }
}

function setStatus(text, kind = '') {
  els.status.textContent = text;
  els.status.className = 'status' + (kind ? ' ' + kind : '');
}

// ===== The microphones, positions and distances =====
const LISTS_KEY = 'speaker-capture-lists';
const oneLine = (s) => String(s ?? '').replace(/\s+/g, ' ').trim();
const cleanName = (s) => oneLine(String(s ?? '').replace(/[\\/:*?"<>|]/g, ' ')); // these names become parts of file names
const sameName = (a, b) => a.toLowerCase() === b.toLowerCase();
const uniqueNames = (list) => (Array.isArray(list) ? list : []).map(cleanName).filter((n, i, all) => n && all.findIndex((m) => sameName(m, n)) === i);

// Lists as they are used and stored: names cleaned, blanks and repeats dropped. Null when a list would be empty.
function tidyLists(raw) {
  if (!raw || typeof raw !== 'object') return null;
  const mics = [];
  for (const m of Array.isArray(raw.mics) ? raw.mics : []) {
    const id = cleanName(m?.id);
    if (id && !mics.some((other) => sameName(other.id, id))) mics.push({ id, label: oneLine(m.label), close: !!m.close });
  }
  const tidy = { mics, positions: uniqueNames(raw.positions), distances: uniqueNames(raw.distances), skip: uniqueNames(raw.skip) };
  return tidy.mics.length && tidy.positions.length && tidy.distances.length ? tidy : null;
}

function saveLists(value) {
  try { localStorage.setItem(LISTS_KEY, JSON.stringify(value)); } catch { /* storage unavailable: the lists last until the page closes */ }
}

function loadLists() {
  let stored = null;
  try { stored = tidyLists(JSON.parse(localStorage.getItem(LISTS_KEY))); } catch { /* nothing usable stored */ }
  if (stored) return stored;
  const defaults = tidyLists(DEFAULT_LISTS);
  saveLists(defaults); // nothing stored yet: start from the pack's lists
  return defaults;
}

let lists = loadLists(); // { mics: [{ id, label, close }], positions, distances, skip }

function fillMics(keep = els.mic.value) {
  els.mic.textContent = '';
  lists.mics.forEach((m) => els.mic.appendChild(new Option(m.label ? `${m.id} · ${m.label}` : m.id, m.id)));
  if (lists.mics.some((m) => m.id === keep)) els.mic.value = keep;
}

// ===== The list =====
function buildRows() {
  const mic = lists.mics.find((m) => m.id === els.mic.value) || lists.mics[0];
  const skip = new Set(lists.skip.map((s) => s.toLowerCase()));
  const out = [];
  const add = (pos, dist) => {
    if (isCloseDistance(dist) && !mic.close) return;
    if (skip.has(`${pos} ${dist}`.toLowerCase())) return;
    out.push({ pos, dist, base: `${mic.id}-${pos}-${dist}` });
  };
  if (els.order.value === 'distance') for (const dist of lists.distances) for (const pos of lists.positions) add(pos, dist);
  else for (const pos of lists.positions) for (const dist of lists.distances) add(pos, dist);
  return out;
}

function speakerFolder() {
  const name = cleanName(els.speaker.value);
  return name ? `${name} ${els.cab.value}` : '';
}

const wanted = () => OUTPUTS.filter((o) => els[o.box].checked);
const doneKey = (o, base) => `${o.id}/${base}`;
const wordList = (words) => (words.length < 2 ? words.join('') : words.slice(0, -1).join(', ') + ' and ' + words[words.length - 1]);

// 'saved' when every ticked kind of file exists for the row, 'partly' when only some do.
function rowState(row) {
  const want = wanted();
  const have = want.filter((o) => done.has(doneKey(o, row.base))).length;
  return want.length && have === want.length ? 'saved' : have ? 'partly' : '';
}

function renderList() {
  const groupKey = els.order.value === 'distance' ? 'dist' : 'pos';
  els.list.textContent = '';
  rows.forEach((row, i) => {
    const state = rowState(row);
    const el = document.createElement('div');
    el.className = 'row' + (i === selected ? ' sel' : '') + (state === 'saved' ? ' done' : '') + (i > 0 && rows[i - 1][groupKey] !== row[groupKey] ? ' group-start' : '');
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
    } else act.textContent = state;
    el.append(num, pos, dist, act);
    el.addEventListener('click', () => select(i));
    els.list.appendChild(el);
  });
  renderNext();
}

function renderNext() {
  const row = rows[selected];
  els.next.classList.toggle('rec', busy);
  const state = row ? rowState(row) : '';
  els.nextLabel.textContent = busy ? 'Capturing' : state ? `Next (${state === 'saved' ? 'already' : 'partly'} saved, will be replaced)` : 'Next';
  els.nextCount.textContent = rows.length ? `${selected + 1}/${rows.length}` : '';
  els.nextName.textContent = row ? `${row.pos} · ${row.dist}` : '–';
  const folder = speakerFolder();
  const kinds = wanted().map((o) => o.word);
  els.nextFile.textContent = row ? `${folder ? folder + ' / ' : ''}${row.base} · ${kinds.length ? 'saves the ' + wordList(kinds) : 'nothing is ticked to save'}` : '';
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
  const current = keepSelection && rows[selected] ? rows[selected].base : null;
  rows = buildRows();
  await scanDone();
  let i = current ? rows.findIndex((r) => r.base === current) : -1;
  if (i < 0) i = rows.findIndex((r) => rowState(r) !== 'saved');
  selected = Math.max(0, i);
  renderList();
  els.list.querySelector('.row.sel')?.scrollIntoView({ block: 'nearest' });
}

// ===== Saving: a folder chosen once, then every file goes into "<kind>/<speaker> <cabinet>" inside it =====
const FS_OK = typeof window.showDirectoryPicker === 'function';

function idb(mode, fn) {
  return new Promise((resolve, reject) => {
    const open = indexedDB.open('speaker-capture', 1);
    open.onupgradeneeded = () => open.result.createObjectStore('kv');
    open.onerror = () => reject(open.error);
    open.onsuccess = () => {
      const tx = open.result.transaction('kv', mode);
      let req;
      try { req = fn(tx.objectStore('kv')); } catch (err) { reject(err); return; }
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
  els.processBtn.disabled = !FS_OK || processing;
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

// Which files already exist for this speaker, so the rows show as saved.
async function scanDone() {
  done = new Set();
  const folder = speakerFolder();
  if (!folder || !(await hasFolderAccess(false))) return;
  for (const o of OUTPUTS) {
    try {
      const dir = await (await rootDir.getDirectoryHandle(o.dir)).getDirectoryHandle(folder);
      for await (const name of dir.keys()) if (name.endsWith(o.ext)) done.add(doneKey(o, name.slice(0, -o.ext.length)));
    } catch { /* nothing of this kind has been saved for the speaker yet */ }
  }
}

// Writes one file and says where it went.
async function saveFile(o, base, blob) {
  if (FS_OK && rootDir && (await hasFolderAccess(false))) {
    const kind = await rootDir.getDirectoryHandle(o.dir, { create: true });
    const dir = await kind.getDirectoryHandle(speakerFolder(), { create: true });
    const file = await dir.getFileHandle(base + o.ext, { create: true });
    const writable = await file.createWritable();
    await writable.write(blob);
    await writable.close();
    return `“${rootDir.name}”`;
  }
  // Fallback for browsers without folder access: an ordinary download, as Capture Assistant does.
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url; a.download = base + o.download;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
  return 'Downloads';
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

// ===== Spectrum and IR, as Capture Assistant exported them =====
const smoothingPercent = () => Math.max(0, Math.min(100, Number(els.smoothing.value) || 0));

// The averaged spectrum in dB (16,384-point Hamming frames, half overlapping), smoothed by the Smoothing setting.
function analyse(samples, sampleRate) {
  let { freq, magDb } = computeSpectrum(samples, sampleRate, FFT_SIZE);
  const smooth = smoothingPercent() / 100;
  if (smooth > 0) magDb = applyFrequencySmoothing(freq, magDb, smooth, FFT_SIZE);
  return { freq, magDb };
}

// A .spectrum file: the sample rate, then one linear magnitude per bin, eight decimals, CRLF between lines.
function spectrumBlob(magDb, sampleRate) {
  const lines = [String(sampleRate)];
  for (let i = 0; i < magDb.length; i++) lines.push(Math.pow(10, (Number.isFinite(magDb[i]) ? magDb[i] : 0) / 20).toFixed(8));
  return new Blob([lines.join('\r\n')], { type: 'text/plain' });
}

// The minimum-phase IR of that spectrum, cut to `length` samples with a fade over the last tenth, peak at full scale.
function buildIr(freq, magDb, sampleRate, length) {
  const ir = truncateAndWindowIR(buildMinimumPhaseIRFromMag(freq, magDb, sampleRate, FFT_SIZE), length);
  let peak = 1e-12;
  for (let i = 0; i < ir.length; i++) peak = Math.max(peak, Math.abs(ir[i]));
  for (let i = 0; i < ir.length; i++) ir[i] /= peak;
  return ir;
}

// ===== Spectrum files and IRs from recordings that are already saved =====
// The first channel of a PCM (16, 24 or 32 bit) or 32-bit float WAV file.
function decodeWav(buffer) {
  const view = new DataView(buffer);
  const tag = (o) => String.fromCharCode(view.getUint8(o), view.getUint8(o + 1), view.getUint8(o + 2), view.getUint8(o + 3));
  if (view.byteLength < 12 || tag(0) !== 'RIFF' || tag(8) !== 'WAVE') throw new Error('not a WAV file');
  let fmt = null, data = null;
  for (let o = 12; o + 8 <= view.byteLength;) {
    const size = view.getUint32(o + 4, true);
    if (tag(o) === 'fmt ') {
      let format = view.getUint16(o + 8, true);
      if (format === 0xfffe && size >= 26) format = view.getUint16(o + 32, true); // extensible: the real format is in the sub-format
      fmt = { format, channels: view.getUint16(o + 10, true), sampleRate: view.getUint32(o + 12, true), bits: view.getUint16(o + 22, true) };
    } else if (tag(o) === 'data') data = { start: o + 8, size: Math.min(size, view.byteLength - o - 8) };
    o += 8 + size + (size & 1);
  }
  if (!fmt || !data) throw new Error('no audio in the file');
  const bytes = fmt.bits / 8, frame = bytes * fmt.channels;
  const read = fmt.format === 3 && fmt.bits === 32 ? (o) => view.getFloat32(o, true)
    : fmt.format === 1 && fmt.bits === 16 ? (o) => view.getInt16(o, true) / 0x8000
    : fmt.format === 1 && fmt.bits === 24 ? (o) => ((view.getInt8(o + 2) << 16) | view.getUint16(o, true)) / 0x800000
    : fmt.format === 1 && fmt.bits === 32 ? (o) => view.getInt32(o, true) / 0x80000000
    : null;
  if (!read || !fmt.channels) throw new Error(`${fmt.bits}-bit format ${fmt.format} is not supported`);
  const samples = new Float32Array(Math.floor(data.size / frame));
  for (let i = 0; i < samples.length; i++) samples[i] = read(data.start + i * frame);
  if (!samples.length) throw new Error('the file is empty');
  return { samples, sampleRate: fmt.sampleRate };
}

// Makes the spectrum file and the IR for every recording in "Recording/<speaker>" that lacks one in "Spectrum/<speaker>" or
// "IR/<speaker>", for every speaker in the chosen folder, with the smoothing and IR length set on the page. Recordings and
// files that already exist are left as they are.
async function processRecordings() {
  if (busy || starting || processing) return;
  const [recOut, specOut, irOut] = OUTPUTS;
  if (!FS_OK || !rootDir) { setStatus('Choose the folder that holds the recordings first.', 'warn'); return; }
  if (!(await hasFolderAccess(true))) { await updateFolderLabel(); setStatus(`“${rootDir.name}” needs permission again: click Choose folder.`, 'warn'); return; }
  const irLength = Number(els.irLength.value) || IR_LENGTH_DEFAULT;
  processing = true;
  els.processBtn.disabled = true;
  const made = { [specOut.id]: 0, [irOut.id]: 0 };
  const count = () => `${made[specOut.id]} spectrum ${made[specOut.id] === 1 ? 'file' : 'files'} and ${made[irOut.id]} ${made[irOut.id] === 1 ? 'IR' : 'IRs'}`;
  const failed = [];
  try {
    let recRoot;
    try { recRoot = await rootDir.getDirectoryHandle(recOut.dir); }
    catch { setStatus(`There is no “${recOut.dir}” folder in “${rootDir.name}”, so there are no recordings to process.`, 'warn'); return; }
    setStatus('Looking for recordings without a spectrum file or an IR…');
    // the names (lower case: Windows file names ignore case) already in "<kind>/<speaker>"
    const existing = async (o, speaker) => {
      const names = new Set();
      try {
        const dir = await (await rootDir.getDirectoryHandle(o.dir)).getDirectoryHandle(speaker);
        for await (const name of dir.keys()) names.add(name.toLowerCase());
      } catch { /* nothing of this kind for the speaker yet */ }
      return names;
    };
    const jobs = [];
    for await (const [speaker, dir] of recRoot.entries()) {
      if (dir.kind !== 'directory') continue;
      const have = { [specOut.id]: await existing(specOut, speaker), [irOut.id]: await existing(irOut, speaker) };
      for await (const [name, file] of dir.entries()) {
        if (file.kind !== 'file' || !name.toLowerCase().endsWith(recOut.ext)) continue;
        const base = name.slice(0, -recOut.ext.length);
        const missing = [specOut, irOut].filter((o) => !have[o.id].has((base + o.ext).toLowerCase()));
        if (missing.length) jobs.push({ speaker, name, base, file, missing });
      }
    }
    jobs.sort((a, b) => a.speaker.localeCompare(b.speaker) || a.name.localeCompare(b.name));
    for (const [i, job] of jobs.entries()) {
      setStatus(`Processing recording ${i + 1} of ${jobs.length}: ${job.speaker} / ${job.name}`);
      try {
        const { samples, sampleRate } = decodeWav(await (await job.file.getFile()).arrayBuffer());
        const { freq, magDb } = analyse(samples, sampleRate);
        for (const o of job.missing) {
          const blob = o === specOut ? spectrumBlob(magDb, sampleRate) : encodeWav24(buildIr(freq, magDb, sampleRate, irLength), sampleRate);
          const dir = await (await rootDir.getDirectoryHandle(o.dir, { create: true })).getDirectoryHandle(job.speaker, { create: true });
          const writable = await (await dir.getFileHandle(job.base + o.ext, { create: true })).createWritable();
          await writable.write(blob);
          await writable.close();
          made[o.id] += 1;
        }
      } catch (err) { failed.push(`${job.speaker} / ${job.name} (${err.message || err})`); }
    }
    const summary = jobs.length
      ? `Made ${count()} in “${rootDir.name}” (${smoothingPercent()} % smoothing, IRs of ${irLength} samples).`
      : 'Every recording already has a spectrum file and an IR; nothing was made.';
    if (failed.length) setStatus(`${summary} ${failed.length} could not be processed: ${failed.slice(0, 3).join('; ')}${failed.length > 3 ? '; …' : ''}`, 'err');
    else setStatus(summary);
  } catch (err) {
    setStatus(`Stopped after ${count()}: ${err.message || err}`, 'err');
  } finally {
    processing = false;
    els.processBtn.disabled = !FS_OK;
    if (!busy) await refreshList(true);
  }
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

let lastCapture = null; // { folder, base } of the capture made most recently, for "repeat"
let starting = false;   // true while go() is still checking audio and folder access, before the noise starts

// Captures the selected row. Resolves to true when the file was saved.
async function go() {
  if (busy || starting || processing || els.listsDialog.open) return false;
  const row = rows[selected];
  if (!row) return false;
  if (!speakerFolder()) { setStatus('Type the name of the speaker first.', 'warn'); els.speaker.focus(); return false; }
  const want = wanted();
  if (!want.length) { setStatus('Nothing is ticked to save. Tick the recording, the spectrum or the IR first.', 'warn'); return false; }
  const irLength = Number(els.irLength.value) || IR_LENGTH_DEFAULT;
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
    const sr = ctx.sampleRate | 0;
    const { delay, contrastDb } = findBurst(rec, sr, fade, hold);
    const start = Math.min(delay + fade, rec.length - hold);
    const clip = rec.slice(start, start + hold); // only the full-level 3 seconds
    let peak = 0;
    for (let i = 0; i < clip.length; i++) { const a = Math.abs(clip[i]); if (a > peak) peak = a; }
    const peakDb = 20 * Math.log10(peak + 1e-9);
    const { freq, magDb } = analyse(clip, sr);
    const make = {
      recording: () => encodeWav24(clip, sr),
      spectrum: () => spectrumBlob(magDb, sr),
      ir: () => encodeWav24(buildIr(freq, magDb, sr, irLength), sr),
    };
    let place = '';
    for (const o of want) { place = await saveFile(o, row.base, make[o.id]()); done.add(doneKey(o, row.base)); }
    lastSpectrum = { mag: Float64Array.from(magDb, (db, k) => (k ? Math.pow(10, db / 20) : 0)), sampleRate: sr, name: row.base }; // the graph shows what the .spectrum file holds
    els.graphTitle.textContent = `${row.pos} · ${row.dist}`;
    els.graphInfo.textContent = `${row.base} · peak ${peakDb.toFixed(1)} dBFS · delay ${Math.round((delay / sr) * 1000)} ms`;
    drawSpectrum();
    const where = `the ${wordList(want.map((o) => o.word))} of ${row.base} in ${place}`;
    if (peak >= 0.999) setStatus(`Saved ${where}, but the input clipped. Lower the preamp gain or the noise level and capture it again.`, 'err');
    else if (contrastDb < 10) setStatus(`Saved ${where}, but the noise barely stood out from the background (${contrastDb.toFixed(0)} dB). Check the input, channel and levels.`, 'warn');
    else if (peakDb < -40) setStatus(`Saved ${where}. The level is low (peak ${peakDb.toFixed(0)} dBFS); consider more gain.`, 'warn');
    else setStatus(`Saved ${where}`);
    busy = false;
    saved = true;
    lastCapture = { folder: speakerFolder(), base: row.base };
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
  const i = lastCapture && lastCapture.folder === speakerFolder() ? rows.findIndex((r) => r.base === lastCapture.base) : -1;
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
// The commands in words that are nothing but commands, else none. Every word is a command of its own: "skip skip" skips twice.
const commandsIn = (words) => (words.every((w) => Object.hasOwn(COMMANDS, w)) ? words : []);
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
  // The browser keeps adding to one result while commands follow each other ("skip", then "skip skip", then "skip skip skip"),
  // so each result remembers how many of its words have run a command already: only the words after those are new.
  const ran = new Map(); // result index -> how many of its words have run a command
  r.onresult = (ev) => {
    for (let i = ev.resultIndex; i < ev.results.length; i++) {
      const res = ev.results[i];
      const said = spoken(res[0].transcript);
      let words = []; // the first reading of the phrase that is nothing but commands
      for (let a = 0; a < res.length && !words.length; a++) {
        const w = spoken(res[a].transcript).split(' ').filter(Boolean);
        if (commandsIn(w).length) words = w;
      }
      const fresh = commandsIn(words.slice(ran.get(i) || 0));
      if (said) setVoiceState(`heard “${said.slice(-24)}”`, fresh.length ? 'heard' : 'on');
      clearTimeout(goTimer);
      if (!fresh.length) continue;
      const run = () => { ran.set(i, words.length); for (const c of fresh) COMMANDS[c](); };
      if (res.isFinal) run();
      else goTimer = setTimeout(run, 350); // a command and nothing after it for a moment: no need to wait for the final result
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
  catch {
    try { r.start(); }
    catch { recog = null; setVoiceState('starting again…'); setTimeout(restartVoice, 1000); return; } // no session began, so no end event will come to retry from
  }
  setVoiceState(ctx ? 'listening' : 'listening (connect audio to use the chosen input)', 'on');
}

// ===== Editing the lists =====
function micRow(mic = { id: '', label: '', close: false }) {
  const row = document.createElement('div');
  row.className = 'mic-row';
  const text = (cls, value, name, example) => {
    const el = document.createElement('input');
    el.type = 'text'; el.className = cls; el.value = value; el.placeholder = example; el.autocomplete = 'off'; el.spellcheck = false;
    el.setAttribute('aria-label', name);
    return el;
  };
  const box = document.createElement('input');
  box.type = 'checkbox'; box.className = 'mic-close'; box.checked = !!mic.close;
  const label = document.createElement('label');
  label.append(box, ' Include Near and negative distances');
  const button = (symbol, name, fn) => {
    const b = document.createElement('button');
    b.type = 'button'; b.textContent = symbol; b.title = name; b.setAttribute('aria-label', name);
    b.addEventListener('click', fn);
    return b;
  };
  row.append(
    text('mic-id', mic.id, 'Name in the file names', 'SM57'), text('mic-label', mic.label, 'Description', 'Shure SM57'), label,
    button('↑', 'Move up', () => row.previousElementSibling?.before(row)), button('✕', 'Remove', () => row.remove()),
  );
  return row;
}

function showLists(value) {
  els.micRows.replaceChildren(...value.mics.map(micRow));
  els.positionsText.value = value.positions.join('\n');
  els.distancesText.value = value.distances.join('\n');
  els.skipText.value = value.skip.join('\n');
  els.listsError.textContent = '';
}

// The lists as typed in the dialog. Throws with what to put right when they cannot be used.
function readLists() {
  const mics = [];
  for (const row of els.micRows.children) {
    const id = cleanName(row.querySelector('.mic-id').value);
    const label = oneLine(row.querySelector('.mic-label').value);
    if (!id && !label) continue; // a row left empty
    if (!id) throw new Error(`Give “${label}” a short name: it starts the name of each of its files.`);
    if (mics.some((m) => sameName(m.id, id))) throw new Error(`Two microphones are named “${id}”. The name starts each file name, so every microphone needs its own.`);
    mics.push({ id, label, close: row.querySelector('.mic-close').checked });
  }
  if (!mics.length) throw new Error('Add at least one microphone.');
  const lines = (el) => el.value.split('\n');
  if (!uniqueNames(lines(els.positionsText)).length) throw new Error('List at least one position.');
  if (!uniqueNames(lines(els.distancesText)).length) throw new Error('List at least one distance.');
  return tidyLists({ mics, positions: lines(els.positionsText), distances: lines(els.distancesText), skip: lines(els.skipText) });
}

function openLists() {
  showLists(lists);
  els.listsDialog.showModal();
}

function applyLists(ev) {
  ev.preventDefault();
  if (busy || starting || processing) { els.listsError.textContent = 'Wait for the capture to finish, then save.'; return; }
  let next;
  try { next = readLists(); } catch (err) { els.listsError.textContent = err.message; return; }
  els.listsError.textContent = '';
  lists = next;
  saveLists(lists);
  fillMics();
  saveUi();
  els.listsDialog.close();
  refreshList(true);
  setStatus('Lists saved.');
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
  const ui = loadUi();
  fillMics(ui.mic);
  if (ui.speaker) els.speaker.value = ui.speaker;
  if (ui.cab) els.cab.value = ui.cab;
  if (ui.order) els.order.value = ui.order;
  if (ui.volume) els.volume.value = ui.volume;
  if (ui.channel) els.channel.value = ui.channel;
  if (ui.outChannel) savedOutChannel = String(ui.outChannel);
  els.voice.checked = !!ui.voice;
  IR_LENGTHS.forEach((n) => els.irLength.appendChild(new Option(`${n} samples`, String(n))));
  els.irLength.value = IR_LENGTHS.includes(Number(ui.irLength)) ? String(ui.irLength) : String(IR_LENGTH_DEFAULT);
  for (const o of OUTPUTS) if (typeof ui[o.box] === 'boolean') els[o.box].checked = ui[o.box];
  if (ui.v >= SETTINGS_VERSION && ui.smoothing != null && ui.smoothing !== '') els.smoothing.value = ui.smoothing;
  const showOutputs = () => { els.irLength.disabled = !els.saveIr.checked; els.smoothing.disabled = !els.saveSpectrum.checked && !els.saveIr.checked; };
  showOutputs();
  const showVolume = () => { els.volumeLabel.textContent = Math.round(Number(els.volume.value) * 100) + '%'; };
  showVolume();

  els.volume.addEventListener('input', () => { showVolume(); saveUi(); });
  els.connect.addEventListener('click', () => connectAudio().catch((err) => setStatus(err.message || String(err), 'err')));
  els.input.addEventListener('change', () => { saveUi(); if (ctx) connectAudio().catch((err) => setStatus(err.message || String(err), 'err')); });
  els.output.addEventListener('change', () => { saveUi(); applyOutput(); });
  els.channel.addEventListener('change', () => { saveUi(); routeChannel(); });
  els.outChannel.addEventListener('change', () => { savedOutChannel = els.outChannel.value; saveUi(); routeOutput(); });
  els.folderBtn.addEventListener('click', chooseFolder);
  els.processBtn.addEventListener('click', processRecordings);
  for (const el of [els.cab, els.mic, els.order]) el.addEventListener('change', () => { saveUi(); refreshList(el === els.order); });
  let typing = null;
  els.speaker.addEventListener('input', () => { saveUi(); renderNext(); clearTimeout(typing); typing = setTimeout(() => refreshList(true), 400); });
  els.voice.addEventListener('change', () => { saveUi(); restartVoice(); });
  for (const o of OUTPUTS) els[o.box].addEventListener('change', () => { saveUi(); showOutputs(); if (!busy) renderList(); });
  for (const el of [els.irLength, els.smoothing]) el.addEventListener('change', saveUi);
  els.listsBtn.addEventListener('click', openLists);
  els.addMic.addEventListener('click', () => { const row = micRow(); els.micRows.appendChild(row); row.querySelector('.mic-id').focus(); });
  els.listsDefaults.addEventListener('click', () => showLists(tidyLists(DEFAULT_LISTS))); // into the dialog only: Save keeps them
  els.listsCancel.addEventListener('click', () => els.listsDialog.close());
  els.listsForm.addEventListener('submit', applyLists);

  document.addEventListener('keydown', (ev) => {
    if (els.listsDialog.open) return; // typing in the dialog is not a capture
    const tag = ev.target.tagName;
    const typingText = tag === 'TEXTAREA' || (tag === 'INPUT' && (ev.target.type === 'text' || ev.target.type === 'number'));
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
window.captureAppInternals = { go, repeat, skip, decodeWav, processRecordings, buildRows, findBurst, encodeWav24, analyse, spectrumBlob, buildIr, commandsIn, drawSpectrum, setSpectrum: (mag, sampleRate, name) => { lastSpectrum = { mag, sampleRate, name }; drawSpectrum(); } };
