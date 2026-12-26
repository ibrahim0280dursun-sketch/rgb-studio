"""Motor testlerinin ortak sahte ortamı: openrgb paketi ve cihazlar, pynput, ağdaki OpenRGB sunucusu (fake_server).
kur(ad) programı temiz ayar dosyasıyla yükler, App'i kurar, motoru başlatır ve cihazların taranmasını bekler."""
import enum, os, sys, tempfile, threading, time, traceback, types
_TEST=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _TEST)
from fake_server import FakeOpenRGB
class ZoneType(enum.IntEnum): SINGLE=0; LINEAR=1; MATRIX=2
class DeviceType(enum.IntEnum): MOTHERBOARD=0; DRAM=1; GPU=2; KEYBOARD=5; MOUSE=6
class RGBColor:
    def __init__(s,r,g,b): s.red,s.green,s.blue=r,g,b
class LED:
    def __init__(s,name): s.name=name
class Mode:
    def __init__(s,name): s.name=name
class Zone:
    def __init__(s,name,n,typ,mm=None,names=None):
        s.name=name; s.type=typ; s.matrix_map=mm; s.leds=[LED(x) for x in (names or [f"LED {i}" for i in range(n)])]
    def resize(s,n): s.leds=[LED(f"LED {i}") for i in range(n)]
class Dev:
    def __init__(s,i,name,typ,zones,loc,modes=("Direct","Static")):
        s.id=i; s.name=name; s.type=typ; s.zones=zones; s.metadata=types.SimpleNamespace(location=loc); s.modes=[Mode(m) for m in modes]
    @property
    def leds(s): return [l for z in s.zones for l in z.leds]
    @property
    def colors(s): return [RGBColor(1,2,3) for _ in s.leds]
    def set_custom_mode(s): pass
keys=["Key: Escape","Key: 1","Key: 2","Key: Q","Key: W","Key: A","Key: S","Key: Caps Lock","Key: Space","Key: Enter"]
mm=[[0,1,2,None],[3,4,None,9],[5,6,None,None],[7,8,None,None]]
kb=Zone('Keyboard',10,ZoneType.MATRIX,mm,keys)
d1=Zone('D_LED1',0,ZoneType.LINEAR); d2=Zone('D_LED2',0,ZoneType.LINEAR); c2=Zone('LED_C2',1,ZoneType.SINGLE)
mouse=Zone('Logo',1,ZoneType.SINGLE); ram=Zone('DRAM',8,ZoneType.LINEAR); gpu=Zone('GPU',4,ZoneType.LINEAR)
DEVS=[Dev(0,'B550 AORUS ELITE V2',DeviceType.MOTHERBOARD,[c2,d1,d2],"HID1"),
      Dev(1,'SteelSeries Apex 5',DeviceType.KEYBOARD,[kb],"HID2"),
      Dev(2,'SteelSeries Rival 5',DeviceType.MOUSE,[mouse],"HID3"),
      Dev(3,'ENE DRAM',DeviceType.DRAM,[ram],"I2C 0x58"),
      Dev(4,'Gigabyte RTX',DeviceType.GPU,[gpu],"I2C GPU",modes=("Static","Breathing"))]
class Client:
    def __init__(s,*a): s.devices=DEVS
    def update(s): pass
    def disconnect(s): pass
u=types.ModuleType('openrgb.utils'); u.RGBColor=RGBColor; u.ZoneType=ZoneType
m=types.ModuleType('openrgb'); m.OpenRGBClient=Client; m.utils=u
sys.modules['openrgb']=m; sys.modules['openrgb.utils']=u
listeners={}
class L:
    def __init__(s, **kw): s.kw=kw; listeners[len(listeners)]=s
    def start(s): pass
kbm=types.ModuleType('pynput.keyboard'); kbm.Listener=L
msm=types.ModuleType('pynput.mouse'); msm.Listener=L
pn=types.ModuleType('pynput'); pn.keyboard=kbm; pn.mouse=msm
sys.modules.update({'pynput':pn,'pynput.keyboard':kbm,'pynput.mouse':msm})
def _hatada_cik(*a):     # arka plan iş parçacıkları süreci açık tutmasın
    traceback.print_exception(*a); sys.stderr.flush(); os._exit(1)
