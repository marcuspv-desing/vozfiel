---
name: vozfiel
description: Comprueba que una voz en off dijo lo que decía el guion. Úsala antes de generar una voz con TTS y después de generarla, antes de montar o exportar el video.
---

# vozfiel

Si el guion no está en español, añade `--idioma en`, `--idioma pt` o el código que corresponda a todas las órdenes. Con otros idiomas las cifras quedan sin verificar.

No puedes oír el audio que generas. No digas que una voz quedó bien sin haberla revisado con esta herramienta.

1. **Antes de generar:** `python -m vozfiel guion guion.txt`. Reescribe con palabras lo que marque. Pregunta a la persona cómo quiere que se diga cada sigla.
2. **Después de generar:** `python -m vozfiel audio guion.txt voz.mp3 --json`, o `python -m vozfiel lote voz.json carpeta --json` para varios audios. Añade `--terminos auto`, o la lista si ya la sabes: `--terminos "marca,sigla"`.
3. **Según el resultado:**
   - `error`: puede ser la voz o el reconocedor. Regenera esa línea una vez. Si sigue igual, dale a la persona el segundo exacto para que lo escuche.
   - `duda`: menciónala, sin regenerar por tu cuenta.
   - `termino`: no se verificó. Dale a la persona la lista con los segundos para que las escuche.
   - Código de salida 2: no se pudo revisar. Dilo así; no significa que esté bien.

4. **Si hay algo que la persona deba escuchar,** añade `--reporte revision.html` a la misma orden y entrégale esa página: marca las diferencias en el guion y reproduce cada una con un botón. Lleva el audio dentro, así que no la publiques sin permiso.

No cambies el guion para que coincida con lo que se oyó. Un resultado limpio confirma las palabras, no el acento, el tono ni la emoción.
