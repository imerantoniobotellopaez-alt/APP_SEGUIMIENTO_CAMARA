import os
import platform
import subprocess
import wave

try:
    import sounddevice as sd
except Exception:
    sd = None

try:
    import imageio_ffmpeg
except Exception:
    imageio_ffmpeg = None


CREATE_NO_WINDOW = (
    0x08000000 if platform.system() == "Windows" else 0
)


def ffmpeg_disponible():
    return imageio_ffmpeg is not None


def _ffmpeg():
    return imageio_ffmpeg.get_ffmpeg_exe()


def _ejecutar(comando):
    try:
        resultado = subprocess.run(
            comando,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            creationflags=CREATE_NO_WINDOW,
        )
        salida = resultado.stderr.decode("utf-8", errors="ignore")
        return resultado.returncode == 0, salida
    except Exception as error:
        return False, str(error)


def _ruta_temporal(ruta, sufijo):
    base, _ = os.path.splitext(ruta)
    return f"{base}_{sufijo}.mp4"


def _borrar(ruta):
    try:
        if ruta and os.path.exists(ruta):
            os.remove(ruta)
    except OSError:
        pass


def tiene_audio(ruta):
    if not ffmpeg_disponible() or not os.path.exists(ruta):
        return False

    _, salida = _ejecutar(
        [_ffmpeg(), "-hide_banner", "-i", ruta]
    )
    return "Audio:" in salida


def unir_audio(video_sin_audio, audio_wav, video_salida):
    if not ffmpeg_disponible():
        return False

    if not (
        os.path.exists(video_sin_audio)
        and os.path.exists(audio_wav)
    ):
        return False

    comando = [
        _ffmpeg(),
        "-y",
        "-hide_banner",
        "-i",
        video_sin_audio,
        "-i",
        audio_wav,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-shortest",
        video_salida,
    ]

    ok, _ = _ejecutar(comando)
    return ok


def conservar_audio(video_procesado, video_original):
    if not tiene_audio(video_original):
        return False

    ruta_temp = _ruta_temporal(video_procesado, "audio")

    comando = [
        _ffmpeg(),
        "-y",
        "-hide_banner",
        "-i",
        video_procesado,
        "-i",
        video_original,
        "-map",
        "0:v:0",
        "-map",
        "1:a:0?",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-shortest",
        ruta_temp,
    ]

    ok, _ = _ejecutar(comando)

    if ok and os.path.exists(ruta_temp):
        try:
            os.replace(ruta_temp, video_procesado)
            return True
        except OSError:
            _borrar(ruta_temp)
            return False

    _borrar(ruta_temp)
    return False


class GrabadorAudio:
    def __init__(self, ruta, dispositivo=None):
        self.ruta = ruta
        self.dispositivo = dispositivo
        self.error = None
        self.samplerate = 44100
        self.canales = 1
        self._stream = None
        self._archivo = None

    def iniciar(self):
        if sd is None:
            self.error = RuntimeError("sounddevice no esta instalado")
            return False

        try:
            indice = self.dispositivo
            if indice is None:
                indice = sd.default.device[0]

            if indice is None or indice < 0:
                raise RuntimeError("No hay microfono predeterminado")

            info = sd.query_devices(indice)
            if info["max_input_channels"] < 1:
                raise RuntimeError(
                    "El dispositivo de audio no tiene entrada"
                )

            self.samplerate = int(
                info.get("default_samplerate") or 44100
            )
            self.canales = 1

            self._archivo = wave.open(self.ruta, "wb")
            self._archivo.setnchannels(self.canales)
            self._archivo.setsampwidth(2)
            self._archivo.setframerate(self.samplerate)

            self._stream = sd.InputStream(
                device=indice,
                channels=self.canales,
                samplerate=self.samplerate,
                dtype="int16",
                callback=self._callback,
            )
            self._stream.start()
            return True

        except Exception as error:
            self.error = error
            self._cerrar()
            return False

    def _callback(self, indata, frames, time_info, status):
        if self._archivo is None:
            return

        try:
            self._archivo.writeframes(indata.tobytes())
        except Exception as error:
            self.error = error

    def _cerrar(self):
        if self._stream is not None:
            try:
                self._stream.stop()
            except Exception:
                pass
            try:
                self._stream.close()
            except Exception:
                pass
            self._stream = None

        if self._archivo is not None:
            try:
                self._archivo.close()
            except Exception:
                pass
            self._archivo = None

    def detener(self):
        self._cerrar()