sys.excepthook=_hatada_cik
hatalar=[]               # arka plan iş parçacıklarında yakalanmayan hatalar
olaylar=[]               # motorun uiq'ya yazdıkları


def kur(ad, delays=None):
    sys.path.insert(0, os.environ.get("RGB_DIR", os.path.join(os.path.dirname(_TEST), "program", "dosyalar")))
    import rgb_studio as r
    def tk_yok(*a, **k): raise AssertionError("Tk açıldı")
    if r.tk is not None: r.tk.Tk=tk_yok
    threading.excepthook=lambda a: hatalar.append(repr(a.exc_value))
    r.LOG_DIR=tempfile.mkdtemp(prefix="rgb_test_log_")
    r.SETTINGS_FILE=os.path.join(tempfile.mkdtemp(prefix="rgb_test_"), ad+".json")
    srv=FakeOpenRGB(delays=delays) if delays else FakeOpenRGB()
    r.DEFAULTS["port"]=srv.port
    r.App._launcher=lambda self: None
    r.App._startup_setup=lambda self: None       # gerçek Başlangıç kaydına / göreve / exe'ye dokunulmasın
    r.App._start_tray=lambda self: None          # gerçek tepsi simgesi çıkmasın
    r.FAN.start=lambda: None                     # fan süreci test dosyasını yeniden çalıştırmasın
    r.OUTPUTS.start=lambda *a, **k: None
    try:
        from studio import pawnio                # gerçek sürücü, winget ve PowerShell kullanılmasın; soru çıkmasın
        r.GERCEK_RAM=pawnio.ram_modeli
        pawnio.kurulu=lambda: True
        pawnio.ram_modeli=lambda: ["RAM"]
        def winget_yok(*a): raise AssertionError("gerçek komut")
        pawnio._calistir=winget_yok
    except ImportError: pass
    try:
        from studio import ses_eklenti           # gerçek ses eklentisine ve ses hizmetine dokunulmasın
        def ses_yok(*a): raise AssertionError("gerçek ses eklentisi")
        ses_eklenti.VERI=tempfile.mkdtemp(prefix="rgb_ses_"); ses_eklenti.izle=lambda *a: None
        ses_eklenti.kurulu=lambda: False; ses_eklenti.calistir=ses_yok
    except ImportError: pass
    try:
        from studio import kamera                # gerçek Windows kamerası açılmasın
        def kamera_yok(*a): raise AssertionError("gerçek kamera")
        kamera.kurulu=lambda: False; kamera.calistir=kamera_yok
    except ImportError: pass
    try:
        from studio import ek_ekran              # gerçek sanal ekran açılmasın
        def ekran_yok(*a): raise AssertionError("gerçek ek ekran")
        ek_ekran.kurulu=lambda: False; ek_ekran.calistir=ek_ekran._aygit=ekran_yok
    except ImportError: pass
    try:
        from studio import gorev_cubugu          # gerçek görev çubuğunun ayarına yazılmasın
        gorev_cubugu.KLASOR=tempfile.mkdtemp(prefix="rgb_ttb_"); gorev_cubugu.MAGAZA_AYARI=""
    except ImportError: pass
    app=r.App(); app.s["karsilama"]=False; app._start_background()       # ilk açılış penceresi testlerin önüne çıkmasın
    assert bekle(app, lambda: len({z["dev_index"] for z in app.zone_info})==len(DEVS) and app.scene_ui), "motor cihazları taramadı"
    return r, app, srv


def pompala(app):
    """pencere.run'ın yerine: motorun olaylarını işler."""
    while not app.uiq.empty():
        kind, data=app.uiq.get(); olaylar.append((kind, data))
        if kind=="devices": app._on_devices(data)
        elif kind=="next_mode": app._next_mode()


def bekle(app, kosul, sure=5.0):
    son=time.time()+sure
    while time.time()<son:
        pompala(app)
        try:
            if kosul(): return True
        except (IndexError, KeyError): pass       # motor sahneyi henüz kurmadı
        time.sleep(0.01)
    return False
