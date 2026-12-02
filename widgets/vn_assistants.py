import os
from kivy.animation import Animation
from kivy.clock import Clock
from kivy.core.audio import SoundLoader
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.app import MDApp
from widgets.operation_sounds import OperationSoundSequencer
from kivy.core.window import Window

def _debug_touch(win, touch):
    print("TOUCH:", touch.pos, "children on Window:", [type(c).__name__ for c in win.children])
    return False  # False — не блокируем событие, даём идти дальше

Window.bind(on_touch_down=_debug_touch)

try:
    from PIL import Image as PilImage
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(BASE_DIR)
CACHE_DIR = os.path.join(PROJECT_DIR, "assets", ".vn_cache")

SPRITE_SIZE = (dp(185), dp(245))
SLIDE_OFFSET = dp(36)

REI_EVENTS = {
    "reminder_today": (
        "rei_1.png",
        "rei_reminder_today",
        'напоминаю сегодня будет гэнг-бэнг:"{name}"',
    ),
    "calendar_open": (
        "rei_2.png",
        "rei_calendar_open",
        "печально это конечно всё",
    ),
    "wallet_open": (
        "rei_3.png",
        "rei_wallet_open",
        "хочу нажраться так чтобы ползать",
    ),
}

ALICE_EVENTS = {
    "cat_gaming": (
        "alis_1.png",
        "alice_cat_gaming",
        "Ну ты шалун... снова впустил мамины деньги на топовые скины",
    ),
    "cat_clothes": (
        "alis_2.png",
        "alice_cat_clothes",
        "конечно блять нефорский шмот себя не купит, да пидарюга?",
    ),
    "cat_entertainment": (
        "alis_3.jpg",
        "alice_cat_entertainment",
        "Один раз живём. можно и мамину хату депнуть",
    ),
    "filter_changed": (
        "alis_4.jpg",
        "alice_filter_changed",
        "А может хватит дрочить свои копейки, нищиёб?",
    ),
    "charts_open": (
        "alis_5.png",
        "alice_charts_open",
        "заходи заходи сюда щенок ты же хочешь поплакать",
    ),
    "expense_added": (
        "gif_shout.gif",
        "",
        "",
    ),
}


def _resolve_image_path(filename):
    stem, ext = os.path.splitext(filename)
    exts = [ext] if ext else []
    for e in (".gif", ".png", ".jpg", ".jpeg", ".webp", ""):
        if e not in exts:
            exts.append(e)
    names = [filename] + [stem + e for e in exts if stem + e != filename]

    roots = [
        os.path.join(PROJECT_DIR, "assets", "characters"),
        os.path.join(PROJECT_DIR, "assets"),
        PROJECT_DIR,
        os.path.join("assets", "characters"),
        "assets",
        ".",
    ]
    for root in roots:
        for name in names:
            p = os.path.join(root, name)
            if os.path.exists(p):
                return p
    return None


def _prepare_sprite_image(src_path):
    """Если на картинке запечён шахматный фон (нет альфа-канала), чистим его через PIL."""
    if not HAS_PIL or not src_path:
        return src_path
    if src_path.lower().endswith(".gif"):
        return src_path

    try:
        os.makedirs(CACHE_DIR, exist_ok=True)
        base_name = os.path.splitext(os.path.basename(src_path))[0] + "_clean.png"
        out_path = os.path.join(CACHE_DIR, base_name)

        src_mtime = os.path.getmtime(src_path)
        if os.path.exists(out_path) and os.path.getmtime(out_path) >= src_mtime:
            return out_path

        im = PilImage.open(src_path).convert("RGBA")
        alpha = im.getchannel("A")
        min_a, _ = alpha.getextrema()
        if min_a < 250:
            return src_path

        w, h = im.size
        px = im.load()

        def is_checker_pixel(r, g, b):
            if max(r, g, b) - min(r, g, b) > 12:
                return False
            return r >= 185

        visited = bytearray(w * h)
        stack = []

        for x in range(w):
            for y in (0, h - 1):
                r, g, b, _ = px[x, y]
                if is_checker_pixel(r, g, b):
                    idx = y * w + x
                    visited[idx] = 1
                    stack.append((x, y))

        for y in range(h):
            for x in (0, w - 1):
                r, g, b, _ = px[x, y]
                if is_checker_pixel(r, g, b):
                    idx = y * w + x
                    if not visited[idx]:
                        visited[idx] = 1
                        stack.append((x, y))

        while stack:
            cx, cy = stack.pop()
            px[cx, cy] = (0, 0, 0, 0)
            for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                if 0 <= nx < w and 0 <= ny < h:
                    nidx = ny * w + nx
                    if not visited[nidx]:
                        r, g, b, _ = px[nx, ny]
                        if is_checker_pixel(r, g, b):
                            visited[nidx] = 1
                            stack.append((nx, ny))

        im.save(out_path, "PNG")
        return out_path
    except Exception:
        return src_path


