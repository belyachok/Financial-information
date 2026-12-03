from datetime import date
from kivy.clock import Clock
from kivy.metrics import dp
from kivymd.app import MDApp
from kivymd.uix.boxlayout import MDBoxLayout
from kivymd.uix.label import MDLabel
from kivymd.uix.list import MDList, OneLineIconListItem, IconLeftWidget
from kivymd.uix.navigationdrawer import MDNavigationLayout, MDNavigationDrawer
from kivymd.uix.screenmanager import MDScreenManager
from kivymd.uix.dialog import MDDialog
from kivymd.uix.button import MDFlatButton, MDRaisedButton
from kivymd.uix.textfield import MDTextField

import database as db
from models import format_date_ru, format_money, BANK_NAMES
from settings_store import VNSettingsStore
from screens.wallet_screen import WalletScreen
from screens.calendar_screen import CalendarScreen
from screens.recurring_screen import RecurringScreen
from screens.reminders_screen import RemindersScreen
from screens.charts_screen import ChartsScreen
from screens.settings_screen import SettingsScreen
from widgets.vn_assistants import VNAssistantStage
from widgets.operation_sounds import OperationSoundSequencer
from kivy.animation import Animation
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.image import Image
from pathlib import Path
from kivy.core.audio import SoundLoader

VOICE_EXTS = (".mp3", ".wav", ".ogg")
VOICE_DIRS = ("assets/voic", "assets/voice")

