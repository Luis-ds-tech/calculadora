[app]

title = Calculadora
package.name = calculadora
package.domain = org.luisdstech

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,json

version = 0.1.0

requirements = python3,kivy==2.3.0,kivymd==1.1.1,pillow

presplash.filename = %(source.dir)s/calcu.png
icon.filename = %(source.dir)s/calcu.png

orientation = portrait
fullscreen = 0

android.api = 33
android.minapi = 21
android.ndk = 25b
android.ndk_api = 21
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = True

android.release_artifact = aab
android.debug_artifact = apk

p4a.fork = kivy
p4a.branch = develop
p4a.bootstrap = sdl2

[buildozer]

log_level = 2
warn_on_root = 0
