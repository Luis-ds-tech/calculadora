[app]

title = Calculadora
package.name = calculadora
package.domain = org.luisdstech

source.dir = .
source.include_exts = py,png,jpg,jpeg,kv,atlas,ttf,json

version = 0.1.0

requirements = python3==3.10.5,hostpython3==3.12.9,kivy==2.3.0,kivymd==1.2.0,pillow

orientation = portrait
fullscreen = 0

android.api = 33
android.minapi = 26
android.ndk = 25b
android.ndk_api = 26
android.archs = arm64-v8a

android.accept_sdk_license = True
android.skip_update = True

p4a.fork = kivy
p4a.branch = master

[buildozer]

log_level = 2
warn_on_root = 0
