"""Information page for the IR pack: how the captures were made, the microphones and the speakers.

One page with the figures inline. The only outside font is Catamaran for the main heading (just its letters, from Google
Fonts), as on the shop banner; everything else uses the system font. The speaker and microphone drawings and the two photographs of the
setup are files in Images/, linked from index.html, and embedded in the artifact copy, which has to stand alone:

  <project>/index.html              full document (the GitHub Pages front page)
  <here>/ir-pack-readme.html        the same page without the document skeleton, for publishing as an artifact

The words live in infotext.py; the counts in the header are read from Data-Wav each time this runs.
"""
import base64, collections, html, os, re, subprocess
import cabfig
import infofig
from infotext import CABINETS, MICS, SPEAKERS, MIC_FACTS, SPEAKER_FACTS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))  # the repository
MIC_KEYS = ['SM57', 'SM58', 'e906', 'AT2020', 'LCT440', 'SZ-R2']
DISTANCES = ['-2cm', '0cm', '2cm', '5cm', '10cm', 'Near']
E = html.escape


def svg(name):
    """The link to a speaker or microphone drawing in Images/."""
    assert os.path.isfile(f'{ROOT}/Images/{name}.svg'), name
    return f'Images/{name}.svg'


# ---- what is actually in Data-Wav ----
def listing(path):
    """The names in a folder, without hidden files such as macOS's .DS_Store."""
    return [n for n in os.listdir(path) if not n.startswith('.')]


folders = sorted(listing(f'{ROOT}/Data-Wav'))
count = {d: len(listing(f'{ROOT}/Data-Wav/{d}')) for d in folders}
total = sum(count.values())
for d in folders:
    for f in listing(f'{ROOT}/Data-Wav/{d}'):
        assert any(f.startswith(k + '-') for k in MIC_KEYS), f
assert {s['folder'] for s in SPEAKERS if s['folder']} == set(folders) == set(SPEAKER_FACTS), set(folders) ^ {s['folder'] for s in SPEAKERS if s['folder']}

zchart, chart = infofig.impedance_charts()
diagram = infofig.position_diagram()
cab_drawings = cabfig.cabinet_drawings()


def logo():
    """Images/Logo-2-New.svg as inline SVG, drawn in the text colour so that it shows in the light and the dark theme."""
    src = open(f'{ROOT}/Images/Logo-2-New.svg', encoding='utf-8').read()
    view = re.search(r'viewBox="([^"]+)"', src).group(1)
    art = src[src.index('</style>') + len('</style>'):src.rindex('</svg>')]
    assert '#000000' in art and not re.search(r'class="(?!st4")', art), 'the logo file has changed: check the colours and classes'
    art = re.sub(r'<!--.*?-->', '', art, flags=re.S)
    art = re.sub(r'\s+(?:sodipodi|inkscape):[\w-]+="[^"]*"', '', art)              # editor data
    art = re.sub(r'\s+id="[^"]*"', '', art)                                        # ids could clash with the page's own
    art = art.replace('class="st4"', 'fill-rule="evenodd" clip-rule="evenodd"')     # the one class of the file's style sheet in use
    art = art.replace('fill:#000000', 'fill:currentColor')
    return f'<svg class="logo" viewBox="{view}" role="img" aria-label="Ghost Note Audio">{" ".join(art.split())}</svg>'


# The two packs, as files at the top of the repository on GitHub: (file, label). A link to github.com/.../raw/main/<file>
# starts the download straight away.
REPO_RAW = 'https://github.com/GhostNoteAudio/IR-Captures/raw/main'
PACKS = [('IR-Pack.zip', 'Download IR Pack'), ('IR-Pack-Impedance-Corrected.zip', 'Download IR - Impedance Corrected Pack')]
downloads = ''.join(f'<a href="{REPO_RAW}/{name}" download>{E(label)} (zip - {os.path.getsize(f"{ROOT}/{name}") / 1e6:.0f}MB)</a>' for name, label in PACKS)