class VNSprite(FloatLayout):
    """Образ персонажа единого размера с плавным выездом сбоку и поддержкой GIF."""

    def __init__(self, side="left", fallback_title="", accent_color=(1, 1, 1, 1), **kw):
        super().__init__(
            size_hint=(None, None),
            size=SPRITE_SIZE,
            opacity=0,
            disabled=True,
            **kw,
        )
        self.side = side
        self.fallback_title = fallback_title
        self.accent_color = accent_color
        self._target_x = dp(10)
        self._target_y = dp(106)
        self._gif_ev = None
        self._gif_frames = []
        self._gif_idx = 0

        self.img = Image(
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            allow_stretch=True,
            keep_ratio=True,
            anim_delay=0.06,
            opacity=0,
        )
        self.fallback_lbl = MDLabel(
            text=fallback_title,
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            halign="center",
            valign="bottom",
            bold=True,
            font_style="Caption",
            theme_text_color="Custom",
            text_color=accent_color,
        )
        self.add_widget(self.img)
        self.add_widget(self.fallback_lbl)

    def stop_gif(self):
        if self._gif_ev:
            self._gif_ev.cancel()
            self._gif_ev = None
        self._gif_frames = []
        self._gif_idx = 0

    def _start_pil_gif(self, gif_path):
        self.stop_gif()
        if not HAS_PIL:
            self.img.source = gif_path
            self.img.anim_delay = 0.06
            self.img.anim_reset(True)
            self.img.reload()
            return

        try:
            os.makedirs(CACHE_DIR, exist_ok=True)
            stem = os.path.splitext(os.path.basename(gif_path))[0]
            im = PilImage.open(gif_path)
            frame_paths = []
            duration_ms = im.info.get("duration", 70) or 70
            n_frames = getattr(im, "n_frames", 1)

            for i in range(n_frames):
                im.seek(i)
                rgba = im.convert("RGBA")
                fpath = os.path.join(CACHE_DIR, f"{stem}_f{i}.png")
                rgba.save(fpath, "PNG")
                frame_paths.append(fpath)

            if len(frame_paths) > 1:
                self._gif_frames = frame_paths
                self._gif_idx = 0
                self.img.source = self._gif_frames[0]
                self.img.reload()
                interval = max(0.03, min(0.25, duration_ms / 1000.0))
                self._gif_ev = Clock.schedule_interval(self._step_gif_frame, interval)
            else:
                self.img.source = gif_path
                self.img.anim_delay = 0.06
                self.img.anim_reset(True)
                self.img.reload()
        except Exception:
            self.img.source = gif_path
            self.img.anim_delay = 0.06
            self.img.anim_reset(True)
            self.img.reload()

    def _step_gif_frame(self, dt):
        if not self._gif_frames:
            return False
        self._gif_idx = (self._gif_idx + 1) % len(self._gif_frames)
        self.img.source = self._gif_frames[self._gif_idx]
        self.img.reload()
        return True

    def place_on_parent(self, parent_w, box_h):
        self.size = SPRITE_SIZE
        self._target_y = dp(12) + box_h
        if self.side == "left":
            self._target_x = dp(10)
        else:
            self._target_x = max(dp(10), parent_w - self.width - dp(10))
        self.pos = (self._target_x, self._target_y)

    def animate_in(self):
        Animation.cancel_all(self)
        start_x = self._target_x - SLIDE_OFFSET if self.side == "left" else self._target_x + SLIDE_OFFSET
        self.x = start_x
        self.y = self._target_y
        self.opacity = 0
        Animation(x=self._target_x, opacity=1, d=0.22, t="out_cubic").start(self)

    def animate_out(self, on_done=None):
        self.stop_gif()
        Animation.cancel_all(self)
        out_x = self._target_x - SLIDE_OFFSET if self.side == "left" else self._target_x + SLIDE_OFFSET
        anim = Animation(x=out_x, opacity=0, d=0.16, t="in_quad")
        if on_done:
            anim.bind(on_complete=lambda *a: on_done())
        anim.start(self)

    def set_image(self, filename):
            self.stop_gif()
            stem = os.path.splitext(os.path.basename(filename))[0].lower()
            if stem in ("rei_1", "rei_2", "rei_3"):
                app = MDApp.get_running_app()
                if app and hasattr(app, "play_rei_voice"):
                    app.play_rei_voice(stem)
            raw_path = _resolve_image_path(filename)
            if raw_path:
                is_gif = raw_path.lower().endswith(".gif") or "gif_shout" in os.path.basename(raw_path).lower()
                if is_gif:
                    self._start_pil_gif(raw_path)
                else:
                    path = _prepare_sprite_image(raw_path)
                    self.img.source = path
                    self.img.reload()
                self.img.opacity = 1
                self.fallback_lbl.opacity = 0
            else:
                self.img.opacity = 0
                self.fallback_lbl.text = f"{self.fallback_title}\n({filename})"
                self.fallback_lbl.opacity = 1


