[app]

# Название приложения на телефоне
title = Wallet

# Имя пакета и домен
package.name = walletvn
package.domain = org.vlad.walletvn

# Директория исходников
source.dir = .

# Расширения файлов, которые попадут в APK
source.include_exts = py,png,jpg,jpeg,webp,gif,kv,json,db,ogg,mp3,wav,ttf

# Включаем папки с ресурсами, экранами и виджетами
source.include_patterns = assets/*,assets/characters/*,assets/music/*,assets/voic/*,assets/audio/*,screens/*,widgets/*

# Исключаем временные папки, чтобы не раздувать APK
source.exclude_dirs = tests, bin, .buildozer, .venv, __pycache__, .git

# Версия приложения
version = 0.1

# Зависимости (при необходимости добавь materialyoucolor,asynckivy,asyncgui)
requirements = python3,kivy,kivymd,materialyoucolor,asynckivy,asyncgui,pillow,sdl2_ttf,sdl2_image,sdl2_mixer

# Ориентация экрана (portrait / landscape / all)
orientation = portrait

# Полноэкранный режим (0 = с верхней шторкой Android, 1 = на весь экран)
fullscreen = 0

# Ветка python-for-android с поддержкой Python 3.14
p4a.branch = develop

[android]

# Разрешения приложения
android.permissions = INTERNET,VIBRATE

# Целевой и минимальный Android API
android.api = 33
android.minapi = 21

# Версия NDK
android.ndk = 25b

# Автоматическое принятие лицензий Android SDK
android.accept_sdk_license = True

# Архитектура процессора
android.archs = arm64-v8a

# Разрешить резервное копирование данных приложения
android.allow_backup = True

[buildozer]

# Уровень детализации логов (2 = полный лог для отладки)
log_level = 2

# Предупреждать при запуске от root (0 = не мешать)
warn_on_root = 0