"""The words on the information page. Facts come from the sources listed at the end (researched 2026-11-29);
nothing here is measured from the captures. Paragraph text is HTML (use &amp; etc.), specs are plain text."""

MICS = {
    'SM57': dict(
        name='Shure SM57', file='mic-shure-sm57',
        text=['A dynamic cardioid microphone introduced in 1965, and a standard choice on guitar cabinets. Shure describes a contoured response with a presence rise. '
              'The flat grille lets the capsule sit very close to the speaker, where the proximity effect fills out the low end.'],
        specs=[('Type', 'dynamic, cardioid'), ('Response', '40 Hz – 15 kHz'), ('Sensitivity', '1.6 mV/Pa'), ('Impedance', '150 Ω')]),
    'SM58': dict(
        name='Shure SM58', file='mic-shure-sm58',
        text=['Shure\'s vocal microphone, introduced in 1966. It is built on the same Unidyne III cartridge as the SM57, and Shure says the main difference is the grille. '
              'The ball grille and its pop filter keep the capsule further from the source, so there is less proximity bass boost than an SM57 gives in the same spot.'],
        specs=[('Type', 'dynamic, cardioid'), ('Response', '50 Hz – 15 kHz'), ('Sensitivity', '1.85 mV/Pa'), ('Impedance', '150 Ω')]),
    'e906': dict(
        name='Sennheiser e 906', file='mic-sennheiser-e906',
        text=['A dynamic supercardioid microphone with a flat, side-address body, designed for guitar amplifiers: it can hang by its cable flat against the grille, with no stand. '
              'A three-position switch sets the presence range to bright, moderate or dark. RecordingHacks describes the response as flat from about 120 Hz to 2.5 kHz, with a peak of about 5 dB near 4.2 kHz.'],
        specs=[('Type', 'dynamic, supercardioid'), ('Response', '40 Hz – 18 kHz'), ('Sensitivity', '2.2 mV/Pa'), ('Impedance', '350 Ω')]),
    'AT2020': dict(
        name='Audio-Technica AT2020', file='mic-audio-technica-at2020',
        text=['A side-address cardioid condenser with a permanently polarised capsule, made for project and home studios. '
              'It handles 144 dB SPL, enough to sit close to a loud cabinet, and its response runs from 20 Hz to 20 kHz, wider than the dynamic microphones in this pack. It needs 48 V phantom power.'],
        specs=[('Type', 'condenser, cardioid'), ('Response', '20 Hz – 20 kHz'), ('Sensitivity', '14.1 mV/Pa'), ('Max SPL', '144 dB'), ('Self-noise', '20 dB(A)')]),
    'LCT440': dict(
        name='Lewitt LCT 440 PURE', file='mic-lewitt-lct440-pure',
        text=['A large-diaphragm cardioid condenser introduced in 2017, with a 1-inch capsule, very low self-noise and a maximum level of 140 dB SPL. '
              'Sound On Sound found a gentle presence lift peaking near 12 kHz, with a smaller one at 4 kHz. Lewitt names guitar amps among its uses.'],
        specs=[('Type', 'condenser, cardioid'), ('Response', '20 Hz – 20 kHz'), ('Sensitivity', '27.4 mV/Pa'), ('Max SPL', '140 dB'), ('Self-noise', '7 dB(A)')]),
    'SZ-R2': dict(
        name='SubZero SZ-R2', file='mic-subzero-sz-r2',
        text=['A ribbon microphone from Gear4music\'s SubZero brand, with a figure-8 pattern that picks up from the back as well as the front. It needs 48 V phantom power. '
              'Gear4music describes a natural, balanced sound that softens harsh highs, and names close-miked guitar amps among its uses.'],
        specs=[('Type', 'ribbon, figure-8'), ('Response', '30 Hz – 15 kHz'), ('Sensitivity', '−54 dB'), ('Impedance', '≤ 600 Ω'), ('Max SPL', '148 dB')]),
}

# The two cabinets: (key used by SPEAKERS, heading, internal width, height and depth in mm).
CABINETS = [('1×12', '1×12 cabinet', (454, 368, 255)), ('2×12', '2×12 cabinet', (665, 360, 255))]

