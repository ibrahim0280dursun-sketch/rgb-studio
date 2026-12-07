"""
RGB Studio - ARGB fanlar için kendi efekt motorumuz
====================================================
Donanımla konuşmayı OpenRGB yapar (SDK sunucusu), efektleri bu program üretir.

Gerekenler:
    pip install openrgb-python psutil soundcard numpy   (soundcard+numpy: şarkı modları için)
    OpenRGB açık olmalı ve SDK Server başlatılmış olmalı (varsayılan port 6742)
    Gigabyte Control Center / RGB Fusion ve SteelSeries GG KAPALI olmalı (çakışır)

Bu dosya sadece giriş noktasıdır. Kodun kendisi yanındaki studio/ klasöründe, konu konu ayrı dosyalarda.
Hangi özelliğin hangi dosyada olduğu: kök klasördeki CLAUDE.md.

Eski tek dosya düzeniyle uyum: "import rgb_studio as r" ile r.App, r.FAN, r.SETTINGS_FILE gibi bütün adlara
hâlâ ulaşılır (testler böyle kullanır). r.AD = değer ile yapılan değişiklik, o adı kullanan bütün studio
modüllerine yazılır.
"""

import importlib
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import studio

    _MODULES = [importlib.import_module("studio." + _ad) for _ad in studio.MODULES]
except Exception:
    # Güncellemeden sonra program yüklenemiyorsa güncellemeden önceki sürüm (yedek/) geri konur ve o açılır.
    _yedek = os.path.join(os.path.dirname(os.path.abspath(__file__)), "yedek")
    if __name__ != "__main__" or not os.path.isdir(_yedek):
        raise
    import shutil
    import subprocess
    shutil.copytree(_yedek, os.path.dirname(_yedek), dirs_exist_ok=True)
    shutil.rmtree(_yedek, ignore_errors=True)
    subprocess.Popen([sys.executable, os.path.abspath(__file__), *sys.argv[1:]])
    sys.exit(1)


class _TekDosyaGibi(types.ModuleType):
    """Bütün studio modüllerini tek bir modülmüş gibi gösterir (eski 'rgb_studio' adlarıyla uyum)."""

    def __getattr__(self, name):
        for m in _MODULES:
            if name in vars(m):
                return vars(m)[name]
        raise AttributeError(f"module 'rgb_studio' has no attribute {name!r}")

    def __setattr__(self, name, value):
        for m in _MODULES:
            if name in vars(m):
                setattr(m, name, value)
        super().__setattr__(name, value)

    def __dir__(self):
        names = set(super().__dir__())
        for m in _MODULES:
            names.update(vars(m))
        return sorted(names)


sys.modules[__name__].__class__ = _TekDosyaGibi


if __name__ == "__main__":
    import traceback
    from studio.baslat import main
    from studio.kayit import report_crash, shutdown_process
    try:
        main()
    except Exception:
        report_crash(traceback.format_exc())
    finally:
        shutdown_process()
        os._exit(0)          # arka planda kalan iş parçacıkları (tepsi vb.) işlemi açık tutmasın
