from kivy.metrics import dp
from kivy.uix.widget import Widget
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.boxlayout import MDBoxLayout

ACCENT_TINT = (0.4, 0.5, 1, 1)
RECURRING_TINT = (0.25, 0.85, 0.75, 1)


class DayCell(MDCard):
    def __init__(self, day, has_tx, is_today, is_selected, on_pick, has_recurring=False, height=dp(48), **kw):
        super().__init__(
            size_hint=(1, None), height=height,
            radius=[12, 12, 12, 12],
            md_bg_color=(0, 0, 0, 0),
            ripple_behavior=False,
            **kw,
        )
        self.day_num = day
        self.is_today = is_today
        self.on_pick = on_pick

        root = MDBoxLayout(orientation="vertical")
        self.day_label = MDLabel(
            text=str(day), halign="center", valign="middle",
            bold=is_today,
        )
        if is_today:
            self.day_label.theme_text_color = "Custom"
            self.day_label.text_color = ACCENT_TINT
        root.add_widget(self.day_label)

        dots_row = MDBoxLayout(
            orientation="horizontal", size_hint_y=None, height=dp(12),
            spacing=dp(2),
        )
        if has_tx or has_recurring:
            dots_row.add_widget(Widget())
            if has_tx:
                dots_row.add_widget(MDLabel(
                    text="•", halign="center", valign="middle",
                    font_size=dp(14),
                    theme_text_color="Custom",
                    text_color=ACCENT_TINT,
                    size_hint_x=None, width=dp(8),
                ))
            if has_recurring:
                dots_row.add_widget(MDLabel(
                    text="•", halign="center", valign="middle",
                    font_size=dp(14),
                    theme_text_color="Custom",
                    text_color=RECURRING_TINT,
                    size_hint_x=None, width=dp(8),
                ))
            dots_row.add_widget(Widget())
        else:
            dots_row.add_widget(Widget())

        root.add_widget(dots_row)
        self.add_widget(root)
        self.set_selected(is_selected)

    def set_selected(self, selected):
        if selected:
            self.md_bg_color = (0.36, 0.42, 0.95, 0.35)
        elif self.is_today:
            self.md_bg_color = (0.36, 0.42, 0.95, 0.12)
        else:
            self.md_bg_color = (0, 0, 0, 0)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            return True
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos):
            self.on_pick()
            return True
        return super().on_touch_up(touch)