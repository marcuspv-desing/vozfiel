# vozfiel

**Checks that an AI voice-over actually said what the script says. Spanish, English and Portuguese.**

[Español](README.md)

AI assistants write the script, generate the voice and edit the video, but they can't hear the result. If the voice says "seventy" instead of "sixty", or cuts off early, nobody notices until it's published. vozfiel listens to the audio on your computer and tells you which second to check.

> Version 0.2, experimental. The program's messages are in Spanish; `--json` gives you structured output.

## Use

```
pip install "vozfiel[audio] @ git+https://github.com/marcuspv-desing/vozfiel"

python -m vozfiel guion script.txt --idioma en             # before: what a voice may misread
python -m vozfiel audio script.txt voice.mp3 --idioma en   # after: compare the audio with the script
python -m vozfiel lote lines.json folder --idioma en       # many files: {"intro": "text"} and folder/intro.mp3
```

Needs Python 3.10+ and Git. The first audio check downloads Whisper's `small` model (about 490 MB). After that it works offline and your audio never leaves your computer.

Use `--terminos "Brand,ACRONYM"` for words the recognizer won't know. They are listed as unverified (`termino` in the JSON) instead of counting as errors.

Exit codes: 0, no errors (there may be doubts or unverified words); 1, errors found; 2, could not check.

## Languages

Spanish (`es`, the default), US English (`en`) and Brazilian Portuguese (`pt`) check words, numbers, units and negations. Other languages that Whisper knows and that put spaces between words run in a basic, unmeasured mode: numbers are left unverified. Chinese, Japanese and Thai are not supported.

## Results

20 sentences per language that were kept aside and not used to tune the rules, two Edge TTS voices each:

| Test | English | Portuguese |
|---|---|---|
| Correct audio, no warnings | 38 of 40 | 35 of 40 |
| Correct audio, doubts only | 0 | 4 |
| Correct audio, false error | 2 | 1 |
| Audio with a deliberate change, reported as an error | 20 of 20 | 20 of 20 |

These are few, short sentences without brand names or jargon, so real scripts will produce more warnings. No native speaker has reviewed the rules yet. The Spanish results are in the [Spanish README](README.md#resultados).

## Limits

- It does not judge accent, intonation, emotion or volume.
- The recognizer makes mistakes too, and it can "fix" a mispronounced word and hide the problem.
- The same audio can give slightly different results on different computers.

MIT license.
