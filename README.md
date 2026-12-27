# vozfiel

**Comprueba que una voz generada con IA dijo lo que decía el guion. En español, inglés y portugués.**

[English](README.en.md)

[![Pruebas](https://github.com/marcuspv-desing/vozfiel/actions/workflows/pruebas.yml/badge.svg?branch=main)](https://github.com/marcuspv-desing/vozfiel/actions/workflows/pruebas.yml)

Los asistentes de IA escriben el guion, generan la voz y montan el video, pero no oyen el resultado. Si la voz dice "setenta" en vez de "sesenta", o se corta al final, nadie se entera hasta publicarlo. vozfiel escucha el audio en tu computadora y te dice en qué segundo revisar.

> Versión 0.4, experimental.

## Uso

Antes de generar la voz, busca lo que suele leerse mal:

```console
$ python -m vozfiel guion guion.txt
series: «3x12» -> «tres por doce»   puede leerse «equis»
porcentaje: «70%» -> «setenta por ciento»   escríbelo con palabras para asegurar la lectura
2 partes por revisar
```

Después, compara el audio con el guion:

```
python -m vozfiel audio guion.txt voz.mp3
python -m vozfiel lote voz.json carpeta-de-audios
python -m vozfiel comparar guion.txt transcripcion.txt
```

Así se ve un audio que se cortó antes de terminar:

```console
musculo_descanso: 83% del guion, 1 errores, 0 dudas
  ERROR 8.1s falta: «a nueve horas» -> «»   (…Duerme de siete a nueve horas…)
```

**Mira y oye cada diferencia.** Con `--reporte`, `audio` y `lote` crean además una página con el guion, las diferencias marcadas y un botón que reproduce ese momento:

```
python -m vozfiel audio guion.txt voz.mp3 --reporte revision.html
```

![Reporte con las diferencias marcadas en el guion y un botón para oír cada una](docs/reporte.png)

La página lleva el audio dentro: puedes moverla o enviarla, y se abre sin internet. Si los audios suman más de 50 MB, los enlaza, y entonces no hay que moverlos de lugar.

**Dile qué palabras no va a reconocer.** Las marcas, las siglas y el inglés confunden al reconocedor. Con `--terminos auto`, vozfiel las busca en el guion; también puedes escribirlas tú. Aparecen como «sin verificar», para que las escuches tú, en vez de contarse como errores:

```
python -m vozfiel lote voz.json audios --terminos auto
python -m vozfiel lote voz.json audios --terminos "coach,RIR,Mi Marca"
```

`lote` recibe un JSON `{"intro": "texto…"}` y busca `intro.mp3` en la carpeta. `--json` da una salida para programas. Termina con 0 si no hay errores (puede haber dudas o palabras sin verificar), 1 si los hay y 2 si no se pudo revisar.

**Escribe las cifras con palabras si la voz es de otro país.** Con voces de Argentina y Colombia, «1,200» se leyó como «uno coma dos cero cero» y «$7,999» como dólares. `guion` te avisa de esas cifras.

**Escucha dos veces.** Cuando algo no coincide, vuelve a oír el audio un poco más lento. Lo que solo falló en una de las dos escuchas baja de error a duda, y las dudas resueltas desaparecen. En audios con muchos avisos, eso duplica el tiempo.

## Idiomas

```
python -m vozfiel audio guion.txt voz.mp3 --idioma en
```

| Idioma | `--idioma` | Qué revisa |
|---|---|---|
| Español de México | `es` (por omisión) | Palabras, cifras, unidades y negaciones |
| Inglés de Estados Unidos | `en` | Lo mismo |
| Portugués de Brasil | `pt` | Lo mismo |
| Otros que Whisper reconozca y separen palabras con espacios | `fr`, `it`, `de`… | **Modo básico, sin medir:** solo palabras; las cifras salen como «sin verificar» |

Chino, japonés, tailandés y otros que no separan palabras no están admitidos. Los mensajes del programa están en español.

Para agregar un idioma, lee [CONTRIBUTING.md](CONTRIBUTING.md).

## Instalación

Necesita Python 3.10 o posterior. `guion` y `comparar` no necesitan nada más. Con Git instalado:

```
pip install "vozfiel[audio] @ git+https://github.com/marcuspv-desing/vozfiel"
```

En Mac y Linux, crea antes un entorno; al abrir otra terminal, repite la segunda línea:

```
python3 -m venv vozfiel-env
source vozfiel-env/bin/activate
```

Cada cambio se prueba en Windows, Linux (Intel/AMD), Mac con chip Apple y Mac con Intel, con un audio corto en inglés. En Mac con Intel usa Python 3.12: con 3.14 falta un componente del reconocedor.

La primera revisión de audio descarga el modelo `small` de Whisper (unos 490 MB). Después funciona sin internet y el audio no sale de tu computadora.

Para usarlo con Claude Code, copia `skills/vozfiel` a `~/.claude/skills/`.

## Qué distingue

- «60» y «sesenta», «2.5 kg» y «dos coma cinco kilos», «hip thrust» y «hipthrust» cuentan como iguales.
- Un número cambiado o un «no» perdido siempre es **error**.
- «descansa» y «descanza» cuentan como iguales: suenan igual en México.
- Una palabra parecida, o una muy corta que falta, es **duda**: puede ser un fallo del reconocedor.

## Resultados

### Frases cortas

Frases inventadas sobre temas variados, con voces de Edge TTS. Son las 20 frases de cada idioma que se reservaron y no se usaron para ajustar las reglas. El español usa voces de México, España, Argentina y Colombia, y sus errores son más sutiles («dañó», «empezó», una palabra repetida).

| Prueba | Español | Inglés | Portugués |
|---|---|---|---|
| Audios correctos, sin avisos | 31 de 40 | 38 de 40 | 35 de 40 |
| Audios correctos, solo con dudas | 6 | 0 | 4 |
| Audios correctos, con error falso | 3 | 2 | 1 |
| Audios alterados que recibieron algún aviso | 19 de 20 | 20 de 20 | 20 de 20 |
| … marcados como error | 18 de 20 | 20 de 20 | 20 de 20 |

En español, los tres errores falsos venían de cómo se leían los centavos y una hora; se corrigieron después de medir. El cambio que se escapó fue una palabra corta repetida («el el»), que el reconocedor omitió.

### Audios de más de un minuto

Un guion de unas 240 palabras por idioma, correcto y con cinco cambios: dos números, una negación, una frase omitida y una palabra repetida. **Detectó los 15 cambios como error.** En las tres versiones correctas dio un error falso y una duda.

### Voz real de videos

123 líneas de videos de gimnasio (unos 18 minutos, voces `es-MX`), con `--terminos auto`: 105 sin avisos, 14 solo con dudas y 4 con error. Las reglas se ajustaron con estos audios, y nadie los ha escuchado uno por uno para confirmar qué avisos son falsos. De 8 audios cortados antes de terminar, marcó los 8.

Son pruebas pequeñas y con un solo servicio de voz. Ningún hablante nativo ha revisado las reglas de inglés y portugués. Puedes repetirlas con [`evaluacion/medir.py`](evaluacion/medir.py) y [`evaluacion/largos.py`](evaluacion/largos.py).

## Lo que no hace

- **No siempre da el mismo resultado.** Con otra configuración de hilos cambió la transcripción de 31 de 123 líneas.
- La segunda escucha puede quitar una duda que sí era un tropiezo leve de la voz.
- No juzga acento, entonación, emoción ni volumen.
- El reconocedor también se equivoca, sobre todo con siglas, marcas y palabras en inglés. También puede "corregir" una palabra mal pronunciada y ocultar el fallo.
- Las cifras se leen al estilo de cada idioma: `1,500` es mil quinientos en español de México y en inglés; en portugués se escribe `1.500`.
- En inglés, un año escrito con palabras («twenty twenty-six») no coincide con `2026`.

## Pruebas

```
python -m unittest discover -s tests
```

[`tests/audio_real.py`](tests/audio_real.py) revisa además un audio de verdad; GitHub lo corre en cada sistema.

Licencia MIT.
