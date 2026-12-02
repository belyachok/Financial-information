from datetime import date
import json
from pathlib import Path
from kivy.core.audio import SoundLoader
from kivy.clock import Clock


SET_1_TO_10 = [
    "1.mp3",
    "2.mp3",
    "3.mp3",
    "4.mp3",
    "5.mp3",
    "6.mp3",
    "7.mp3",
    "8.mp3",
    "9.mp3",
    "10.mp3",
]

SET_11_TO_1010 = [
    "11.mp3",
    "22.mp3",
    "33.wav",
    "44.wav",
    "55.wav",
    "66.mp3",
    "77.mp3",
    "88.wav",
    "99.mp3",
    "1010.wav",
]

AUDIO_EXTS = (".mp3", ".wav", ".ogg")
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp", ".gif")


class OperationSoundSequencer:
    """Управляет звуками операций, сериями из 3 одинаковых действий и событием win."""

    _active_sound = None
    @classmethod
    def stop_all_sounds(cls):
        """Мгновенно останавливает любой текущий звук приложения."""
        snd = cls._active_sound
        if snd is not None:
            try:
                snd.stop()
            except Exception:
                pass
            try:
                snd.unload()
            except Exception:
                pass
            cls._active_sound = None

    def _play_file(self, path: Path, volume: float = 1.0) -> str | None:
        if not path.exists():
            return None

        # Всегда глушим любой предыдущий звук до запуска нового
        self.stop_all_sounds()

        sound = SoundLoader.load(str(path))
        if sound is not None:
            sound.volume = max(0.0, min(1.0, volume))
            sound.play()
            OperationSoundSequencer._active_sound = sound

        return path.name

    def play_external_sound(self, path: str | Path, volume: float = 1.0) -> str | None:
        """Запускает внешний звук (например, rei_1..rei_3 или реплику VN), гася прошлый."""
        return self._play_file(Path(path), volume=volume)

    def __init__(
        self,
        music_dir: str | Path = "assets/music",
        assets_dir: str | Path = "assets",
        state_file: str | Path = "sound_sequence_state.json",
        on_win_image=None,
        
    ):
        self.music_dir = Path(music_dir)
        self.assets_dir = Path(assets_dir)
        self.state_file = Path(state_file)
        self.on_win_image = on_win_image
        self._current_sound = None
        self.state = self._load_state()
        self._after_sound_queue = []
        self._after_sound_ev = None

    def enqueue_after_current_sound(self, callback, fallback_delay: float = 1.4):
            """Ставит действие в очередь после текущего звука. Если звук не играет — запустит сразу."""
            if callable(callback):
                self._after_sound_queue.append((callback, fallback_delay))

            snd = OperationSoundSequencer._active_sound
            if snd is None or getattr(snd, "state", None) != "play":
                self._flush_after_sound_queue()

    def _flush_after_sound_queue(self):
        if self._after_sound_ev:
            self._after_sound_ev.cancel()
            self._after_sound_ev = None
        while self._after_sound_queue:
            cb, _ = self._after_sound_queue.pop(0)
            try:
                cb()
            except Exception:
                pass

    def _schedule_after_sound(self, sound, fallback_delay: float = 1.4):
        if self._after_sound_ev:
            self._after_sound_ev.cancel()
            self._after_sound_ev = None

        if not self._after_sound_queue:
            return

        # В Kivy/SDL2 length может быть > 0 или 0; берём длину с небольшим запасом
        length = getattr(sound, "length", 0) or 0
        delay = length + 0.15 if length > 0.1 else fallback_delay

        def _on_stop(*_args):
            self._flush_after_sound_queue()

        try:
            sound.bind(on_stop=_on_stop)
        except Exception:
            pass

        self._after_sound_ev = Clock.schedule_once(lambda *_: self._flush_after_sound_queue(), delay)

    def _load_state(self) -> dict:
        today_str = date.today().isoformat()
        default_state = {
            "start_date": today_str,
            "current_date": today_str,
            "op_index": 0,
            "last_tx_type": None,
            "streak_count": 0,
        }
        if not self.state_file.exists():
            return default_state

        try:
            data = json.loads(self.state_file.read_text(encoding="utf-8"))
            data.setdefault("start_date", today_str)
            data.setdefault("current_date", today_str)
            data.setdefault("op_index", 0)
            data.setdefault("last_tx_type", None)
            data.setdefault("streak_count", 0)
            return data
        except Exception:
            return default_state

    def _save_state(self) -> None:
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state_file.write_text(
            json.dumps(self.state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _sync_day(self, today: date) -> int:
        today_str = today.isoformat()
        start_date = date.fromisoformat(self.state["start_date"])
        day_offset = max(0, (today - start_date).days)

        if self.state.get("current_date") != today_str:
            self.state["current_date"] = today_str
            self.state["op_index"] = 0
            self.state["last_tx_type"] = None
            self.state["streak_count"] = 0
            self._save_state()

        return day_offset

    def _update_streak(self, tx_type: str) -> int:
        if self.state.get("last_tx_type") == tx_type:
            self.state["streak_count"] = int(self.state.get("streak_count", 0)) + 1
        else:
            self.state["last_tx_type"] = tx_type
            self.state["streak_count"] = 1
        return self.state["streak_count"]

    def get_next_sequence_filename(self, advance: bool = True) -> str:
        today = date.today()
        day_offset = self._sync_day(today)
        idx = int(self.state.get("op_index", 0))

        if day_offset % 2 == 0:
            filename = SET_1_TO_10[idx % len(SET_1_TO_10)]
        else:
            active_set = SET_1_TO_10 if idx % 2 == 0 else SET_11_TO_1010
            filename = active_set[idx % len(active_set)]

        if advance:
            self.state["op_index"] = idx + 1
            self._save_state()

        return filename

    def _find_win_sound(self) -> Path | None:
        for ext in AUDIO_EXTS:
            candidate = self.music_dir / f"win{ext}"
            if candidate.exists():
                return candidate
        return None

    def find_win_image(self) -> Path | None:
        for ext in IMAGE_EXTS:
            candidate = self.assets_dir / f"win{ext}"
            if candidate.exists():
                return candidate
        return None

    def _play_file(self, path: Path, volume: float = 1.0, fallback_delay: float = 1.4) -> str | None:
            if not path.exists():
                self._flush_after_sound_queue()
                return None

            if self._after_sound_ev:
                self._after_sound_ev.cancel()
                self._after_sound_ev = None
            self._after_sound_queue.clear()

            self.stop_all_sounds()

            sound = SoundLoader.load(str(path))
            if sound is not None:
                sound.volume = max(0.0, min(1.0, volume))
                sound.play()
                OperationSoundSequencer._active_sound = sound
                self._schedule_after_sound(sound, fallback_delay=fallback_delay)
            else:
                self._flush_after_sound_queue()

            return path.name

    def play_win(self, volume: float = 1.0) -> str | None:
        """Проигрывает звук win из assets/music и отдаёт картинку win из assets."""
        img_path = self.find_win_image()
        if img_path and callable(self.on_win_image):
            self.on_win_image(str(img_path))

        win_sound = self._find_win_sound()
        if win_sound:
            return self._play_file(win_sound, volume=volume)
        return None

    def choose_sound_filename(
        self,
        amount: float,
        tx_type: str,
        balance: float | None = None,
    ) -> str:
        self._sync_day(date.today())
        streak = self._update_streak(tx_type)

        # 1. Три одинаковые операции подряд (расход или доход)
        if tx_type in ("income", "expense") and streak >= 3:
            self.state["streak_count"] = 0
            self._save_state()
            return "raza3.wav"

        # 2. Спецзвуки по порогам сумм
        if tx_type == "expense":
            if amount >= 10000:
                self._save_state()
                return "rasxod10000.mp3"
            if amount >= 5000:
                self._save_state()
                return "rasxod5000.mp3"
        elif tx_type == "income":
            if amount >= 5000:
                self._save_state()
                return "popol5000.mp3"
            if amount >= 1000:
                self._save_state()
                return "popol1000.mp3"

        # 3. Порог баланса от 10 000
        if balance is not None and balance >= 10000:
            self._save_state()
            return "balance10000.mp3"

        # 4. Обычная последовательность 1-10 / 11-1010
        return self.get_next_sequence_filename(advance=True)

    def play_on_operation(
        self,
        amount: float = 0.0,
        tx_type: str = "expense",
        balance: float | None = None,
        volume: float = 1.0,
    ) -> str | None:
        filename = self.choose_sound_filename(
            amount=amount,
            tx_type=tx_type,
            balance=balance,
        )
        return self._play_file(self.music_dir / filename, volume=volume)