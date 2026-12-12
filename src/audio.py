"""Audioaufnahme vom Mikrofon und Pegelmessung für den Mikrofontest."""
import logging
import threading

import numpy as np
import sounddevice as sd

SAMPLE_RATE = 16000  # Whisper erwartet 16 kHz
CHANNELS = 1

log = logging.getLogger(__name__)


def _preferred_hostapi():
    """Host-API des Standard-Mikrofons (unter Windows meist MME).
    Sonst erscheint jedes Mikrofon 3–4-mal (MME, DirectSound, WASAPI, WDM-KS)."""
    try:
        default_in = sd.default.device[0]
        if default_in is not None and default_in >= 0:
            return sd.query_devices(default_in)["hostapi"]
    except Exception:
        pass
    return None


def list_input_devices():
    """Liefert Liste (index, name) aller Eingabegeräte – ohne Duplikate."""
    devices = []
    seen = set()
    try:
        hostapi = _preferred_hostapi()
        for i, dev in enumerate(sd.query_devices()):
            if dev.get("max_input_channels", 0) <= 0:
                continue
            if hostapi is not None and dev.get("hostapi") != hostapi:
                continue
            name = dev["name"]
            if name in seen:
                continue
            seen.add(name)
            devices.append((i, name))
    except Exception:
        log.exception("Eingabegeräte konnten nicht gelesen werden")
    return devices


def resolve_device(name=None, legacy_index=None):
    """Geräte-Index zu einem gespeicherten Namen finden.
    Indizes ändern sich beim An-/Abstecken, Namen nicht. None = Standardgerät."""
    if name:
        devices = list_input_devices()
        for idx, dev_name in devices:
            if dev_name == name:
                return idx
        for idx, dev_name in devices:
            if name.lower() in dev_name.lower() or dev_name.lower() in name.lower():
                return idx
        log.warning("Mikrofon '%s' nicht gefunden – nutze Standardmikrofon", name)
        return None
    return legacy_index


def resample(audio, src_rate, dst_rate=SAMPLE_RATE):
    """Einfaches lineares Resampling (reicht für Sprache völlig aus)."""
    if src_rate == dst_rate or len(audio) == 0:
        return audio.astype(np.float32)
    duration = len(audio) / float(src_rate)
    n_dst = int(round(duration * dst_rate))
    x_src = np.linspace(0.0, duration, num=len(audio), endpoint=False)
    x_dst = np.linspace(0.0, duration, num=n_dst, endpoint=False)
    return np.interp(x_dst, x_src, audio).astype(np.float32)


def _open_stream(device_index, callback):
    """Öffnet einen Eingabestream mit 16 kHz; falls das Gerät das nicht kann
    (z. B. WASAPI), mit seiner eigenen Abtastrate. Liefert (stream, rate)."""
    try:
        stream = sd.InputStream(
            samplerate=SAMPLE_RATE, channels=CHANNELS, dtype="float32",
            device=device_index, callback=callback,
        )
        return stream, SAMPLE_RATE
    except Exception as first_error:
        try:
            info = sd.query_devices(device_index if device_index is not None else sd.default.device[0])
            rate = int(info["default_samplerate"])
        except Exception:
            raise first_error
        log.info("16 kHz nicht unterstützt, nehme mit %d Hz auf und rechne um", rate)
        stream = sd.InputStream(
            samplerate=rate, channels=CHANNELS, dtype="float32",
            device=device_index, callback=callback,
        )
        return stream, rate


class Recorder:
    """Nimmt Audio auf und liefert es als float32 mit 16 kHz."""

    def __init__(self, device_index=None):
        self.device_index = device_index
        self._frames = []
        self._stream = None
        self._rate = SAMPLE_RATE
        self._lock = threading.Lock()
        self.recording = False

    def _callback(self, indata, frames, time_info, status):
        with self._lock:
            self._frames.append(indata.copy())

    def start(self):
        with self._lock:
            self._frames = []
        self._stream, self._rate = _open_stream(self.device_index, self._callback)
        self._stream.start()
        self.recording = True

    def stop(self):
        self.recording = False
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        with self._lock:
            if not self._frames:
                return np.zeros(0, dtype=np.float32)
            audio = np.concatenate(self._frames, axis=0).flatten()
            self._frames = []
        return resample(audio, self._rate, SAMPLE_RATE)


class LevelMeter:
    """Liefert kontinuierlich den aktuellen Mikrofonpegel (0..1) für den Test."""

    def __init__(self, device_index=None):
        self.device_index = device_index
        self._stream = None
        self._level = 0.0
        self._lock = threading.Lock()

    def _callback(self, indata, frames, time_info, status):
        rms = float(np.sqrt(np.mean(np.square(indata)))) if frames else 0.0
        # leicht skalieren, damit normale Sprache den Balken gut füllt
        level = min(1.0, rms * 4.0)
        with self._lock:
            self._level = level

    def start(self):
        self._stream, _ = _open_stream(self.device_index, self._callback)
        self._stream.start()

    def stop(self):
        if self._stream is not None:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None
        with self._lock:
            self._level = 0.0

    def level(self):
        with self._lock:
            return self._level
