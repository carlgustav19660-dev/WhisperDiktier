"""Spracherkennung mit faster-whisper (lokal, offline)."""
import logging
import os
import re
import sys
import threading
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)

# Modelle liegen im AppData, damit sie offline verfügbar bleiben
MODEL_CACHE = Path(os.environ.get("APPDATA", Path.home())) / "WhisperDiktier" / "models"

MIN_AUDIO_SECONDS = 0.4      # kürzere Aufnahmen sind fast immer Fehlbedienung
SILENCE_RMS = 0.003          # darunter ist praktisch nichts gesprochen worden

# Typische Whisper-"Halluzinationen" bei Stille/Rauschen (v. a. auf Deutsch).
# Whisper hat viele Fernseh-Untertitel gelernt und erfindet diese Sätze gern.
_HALLUCINATIONS = [
    r"untertitel(ung)?( im auftrag)? (des|der|von) (zdf|ard|wdr|ndr|swr|br|mdr|hr|rbb|sr|funk)",
    r"untertitel(ung)? (der|von) amara\.org",
    r"amara\.org-community",
    r"(vielen )?dank (fürs|für's|für das|für ihr) zu(schauen|sehen|hören)",
    r"bis zum nächsten mal\.?$",
    r"copyright .*(wdr|zdf|ard|swr|ndr|mdr|br)",
    r"thanks? (you )?for watching",
    r"subtitles by",
    r"^[\s\.\…♪,!?-]*$",
]
_HALLU_RE = re.compile("|".join(f"(?:{p})" for p in _HALLUCINATIONS), re.IGNORECASE)


def is_hallucination(text):
    return bool(_HALLU_RE.search(text.strip()))


def _resource_base():
    """Pfad zum gebündelten Ordner (PyInstaller) oder zum Projekt."""
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def installed_model_path(model_size):
    """Pfad eines vollständig installierten Modells oder None."""
    for base in (MODEL_CACHE, _resource_base() / "models"):
        p = base / model_size
        if (p / "model.bin").exists():
            return p
    return None


class Transcriber:
    def __init__(self, model_size="small", device="auto", language="de", initial_prompt=""):
        self.model_size = model_size
        self.device = device
        self.language = language
        self.initial_prompt = initial_prompt or None
        self._model = None
        self._on_cpu = False
        # Ein Modell darf nicht von zwei Aufnahmen gleichzeitig benutzt werden
        self._lock = threading.Lock()

    def _resolve_device(self):
        if self.device != "auto":
            return self.device, "int8" if self.device == "cpu" else "float16"
        # automatische Erkennung: CUDA falls vorhanden, sonst CPU
        try:
            import ctranslate2
            if ctranslate2.get_cuda_device_count() > 0:
                return "cuda", "float16"
        except Exception:
            pass
        return "cpu", "int8"

    def _model_id(self):
        path = installed_model_path(self.model_size)
        if path is not None:
            return str(path)
        log.info("Modell '%s' nicht lokal vorhanden – wird heruntergeladen", self.model_size)
        return self.model_size

    def _create(self, device, compute_type):
        from faster_whisper import WhisperModel
        MODEL_CACHE.mkdir(parents=True, exist_ok=True)
        model = WhisperModel(
            self._model_id(),
            device=device,
            compute_type=compute_type,
            download_root=str(MODEL_CACHE),
        )
        self._on_cpu = device == "cpu"
        log.info("Modell '%s' geladen (%s, %s)", self.model_size, device, compute_type)
        return model

    def load(self):
        with self._lock:
            self._load_unlocked()

    def _load_unlocked(self):
        device, compute_type = self._resolve_device()
        try:
            self._model = self._create(device, compute_type)
        except Exception:
            if device == "cpu":
                raise
            log.exception("Laden auf %s fehlgeschlagen – Rückfall auf CPU", device)
            self._model = self._create("cpu", "int8")

    def is_loaded(self):
        return self._model is not None

    def _run(self, audio):
        lang = None if self.language == "auto" else self.language
        segments, _ = self._model.transcribe(
            audio,
            language=lang,
            beam_size=5,
            vad_filter=True,                    # Stille herausfiltern
            condition_on_previous_text=False,   # verhindert Wiederholungsschleifen
            initial_prompt=self.initial_prompt,
        )
        parts = []
        for seg in segments:  # Generator: hier passiert die eigentliche Arbeit
            text = seg.text.strip()
            if not text:
                continue
            if seg.no_speech_prob > 0.6 and seg.avg_logprob < -1.0:
                continue
            if is_hallucination(text):
                log.info("Phantomtext verworfen: %r", text)
                continue
            parts.append(text)
        return " ".join(parts).strip()

    def transcribe(self, audio):
        if audio is None or len(audio) < MIN_AUDIO_SECONDS * 16000:
            return ""
        if float(np.sqrt(np.mean(np.square(audio)))) < SILENCE_RMS:
            log.info("Aufnahme praktisch still – nichts zu erkennen")
            return ""
        with self._lock:
            if self._model is None:
                self._load_unlocked()
            try:
                return self._run(audio)
            except Exception:
                # Typisch unter Windows: CUDA erkannt, aber cuBLAS/cuDNN-DLLs fehlen.
                # Das fällt erst beim Erkennen auf -> einmalig auf CPU umschalten.
                if self._on_cpu:
                    raise
                log.exception("Erkennung auf der Grafikkarte fehlgeschlagen – wechsle auf CPU")
                self._model = self._create("cpu", "int8")
                return self._run(audio)
