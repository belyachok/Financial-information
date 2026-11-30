from kivy.metrics import dp
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.button import MDIconButton

class PillButton(MDCard):
    def __init__(self, text, icon=None, on_release=None, **kw):
        super().__init__(
            size_hint=(None, None), height=dp(44),
            radius=[22, 22, 22, 22],
            md_bg_color=(0.12, 0.12, 0.14, 1),
            line_color=(0.3, 0.3, 0.3, 1),
            ripple_behavior=True,
            **kw,
        )
        self.on_release_callback = on_release
        
        layout = MDBoxLayout(padding=[dp(12), 0, dp(4), 0], spacing=dp(4), pos_hint={"center_y": 0.5})
        
        if icon:
            btn = MDIconButton(
                icon=icon, theme_icon_color="Custom", 
                icon_color=(0.8, 0.8, 0.8, 1), size_hint=(None, None), 
                size=(dp(24), dp(24)), pos_hint={"center_y": 0.5}
            )
            layout.add_widget(btn)
            
        self.label = MDLabel(
            text=text, halign="left", valign="middle",
            font_style="Body2", bold=True,
        )
        layout.add_widget(self.label)
        
        chevron = MDIconButton(
            icon="chevron-down", theme_icon_color="Custom", 
            icon_color=(0.5, 0.5, 0.5, 1), size_hint=(None, None), 
            size=(dp(24), dp(24)), pos_hint={"center_y": 0.5}
        )
        layout.add_widget(chevron)
        
        self.add_widget(layout)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos):
            return True
        return super().on_touch_down(touch)

    def on_touch_up(self, touch):
        if self.collide_point(*touch.pos):
            if self.on_release_callback:
                self.on_release_callback(self)
            return True
        return super().on_touch_up(touch)