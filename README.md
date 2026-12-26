# vozfiel

**Comprueba que una voz generada con IA dijo lo que decía el guion. En español, inglés y portugués.**

[English](README.en.md)

Los asistentes de IA escriben el guion, generan la voz y montan el video, pero no oyen el resultado. Si la voz dice "setenta" en vez de "sesenta", o se corta al final, nadie se entera hasta publicarlo. vozfiel escucha el audio en tu computadora y te dice en qué segundo revisar.

> Versión 0.2, experimental.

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

**Dile qué palabras no va a reconocer.** Las marcas, las siglas y el inglés confunden al reconocedor. Con `--terminos` aparecen como «sin verificar», para que las escuches tú, en vez de contarse como errores:

```
python -m vozfiel lote voz.json audios --terminos "coach,RIR,Mi Marca"
```

`lote` recibe un JSON `{"intro": "texto…"}` y busca `intro.mp3` en la carpeta. `--json` da una salida para programas. Termina con 0 si no hay errores (puede haber dudas o palabras sin verificar), 1 si los hay y 2 si no se pudo revisar.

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

La primera revisión de audio descarga el modelo `small` de Whisper (unos 490 MB). Después funciona sin internet y el audio no sale de tu computadora.

Para usarlo con Claude Code, copia `skills/vozfiel` a `~/.claude/skills/`.

## Qué distingue

- «60» y «sesenta», «2.5 kg» y «dos coma cinco kilos», «hip thrust» y «hipthrust» cuentan como iguales.
- Un número cambiado o un «no» perdido siempre es **error**.
- «descansa» y «descanza» cuentan como iguales: suenan igual en México.
- Una palabra parecida, o una muy corta que falta, es **duda**: puede ser un fallo del reconocedor.

## Resultados

### Español

Medido con 123 líneas de voz reales (unos 18 minutos, voces `es-MX` de Edge TTS, tema: gimnasio), el modelo `small` y cinco términos declarados:

| Prueba | Resultado |
|---|---|
| Líneas sin errores ni dudas | 99 de 123 |
| Líneas con errores, casi todos del reconocedor | 7 de 123 |
| Líneas solo con dudas | 17 de 123 |
| Audios cortados antes de terminar | 8 de 8 marcados como error |
| Número cambiado en el guion | 81 de 81 marcados como error |
| «No» quitado del guion | 24 de 24 marcados como error |
| Palabra al azar quitada del guion | 123 de 123 señaladas; 82 como error, el resto como duda o sin verificar |

Sin declarar términos, los avisos suben a 47 líneas. Las reglas se ajustaron con estos mismos audios, así que con otras voces y temas el resultado puede ser peor. Nadie ha escuchado las 123 líneas una por una para confirmar qué avisos son falsos.

En una computadora de 16 hilos, con tres procesos a la vez, los 18 minutos tardaron unos 6.

### Inglés y portugués

Medido con frases inventadas sobre temas variados y dos voces de Edge TTS por idioma. Estas son las 20 frases de cada idioma que se reservaron y no se usaron para ajustar las reglas:

| Prueba | Inglés | Portugués |
|---|---|---|
| Audios correctos, sin avisos | 38 de 40 | 35 de 40 |
| Audios correctos, solo con dudas | 0 | 4 |
| Audios correctos, con error falso | 2 | 1 |
| Audios con un cambio a propósito, marcados como error | 20 de 20 | 20 de 20 |

Son pocas frases, cortas y sin marcas ni tecnicismos: un guion real dará más avisos. Los errores falsos fueron horas escritas como «8.30» y un siglo escrito como «XIX». Ningún hablante nativo ha revisado todavía estas reglas. Puedes repetir la prueba con [`evaluacion/medir.py`](evaluacion/medir.py).

## Lo que no hace

- **No siempre da el mismo resultado.** Al repetir la prueba con otra configuración de hilos cambió la transcripción de 31 de las 123 líneas, y las limpias pasaron de 99 a 104. En un audio llegó a omitir la palabra «Nivel» del inicio.
- No juzga acento, entonación, emoción ni volumen.
- El reconocedor también se equivoca, sobre todo con siglas, marcas y palabras en inglés. También puede "corregir" una palabra mal pronunciada y ocultar el fallo.
- Las cifras se leen al estilo de cada idioma: `1,500` es mil quinientos en español de México y en inglés; en portugués se escribe `1.500`.
- En inglés, un año escrito con palabras («twenty twenty-six») no coincide con `2026`.

## Pruebas

```
python -m unittest discover -s tests
```

Licencia MIT.
