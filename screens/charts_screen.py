import math
from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle
from kivy.metrics import dp
from kivymd.uix.screen import MDScreen
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.gridlayout import MDGridLayout
from kivymd.uix.card import MDCard
from kivymd.uix.label import MDLabel
from kivymd.uix.scrollview import MDScrollView
from kivymd.uix.toolbar import MDTopAppBar
from kivymd.uix.menu import MDDropdownMenu
from kivymd.uix.widget import MDWidget

import database as db
from models import format_money, MONTHS_SHORT, CATEGORY_MAP
from widgets.chip import Chip
from widgets.pill_button import PillButton


class DonutChartWidget(MDWidget):
    """Кольцевая диаграмма долей по категориям в стиле аналитики."""

    def __init__(self, slices=None, center_text="", **kw):
        super().__init__(**kw)
        self.slices = slices or []
        self.center_text = center_text
        self.bind(pos=self._redraw, size=self._redraw)
        Clock.schedule_once(lambda *a: self._redraw(), 0)

    def set_data(self, slices, center_text=""):
        self.slices = slices or []
        self.center_text = center_text
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        total = sum(amt for _, amt, _ in self.slices)
        if total <= 0 or self.width <= 0 or self.height <= 0:
            return

        cx = self.x + self.width / 2.0
        cy = self.y + self.height / 2.0
        radius = min(self.width, self.height) * 0.36
        line_w = max(dp(10), radius * 0.34)

        with self.canvas:
            angle = 90.0
            for _, amt, color in self.slices:
                sweep = (amt / total) * 360.0
                if sweep <= 0.5:
                    continue
                Color(*color)
                # Рисуем дугу по часовой стрелке от верхнего края (90 -> 90 - sweep)
                Line(
                    circle=(cx, cy, radius, angle - sweep, angle),
                    width=line_w,
                    cap="none",
                )
                angle -= sweep


class MonthlyBarsWidget(MDWidget):
    """Столбчатая диаграмма трат по месяцам."""

    def __init__(self, series=None, **kw):
        super().__init__(**kw)
        self.series = series or []
        self.bind(pos=self._redraw, size=self._redraw)
        Clock.schedule_once(lambda *a: self._redraw(), 0)

    def set_series(self, series):
        self.series = series or []
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        if not self.series or self.width <= 0 or self.height <= 0:
            return

        max_val = max((item["total"] for item in self.series), default=0.0)
        count = len(self.series)
        pad_x = dp(8)
        gap = dp(10)
        usable_w = max(dp(40), self.width - pad_x * 2 - gap * (count - 1))
        bar_w = usable_w / count
        max_bar_h = max(dp(12), self.height - dp(24))

        with self.canvas:
            for idx, item in enumerate(self.series):
                x = self.x + pad_x + idx * (bar_w + gap)
                y0 = self.y + dp(20)
                if max_val > 0 and item["total"] > 0:
                    exp_h = (item["expense"] / max_val) * max_bar_h
                    tr_h = (item["transfer"] / max_val) * max_bar_h

                    # Расходы — синий, переводы — голубой поверх
                    Color(0.20, 0.55, 0.98, 1)
                    Rectangle(pos=(x, y0), size=(bar_w, exp_h))

                    if tr_h > 0:
                        Color(0.45, 0.78, 0.98, 1)
                        Rectangle(pos=(x, y0 + exp_h), size=(bar_w, tr_h))
                else:
                    Color(0.22, 0.23, 0.28, 1)
                    Rectangle(pos=(x, y0), size=(bar_w, dp(4)))


