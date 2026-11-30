from kivy.metrics import dp
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel

ACTIVE_BG = (0.36, 0.42, 0.95, 1)
INACTIVE_BG = (0.18, 0.19, 0.24, 1)


class Chip(MDCard):
    def __init__(self, text, key, on_pick, active=False, **kw):
        super().__init__(
            size_hint_y=None, height=dp(36),
            radius=[18, 18, 18, 18],
            md_bg_color=ACTIVE_BG if active else INACTIVE_BG,
            ripple_behavior=False,
            **kw,
        )
        self.key = key
        self.on_pick = on_pick
        self._label = MDLabel(
            text=text, halign="center", valign="middle",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1) if active else (0.72, 0.72, 0.78, 1),
            font_style="Caption", bold=active,
        )
        self.add_widget(self._label)

    def set_active(self, active):
        self.md_bg_color = ACTIVE_BG if active else INACTIVE_BG
        self._label.text_color = (1, 1, 1, 1) if active else (0.72, 0.72, 0.78, 1)
        self._label.bold = active

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            return True
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos):
            self.on_pick(self.key)
            return True
        return super().on_touch_up(touch)