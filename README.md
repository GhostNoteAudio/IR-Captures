# IR Captures

Guitar speaker impulse responses by Ghost Note Audio: 13 speakers, each recorded with 6 microphones at up to ten positions
and several distances, 3,431 impulse responses in all (48 kHz, 24-bit, mono, 2,048 samples, minimum phase).

**Notes on the pack:** <https://ghostnoteaudio.github.io/IR-Captures/>, covering the speakers, microphones, cabinets,
positions and distances, how the captures were made, and the two sets of impulse responses.

## What is in the repository

| Folder | Contents |
| --- | --- |
| `Data-Wav/` | The impulse responses as measured, one folder per speaker and cabinet size |
| `Data-Wav-Impedance-Corrected/` | The same impulse responses with the effect of the speaker's impedance on a valve amplifier added |
| `Data-Spectrum/` | The averaged spectrum of each capture, from which the impulse responses are made |
| `capture-assist/` | The browser app used to make the captures ([open it](https://ghostnoteaudio.github.io/IR-Captures/capture-assist/)) |
| `tools/` | Python scripts that build minimum-phase impulse responses from the spectra and apply the impedance correction |
| `graphics/`, `Images/` | Drawings of the speakers and microphones used on the notes page, and the speaker photos they were traced from |

File names have three parts: microphone, position and distance. `SM57-CapEdge45-2cm.wav` is the SM57 at the edge of the
dust cap, turned 45° towards the cone, 2 cm from the baffle.

## Running the capture app locally

The app needs `http://localhost` or HTTPS for microphone and folder access, so it cannot be opened straight from the file.
Run `capture-assist/start-capture-app.command` (macOS) or `capture-assist/start-capture-app.bat` (Windows); both need Python 3.
Folder saving works in Chrome and Edge.
