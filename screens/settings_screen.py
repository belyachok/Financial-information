from kivy.animation import Animation
from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.screen import MDScreen
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.toolbar import MDTopAppBar


class ToggleSwitch(MDCard):
    """Надёжный тумблер вкл/выкл без багов MDSwitch.ids.thumb в KivyMD 1.2.0."""

    def __init__(self, active=True, on_toggle=None, **kw):
        super().__init__(
            size_hint=(None, None),
            size=(dp(50), dp(28)),
            pos_hint={"center_y": 0.5},
            radius=[dp(14), dp(14), dp(14), dp(14)],
            md_bg_color=(0.30, 0.45, 0.92, 1) if active else (0.25, 0.26, 0.30, 1),
            ripple_behavior=False,
            elevation=0,
            **kw,
        )
        self.active = bool(active)
        self.on_toggle = on_toggle

        self.thumb = MDCard(
            size_hint=(None, None),
            size=(dp(22), dp(22)),
            pos=(dp(25) if self.active else dp(3), dp(3)),
            radius=[dp(11), dp(11), dp(11), dp(11)],
            md_bg_color=(1, 1, 1, 1),
            ripple_behavior=False,
            elevation=0,
        )
        self.add_widget(self.thumb)
        self.bind(pos=self._sync_thumb_pos, size=self._sync_thumb_pos)

    def _sync_thumb_pos(self, *args):
        target_x = self.x + self.width - self.thumb.width - dp(3) if self.active else self.x + dp(3)
        target_y = self.y + (self.height - self.thumb.height) / 2.0
        self.thumb.pos = (target_x, target_y)

    def set_active(self, val, animate=True, notify=False):
        val = bool(val)
        changed = val != self.active
        self.active = val
        target_bg = (0.30, 0.45, 0.92, 1) if self.active else (0.25, 0.26, 0.30, 1)
        target_x = self.x + self.width - self.thumb.width - dp(3) if self.active else self.x + dp(3)
        target_y = self.y + (self.height - self.thumb.height) / 2.0

        self.md_bg_color = target_bg
        Animation.cancel_all(self.thumb)
        if animate:
            Animation(pos=(target_x, target_y), d=0.14, t="out_quad").start(self.thumb)
        else:
            self.thumb.pos = (target_x, target_y)

        if notify and changed and self.on_toggle:
            self.on_toggle(self.active)

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos):
            self.set_active(not self.active, animate=True, notify=True)
            return True
        return super().on_touch_up(touch)


class SettingsScreen(MDScreen):
    def __init__(self, settings_store, on_menu_open=None, on_settings_changed=None, **kw):
        super().__init__(**kw)
        self.settings = settings_store
        self.on_menu_open = on_menu_open
        self.on_settings_changed = on_settings_changed
        self._switches = {}

        root = MDBoxLayout(orientation="vertical")
        root.add_widget(MDTopAppBar(
            title="Настройки",
            elevation=0,
            left_action_items=[["menu", lambda *a: self._trigger_menu()]],
        ))

        scroll = MDScrollView()
        body = MDBoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(12),
            padding=[dp(14), dp(12), dp(14), dp(24)],
        )
        body.bind(minimum_height=body.setter("height"))

        card = MDCard(
            orientation="vertical",
            size_hint_y=None,
            height=dp(248),
            padding=[dp(14), dp(10)],
            spacing=dp(8),
            radius=[16, 16, 16, 16],
            md_bg_color=(0.12, 0.12, 0.14, 1),
            elevation=0,
        )
        card.add_widget(MDLabel(
            text="Ассистенты (Рей и Элис)",
            font_style="Subtitle1",
            bold=True,
            size_hint_y=None,
            height=dp(26),
        ))

        rows_spec = [
            ("voice_enabled", "Озвучка", "Проигрывать аудиофайлы из assets/audio при событиях"),
            ("images_enabled", "Картинки персонажей", "Показывать образы Рей слева и Элис справа"),
            ("text_enabled", "Текст реплик", "Показывать нижнюю плашку с текстом"),
        ]

        for key, title, subtitle in rows_spec:
            card.add_widget(self._build_toggle_row(key, title, subtitle))

        body.add_widget(card)
        scroll.add_widget(body)
        root.add_widget(scroll)
        self.add_widget(root)

        self.refresh()

    def _build_toggle_row(self, key, title, subtitle):
        row = MDBoxLayout(
            orientation="horizontal",
            size_hint_y=None,
            height=dp(62),
            spacing=dp(10),
        )
        text_col = MDBoxLayout(orientation="vertical", spacing=dp(2), pos_hint={"center_y": 0.5})
        text_col.add_widget(MDLabel(
            text=title,
            font_style="Body1",
            bold=True,
            size_hint_y=None,
            height=dp(22),
        ))
        text_col.add_widget(MDLabel(
            text=subtitle,
            font_style="Caption",
            theme_text_color="Secondary",
            size_hint_y=None,
            height=dp(20),
        ))
        row.add_widget(text_col)

        sw = ToggleSwitch(
            active=self.settings.get(key),
            on_toggle=lambda val, k=key: self._on_switch_active(k, val),
        )
        self._switches[key] = sw
        row.add_widget(sw)
        return row

    def _on_switch_active(self, key, value):
        self.settings.set(key, bool(value))
        if self.on_settings_changed:
            self.on_settings_changed(key, bool(value))

    def refresh(self):
        data = self.settings.get_all()
        for key, sw in self._switches.items():
            sw.set_active(bool(data.get(key, True)), animate=False, notify=False)

    def _trigger_menu(self):
        if self.on_menu_open:
            self.on_menu_open()