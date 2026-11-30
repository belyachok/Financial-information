import os
from kivy.metrics import dp
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.fitimage import FitImage
from models import BANK_COLORS, BANK_LETTERS

class BankIcon(MDCard):
    def __init__(self, bank, size=dp(40), **kw):
        super().__init__(
            size_hint=(None, None),
            size=(size, size),
            radius=[size / 2, size / 2, size / 2, size / 2],
            md_bg_color=(0, 0, 0, 0), # Прозрачный фон для картинки
            elevation=0,
            ripple_behavior=False,
            **kw,
        )
        
        img_path = f"assets/{bank}.png"
        
        if os.path.exists(img_path):
            self.add_widget(FitImage(source=img_path, radius=[size / 2]))
        else:
            # Фолбэк, если картинок нет
            self.md_bg_color = BANK_COLORS[bank]
            self.add_widget(MDLabel(
                text=BANK_LETTERS[bank],
                halign="center", valign="middle",
                bold=True, font_style="Subtitle2",
                theme_text_color="Custom", text_color=(1, 1, 1, 1),
            ))