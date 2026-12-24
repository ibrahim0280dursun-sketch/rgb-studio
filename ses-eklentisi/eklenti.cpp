// RGB Studio ses eklentisi (APO), 1. aşama: sesi değiştirmeden geçirir, yalnızca çalıştığını durum dosyasına yazar.
// audiodg.exe içinde çalışır: burada bir çökme bilgisayarın bütün sesini keser. Ses iş parçacığında (APOProcess)
// dosya, kilit ve bellek ayırma yok. Tasarım: docs/superpowers/specs/2026-12-24-ses-eklentisi-design.md
#include <windows.h>
#include <mmreg.h>
#include <audioenginebaseapo.h>
#include <new>
#include "eklenti.h"

static const GUID FLOAT_TUR = {0x00000003, 0x0000, 0x0010, {0x80, 0x00, 0x00, 0xaa, 0x00, 0x38, 0x9b, 0x71}};   // IEEE_FLOAT

static volatile LONG g_nesne = 0;       // yaşayan nesneler + LockServer
static Durum* g_durum = nullptr;        // dosya yoksa nullptr: eklenti yine çalışır

static void say(LONG Durum::*alan) {
    if (g_durum) InterlockedIncrement(&(g_durum->*alan));
}

static void durum_ac() {
    HANDLE dosya = CreateFileW(DURUM_YOLU, GENERIC_READ | GENERIC_WRITE, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE,
                               nullptr, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    if (dosya == INVALID_HANDLE_VALUE) return;
    LARGE_INTEGER boy;
    if (GetFileSizeEx(dosya, &boy) && boy.QuadPart >= (LONGLONG)sizeof(Durum)) {      // kısa dosya eşlenirse erişim çöker
        if (HANDLE es = CreateFileMappingW(dosya, nullptr, PAGE_READWRITE, 0, sizeof(Durum), nullptr)) {
            g_durum = static_cast<Durum*>(MapViewOfFile(es, FILE_MAP_READ | FILE_MAP_WRITE, 0, 0, sizeof(Durum)));
            CloseHandle(es);            // görünüm açık kaldıkça eşleme de yaşar
        }
    }
    CloseHandle(dosya);
}

// Windows nesneyi başka bir nesnenin parçası olarak kurabilir (COM birleştirme): bütün arayüzler dıştakine sorar,
// yalnızca Ic kendi sayacını tutar. İkisi karışırsa audiodg sonsuz döngüye girip çöker.
class Eklenti final : public IAudioProcessingObject, public IAudioProcessingObjectRT,
                      public IAudioProcessingObjectConfiguration, public IAudioSystemEffects {
    struct Ic final : IUnknown {
        Eklenti* sahip = nullptr;
        volatile LONG sayac = 1;
        STDMETHODIMP QueryInterface(REFIID iid, void** pp) override { return sahip->bul(iid, pp); }
        STDMETHODIMP_(ULONG) AddRef() override { return InterlockedIncrement(&sayac); }
        STDMETHODIMP_(ULONG) Release() override {
            LONG n = InterlockedDecrement(&sayac);
            if (!n) delete sahip;
            return n;
        }
    } ic;
    IUnknown* dis;                      // başvurusu tutulmaz (COM kuralı): dıştaki nesne bizi içeriyor
    bool hazir = false, kilitli = false;
    UINT32 kanal = 0, en_cok = 0;       // en_cok: tampona sığan kare

    HRESULT bul(REFIID iid, void** pp) {
        if (!pp) return E_POINTER;
        *pp = nullptr;
        if (iid == __uuidof(IUnknown)) *pp = static_cast<IUnknown*>(&ic);
        else if (iid == __uuidof(IAudioProcessingObject)) *pp = static_cast<IAudioProcessingObject*>(this);
        else if (iid == __uuidof(IAudioProcessingObjectRT)) *pp = static_cast<IAudioProcessingObjectRT*>(this);
        else if (iid == __uuidof(IAudioProcessingObjectConfiguration)) *pp = static_cast<IAudioProcessingObjectConfiguration*>(this);
        else if (iid == __uuidof(IAudioSystemEffects)) *pp = static_cast<IAudioSystemEffects*>(this);
        else return E_NOINTERFACE;
        static_cast<IUnknown*>(*pp)->AddRef();
        return S_OK;
    }

    static bool bicim(IAudioMediaType* t, UNCOMPRESSEDAUDIOFORMAT& f) {
        return t && SUCCEEDED(t->GetUncompressedAudioFormat(&f)) && f.guidFormatType == FLOAT_TUR &&
               f.dwBytesPerSampleContainer == 4 && f.dwValidBitsPerSample == 32 && f.dwSamplesPerFrame >= 1 && f.fFramesPerSecond > 0;
    }

    // Yalnızca 32 bit kayan nokta; giriş ile çıkış aynı biçimde olmalı (hız ve kanal sayısı çevrilmez)
    static HRESULT uyar_mi(IAudioMediaType* karsi, IAudioMediaType* istenen, IAudioMediaType** olur) {
        if (!istenen || !olur) return E_POINTER;
        *olur = nullptr;
        UNCOMPRESSEDAUDIOFORMAT i{}, k{};
        const bool karsi_var = karsi && bicim(karsi, k);
        if (karsi && !karsi_var) return APOERR_FORMAT_NOT_SUPPORTED;
        if (bicim(istenen, i) && (!karsi_var || (i.dwSamplesPerFrame == k.dwSamplesPerFrame && i.fFramesPerSecond == k.fFramesPerSecond))) {
            *olur = istenen;
            istenen->AddRef();
            return S_OK;
        }
        if (!karsi_var) return APOERR_FORMAT_NOT_SUPPORTED;
        *olur = karsi;                  // önerilen: öteki uçla aynı
        karsi->AddRef();
        return S_FALSE;
    }

public:
    explicit Eklenti(IUnknown* dista) : dis(dista) {
        ic.sahip = this;
        if (!dis) dis = &ic;
        InterlockedIncrement(&g_nesne);
        say(&Durum::kurulan);
    }
    ~Eklenti() { InterlockedDecrement(&g_nesne); }
    IUnknown* icteki() { return &ic; }

    STDMETHODIMP QueryInterface(REFIID iid, void** pp) override { return dis->QueryInterface(iid, pp); }
    STDMETHODIMP_(ULONG) AddRef() override { return dis->AddRef(); }
    STDMETHODIMP_(ULONG) Release() override { return dis->Release(); }

    STDMETHODIMP Reset() override { return S_OK; }
    STDMETHODIMP GetLatency(HNSTIME* t) override {
        if (!t) return E_POINTER;
        *t = 0;
        return S_OK;
    }
    STDMETHODIMP GetRegistrationProperties(APO_REG_PROPERTIES** pp) override {
        if (!pp) return E_POINTER;
        auto* p = static_cast<APO_REG_PROPERTIES*>(CoTaskMemAlloc(sizeof(APO_REG_PROPERTIES)));
        *pp = p;
        if (!p) return E_OUTOFMEMORY;
        ZeroMemory(p, sizeof *p);
        p->clsid = EKLENTI_CLSID;
        p->Flags = APO_FLAG_DEFAULT;    // deneme.ps1 kayda aynı değerleri yazar
        lstrcpynW(p->szFriendlyName, EKLENTI_ADI, ARRAYSIZE(p->szFriendlyName));
        lstrcpynW(p->szCopyrightInfo, EKLENTI_ADI, ARRAYSIZE(p->szCopyrightInfo));
        p->u32MajorVersion = 1;
        p->u32MinInputConnections = p->u32MaxInputConnections = p->u32MinOutputConnections = p->u32MaxOutputConnections = 1;
        p->u32MaxInstances = 0xffffffff;
        p->u32NumAPOInterfaces = 1;
        p->iidAPOInterfaceList[0] = __uuidof(IAudioProcessingObject);
        return S_OK;
    }
    STDMETHODIMP Initialize(UINT32 boy, BYTE* veri) override {
        if (!veri != !boy) return E_INVALIDARG;
        if (hazir) return APOERR_ALREADY_INITIALIZED;
        hazir = true;
        say(&Durum::hazirlanan);
        return S_OK;
    }
    STDMETHODIMP IsInputFormatSupported(IAudioMediaType* cikis, IAudioMediaType* istenen, IAudioMediaType** olur) override { return uyar_mi(cikis, istenen, olur); }
    STDMETHODIMP IsOutputFormatSupported(IAudioMediaType* giris, IAudioMediaType* istenen, IAudioMediaType** olur) override { return uyar_mi(giris, istenen, olur); }
    STDMETHODIMP GetInputChannelCount(UINT32* n) override {
        if (!n) return E_POINTER;
        *n = kanal;
        return S_OK;
    }

    STDMETHODIMP LockForProcess(UINT32 ng, APO_CONNECTION_DESCRIPTOR** g, UINT32 nc, APO_CONNECTION_DESCRIPTOR** c) override {
        if (!hazir) return APOERR_NOT_INITIALIZED;
        if (kilitli) return APOERR_APO_LOCKED;
        if (ng != 1 || nc != 1 || !g || !c || !g[0] || !c[0]) return APOERR_NUM_CONNECTIONS_INVALID;
        UNCOMPRESSEDAUDIOFORMAT fg{}, fc{};
        if (!bicim(g[0]->pFormat, fg) || !bicim(c[0]->pFormat, fc) || fg.dwSamplesPerFrame != fc.dwSamplesPerFrame ||
            fg.fFramesPerSecond != fc.fFramesPerSecond) return APOERR_FORMAT_NOT_SUPPORTED;
        kanal = fg.dwSamplesPerFrame;
        en_cok = min(g[0]->u32MaxFrameCount, c[0]->u32MaxFrameCount);
        kilitli = true;
        if (g_durum) {
            g_durum->kanal = (LONG)kanal;
            g_durum->hiz = (LONG)fg.fFramesPerSecond;
        }
        say(&Durum::kilitlenen);
        return S_OK;
    }
    STDMETHODIMP UnlockForProcess() override {
        if (!kilitli) return APOERR_ALREADY_UNLOCKED;
        kilitli = false;
        return S_OK;
    }

    STDMETHODIMP_(UINT32) CalcInputFrames(UINT32 n) override { return n; }
    STDMETHODIMP_(UINT32) CalcOutputFrames(UINT32 n) override { return n; }
    STDMETHODIMP_(void) APOProcess(UINT32 ng, APO_CONNECTION_PROPERTY** g, UINT32 nc, APO_CONNECTION_PROPERTY** c) override {
        if (!kilitli || ng != 1 || nc != 1) return;
        const APO_CONNECTION_PROPERTY& gir = *g[0];
        APO_CONNECTION_PROPERTY& cik = *c[0];
        const UINT32 kare = min(gir.u32ValidFrameCount, en_cok);
        const size_t bayt = size_t(kare) * kanal * sizeof(float);
        if (gir.u32BufferFlags == BUFFER_VALID && gir.pBuffer != cik.pBuffer)
            memcpy(reinterpret_cast<void*>(cik.pBuffer), reinterpret_cast<const void*>(gir.pBuffer), bayt);
        else if (gir.u32BufferFlags == BUFFER_SILENT)
            memset(reinterpret_cast<void*>(cik.pBuffer), 0, bayt);
        cik.u32ValidFrameCount = kare;
        cik.u32BufferFlags = gir.u32BufferFlags;
        if (g_durum) {
            InterlockedIncrement(&g_durum->blok);
            if (gir.u32BufferFlags == BUFFER_VALID) InterlockedIncrement(&g_durum->sesli);
            g_durum->son = GetTickCount();
        }
    }
};

struct Fabrika final : IClassFactory {      // tek ve durağan: başvurusu varken DLL boşaltılmaz
    STDMETHODIMP QueryInterface(REFIID iid, void** pp) override {
        if (!pp) return E_POINTER;
        *pp = iid == __uuidof(IUnknown) || iid == __uuidof(IClassFactory) ? this : nullptr;
        if (!*pp) return E_NOINTERFACE;
        AddRef();
        return S_OK;
    }
    STDMETHODIMP_(ULONG) AddRef() override { return InterlockedIncrement(&g_nesne); }
    STDMETHODIMP_(ULONG) Release() override { return InterlockedDecrement(&g_nesne); }
    STDMETHODIMP CreateInstance(IUnknown* dista, REFIID iid, void** pp) override {
        if (!pp) return E_POINTER;
        *pp = nullptr;
        if (dista && iid != __uuidof(IUnknown)) return CLASS_E_NOAGGREGATION;
        auto* e = new (std::nothrow) Eklenti(dista);
        if (!e) return E_OUTOFMEMORY;
        HRESULT h = e->icteki()->QueryInterface(iid, pp);
        e->icteki()->Release();
        return h;
    }
    STDMETHODIMP LockServer(BOOL b) override {
        b ? InterlockedIncrement(&g_nesne) : InterlockedDecrement(&g_nesne);
        return S_OK;
    }
} g_fabrika;

STDAPI DllGetClassObject(REFCLSID clsid, REFIID iid, void** pp) {
    if (!pp) return E_POINTER;
    *pp = nullptr;
    return clsid == EKLENTI_CLSID ? g_fabrika.QueryInterface(iid, pp) : CLASS_E_CLASSNOTAVAILABLE;
}

STDAPI DllCanUnloadNow() { return g_nesne ? S_FALSE : S_OK; }

BOOL APIENTRY DllMain(HMODULE m, DWORD neden, void* kapanis) {
    if (neden == DLL_PROCESS_ATTACH) {
        DisableThreadLibraryCalls(m);
        durum_ac();
        if (g_durum) g_durum->surec = (LONG)GetCurrentProcessId();
        say(&Durum::yuklenen);
    } else if (neden == DLL_PROCESS_DETACH && !kapanis && g_durum) {
        UnmapViewOfFile(g_durum);
        g_durum = nullptr;
    }
    return TRUE;
}