class VNTextBox(MDCard):
    """Нижнее окно диалога с именем и посимвольным выводом текста."""

    def __init__(self, speaker_name, name_color, border_color, **kw):
        super().__init__(
            orientation="vertical",
            size_hint=(None, None),
            size=(dp(300), dp(96)),
            pos=(dp(10), dp(10)),
            padding=[dp(14), dp(8)],
            spacing=dp(2),
            radius=[14, 14, 14, 14],
            md_bg_color=(0.07, 0.08, 0.11, 0.96),
            line_color=border_color,
            line_width=dp(1.3),
            opacity=0,
            disabled=True,
            elevation=0,
            **kw,
        )
        self.add_widget(MDLabel(
            text=speaker_name,
            font_style="Subtitle2",
            bold=True,
            size_hint_y=None,
            height=dp(20),
            theme_text_color="Custom",
            text_color=name_color,
        ))
        self.line_label = MDLabel(
            text="",
            font_style="Body2",
            valign="top",
            theme_text_color="Custom",
            text_color=(0.96, 0.97, 0.99, 1),
        )
        self.add_widget(self.line_label)

    def place_on_parent(self, parent_w):
        pad = dp(12)
        self.width = max(dp(180), parent_w - pad * 2)
        self.pos = (pad, dp(10))