SPEAKERS = [
    dict(folder='V30 1x12', cab='1×12', name='Celestion Vintage 30', file='speaker-celestion-vintage30',
         text=['Celestion began developing the Vintage 30 in 1986 for hard-rock players with hot-rodded amps, who needed more power handling and a speaker that stayed composed under overdrive. '
               'Celestion describes detailed, complex overtones with a warm low end, a rich vocal midrange and a detailed top end, and names Slash, Steve Stevens and Peter Frampton among its users.',
               'This pair carries the older black and gold Celestion International label.'],
         specs=[('Power', '60 W'), ('Sensitivity', '100 dB'), ('Resonance', '75 Hz'), ('Range', '70 Hz – 5 kHz'), ('Magnet', 'ceramic, 50 oz'), ('Voice coil', '1.75 in')]),
    dict(folder='Celestion G12K-100 1x12', cab='1×12', name='Celestion G12K-100', file='speaker-celestion-g12k100',
         text=['A 100 W Celestion with the heaviest magnet used on the G12 chassis. Celestion describes a very big low end, a hard, firm midrange and a restrained top end, aimed at modern high-gain sounds. '
               'It says the speaker is used in 4×12 cabinets for low-end punch and in small combos for warmth and midrange attack. Celestion now lists it as a legacy product.'],
         specs=[('Power', '100 W'), ('Impedance', '8 Ω'), ('Sensitivity', '99 dB'), ('Resonance', '85 Hz'), ('Range', '80 Hz – 5.5 kHz'), ('Magnet', 'ceramic, 50 oz')]),
    dict(folder='Fane F25 1x12', cab='1×12', name='Fane Ascension F25', file='speaker-fane-f25',
         text=['A 25 W ceramic speaker from Fane\'s Ascension series, made in England. Fane builds it around crunch and midrange presence, with a detailed but reduced top end and warm cleans, '
               'and says it is at its best when a valve amp is pushed into overdrive.',
               'Guitar Player\'s 2022 review found it close to a Greenback without being a copy, and suggested it for amps up to about 15 to 20 W.'],
         specs=[('Power', '25 W'), ('Sensitivity', '98 dB'), ('Resonance', '85 Hz'), ('Range', '75 Hz – 5 kHz'), ('Magnet', 'ceramic, 35 oz'), ('Voice coil', '1.75 in')]),
    dict(folder='Fane Purpleback 1x12', cab='1×12', name='Fane for Hiwatt, purple label', file='speaker-fane-purpleback',
         text=['A vintage speaker made by Fane Acoustics for Hiwatt, with the purple &ldquo;Heavy Duty Loudspeaker&rdquo; label that players call a purpleback. '
               'Fane put this label on several models from about 1969 into the late 1970s, most of them rated at 50 W. The power and impedance boxes on this one are blank, so its exact model is not known.',
               'These speakers are counted as a large part of the Hiwatt cabinet sound: loud, with a darker top end and a chime that has been compared to the Vox blue speakers. '
               'Pete Townshend\'s Hiwatt 4×12s carried four 50 W Fanes until 1975.'],
         specs=[('Maker', 'Fane Acoustics, Batley'), ('Era', 'about 1969 to late 1970s'), ('Power', 'not marked, typically 50 W'), ('Impedance', 'not marked')]),
    dict(folder='LCFR-150 1x12', cab='1×12', name='Lichtlaerm Audio LCFR-150', file='speaker-fane-lcfr150',
         text=['Developed by Lichtlaerm Audio of Berlin together with Fane Acoustics, who build it, and announced in 2024. Lichtlaerm designed it for low-tuned guitars while working on its Prometheus amplifier.',
               'The maker describes a deep, stable low end with a 65 Hz resonance that gives palm mutes weight, growling mids, and smooth highs from an untreated cone and dust cap. The 150 W rating is there to give headroom in small cabinets.'],
         specs=[('Power', '150 W'), ('Impedance', '8 Ω'), ('Sensitivity', '99.4 dB'), ('Resonance', '65 Hz'), ('Range', '55 Hz – 5 kHz'), ('Magnet', 'ceramic, 1.1 kg')]),
    dict(folder='Jensen Silverbird 1x12', cab='1×12', name='Jensen Jet Silverbird 12', file='speaker-jensen-silverbird',
         text=['The 12-inch Silverbird from Jensen\'s Jet series, model C12/70 SB, made in Italy. Jensen presents it as a more affordable ceramic take on the vintage character of its alnico Blackbird. '
               'It describes the sound as full and fat, open and airy in an open-back cabinet and more aggressive in a closed one, with the top end smoothed for overdrive.'],
         specs=[('Power', '70 W'), ('Impedance', '8 Ω'), ('Sensitivity', '97 dB'), ('Resonance', '87 Hz'), ('Magnet', 'ceramic, 29 oz'), ('Voice coil', '1.5 in')]),
    dict(folder='Jensen Tornado 1x12', cab='1×12', name='Jensen Jet Tornado Special Edition', file='speaker-jensen-tornado',
         text=['A neodymium speaker from Jensen\'s Jet series, model N12/100 TR S.E., made in Italy. It is a re-voiced version of the Tornado, and the small magnet keeps its weight to 2 kg. '
               'Jensen says some deep-bass energy is moved into the low mids, with a slight presence lift and a smooth roll-off in the highs to avoid fizz, for anything from clean sounds to high gain.'],
         specs=[('Power', '100 W'), ('Impedance', '8 Ω'), ('Sensitivity', '97.1 dB'), ('Resonance', '85 Hz'), ('Magnet', 'neodymium, 6 oz'), ('Voice coil', '2 in')]),
    dict(folder='Jensen C12-35 1x12', cab='1×12', name='Jensen CH 12/35', file='speaker-jensen-ch12-35',
         text=['A 35 W ceramic speaker from Jensen\'s CH series, built by SICA in Italy and sold in the USA as the MOD 12-35. It is the affordable end of the Jensen range, with a small 270 g magnet and a 1-inch voice coil. '
               'Jensen describes the current version as plain-voiced and focused on the low end: fat lows, firm mids, subtle highs and an edgy overdrive.'],
         specs=[('Power', '35 W'), ('Impedance', '8 Ω'), ('Sensitivity', '95.6 dB'), ('Resonance', '78 Hz'), ('Magnet', 'ceramic, 270 g'), ('Voice coil', '1 in')]),
    dict(folder='DV-77 2x12', cab='2×12', name='Eminence DV-77', file='speaker-eminence-dv77',
         text=['Eminence\'s signature speaker for Slipknot guitarist Mick Thomson, designed and assembled in the USA. '
               'Eminence describes tight, punchy lows, thick and harmonically complex mids, and detailed highs that stay free of fizz. It lists the speaker for metal and rock, in open or closed cabinets.'],
         specs=[('Power', '70 W'), ('Impedance', '8 Ω'), ('Sensitivity', '100.6 dB'), ('Resonance', '70 Hz'), ('Range', '70 Hz – 5.3 kHz'), ('Magnet', 'ceramic, 50 oz')]),
    dict(folder='Reaper 2x12', cab='2×12', name='Warehouse Reaper HP', file='speaker-wgs-reaper-hp',
         text=['The 50 W version of the Reaper from Warehouse Guitar Speakers of Paducah, Kentucky, part of its British Invasion range. '
               'WGS calls the 30 W Reaper a drop-in replacement for the Celestion G12H30, and describes the HP as warmer and more powerful, with good cleans and some breakup at medium to high volume.'],
         specs=[('Power', '50 W'), ('Impedance', '8 Ω'), ('Sensitivity', '99.4 dB'), ('Resonance', '102 Hz'), ('Weight', '10 lb')]),
    dict(folder='Hesu Demon 2x12', cab='2×12', name='Hesu Demon', file='speaker-hesu-demon',
         text=['A 60 W ceramic speaker from the Polish maker Hesu, handmade in Syców according to its label. Hesu built it for high-gain amplifiers and says it still gives true cleans. '
               'Its published sensitivity of 103.5 dB is the highest figure in this pack.'],
         specs=[('Power', '60 W'), ('Impedance', '8 Ω'), ('Sensitivity', '103.5 dB'), ('Resonance', '73 Hz'), ('Range', '70 Hz – 5 kHz'), ('Magnet', 'ceramic, 1.5 kg')]),
    dict(folder='Blue Marvel 1x12', cab='1×12', name='Peavey Blue Marvel', file='speaker-peavey-blue-marvel',
         text=['Peavey\'s house guitar speaker. Peavey has it made to its own specification for particular amplifiers, so several different speakers carry the name. '
               'Retailers list 12-inch Blue Marvels as the speakers of combos such as the Classic 30, Classic 50 and Bandit 112.',
               'Peavey publishes no data sheet for this part number. The label calls it specially voiced in Mississippi.'],
         specs=[('Impedance', '8 Ω'), ('Part number', '70777104'), ('Power', 'not published for this part')]),
    dict(folder='Peavey Sheffield XXX 1x12', cab='1×12', name='Peavey Sheffield Triple XXX', file='speaker-peavey-sheffield-xxx',
         text=['The chrome-framed Sheffield speaker that Peavey designed for its Triple XXX cabinets in the early 2000s, made in the USA. Peavey\'s literature gives it no model number. '
               'The Triple XXX 4×12 holds four of them and is rated at 400 W. Peavey says the cabinets emphasise the low end while letting the mids and highs through, for tight rhythm playing and thick chords.'],
         specs=[('Impedance', '16 Ω'), ('Power', '50 to 100 W, sources differ'), ('Era', 'early 2000s')]),
    dict(folder='Karnivore 1x12', cab='1×12', name='Eminence Karnivore', file='speaker-eminence-karnivore',
         text=['Eminence\'s signature speaker for metal producer Kristian Kohle, made in Eminence, Kentucky. Eminence describes a tight low end, '
               'a thick, vocal midrange and an extended top end that cuts through a dense mix without turning brittle.'],
         specs=[]),
]