class ChartsScreen(MDScreen):
    def __init__(self, on_menu_open=None, **kw):
        super().__init__(**kw)
        self.on_menu_open = on_menu_open
        self.bank_filter = "all"
        self.period_filter = "month"

        root = MDBoxLayout(orientation="vertical")
        root.add_widget(MDTopAppBar(
            title="Графики",
            elevation=0,
            left_action_items=[["menu", lambda *a: self._trigger_menu()]],
        ))

        filter_scroll = MDScrollView(
            size_hint_y=None, height=dp(54),
            do_scroll_x=True, do_scroll_y=False,
        )
        filter_row = MDBoxLayout(
            size_hint_x=None, spacing=dp(8),
            padding=[dp(14), dp(6), dp(14), dp(6)],
        )
        filter_row.bind(minimum_width=filter_row.setter("width"))

        self.period_btn = PillButton(text="Месяц", icon="calendar", on_release=self._open_period_menu)
        filter_row.add_widget(self.period_btn)

        self.bank_chips = {}
        for key, label in [("all", "Все счета"), ("vtb", "ВТБ"), ("sber", "Сбер")]:
            chip = Chip(
                text=label, key=key, on_pick=self._set_bank,
                active=(key == self.bank_filter), size_hint_x=None, width=dp(90),
            )
            self.bank_chips[key] = chip
            filter_row.add_widget(chip)

        filter_scroll.add_widget(filter_row)
        root.add_widget(filter_scroll)

        self.period_menu = MDDropdownMenu(
            items=[
                {"viewclass": "OneLineListItem", "text": "Неделя", "on_release": lambda x="week": self._set_period(x)},
                {"viewclass": "OneLineListItem", "text": "Месяц", "on_release": lambda x="month": self._set_period(x)},
                {"viewclass": "OneLineListItem", "text": "Год", "on_release": lambda x="year": self._set_period(x)},
                {"viewclass": "OneLineListItem", "text": "Всё время", "on_release": lambda x="all": self._set_period(x)},
            ],
            width_mult=3,
        )

        scroll = MDScrollView()
        self.body = MDBoxLayout(
            orientation="vertical", size_hint_y=None,
            spacing=dp(12), padding=[dp(14), dp(10), dp(14), dp(24)],
        )
        self.body.bind(minimum_height=self.body.setter("height"))
        scroll.add_widget(self.body)
        root.add_widget(scroll)

        self.add_widget(root)
        self.refresh()

    def _trigger_menu(self):
        if self.on_menu_open:
            self.on_menu_open()

    def _open_period_menu(self, instance):
        self.period_menu.caller = instance
        self.period_menu.open()

    def _set_period(self, key):
        self.period_filter = key
        labels = {"week": "Неделя", "month": "Месяц", "year": "Год", "all": "Всё время"}
        self.period_btn.label.text = labels[key]
        self.period_menu.dismiss()
        self.refresh()

    def _set_bank(self, key):
        self.bank_filter = key
        for k, c in self.bank_chips.items():
            c.set_active(k == key)
        self.refresh()

    def refresh(self):
        self.body.clear_widgets()
        data = db.get_analytics(bank=self.bank_filter, period=self.period_filter)

        exp = data["expense"]
        tr = data["transfers"]
        inc = data["income"]
        out_total = exp + tr

        # Карточка 1: Кольцевой график по категориям + цветные бейджи
        cat_rows = data["by_category"]
        slices = []
        for cat_key, amt in cat_rows:
            info = CATEGORY_MAP.get(cat_key, CATEGORY_MAP["other"])
            slices.append((info["label"], amt, info["color"]))

        badge_rows = math.ceil(len(slices) / 2) if slices else 0
        donut_card_h = dp(248) + badge_rows * dp(36)
        donut_card = MDCard(
            orientation="vertical", size_hint_y=None, height=donut_card_h,
            padding=dp(14), spacing=dp(8), radius=[16, 16, 16, 16],
            md_bg_color=(0.12, 0.12, 0.14, 1), elevation=0,
        )
        donut_card.add_widget(MDLabel(
            text="Расходы и переводы по категориям",
            font_style="Subtitle1", bold=True,
            size_hint_y=None, height=dp(24),
        ))
        donut_card.add_widget(MDLabel(
            text=format_money(out_total),
            font_style="H5", bold=True,
            size_hint_y=None, height=dp(30),
        ))

        if out_total <= 0 or not slices:
            donut_card.add_widget(MDLabel(
                text="За выбранный период трат нет.",
                theme_text_color="Secondary", font_style="Body2",
            ))
        else:
            donut = DonutChartWidget(slices=slices, size_hint_y=None, height=dp(136))
            donut_card.add_widget(donut)

            # Проценты и суммы под кольцом
            pct_line = MDBoxLayout(size_hint_y=None, height=dp(20), spacing=dp(6))
            for label, amt, color in slices[:4]:
                pct = int(round((amt / out_total) * 100))
                lbl = MDLabel(
                    text=f"{pct}%", halign="center", font_style="Caption", bold=True,
                    theme_text_color="Custom", text_color=color,
                )
                pct_line.add_widget(lbl)
            donut_card.add_widget(pct_line)

            grid = MDGridLayout(
                cols=2, spacing=dp(6),
                size_hint_y=None, height=max(dp(32), badge_rows * dp(34)),
            )
            for label, amt, color in slices:
                r, g, b, _ = color
                pill = MDCard(
                    size_hint_y=None, height=dp(28),
                    radius=[10, 10, 10, 10],
                    md_bg_color=(r * 0.55, g * 0.55, b * 0.55, 0.95),
                    padding=[dp(8), 0],
                    elevation=0,
                )
                pill.add_widget(MDLabel(
                    text=f"{label} {format_money(amt)}",
                    font_style="Caption", bold=True,
                    shorten=True, shorten_from="right",
                    theme_text_color="Custom", text_color=(1, 1, 1, 1),
                ))
                grid.add_widget(pill)
            donut_card.add_widget(grid)

        self.body.add_widget(donut_card)

        # Карточка 2: Столбцы по месяцам
        series = data["months_series"]
        bars_card = MDCard(
            orientation="vertical", size_hint_y=None, height=dp(210),
            padding=dp(14), spacing=dp(6), radius=[16, 16, 16, 16],
            md_bg_color=(0.12, 0.12, 0.14, 1), elevation=0,
        )
        bars_card.add_widget(MDLabel(
            text="Динамика по месяцам",
            font_style="Subtitle1", bold=True,
            size_hint_y=None, height=dp(24),
        ))
        bars_card.add_widget(MDLabel(
            text=f"Доходы за период: {format_money(inc)}",
            font_style="Caption", theme_text_color="Secondary",
            size_hint_y=None, height=dp(18),
        ))

        bars_widget = MonthlyBarsWidget(series=series, size_hint_y=None, height=dp(110))
        bars_card.add_widget(bars_widget)

        labels_row = MDBoxLayout(size_hint_y=None, height=dp(22), spacing=dp(6))
        for item in series:
            m_name = MONTHS_SHORT[item["month"] - 1]
            labels_row.add_widget(MDLabel(
                text=m_name, halign="center", font_style="Caption",
                theme_text_color="Secondary",
            ))
        bars_card.add_widget(labels_row)
        self.body.add_widget(bars_card)