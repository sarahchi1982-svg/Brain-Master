[app]
title = Brain Master
package.name = brainmaster
package.domain = com.brainmaster
source.dir = .
source.include_exts = py,png,jpg,kv,json
version = 1.0.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0
icon.filename = %(source.dir)s/icon.png
android.permissions =
android.archs = arm64-v8a
android.minapi = 23
android.api = 36
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