class WalletApp(MDApp):
    def __init__(self, **kw):
        super().__init__(**kw)
        self._startup_queue = []
        self._active_prompt = None
        self.vn_settings = VNSettingsStore()
        self.op_sounds = OperationSoundSequencer(
                    music_dir="assets/music",
                    assets_dir="assets",
                    on_win_image=self._on_win_image,
                )

    def _find_rei_voice(self, name: str) -> Path | None:
            for folder in VOICE_DIRS:
                base = Path(folder)
                for ext in VOICE_EXTS:
                    candidate = base / f"{name}{ext}"
                    if candidate.exists():
                        return candidate
            return None

    def play_rei_voice(self, voice_name: str, volume: float = 1.0):
            if not voice_name:
                return None
            if hasattr(self, "vn_settings") and not bool(self.vn_settings.get("voice_enabled")):
                return None

            sound_path = self._find_rei_voice(voice_name)
            if not sound_path:
                return None

            if hasattr(self, "op_sounds"):
                return self.op_sounds.play_external_sound(sound_path, volume=volume)

            OperationSoundSequencer.stop_all_sounds()
            sound = SoundLoader.load(str(sound_path))
            if sound is not None:
                sound.volume = max(0.0, min(1.0, volume))
                sound.play()
                OperationSoundSequencer._active_sound = sound
            return sound_path.name

    def _on_win_image(self, image_path: str):
            # При необходимости можно показать картинку win на экране или в VNAssistantStage
            pass

    def play_operation_sound(
        self,
        amount: float = 0.0,
        tx_type: str = "expense",
        balance: float | None = None,
        volume: float = 1.0,
    ):
        if hasattr(self, "op_sounds"):
            self.op_sounds.play_on_operation(
                amount=amount,
                tx_type=tx_type,
                balance=balance,
                volume=volume,
            )

    

    def trigger_win(self, volume: float = 1.0):
        if hasattr(self, "op_sounds"):
            self.op_sounds.play_win(volume=volume)

    def build(self):
        self.theme_cls.primary_palette = "Indigo"
        self.theme_cls.theme_style = "Dark"
        self.theme_cls.material_style = "M3"

        db.init_db()

        nav_layout = MDNavigationLayout()

        self.screen_manager = MDScreenManager()
        self.wallet_screen = WalletScreen(
            name="wallet",
            on_menu_open=self.open_drawer,
            on_alice_event=self._trigger_alice,
        )
        self.calendar_screen = CalendarScreen(
            name="calendar",
            on_menu_open=self.open_drawer,
            on_data_changed=self._on_any_data_changed,
        )
        self.recurring_screen = RecurringScreen(name="recurring", on_menu_open=self.open_drawer)
        self.reminders_screen = RemindersScreen(
            name="reminders",
            on_menu_open=self.open_drawer,
            on_data_changed=self._on_any_data_changed,
        )
        self.charts_screen = ChartsScreen(name="charts", on_menu_open=self.open_drawer)
        self.settings_screen = SettingsScreen(
            name="settings",
            settings_store=self.vn_settings,
            on_menu_open=self.open_drawer,
            on_settings_changed=self._on_vn_settings_changed,
        )

        self.screen_manager.add_widget(self.wallet_screen)
        self.screen_manager.add_widget(self.calendar_screen)
        self.screen_manager.add_widget(self.recurring_screen)
        self.screen_manager.add_widget(self.reminders_screen)
        self.screen_manager.add_widget(self.charts_screen)
        self.screen_manager.add_widget(self.settings_screen)

        self.vn_stage = VNAssistantStage(settings_store=self.vn_settings)

        self.nav_drawer = MDNavigationDrawer(radius=(0, 16, 16, 0))
        drawer_content = MDBoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
        drawer_content.add_widget(MDLabel(
            text="Меню",
            font_style="H6",
            bold=True,
            size_hint_y=None,
            height=dp(44),
            padding=[dp(8), 0],
        ))

        menu_items = [
            ("Операции", "format-list-bulleted", "wallet"),
            ("Календарь", "calendar-month", "calendar"),
            ("Регулярные платежи", "autorenew", "recurring"),
            ("Напоминания", "bell-outline", "reminders"),
            ("Графики", "chart-bar", "charts"),
            ("Настройки", "cog-outline", "settings"),
        ]

        menu_list = MDList()
        for text, icon, screen_name in menu_items:
            item = OneLineIconListItem(
                text=text,
                on_release=lambda inst, sn=screen_name: self._navigate_to(sn),
            )
            item.add_widget(IconLeftWidget(icon=icon))
            menu_list.add_widget(item)

        drawer_content.add_widget(menu_list)
        self.nav_drawer.add_widget(drawer_content)

        nav_layout.add_widget(self.screen_manager)
        nav_layout.add_widget(self.nav_drawer)

        Clock.schedule_once(lambda *a: self._run_startup_checks(), 0.4)

        self._root_container = FloatLayout()
        self._root_container.add_widget(nav_layout)

        Clock.schedule_once(lambda *a: self._run_startup_checks(), 0.4)
        Clock.schedule_once(lambda *a: self.show_win_boot_splash(duration=3.2), 0.05)
        return self._root_container

    def show_win_boot_splash(self, duration: float = 3.2):
        win_gif = self.op_sounds.find_win_image() if hasattr(self, "op_sounds") else None
        gif_path = str(win_gif) if win_gif else "assets/win.gif"

        overlay = FloatLayout(size_hint=(1, 1), opacity=1)
        gif_widget = Image(
            source=gif_path,
            anim_delay=0.05,
            allow_stretch=True,
            keep_ratio=False,
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
        )
        overlay.add_widget(gif_widget)

        def _dismiss(*_args):
            if overlay.parent:
                anim = Animation(opacity=0, duration=0.35)
                anim.bind(on_complete=lambda *_: self._root_container.remove_widget(overlay) if overlay.parent else None)
                anim.start(overlay)

        # Позволяет закрыть по тапу, если нужно пропустить раньше
        overlay.bind(on_touch_down=lambda inst, touch: (_dismiss(), True)[1] if inst.collide_point(*touch.pos) else False)

        self._root_container.add_widget(overlay)
        self.trigger_win()
        Clock.schedule_once(_dismiss, duration)

    def _on_vn_settings_changed(self, key, value):
        if hasattr(self, "vn_stage"):
            self.vn_stage.apply_settings_now()

    def _trigger_rei(self, event_key, **fmt):
            self.vn_stage.trigger_rei(event_key, **fmt)
            event_to_voice = {
                "reminder_today": "rei_1",
                "calendar_open": "rei_2",
                "wallet_open": "rei_3",
            }
            voice_key = event_to_voice.get(event_key)
            if voice_key:
                self.play_rei_voice(voice_key)

    def _trigger_alice(self, event_key, **fmt):
        self.vn_stage.trigger_alice(event_key, **fmt)

    def _run_startup_checks(self):
        today_iso = date.today().isoformat()
        today_reminders = [
            r for r in db.get_reminders(include_resolved=False)
            if r["due_date"] == today_iso
        ]
        if today_reminders:
            ev_name = today_reminders[0]["comment"] or "событие"
            self._trigger_rei("reminder_today", name=ev_name)

        due_recs = db.get_pending_recurring_due()
        past_rems = db.get_past_due_reminders()
        self._startup_queue = [("recurring", r) for r in due_recs] + [("reminder", m) for m in past_rems]
        self._show_next_startup_prompt()

    def _show_next_startup_prompt(self):
        if not self._startup_queue:
            self._active_prompt = None
            return

        kind, item = self._startup_queue.pop(0)
        if kind == "recurring":
            self._prompt_recurring_due(item)
        else:
            self._prompt_reminder_due(item)

    def _prompt_recurring_due(self, rec):
        name = rec["comment"] or BANK_NAMES.get(rec["bank"], rec["bank"])
        bank_label = BANK_NAMES.get(rec["bank"], rec["bank"])
        text = (
            f"Дата: {format_date_ru(rec['due_date'])}\n"
            f"Платёж ({bank_label}): {name} — {format_money(rec['amount'])}\n\n"
            f"Списание по {name} было?"
        )

        def on_yes(*args):
                    db.confirm_recurring_due(rec, actual_amount=rec["amount"], create_tx=True)
                    _, _, current_balance = db.get_balance("all", "all")
                    self.play_operation_sound(
                        amount=rec["amount"],
                        tx_type=rec.get("type", "expense"),
                        balance=current_balance,
                    )
                    self._close_and_next()

        def on_other(*args):
            self._dismiss_active()
            self._prompt_custom_amount(
                default_amount=rec["amount"],
                on_confirm=lambda val: (
                    db.confirm_recurring_due(rec, actual_amount=val, create_tx=True),
                    self.play_operation_sound(),
                    self._close_and_next(),
                ),
                on_cancel=self._show_next_startup_prompt,
            )

        def on_no(*args):
            db.skip_recurring_due(rec)
            self._close_and_next()

        self._active_prompt = MDDialog(
            title="Регулярный платёж",
            text=text,
            buttons=[
                MDFlatButton(text="Нет", on_release=on_no),
                MDFlatButton(text="Другая сумма", on_release=on_other),
                MDRaisedButton(text="Да", on_release=on_yes),
            ],
        )
        self._active_prompt.open()

    def _prompt_reminder_due(self, rem):
        title_txt = rem["comment"] or "Заметка"
        bank_label = BANK_NAMES.get(rem["bank"], rem["bank"])
        text = (
            f"Дата прошла: {format_date_ru(rem['due_date'])}\n"
            f"План ({bank_label}): {title_txt} — {format_money(rem['amount'])}\n\n"
            f"Потратил / выполнил?"
        )

        def on_yes(*args):
            db.resolve_reminder_done(rem["id"], rem["amount"], create_tx=True)
            self._close_and_next()

        def on_other(*args):
            self._dismiss_active()
            self._prompt_custom_amount(
                default_amount=rem["amount"],
                on_confirm=lambda val: (
                    db.resolve_reminder_done(rem["id"], val, create_tx=True),
                    self._close_and_next(),
                ),
                on_cancel=self._show_next_startup_prompt,
            )

        def on_no(*args):
            db.resolve_reminder_skipped(rem["id"])
            self._close_and_next()

        self._active_prompt = MDDialog(
            title="Проверка заметки",
            text=text,
            buttons=[
                MDFlatButton(text="Нет", on_release=on_no),
                MDFlatButton(text="Другая сумма", on_release=on_other),
                MDRaisedButton(text="Да", on_release=on_yes),
            ],
        )
        self._active_prompt.open()

    def _prompt_custom_amount(self, default_amount, on_confirm, on_cancel):
        default_str = str(int(default_amount)) if float(default_amount).is_integer() else str(default_amount)
        field = MDTextField(text=default_str, hint_text="Фактическая сумма, ₽", input_filter="float")
        dlg = None

        def confirm_val(*args):
            try:
                val = float(field.text.replace(",", ".").strip())
                if val <= 0:
                    return
            except ValueError:
                return
            if dlg:
                dlg.dismiss()
            on_confirm(val)

        def cancel_val(*args):
            if dlg:
                dlg.dismiss()
            on_cancel()

        dlg = MDDialog(
            title="Другая сумма",
            type="custom",
            content_cls=field,
            buttons=[
                MDFlatButton(text="Отмена", on_release=cancel_val),
                MDRaisedButton(text="Записать", on_release=confirm_val),
            ],
        )
        self._active_prompt = dlg
        dlg.open()

    def _dismiss_active(self):
        if self._active_prompt is not None:
            self._active_prompt.dismiss()
            self._active_prompt = None

    def _close_and_next(self):
        self._dismiss_active()
        self._on_any_data_changed()
        self._show_next_startup_prompt()

    def _on_any_data_changed(self):
        Clock.schedule_once(lambda *a: self._flush_data_refresh(), 0)

    def _flush_data_refresh(self):
        self.wallet_screen.refresh()
        self.charts_screen.refresh()
        if hasattr(self.calendar_screen, "refresh"):
            self.calendar_screen.refresh()

    def open_drawer(self):
        self.nav_drawer.set_state("open")

    def _navigate_to(self, screen_name):
        self.screen_manager.current = screen_name
        if screen_name == "wallet":
            self.wallet_screen.refresh()
            self._trigger_rei("wallet_open")
        elif screen_name == "calendar":
            self.calendar_screen.scroll_to_today()
            self._trigger_rei("calendar_open")
        elif screen_name == "recurring":
            self.recurring_screen.refresh()
        elif screen_name == "reminders":
            self.reminders_screen.refresh()
            today_iso = date.today().isoformat()
            today_rems = [
                r for r in db.get_reminders(include_resolved=False)
                if r["due_date"] == today_iso
            ]
            if today_rems:
                ev_name = today_rems[0]["comment"] or "событие"
                self._trigger_rei("reminder_today", name=ev_name)
        elif screen_name == "charts":
            self.charts_screen.refresh()
            self._trigger_alice("charts_open")
        elif screen_name == "settings":
            self.settings_screen.refresh()
        self.nav_drawer.set_state("close")


if __name__ == "__main__":
    WalletApp().run()