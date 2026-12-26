# vozfiel

**Comprueba que una voz generada dijo lo que decía el guion, en español.**

*Checks that a Spanish AI voice-over actually said what the script says. Runs locally.*

Los asistentes de IA escriben el guion, generan la voz y montan el video, pero no oyen el resultado. Si la voz dice "setenta" en vez de "sesenta", o se corta al final, nadie se entera hasta publicarlo. vozfiel escucha el audio en tu computadora y te dice en qué segundo revisar.

> Versión 0.1, experimental.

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

## Lo que no hace

- **No siempre da el mismo resultado.** Al repetir la prueba con otra configuración de hilos cambió la transcripción de 31 de las 123 líneas, y las limpias pasaron de 99 a 104. En un audio llegó a omitir la palabra «Nivel» del inicio.
- No juzga acento, entonación, emoción ni volumen.
- El reconocedor también se equivoca, sobre todo con siglas, marcas y palabras en inglés. También puede "corregir" una palabra mal pronunciada y ocultar el fallo.
- Los números se leen al estilo de México: `1,500` es mil quinientos y `1.5` es uno punto cinco.

## Pruebas

```
python -m unittest discover -s tests
```

Licencia MIT.