# Photographs of the setup: (file in Images/, alt text). index.html links them; the artifact copy embeds them.
PHOTOS = [('setup-1', 'A 1×12 cabinet on a workbench with a microphone held in front of the speaker by a fixture that slides on aluminium rails, seen from the side'),
          ('setup-2', 'The same cabinet and fixture seen from the front, with the microphone pointing at the speaker cone')]
photos = ''.join(f'<img src="Images/{name}.png" alt="{E(alt)}" width="1036" height="780" loading="lazy">' for name, alt in PHOTOS)


def embedded_images(page):
    """The page with each linked drawing replaced by an SVG data URI, and each photograph by a JPEG data URI (ImageMagick)."""
    page = re.sub(r' src="Images/([\w.-]+\.svg)"',
                  lambda m: ' src="data:image/svg+xml;base64,' + base64.b64encode(open(f'{ROOT}/Images/{m.group(1)}', 'rb').read()).decode('ascii') + '"', page)
    for name, _ in PHOTOS:
        jpeg = subprocess.run(['magick', f'{ROOT}/Images/{name}.png', '-strip', '-quality', '82', 'jpg:-'], check=True, capture_output=True).stdout
        link = f' src="Images/{name}.png"'
        assert page.count(link) == 1, name
        page = page.replace(link, f' src="data:image/jpeg;base64,{base64.b64encode(jpeg).decode("ascii")}"')
    return page


def card(kind, file, name, facts, alt, note=''):
    items = ''.join(f'<li><span>{E(k)}:</span> {E(v)}</li>' for k, v in facts)
    note = f'<p class="soon">{E(note)}</p>' if note else ''
    return (f'\n    <article class="item {kind}">\n'
            f'      <div class="plate">\n'
            f'        <img src="{svg(file)}" alt="{E(alt)}" loading="lazy">\n'
            f'      </div>\n'
            f'      <div class="body"><h3>{E(name)}</h3>{note}<ul class="speclist">{items}</ul></div>\n'
            f'    </article>')


cab_lists = ''.join(f'<div><h3>{E(title)}</h3><ul>' + ''.join(f'<li>{E(s["name"])}</li>' for s in SPEAKERS if s['cab'] == cab) + '</ul></div>'
                    for cab, title, _ in CABINETS)
cab_sizes = ''.join(f'<li>The {E(cab)} measures {w} × {h} × {d}&nbsp;mm inside (width × height × depth).</li>' for cab, _, (w, h, d) in CABINETS)
mic_cards = ''.join(card('mic', MICS[k]['file'], MICS[k]['name'], MIC_FACTS[k], f'{MICS[k]["name"]}, drawing') for k in MIC_KEYS)
spk_cards = ''.join(card('spk', s['file'], s['name'], s.get('facts') or SPEAKER_FACTS[s['folder']], f'{s["name"]}, rear view',
                         'Captures coming soon' if s.get('pending') else '') for s in SPEAKERS)