SOURCES = [
    ('Shure SM57, product page', 'https://www.shure.com/en-US/products/microphones/sm57'),
    ('Shure SM58, product page', 'https://www.shure.com/en-US/products/microphones/sm58'),
    ('Shure, company history', 'https://www.shure.com/en-US/about-us/history'),
    ('RecordingHacks, Shure SM57', 'https://recordinghacks.com/microphones/Shure/SM57'),
    ('RecordingHacks, Shure SM58', 'https://recordinghacks.com/microphones/Shure/SM58'),
    ('Sennheiser e 906, product page', 'https://www.sennheiser.com/en-us/catalog/products/microphones/e-906/e-906-500202'),
    ('Sennheiser e 906, specifications', 'https://docs.cloud.sennheiser.com/en-us/evolution-wired/specifications-e906.html'),
    ('RecordingHacks, Sennheiser e 906', 'https://recordinghacks.com/microphones/Sennheiser/e906'),
    ('RecordingHacks, Audio-Technica AT2020', 'https://recordinghacks.com/microphones/Audio-Technica/AT2020'),
    ('Lewitt LCT 440 PURE, product page', 'https://www.lewitt-audio.com/microphones/lct-recording/lct-440-pure'),
    ('Sound On Sound, Lewitt LCT 440 PURE review', 'https://www.soundonsound.com/reviews/lewitt-lct-440-pure'),
    ('Gear4music, SubZero R2 ribbon microphone', 'https://gear4music.com/us/en/Recording-and-Computers/SubZero-R2-Ribbon-Microphone/665X'),
    ('Celestion Vintage 30, product page', 'https://celestion.com/product/vintage-30/'),
    ('Celestion G12K-100, product page', 'https://celestion.com/product/g12k-100/'),
    ('Fane Ascension F25, datasheet (2022)', 'https://www.tubeampdoctor.com/media/pdf/6f/ac/7b/fane_ascension_f25_datasheet_2022.pdf'),
    ('Guitar Player, Fane Ascension review', 'https://guitarplayer.com/reviews/fane-ascension-f25-f30-and-a30-guitar-speakers-reviews'),
    ('Hiwatt.org, cabinet registry', 'https://hiwatt.org/RegCabs.php'),
    ('Legendary Tones, Hiwatt and Fane', 'https://legendarytones.com/hiwatt-fane/'),
    ('Premier Guitar, a look at Hiwatt', 'https://www.premierguitar.com/mo-wattsa-nostalgic-look-at-hiwatt'),
    ('Whotabs, Pete Townshend\'s Hiwatt rig', 'https://thewho.net/whotabs/gear/guitar/cp103.html'),
    ('Lichtlaerm Audio LCFR-150, shop page', 'https://lichtlaermaudio.com/shop/lcrf150'),
    ('Jensen Jet Silverbird 12, product page', 'http://www.jensentone.com/jet-series/12-silverbird-12'),
    ('Jensen Jet Tornado Special Edition, product page', 'http://www.jensentone.com/jet-series/12-tornado-special-edition'),
    ('SICA, Tornado Special Edition datasheet', 'https://sica.it/wp-content/uploads/2024/09/ZJ06367.pdf'),
    ('SICA, Jensen JCH 12/35 datasheet (2005)', 'https://www.jukebox-revival.eu/images/pdf/1673610353_ZJ06200.pdf'),
    ('Jensen MOD 12-35, product page', 'http://www.jensentone.com/mod-series/mod-12-35'),
    ('Eminence DV-77, product page', 'https://eminence.com/products/dv-77-12-mick-thomson-signature-speaker'),
    ('Eminence Karnivore, product page', 'https://eminence.com/products/karnivore-by-kristian-kohle-16o-copy'),
    ('Parts Express, Eminence Karnivore listing', 'https://www.parts-express.com/Eminence-Karnivore-by-Kristian-Kohle-12-Guitar-Speaker-8-Ohm-290-5666'),
    ('WGS Reaper HP, product page', 'https://wgsusa.com/ReaperHP'),
    ('WGS Reaper, product page', 'https://wgsusa.com/Reaper'),
    ('Hesu Demon, product page', 'https://hesu-amps.com/product/hesu-demon-12-speaker/'),
    ('Steel Guitar Forum, Peavey on the Blue Marvel (2005)', 'https://steelguitarforum.com/Forum11/HTML/006994.html'),
    ('B&H, Peavey Blue Marvel listing', 'https://www.bhphotovideo.com/c/product/1017383-REG/peavey_488080_12_blue_marvel_classic_1238.html'),
    ('Peavey, Triple XXX 412 specification sheet', 'https://assets.peavey.com/literature/manuals/triplex412_specs.pdf'),
    ('Peavey, Triple XXX 212 specification sheet', 'https://assets.peavey.com/literature/manuals/triplexxx212_specs.pdf'),
]


