from pathlib import Path
from typing import Dict
from app.config import ENABLE_LOCAL_WHISPER, WHISPER_MODEL

_whisper_model = None


def transcribe_audio_file(audio_path: Path) -> Dict[str, object]:
    """
    Optional local Whisper transcription service.
    If openai-whisper is installed and ENABLE_LOCAL_WHISPER=true, transcribes directly.
    Otherwise returns a clear status so the frontend gracefully relies on browser SpeechRecognition.
    """
    if not audio_path.exists():
        return {"ok": False, "source": "none", "text": "", "message": "Audio file not found."}

    if not ENABLE_LOCAL_WHISPER:
        return {
            "ok": False,
            "source": "browser_stt_fallback",
            "text": "",
            "message": (
                "Local Whisper transcription is disabled (ENABLE_LOCAL_WHISPER=false). "
                "Browser SpeechRecognition transcript is used directly. Enable Whisper in backend/.env "
                "after installing openai-whisper to transcribe uploaded audio on the server."
            ),
        }

    global _whisper_model
    try:
        import whisper  # type: ignore

        if _whisper_model is None:
            _whisper_model = whisper.load_model(WHISPER_MODEL)
        result = _whisper_model.transcribe(str(audio_path))
        return {
            "ok": True,
            "source": "whisper",
            "text": (result.get("text") or "").strip(),
            "message": f"Transcribed with Whisper ({WHISPER_MODEL}).",
        }
    except ImportError:
        return {
            "ok": False,
            "source": "browser_stt_fallback",
            "text": "",
            "message": "openai-whisper package is not installed on the server. Using browser transcript instead.",
        }
    except Exception as exc:
        return {
            "ok": False,
            "source": "browser_stt_fallback",
            "text": "",
            "message": f"Whisper transcription failed: {exc}",
        }
