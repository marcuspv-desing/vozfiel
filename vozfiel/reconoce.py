"""Pasa el audio a texto en tu computadora, con faster-whisper."""

from functools import lru_cache


class SinReconocedor(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _modelo(nombre: str):
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise SinReconocedor('falta el reconocedor de voz: pip install "faster-whisper>=1.2.1" "av<17"') from e
    return WhisperModel(nombre, device="cpu", compute_type="int8")


def transcribir(audio: str, modelo: str = "small", idioma: str = "es") -> list[tuple[str, float]]:
    # No se le pasa el guion como pista: si lo conoce, "oye" lo que debería decir.
    segmentos, _ = _modelo(modelo).transcribe(
        audio, language=idioma, word_timestamps=True, condition_on_previous_text=False
    )
    return [(p.word.strip(), round(p.start, 2)) for s in segmentos for p in s.words or []]