# ---- What the page shows since 2026-11-29: a short list per item. The paragraphs and sources above are kept for reference only.
MIC_FACTS = {
    'SM57': [('Type', 'Dynamic, Cardioid'), ('Response', '40 Hz – 15 kHz')],
    'SM58': [('Type', 'Dynamic, Cardioid'), ('Response', '50 Hz – 15 kHz')],
    'e906': [('Type', 'Dynamic, Supercardioid'), ('Response', '40 Hz – 18 kHz')],
    'AT2020': [('Type', 'Condenser, Cardioid'), ('Response', '20 Hz – 20 kHz')],
    'LCT440': [('Type', 'Condenser, Cardioid'), ('Response', '20 Hz – 20 kHz')],
    'SZ-R2': [('Type', 'Ribbon, Figure-8'), ('Response', '30 Hz – 15 kHz')],
}

# Impedance, power, sensitivity, resonance, range, in that order. A figure the maker does not publish is left out.
SPEAKER_FACTS = {
    'V30 1x12': [('Impedance', '8 or 16 Ω'), ('Power', '60 W'), ('Sensitivity', '100 dB'), ('Resonance', '75 Hz'), ('Range', '70 Hz – 5 kHz')],
    'Celestion G12K-100 1x12': [('Impedance', '8 Ω'), ('Power', '100 W'), ('Sensitivity', '99 dB'), ('Resonance', '85 Hz'), ('Range', '80 Hz – 5.5 kHz')],
    'Fane F25 1x12': [('Impedance', '8 or 16 Ω'), ('Power', '25 W'), ('Sensitivity', '98 dB'), ('Resonance', '85 Hz'), ('Range', '75 Hz – 5 kHz')],
    'Fane Purpleback 1x12': [('Impedance', 'not marked'), ('Power', 'not marked, typically 50 W')],
    'LCFR-150 1x12': [('Impedance', '8 Ω'), ('Power', '150 W'), ('Sensitivity', '99.4 dB'), ('Resonance', '65 Hz'), ('Range', '55 Hz – 5 kHz')],
    'Jensen Silverbird 1x12': [('Impedance', '8 Ω'), ('Power', '70 W'), ('Sensitivity', '97 dB'), ('Resonance', '87 Hz')],
    'Jensen Tornado 1x12': [('Impedance', '8 Ω'), ('Power', '100 W'), ('Sensitivity', '97.1 dB'), ('Resonance', '85 Hz')],
    'Jensen C12-35 1x12': [('Impedance', '8 Ω'), ('Power', '35 W'), ('Sensitivity', '95.6 dB'), ('Resonance', '78 Hz')],
    'DV-77 2x12': [('Impedance', '8 Ω'), ('Power', '70 W'), ('Sensitivity', '100.6 dB'), ('Resonance', '70 Hz'), ('Range', '70 Hz – 5.3 kHz')],
    'Reaper 2x12': [('Impedance', '8 Ω'), ('Power', '50 W'), ('Sensitivity', '99.4 dB'), ('Resonance', '102 Hz')],
    'Hesu Demon 2x12': [('Impedance', '8 Ω'), ('Power', '60 W'), ('Sensitivity', '103.5 dB'), ('Resonance', '73 Hz'), ('Range', '70 Hz – 5 kHz')],
    'Blue Marvel 1x12': [('Impedance', '8 Ω')],
    'Peavey Sheffield XXX 1x12': [('Impedance', '16 Ω'), ('Power', '50 to 100 W, sources differ')],
    'Karnivore 1x12': [('Impedance', '8 or 16 Ω'), ('Power', '60 W'), ('Sensitivity', '98.6 dB'), ('Resonance', '77 Hz'), ('Range', '70 Hz – 5.2 kHz')],
}
