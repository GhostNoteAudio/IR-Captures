"""Review page for the IR pack graphics.

Writes ONE self-contained page: every drawing and photo is embedded in the HTML as a data URI, so the page shows its
images wherever it is opened (browser, the Claude app's file pane, a phone, a published artifact). It never refers to
another file.

  <project>/sketches.html           full document, open it anywhere
  <here>/ir-pack-graphics.html      the same page without the document skeleton, for publishing as an artifact
"""
import base64, os, subprocess
from cfg import CFG

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = 'C:/Src/GhostNote/IR Captures'
TMP = os.path.join(HERE, 'w2')
os.makedirs(TMP, exist_ok=True)

ORDER = ['v30', 'g12k', 'f25', 'pb', 'lcfr', 'silverbird', 'tornado', 'c1235', 'dv77', 'reaper', 'hesu', 'bluemarvel', 'sheffield', 'karnivore']
MICS = [('mic-shure-sm57', 'Shure SM57'), ('mic-shure-sm58', 'Shure SM58'), ('mic-sennheiser-e906', 'Sennheiser e 906'),
        ('mic-audio-technica-at2020', 'Audio-Technica AT2020'), ('mic-lewitt-lct440-pure', 'Lewitt LCT 440 PURE'),
        ('mic-subzero-sz-r2', 'SubZero SZ-R2')]
NOTE = {'bluemarvel': 'Photo as taken; the drawing turns the frame so the terminals sit at the top',
        'sheffield': 'Photo as taken; the drawing turns the frame so the terminals sit at the top',
        'karnivore': 'Product image supplied for the drawing; it shows no terminals'}


def uri(path, mime):
    return f'data:{mime};base64,' + base64.b64encode(open(path, 'rb').read()).decode('ascii')


def svg(name):
    return uri(f'{ROOT}/graphics/{name}.svg', 'image/svg+xml')


def photo(k):
    out = os.path.join(TMP, f'web_{k}.jpg')
    subprocess.run(['magick', f'{ROOT}/_trace_work/work/{k}_frame.jpg', '-resize', '800x800', '-strip', '-quality', '80', out], check=True)
    return uri(out, 'image/jpeg')


cards = ''.join(f'<figure class="vec"><img id="v-{k}" src="{svg(CFG[k]["file"])}" alt="{CFG[k]["title"]}, vector drawing">'
                f'<figcaption>{CFG[k]["title"]}</figcaption></figure>' for k in ORDER)
mics = ''.join(f'<figure class="vec mic"><img src="{svg(f)}" alt="{t}, vector drawing"><figcaption>{t}</figcaption></figure>' for f, t in MICS)
# the comparison reuses each drawing from the grid above (copied by the script at the end), so it is embedded only once
pairs = ''.join(f'<h3>{CFG[k]["title"]}</h3><div class="pair">'
                f'<figure><img src="{photo(k)}" alt="Photo of the {CFG[k]["title"]}"><figcaption>{NOTE.get(k, "Photo, levelled to the mounting holes")}</figcaption></figure>'
                f'<figure class="vec"><img data-from="v-{k}" alt="{CFG[k]["title"]}, vector drawing"><figcaption>graphics/{CFG[k]["file"]}.svg</figcaption></figure></div>'
                for k in ORDER)