class VNAssistantStage(FloatLayout):
    """Слой визуальной новеллы поверх всех окон и диалогов."""

    def on_touch_down(self, touch):
        if self.disabled or self.opacity <= 0.01:
            return False
        if self._active_sprite is None and self._active_box is None:
            return False
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self.disabled or self.opacity <= 0.01:
            return False
        if self._active_sprite is None and self._active_box is None:
            return False
        return super().on_touch_up(touch)

    def __init__(self, **kw):
        settings_store = kw.pop("settings_store", None)
        super().__init__(size_hint=(None, None), size=Window.size, pos=(0, 0), disabled=True, **kw)
        self.settings = settings_store
        self._full_text = ""
        self._char_index = 0
        self._type_ev = None
        self._hide_ev = None
        self._sound = None
        self._active_box = None
        self._active_sprite = None

        self.rei_sprite = VNSprite(
            side="left",
            fallback_title="РЕЙ",
            accent_color=(0.45, 0.65, 0.95, 1),
        )
        self.alice_sprite = VNSprite(
            side="right",
            fallback_title="ЭЛИС",
            accent_color=(0.95, 0.42, 0.68, 1),
        )
        self.rei_box = VNTextBox(
            speaker_name="Рей",
            name_color=(0.55, 0.72, 1, 1),
            border_color=(0.35, 0.45, 0.85, 0.85),
        )
        self.alice_box = VNTextBox(
            speaker_name="Элис",
            name_color=(0.95, 0.42, 0.68, 1),
            border_color=(0.85, 0.30, 0.55, 0.85),
        )

        self.add_widget(self.rei_sprite)
        self.add_widget(self.alice_sprite)
        self.add_widget(self.rei_box)
        self.add_widget(self.alice_box)

        Window.bind(size=self._sync_to_window)
        Clock.schedule_once(lambda *a: self._ensure_on_top(), 0)
        self._reposition_all()

    def _is_enabled(self, key) -> bool:
        if self.settings is None:
            return True
        return bool(self.settings.get(key))

    def apply_settings_now(self):
        show_img = self._is_enabled("images_enabled")
        show_txt = self._is_enabled("text_enabled")
        play_snd = self._is_enabled("voice_enabled")

        if not play_snd:
            OperationSoundSequencer.stop_all_sounds()
            self._sound = None

        if self._active_sprite:
            self._active_sprite.opacity = 1 if show_img else 0
            self._active_sprite.disabled = not show_img
            if not show_img:
                self._active_sprite.stop_gif()

        if self._active_box:
            self._active_box.opacity = 1 if show_txt else 0
            self._active_box.disabled = not show_txt
            if not show_txt and self._type_ev:
                self._type_ev.cancel()
                self._type_ev = None

        if not show_img and not show_txt:
            self.hide()

    def _sync_to_window(self, win, size):
        self.size = size
        self.pos = (0, 0)
        self._reposition_all()

    def _ensure_on_top(self):
        if self.parent is not Window:
            if self.parent is not None:
                self.parent.remove_widget(self)
            Window.add_widget(self)
        else:
            Window.remove_widget(self)
            Window.add_widget(self)
        self.size = Window.size
        self.pos = (0, 0)
        self._reposition_all()

    def _reposition_all(self, *args):
        w = self.width if self.width > 0 else Window.width
        for box in (self.rei_box, self.alice_box):
            box.place_on_parent(w)
        for spr in (self.rei_sprite, self.alice_sprite):
            spr.place_on_parent(w, self.rei_box.height)

    def _play_voice(self, voice_stem):
        if not self._is_enabled("voice_enabled") or not voice_stem:
            return

        OperationSoundSequencer.stop_all_sounds()
        self._sound = None

        for ext in ("ogg", "mp3", "wav"):
            p = os.path.join(PROJECT_DIR, "assets", "voice", f"{voice_stem}.{ext}")
            if os.path.exists(p):
                snd = SoundLoader.load(p)
                if snd:
                    self._sound = snd
                    OperationSoundSequencer._active_sound = snd
                    snd.play()
                break

    def _show_speaker(self, sprite, other_sprite, box, other_box, image_file, voice_stem, text, duration=4.0):
            show_img = self._is_enabled("images_enabled")
            show_txt = self._is_enabled("text_enabled") and bool(text)
            play_snd = self._is_enabled("voice_enabled") and bool(voice_stem)

            if not show_img and not show_txt and not play_snd:
                return

            self._ensure_on_top()

            if self._type_ev:
                self._type_ev.cancel()
                self._type_ev = None
            if self._hide_ev:
                self._hide_ev.cancel()
                self._hide_ev = None

            for w in (sprite, other_sprite, box, other_box):
                Animation.cancel_all(w)

            other_sprite.stop_gif()
            other_sprite.opacity = 0
            other_sprite.disabled = True
            other_box.opacity = 0
            other_box.disabled = True
            box.opacity = 0
            box.disabled = True

            self._active_sprite = sprite
            self._active_box = box if show_txt else None
            self._full_text = text
            self._char_index = 0
            self.opacity = 1
            self.disabled = False

            if show_img:
                sprite.set_image(image_file)
                sprite.disabled = False
                sprite.animate_in()
            else:
                sprite.stop_gif()
                sprite.opacity = 0
                sprite.disabled = True

            if show_txt:
                box.line_label.text = ""
                box.disabled = False
                Animation(opacity=1, d=0.18).start(box)
                self._type_ev = Clock.schedule_interval(self._step_typewriter, 0.025)

            if play_snd:
                self._play_voice(voice_stem)

            self._hide_ev = Clock.schedule_once(lambda *a: self.hide(), duration)

    def trigger_rei(self, event_key, **fmt):
        entry = REI_EVENTS.get(event_key)
        if not entry:
            return
        img_file, voice_stem, tpl = entry
        self._show_speaker(
            sprite=self.rei_sprite,
            other_sprite=self.alice_sprite,
            box=self.rei_box,
            other_box=self.alice_box,
            image_file=img_file,
            voice_stem=voice_stem,
            text=tpl.format(**fmt),
        )

    def trigger_alice(self, event_key, **fmt):
        entry = ALICE_EVENTS.get(event_key)
        if not entry:
            return
        img_file, voice_stem, tpl = entry
        self._show_speaker(
            sprite=self.alice_sprite,
            other_sprite=self.rei_sprite,
            box=self.alice_box,
            other_box=self.rei_box,
            image_file=img_file,
            voice_stem=voice_stem,
            text=tpl.format(**fmt),
        )

    def _step_typewriter(self, dt):
        if not self._active_box or not self._is_enabled("text_enabled"):
            self._type_ev = None
            return False
        if self._char_index >= len(self._full_text):
            self._type_ev = None
            return False
        self._char_index += 1
        self._active_box.line_label.text = self._full_text[: self._char_index]
        return True

    def hide(self):
        if self._type_ev:
            self._type_ev.cancel()
            self._type_ev = None
        if self._hide_ev:
            self._hide_ev.cancel()
            self._hide_ev = None

        for w in (self.rei_sprite, self.alice_sprite, self.rei_box, self.alice_box):
            Animation.cancel_all(w)

        self.rei_sprite.stop_gif()
        self.alice_sprite.stop_gif()

        self.rei_sprite.opacity = 0
        self.rei_sprite.disabled = True
        self.alice_sprite.opacity = 0
        self.alice_sprite.disabled = True
        self.rei_box.opacity = 0
        self.rei_box.disabled = True
        self.alice_box.opacity = 0
        self.alice_box.disabled = True

        self._active_sprite = None
        self._active_box = None
        self.opacity = 0
        self.disabled = True