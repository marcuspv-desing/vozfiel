# Cómo ayudar

*English is welcome in issues and pull requests.*

## Reportar un fallo

Abre un issue con el texto del guion, lo que dijo vozfiel, el idioma y el servicio de voz que usaste. No subas audios ni guiones privados.

## Agregar un idioma

1. Copia `vozfiel/idiomas/pt.py` con el código del idioma nuevo y cambia sus reglas:
   - los números en palabras;
   - las unidades, las monedas y el signo decimal;
   - las negaciones (`criticas`): perder una siempre es un error;
   - las palabras que se escriben distinto y suenan igual.
2. Agrégalo a `CON_REGLAS` en `vozfiel/idiomas/__init__.py`.
3. Añade casos a `tests/test_vozfiel.py` y corre `python -m unittest discover -s tests`.
4. Escribe 40 frases en `evaluacion/<código>.txt`, pon dos voces en `evaluacion/medir.py` y córrelo.

Ajusta las reglas solo con las primeras 20 frases. Las otras 20 dicen si de verdad funciona: míralas al final y publica ese resultado tal como salga.

Si no hablas el idioma, dilo en el pull request para que lo revise alguien que sí.
