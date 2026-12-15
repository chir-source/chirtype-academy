ChirType Academy — English & Bengali Typing Tutor (Windows)
============================================================

A professional, fully offline typing tutor: structured English and
Bengali courses, a day-by-day 30-60 day schedule, six colour themes,
timed tests, adaptive accuracy training, statistics, games and
custom practice. No account, no cloud, no ads, no telemetry.

Install (setup .exe)
--------------------
Run ChirType-Academy-<version>-Windows-Setup.exe. It installs for
your user account only (no administrator password needed) into
%LOCALAPPDATA%\Programs\ChirType Academy, adds a Start Menu shortcut,
and can add a desktop shortcut. Installing a newer version over an
older one upgrades in place and keeps all your data.

This installer is not code-signed (signing certificates cost money),
so Windows SmartScreen may say "Windows protected your PC". Click
"More info", then "Run anyway". You can verify the download against
SHA256SUMS on the GitHub release page.

Portable (.zip)
---------------
Unzip anywhere (for example your Desktop or a USB drive) and run
ChirTypeAcademy.exe inside the folder. Nothing is installed.

Your data
---------
Profiles and progress live in %LOCALAPPDATA%\ChirTypeAcademy
(typing-academy.db). Upgrading or uninstalling does not delete this
folder; delete it yourself only if you want your data gone. Use
Settings -> Back up data before moving to another computer, and
Restore backup there. A backup made on Linux restores on Windows
and vice versa.

Bengali typing
--------------
Add a Bengali keyboard in Windows Settings -> Time & language ->
Language & region, switch with Win+Space, choose a Bengali course in
the app and type normally. Finger guidance matches the Probhat
fixed layout; phonetic layouts work best-effort.

Requirements: 64-bit Windows 10 or 11. No internet needed.
Licence: MIT (see LICENSE). Bundled PySide6/Qt under LGPL-3.0;
the Qt libraries in the _internal folder can be replaced with your
own build. Installer built with Inno Setup; app packaged with
PyInstaller (see README.md in this folder / the GitHub repository).

ChirType Academy was formerly called Linux Typing Academy (renamed
in 0.4.0 when the Windows edition arrived).