HEAD = '''<title>IR Pack Graphics</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>
  /* layout: one column of sections; drawings sit on a "stage" swatch the viewer can switch, in an auto-filling grid */
  :root {
    --bg:#eef0f2; --surface:#ffffff; --fg:#1c2024; --muted:#5b646d; --line:#d0d6dc; --accent:#2f5d8a; --on-accent:#ffffff;
    --stage-light:#f1ede4; --stage-dark:#17181b; --stage-white:#ffffff;
    --sans:"Segoe UI", system-ui, -apple-system, Roboto, "Helvetica Neue", Arial, sans-serif;
  }
  @media (prefers-color-scheme: dark) { :root:not([data-theme="light"]) {
    --bg:#14171a; --surface:#1d2125; --fg:#e8ebee; --muted:#9aa4ae; --line:#2f363d; --accent:#8db7e0; --on-accent:#10161c; color-scheme:dark } }
  :root[data-theme="dark"] {
    --bg:#14171a; --surface:#1d2125; --fg:#e8ebee; --muted:#9aa4ae; --line:#2f363d; --accent:#8db7e0; --on-accent:#10161c; color-scheme:dark }
  * { box-sizing:border-box; }
  body { margin:0; padding-block:28px 56px; padding-left:max(16px, env(safe-area-inset-left, 0px)); padding-right:max(16px, env(safe-area-inset-right, 0px));
         background:var(--bg); color:var(--fg); font:15px/1.5 var(--sans); }
  main { max-width:1200px; margin:0 auto; }
  h1 { font-size:24px; line-height:1.2; margin:0 0 6px; text-wrap:balance; }
  h2 { font-size:18px; margin:40px 0 6px; text-wrap:balance; }
  h3 { font-size:15px; margin:28px 0 8px; }
  p.lead { margin:0 0 16px; color:var(--muted); max-width:68ch; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(210px, 1fr)); gap:14px; }
  .grid.mics { grid-template-columns:repeat(auto-fill, minmax(150px, 1fr)); }
  .pair { display:grid; grid-template-columns:repeat(2, minmax(0, 1fr)); gap:14px; max-width:1000px; }
  figure { margin:0; min-width:0; border-radius:10px; overflow:hidden; border:1px solid var(--line); background:var(--surface); }
  figure img { display:block; width:100%; max-width:100%; height:auto; aspect-ratio:1; object-fit:cover; }
  figure.vec img { padding:3%; background:var(--stage, var(--stage-light)); }
  figure.mic img { aspect-ratio:3/5; object-fit:contain; }
  figcaption { padding:8px 12px; font-size:13px; border-top:1px solid var(--line); color:var(--muted); overflow-wrap:anywhere; }
  .bar { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin:0 0 14px; font-size:13px; color:var(--muted); }
  .bar button { font:inherit; color:var(--fg); padding:5px 12px; border-radius:8px; border:1px solid var(--line); background:var(--surface); cursor:pointer; }
  .bar button[aria-pressed="true"] { background:var(--accent); color:var(--on-accent); border-color:var(--accent); }
  .bar button:focus-visible { outline:2px solid var(--accent); outline-offset:2px; }
  @media (max-width:560px) { .pair { grid-template-columns:1fr; } .grid { grid-template-columns:repeat(2, minmax(0, 1fr)); } .grid.mics { grid-template-columns:repeat(3, minmax(0, 1fr)); } }
</style>
'''

BODY = f'''<main>
<h1>Speaker and microphone graphics</h1>
<p class="lead">Fourteen speakers and six microphones for the IR capture pack. Every image on this page is stored inside the page itself, so it shows wherever the page is opened.</p>
<div class="bar"><span id="stage-label">Background behind the drawings</span>
  <button type="button" id="stage-light" data-stage="--stage-light" aria-pressed="true">Light</button>
  <button type="button" id="stage-dark" data-stage="--stage-dark" aria-pressed="false">Dark</button>
  <button type="button" id="stage-white" data-stage="--stage-white" aria-pressed="false">White</button>
</div>
<h2>Speakers</h2>
<p class="lead">Rear views, idealised: every cutout, hole and rib is generated from shared angles and radii, labels are centred and level, and wear on the labels is left out.</p>
<div class="grid">{cards}</div>
<h2>Microphones</h2>
<p class="lead">Front views, drawn from the manufacturers' product photos: outlines measured from the photo and made symmetric, grilles and slots generated, logos traced.</p>
<div class="grid mics">{mics}</div>
<h2>Speakers compared with the photos</h2>
{pairs}
</main>
<script>
document.querySelectorAll('img[data-from]').forEach(function (i) {{ i.src = document.getElementById(i.dataset.from).src; }});
document.querySelectorAll('.bar button').forEach(function (b) {{
  b.addEventListener('click', function () {{
    document.querySelectorAll('.bar button').forEach(function (o) {{ o.setAttribute('aria-pressed', o === b); }});
    document.querySelectorAll('figure.vec').forEach(function (f) {{ f.style.setProperty('--stage', 'var(' + b.dataset.stage + ')'); }});
  }});
}});
</script>
'''

full = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        + HEAD + '</head>\n<body>\n' + BODY + '</body>\n</html>\n')
assert 'src="graphics/' not in full and 'src="_trace_work' not in full and 'href="http' not in full       # nothing outside the file
open(f'{ROOT}/sketches.html', 'w', encoding='utf-8').write(full)
open(os.path.join(HERE, 'ir-pack-graphics.html'), 'w', encoding='utf-8').write(HEAD + BODY)
print(f'page written: {len(full) / 1e6:.1f} MB, {full.count("data:image")} embedded images, 0 external files')