HEAD = '''<title>The IR Capture Project</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Catamaran:wght@600&amp;text=THEIRCAPUOJ&amp;display=swap">
<style>
  /* layout: one column up to 1040px wide; paragraphs, lists, figures, tables and the gear cards use all of it */
  :root {
    --bg:#f2f3f5; --surface:#ffffff; --fg:#191c20; --muted:#58616b; --line:#d5dae0; --accent:#0b6b78; --on-accent:#ffffff; --plate:#e6e9ed;
    --fig-ink:#2a3038; --fig-frame:#8f98a3; --fig-surround:#c3c9d0; --fig-cone:#e3e6ea; --fig-cap:#f6f7f8;
    --sans:"Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif;
    --mono:ui-monospace, "Cascadia Mono", Consolas, "SF Mono", Menlo, monospace;
  }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
    --bg:#121518; --surface:#1b1f24; --fg:#e7eaee; --muted:#9aa5b0; --line:#2e353d; --accent:#5cc4d2; --on-accent:#0b1215; --plate:#c2c8cf;
    --fig-ink:#cfd6dd; --fig-frame:#4a535d; --fig-surround:#343b43; --fig-cone:#262c33; --fig-cap:#1b1f24; color-scheme:dark } }
  :root[data-theme="dark"] {
    --bg:#121518; --surface:#1b1f24; --fg:#e7eaee; --muted:#9aa5b0; --line:#2e353d; --accent:#5cc4d2; --on-accent:#0b1215; --plate:#c2c8cf;
    --fig-ink:#cfd6dd; --fig-frame:#4a535d; --fig-surround:#343b43; --fig-cone:#262c33; --fig-cap:#1b1f24; color-scheme:dark }
  * { box-sizing:border-box; }
  body { margin:0; padding-block:36px 72px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px));
         background:var(--bg); color:var(--fg); font:16px/1.6 var(--sans); }
  main { max-width:1040px; margin:0 auto; display:flex; flex-direction:column; gap:56px; }
  section, header { display:flex; flex-direction:column; gap:16px; min-width:0; }
  h1 { font-size:clamp(28px, 5vw, 40px); line-height:1.1; margin:0; letter-spacing:-0.01em; text-wrap:balance; }
  /* the main heading in the shop banner's lettering: Catamaran SemiBold, capitals, widely spaced */
  h1.title { font-family:"Catamaran", var(--sans); font-weight:600; font-size:clamp(22px, 4.2vw, 36px); text-transform:uppercase; letter-spacing:0.2em; line-height:1.25; }
  h2 { font-size:22px; line-height:1.25; margin:0; text-wrap:balance; }
  h3 { font-size:17px; line-height:1.3; margin:0; }
  p, ol, ul { margin:0; }
  ol, ul { padding-left:1.3em; display:flex; flex-direction:column; gap:8px; }
  .lead { font-size:18px; color:var(--muted); }
  .note { color:var(--muted); font-size:14px; }
  code { font-family:var(--mono); font-size:0.9em; overflow-wrap:anywhere; }
  a { color:var(--accent); }
  a:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  .logo { display:block; width:230px; max-width:70%; height:auto; color:var(--fg); margin-bottom:14px; }
  .downloads { display:flex; flex-direction:column; align-items:flex-start; gap:6px; margin-top:6px; }
  .app-link { margin:18px 0 0; font-size:15px; color:var(--muted); }
  .app-link a { display:inline-block; margin-right:10px; padding:7px 14px; border-radius:7px; background:var(--accent); color:var(--on-accent); font-weight:600; text-decoration:none; }
  .facts { display:grid; grid-template-columns:repeat(auto-fit, minmax(150px, 1fr)); gap:1px; margin:0; background:var(--line); border:1px solid var(--line); border-radius:10px; overflow:hidden; }
  .facts div { background:var(--surface); padding:12px 14px; min-width:0; }
  .facts dt { font-size:12px; color:var(--muted); }
  .facts dd { margin:2px 0 0; font-size:17px; font-weight:600; font-variant-numeric:tabular-nums; }
  figure { margin:0; background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:14px 14px 10px; min-width:0; }
  figure .scroll { overflow-x:auto; }
  svg.fig { display:block; width:100%; min-width:560px; height:auto; font-family:var(--sans); }
  .figrow { display:flex; flex-wrap:wrap; gap:8px 14px; align-items:center; justify-content:center; }
  .figrow svg { display:block; height:auto; min-width:0; font-family:var(--sans); }
  .figrow .f-front { flex:2 1 290px; max-width:500px; }
  .figrow .f-top { flex:1 1 140px; max-width:245px; }
  /* the cabinet drawings: grow and shrink in proportion to their widths, so the front and the section stay at one scale on a wide screen */
  .figrow .f-cab-3d { flex:290 1 290px; max-width:325px; }
  .figrow .f-cab-front { flex:350 1 350px; max-width:392px; }
  .figrow .f-cab-side { flex:230 1 230px; max-width:258px; }
  .photos { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:10px; }
  .photos img { display:block; width:100%; height:auto; border-radius:6px; }
  figcaption { margin-top:8px; font-size:14px; color:var(--muted); max-width:78ch; }
  .tablewrap { overflow-x:auto; border:1px solid var(--line); border-radius:10px; background:var(--surface); }
  table { border-collapse:collapse; width:100%; font-size:14px; font-variant-numeric:tabular-nums; }
  th, td { padding:9px 12px; text-align:left; border-bottom:1px solid var(--line); vertical-align:top; }
  tr:last-child th, tr:last-child td { border-bottom:0; }
  thead th { font-size:12px; color:var(--muted); font-weight:600; white-space:nowrap; }
  tbody th { font-weight:400; }
  td.num { text-align:right; }
  td.none { color:var(--muted); }
  .sub { display:block; font-size:12px; color:var(--muted); font-family:var(--sans); }
  .items { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:14px; }
  .item { display:grid; gap:20px; align-items:center; min-width:0; background:var(--surface); border:1px solid var(--line); border-radius:10px; padding:14px; }
  .item.spk { grid-template-columns:minmax(0, 190px) minmax(0, 1fr); }
  .item.mic { grid-template-columns:minmax(0, 120px) minmax(0, 1fr); }
  .plate { background:var(--plate); border-radius:8px; padding:7px; }
  .plate img { display:block; width:100%; max-width:100%; height:auto; }
  .item.spk .plate img { aspect-ratio:1; }
  .item.mic .plate img { aspect-ratio:3/5; object-fit:contain; }
  .body { display:flex; flex-direction:column; gap:8px; min-width:0; }
  .speclist { font-size:14px; line-height:1.45; gap:2px; padding-left:1.15em; font-variant-numeric:tabular-nums; }
  .speclist span { color:var(--muted); }
  .soon { font-size:13px; color:var(--accent); font-weight:600; }
  .charttitle { font-size:14px; font-weight:600; margin:2px 0 6px; }
  .scroll + .charttitle { margin-top:18px; }
  .cabs { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:14px 32px; max-width:760px; }
  .cabs > div { display:flex; flex-direction:column; gap:8px; min-width:0; }
  .cabs ul { font-size:15px; gap:4px; }
  @media (max-width:640px) { .items { grid-template-columns:1fr; } .item.spk { grid-template-columns:minmax(0, 130px) minmax(0, 1fr); } .item.mic { grid-template-columns:minmax(0, 84px) minmax(0, 1fr); } .item { gap:14px; } }
  @media (max-width:420px) { .cabs { grid-template-columns:1fr; } }
</style>
'''

