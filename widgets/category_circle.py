from kivy.metrics import dp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel, MDIcon


class CategoryCircle(MDBoxLayout):
    def __init__(self, key, label, icon, color, on_pick, active=False, **kw):
        super().__init__(
            orientation="vertical",
            spacing=dp(4),
            size_hint_y=None,
            height=dp(74),
            **kw,
        )
        self.key = key
        self.on_pick = on_pick
        self.base_color = color
        self.active = active

        self.circle = MDCard(
            size_hint=(None, None),
            size=(dp(48), dp(48)),
            radius=[dp(24), dp(24), dp(24), dp(24)],
            md_bg_color=self._circle_bg(active),
            line_color=(1, 1, 1, 1) if active else (0, 0, 0, 0),
            line_width=dp(2) if active else dp(1),
            pos_hint={"center_x": 0.5},
            ripple_behavior=False,
            elevation=0,
        )
        self.circle.add_widget(MDIcon(
            icon=icon,
            halign="center",
            valign="middle",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        ))
        self.add_widget(self.circle)

        self.title_label = MDLabel(
            text=label,
            halign="center",
            valign="top",
            font_style="Caption",
            bold=active,
            shorten=True,
            shorten_from="right",
            theme_text_color="Custom",
            text_color=(1, 1, 1, 1) if active else (0.72, 0.72, 0.78, 1),
            size_hint_y=None,
            height=dp(18),
        )
        self.add_widget(self.title_label)

    def _circle_bg(self, active):
        r, g, b, _ = self.base_color
        if active:
            return (r, g, b, 1)
        return (r * 0.45, g * 0.45, b * 0.45, 0.85)

    def set_active(self, active):
        self.active = active
        self.circle.md_bg_color = self._circle_bg(active)
        self.circle.line_color = (1, 1, 1, 1) if active else (0, 0, 0, 0)
        self.circle.line_width = dp(2) if active else dp(1)
        self.title_label.bold = active
        self.title_label.text_color = (1, 1, 1, 1) if active else (0.72, 0.72, 0.78, 1)

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos):
            if self.on_pick:
                self.on_pick(self.key)
            return True
        return super().on_touch_up(touch)