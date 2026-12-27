# vozfiel

**Checks that an AI voice-over actually said what the script says. Spanish, English and Portuguese.**

[Español](README.md)

[![Tests](https://github.com/marcuspv-desing/vozfiel/actions/workflows/pruebas.yml/badge.svg?branch=main)](https://github.com/marcuspv-desing/vozfiel/actions/workflows/pruebas.yml)

AI assistants write the script, generate the voice and edit the video, but they can't hear the result. If the voice says "seventy" instead of "sixty", or cuts off early, nobody notices until it's published. vozfiel listens to the audio on your computer and tells you which second to check.

> Version 0.4, experimental. The program's messages are in Spanish; `--json` gives you structured output.

## Use

```
pip install "vozfiel[audio] @ git+https://github.com/marcuspv-desing/vozfiel"

python -m vozfiel guion script.txt --idioma en             # before: what a voice may misread
python -m vozfiel audio script.txt voice.mp3 --idioma en   # after: compare the audio with the script
python -m vozfiel lote lines.json folder --idioma en       # many files: {"intro": "text"} and folder/intro.mp3
```

Needs Python 3.10+ and Git. Every change is tested on Windows, Linux (x86-64), Apple silicon Macs and Intel Macs with one short English clip. On an Intel Mac use Python 3.12: a recognizer component is missing for 3.14. On Mac and Linux, first run `python3 -m venv vozfiel-env` and `source vozfiel-env/bin/activate`. The first audio check downloads Whisper's `small` model (about 490 MB). After that it works offline and your audio never leaves your computer.

Add `--reporte review.html` to `audio` or `lote` to get a page with the script, the differences marked, and a button that plays each one. The audio is embedded, so you can move or share the file (above 50 MB in total it links to your audio files instead).

![Report with the differences marked in the script and a button to play each one](docs/reporte.png)

Use `--terminos auto` to find words the recognizer may not know, or list them: `--terminos "Brand,ACRONYM"`. They are listed as unverified (`termino` in the JSON) instead of counting as errors.

Exit codes: 0, no errors (there may be doubts or unverified words); 1, errors found; 2, could not check.

## Languages

Spanish (`es`, the default), US English (`en`) and Brazilian Portuguese (`pt`) check words, numbers, units and negations. Other languages that Whisper knows and that put spaces between words run in a basic, unmeasured mode: numbers are left unverified. Chinese, Japanese and Thai are not supported.

## Results

20 short sentences per language that were kept aside and not used to tune the rules, with Edge TTS voices. Spanish uses voices from four countries and subtler mistakes.

| Test | Spanish | English | Portuguese |
|---|---|---|---|
| Correct audio, no warnings | 31 of 40 | 38 of 40 | 35 of 40 |
| Correct audio, doubts only | 6 | 0 | 4 |
| Correct audio, false error | 3 | 2 | 1 |
| Altered audio that got any warning | 19 of 20 | 20 of 20 | 20 of 20 |
| … reported as an error | 18 of 20 | 20 of 20 | 20 of 20 |

With one script of over a minute per language, it reported all 15 hidden changes as errors. The three correct versions got one false error and one doubt.

These are small tests with a single voice service. No native speaker has reviewed the English and Portuguese rules yet.

## Limits

- It does not judge accent, intonation, emotion or volume.
- The recognizer makes mistakes too, and it can "fix" a mispronounced word and hide the problem.
- The same audio can give slightly different results on different computers.

MIT license.