BODY = f'''<main>
<header>
  {logo()}
  <h1 class="title">The IR Capture Project</h1>
  <p class="lead">{len(folders)} guitar speakers, each recorded with {len(MIC_KEYS)} microphones at up to ten positions and several distances.</p>
  <dl class="facts">
    <div><dt>Speakers</dt><dd>{len(folders)}</dd></div>
    <div><dt>Microphones</dt><dd>{len(MIC_KEYS)}</dd></div>
    <div><dt>Impulse responses</dt><dd>{total:,}</dd></div>
    <div><dt>Format</dt><dd>48 kHz, 24-bit, mono</dd></div>
    <div><dt>Length</dt><dd>2,048 samples</dd></div>
    <div><dt>Phase</dt><dd>Minimum phase</dd></div>
  </dl>
  <p class="downloads">{downloads}</p>
  <p class="app-link"><a href="capture-assist/">Open the Speaker Capture Assistant</a>The browser app the captures were made with.</p>
</header>

<section id="speakers">
  <h2>Speakers</h2>
  <div class="items">{spk_cards}
  </div>
</section>

<section id="microphones">
  <h2>Microphones</h2>
  <div class="items">{mic_cards}
  </div>
</section>

<section id="cabinets">
  <h2>Cabinet sizes</h2>
  <ul>
    <li>Two cabinets were used for the captures: a 1×12 and a 2×12.</li>
    <li>Both are custom-built, front-loaded cabinets made from 12&nbsp;mm birch plywood with internal bracing.</li>
    <li>Both have a closed back.</li>
    <li>The 1×12 is ported: it has two 61&nbsp;mm diameter ports on the front, each with a pipe 160&nbsp;mm deep.</li>
    {cab_sizes}
  </ul>
  <figure>{cab_drawings}
  <figcaption>The 1×12 cabinet: seen from the front left, from the front, and cut from front to back through one of the two ports. Dimensions are in millimetres and are those of the cabinet as it was built. The width, height and depth are measured inside the cabinet.</figcaption></figure>
  <div class="cabs">{cab_lists}</div>
</section>

<section id="positions">
  <h2>Positions, angles and distances</h2>
  <p>Each folder is named after its speaker and cabinet size. Each file name has three parts: the microphone, the position on the speaker, and the distance. <code>SM57-CapEdge45-2cm.wav</code> is the SM57 pointing at the edge of the dust cap, turned 45° towards the cone, 2 cm from the baffle.</p>
  <figure>{diagram}
  <figcaption>The large drawing is the front of the speaker, with the five positions running from the middle of the dust cap out to the edge of the cone. The two smaller drawings show the microphone from above. A position name ending in <code>45</code> is the same spot with the microphone turned 45° towards the cone instead of pointing straight at the speaker. The drawings are a guide, not to scale.</figcaption></figure>
  <p>Distance is measured along the line the microphone points, from the front of the baffle board to the microphone. At <code>-2cm</code> the microphone is 2 cm past the front of the baffle, inside the cone. <code>Near</code> means it is right up against the cone itself.</p>
</section>

<section id="method">
  <h2>How the captures were made</h2>
  <p>The captures were made by playing a 3-second burst of white noise through a solid state power amplifier with a flat frequency response, and recording it with the microphone. A 16,384-point FFT was constructed from the recording, a minimum-phase transformation was applied, and the resulting impulse response was truncated to 2,048 samples.</p>
  <p>A mechanical fixture was used to precisely position microphones, ensuring repeatability across all tests.</p>
  <figure><div class="photos">{photos}</div></figure>
</section>

<section id="impedance">
  <h2>Two sets of impulse responses</h2>
  <p>The pack contains two sets of impulse responses: one as measured, and one with the effect of a speaker's impedance added.</p>
  <p>A guitar speaker's impedance is not constant. It peaks at the cone's resonance and rises again towards high frequencies. A solid state power amplifier has an output impedance close to zero, so it holds the same voltage across the speaker at every frequency. A valve power amplifier has an output impedance of several ohms or more, which forms a voltage divider with the speaker. The voltage that reaches the speaker is then the fraction Z&nbsp;/&nbsp;(Z&nbsp;+&nbsp;R) of the amplifier's signal, where Z is the speaker's impedance at that frequency and R is the amplifier's output impedance, so the speaker receives more voltage at the frequencies where its impedance is high.</p>
  <p>The captures were made with a solid state amplifier, so the measured set does not include this effect. The second set adds it, calculated for an output impedance of 8&nbsp;Ω with the impedance curve below, which is used for every speaker.</p>
  <figure>
  <div class="charttitle">Speaker impedance</div>
  <div class="scroll">{zchart}</div>
  <div class="charttitle">Resulting frequency response</div>
  <div class="scroll">{chart}</div>
  </figure>
  <p>As a rule of thumb, use the measured set when your amp or amp model already reacts to a speaker load, and the second set when it does not.</p>
</section>

</main>
'''

full = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        + HEAD + '</head>\n<body>\n' + BODY + '</body>\n</html>\n')
assert 'data:image' not in full                                   # index.html links its images instead of embedding them
open(f'{ROOT}/index.html', 'w', encoding='utf-8').write(full)
open(os.path.join(HERE, 'ir-pack-readme.html'), 'w', encoding='utf-8').write(HEAD + embedded_images(BODY))
print(f'index.html written: {len(full) / 1e6:.1f} MB, {total} IRs in {len(folders)} folders, {full.count('.svg"')} linked drawings, {len(PHOTOS)} linked photographs')
