// RGB Studio Kamera: Windows'un kamera hizmetinin (Frame Server, LOCAL SERVICE) yüklediği görüntü kaynağı.
// Kareyi paylaşılan bellekten okur, hiçbir şey yazmaz / kaydetmez. Kamerayı studio/kamera.py açar (MFCreateVirtualCamera).
#include "kamera.h"
#include <initguid.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mferror.h>
#include <ks.h>
#include <ksmedia.h>
#include <ksproxy.h>
#include <sddl.h>
#include <wrl.h>
#include <deque>
#include <mutex>
#include <thread>

using namespace Microsoft::WRL;
#define DENE(x) do { HRESULT hr_ = (x); if (FAILED(hr_)) return hr_; } while (0)
using Kilit = std::lock_guard<std::recursive_mutex>;
constexpr DWORD KARE_MS = 66;       // yeni kare gelmezse son kare bu arayla yinelenir

// ---- paylaşılan bellek: yalnızca yayın sırasında açık ----
class Ortak {
    HANDLE harita = nullptr;
    Bellek* b = nullptr;
public:
    HANDLE olay = nullptr;          // RGB Studio yeni kare yazınca kurar
    void ac() {
        if (b) return;
        SECURITY_ATTRIBUTES izin{ sizeof izin, nullptr, FALSE };       // hizmet ve yönetici: tam; oturum açmış kullanıcı: okur, yazar
        if (!ConvertStringSecurityDescriptorToSecurityDescriptorW(L"D:P(A;;GA;;;SY)(A;;GA;;;LS)(A;;GA;;;BA)(A;;GRGW;;;IU)", SDDL_REVISION_1, &izin.lpSecurityDescriptor, nullptr)) return;
        harita = CreateFileMappingW(INVALID_HANDLE_VALUE, &izin, PAGE_READWRITE, 0, sizeof(Bellek), KAMERA_ADI);
        olay = CreateEventW(&izin, FALSE, FALSE, KAMERA_ADI L"Olay");
        LocalFree(izin.lpSecurityDescriptor);
        if (harita) b = static_cast<Bellek*>(MapViewOfFile(harita, FILE_MAP_ALL_ACCESS, 0, 0, sizeof(Bellek)));
    }
    void kapat() {
        if (b) UnmapViewOfFile(b);
        if (harita) CloseHandle(harita);
        if (olay) CloseHandle(olay);
        b = nullptr; harita = olay = nullptr;
    }
    const BYTE* kare() {            // nullptr: siyah
        if (!b) return nullptr;
        InterlockedExchange(&b->istek, static_cast<LONG>(GetTickCount()));
        const LONG s = b->sira;
        return s ? b->kare[static_cast<UINT32>(s) % KARE_SAYISI] : nullptr;
    }
};

static void yaz(BYTE* hedef, LONG adim, const BYTE* k, bool yuy2) {
    for (UINT32 y = 0; y < BOY; y++) {
        BYTE* h = hedef + static_cast<ptrdiff_t>(adim) * y;
        if (!yuy2) {
            if (k) memcpy(h, k + EN * y, EN); else memset(h, 16, EN);
            continue;
        }
        const BYTE* p = k ? k + EN * y : nullptr;
        const BYTE* r = k ? k + EN * (BOY + y / 2) : nullptr;
        for (UINT32 x = 0; x < EN; x += 2, h += 4) {
            h[0] = p ? p[x] : 16; h[1] = r ? r[x] : 128; h[2] = p ? p[x + 1] : 16; h[3] = r ? r[x + 1] : 128;
        }
    }
    if (!yuy2) for (UINT32 y = 0; y < BOY / 2; y++) {
        BYTE* h = hedef + static_cast<ptrdiff_t>(adim) * (BOY + y);
        if (k) memcpy(h, k + EN * (BOY + y), EN); else memset(h, 128, EN);
    }
}

static HRESULT turYap(REFGUID alt, IMFMediaType** cikis) {
    const bool yuy2 = alt == MFVideoFormat_YUY2;
    const UINT32 boy = yuy2 ? EN * BOY * 2 : NV12_BOY;
    ComPtr<IMFMediaType> t;
    DENE(MFCreateMediaType(&t));
    DENE(t->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video));
    DENE(t->SetGUID(MF_MT_SUBTYPE, alt));
    DENE(MFSetAttributeSize(t.Get(), MF_MT_FRAME_SIZE, EN, BOY));
    DENE(MFSetAttributeRatio(t.Get(), MF_MT_FRAME_RATE, 30, 1));
    DENE(MFSetAttributeRatio(t.Get(), MF_MT_PIXEL_ASPECT_RATIO, 1, 1));
    DENE(t->SetUINT32(MF_MT_INTERLACE_MODE, MFVideoInterlace_Progressive));
    DENE(t->SetUINT32(MF_MT_ALL_SAMPLES_INDEPENDENT, TRUE));
    DENE(t->SetUINT32(MF_MT_FIXED_SIZE_SAMPLES, TRUE));
    DENE(t->SetUINT32(MF_MT_DEFAULT_STRIDE, yuy2 ? EN * 2 : EN));
    DENE(t->SetUINT32(MF_MT_SAMPLE_SIZE, boy));
    DENE(t->SetUINT32(MF_MT_AVG_BITRATE, boy * 8 * 30));
    DENE(t->SetUINT32(MF_MT_VIDEO_NOMINAL_RANGE, MFNominalRange_16_235));
    DENE(t->SetUINT32(MF_MT_YUV_MATRIX, MFVideoTransferMatrix_BT601));
    return t.CopyTo(cikis);
}

// ---- görüntü akışı ----
class Akis : public RuntimeClass<RuntimeClassFlags<ClassicCom>, ChainInterfaces<IMFMediaStream2, IMFMediaStream, IMFMediaEventGenerator>> {
    std::recursive_mutex m;
    ComPtr<IMFMediaEventQueue> kuyruk;
    ComPtr<IMFStreamDescriptor> sd;
    IMFMediaSource* kaynak = nullptr;          // sahiplik kaynakta: burada sayılsa ikisi de hiç silinmezdi
    MF_STREAM_STATE hal = MF_STREAM_STATE_STOPPED;
    std::deque<ComPtr<IUnknown>> istekler;
    std::thread is;
    HANDLE uyan = nullptr;
    bool dur_ = false, yuy2 = false;
    Ortak ortak;

    HRESULT ver(IUnknown* jeton) {
        ComPtr<IMFMediaBuffer> tampon;
        ComPtr<IMF2DBuffer> iki;
        ComPtr<IMFSample> ornek;
        DENE(MFCreate2DMediaBuffer(EN, BOY, yuy2 ? MFVideoFormat_YUY2.Data1 : MFVideoFormat_NV12.Data1, FALSE, &tampon));
        DENE(tampon.As(&iki));
        BYTE* p; LONG adim; DWORD boy;
        DENE(iki->Lock2D(&p, &adim));
        yaz(p, adim, ortak.kare(), yuy2);
        DENE(iki->Unlock2D());
        DENE(iki->GetContiguousLength(&boy));
        DENE(tampon->SetCurrentLength(boy));
        DENE(MFCreateSample(&ornek));
        DENE(ornek->AddBuffer(tampon.Get()));
        DENE(ornek->SetSampleTime(MFGetSystemTime()));
        DENE(ornek->SetSampleDuration(333333));
        if (jeton) DENE(ornek->SetUnknown(MFSampleExtension_Token, jeton));
        return kuyruk->QueueEventParamUnk(MEMediaSample, GUID_NULL, S_OK, ornek.Get());
    }

    void calis() {
        for (;;) {
            // önce kare beklenir, sonra istek: istek zaten bekliyorsa kare gelir gelmez verilir
            if (ortak.olay) WaitForSingleObject(ortak.olay, KARE_MS); else Sleep(KARE_MS / 2);
            ComPtr<IUnknown> jeton;
            for (;;) {
                {
                    Kilit k(m);
                    if (dur_) return;
                    if (!istekler.empty()) { jeton = istekler.front(); istekler.pop_front(); break; }
                }
                WaitForSingleObject(uyan, INFINITE);
            }
            if (FAILED(ver(jeton.Get()))) kuyruk->QueueEventParamVar(MEError, GUID_NULL, E_FAIL, nullptr);
        }
    }
    void bitir() {                              // m tutulmadan çağrılır: iş parçacığı da onu ister
        { Kilit k(m); dur_ = true; istekler.clear(); }
        if (uyan) SetEvent(uyan);
        if (is.joinable()) is.join();
        ortak.kapat();
    }
public:
    ~Akis() { bitir(); if (uyan) CloseHandle(uyan); }
    HRESULT RuntimeClassInitialize(IMFMediaSource* k, IMFStreamDescriptor* d) {
        kaynak = k; sd = d;
        uyan = CreateEventW(nullptr, FALSE, FALSE, nullptr);
        return uyan ? MFCreateEventQueue(&kuyruk) : E_OUTOFMEMORY;
    }
    HRESULT basla(const PROPVARIANT* an) {
        bitir();
        ComPtr<IMFMediaTypeHandler> h; ComPtr<IMFMediaType> t; GUID alt;
        DENE(sd->GetMediaTypeHandler(&h));
        DENE(h->GetCurrentMediaType(&t));
        DENE(t->GetGUID(MF_MT_SUBTYPE, &alt));
        ortak.ac();
        Kilit k(m);
        yuy2 = alt == MFVideoFormat_YUY2;
        dur_ = false;
        hal = MF_STREAM_STATE_RUNNING;
        try { is = std::thread([this] { calis(); }); } catch (...) { return E_OUTOFMEMORY; }
        return kuyruk->QueueEventParamVar(MEStreamStarted, GUID_NULL, S_OK, an);
    }
    HRESULT dur() {
        bitir();
        Kilit k(m);
        if (hal == MF_STREAM_STATE_STOPPED) return S_OK;
        hal = MF_STREAM_STATE_STOPPED;
        return kuyruk->QueueEventParamVar(MEStreamStopped, GUID_NULL, S_OK, nullptr);
    }
    void kapan() {
        bitir();
        Kilit k(m);
        kaynak = nullptr;
        hal = MF_STREAM_STATE_STOPPED;
        kuyruk->Shutdown();
    }
    IFACEMETHODIMP BeginGetEvent(IMFAsyncCallback* c, IUnknown* s) override { return kuyruk->BeginGetEvent(c, s); }
    IFACEMETHODIMP EndGetEvent(IMFAsyncResult* r, IMFMediaEvent** e) override { return kuyruk->EndGetEvent(r, e); }
    IFACEMETHODIMP GetEvent(DWORD b, IMFMediaEvent** e) override { return kuyruk->GetEvent(b, e); }
    IFACEMETHODIMP QueueEvent(MediaEventType t, REFGUID g, HRESULT h, const PROPVARIANT* v) override { return kuyruk->QueueEventParamVar(t, g, h, v); }
    IFACEMETHODIMP GetMediaSource(IMFMediaSource** c) override {
        if (!c) return E_POINTER;
        Kilit k(m);
        if (!kaynak) return MF_E_SHUTDOWN;
        return kaynak->QueryInterface(IID_PPV_ARGS(c));
    }
    IFACEMETHODIMP GetStreamDescriptor(IMFStreamDescriptor** c) override {
        if (!c) return E_POINTER;
        Kilit k(m);
        return kaynak ? sd.CopyTo(c) : MF_E_SHUTDOWN;
    }
    IFACEMETHODIMP RequestSample(IUnknown* jeton) override {
        {
            Kilit k(m);
            if (!kaynak) return MF_E_SHUTDOWN;
            if (hal != MF_STREAM_STATE_RUNNING) return MF_E_INVALIDREQUEST;
            istekler.emplace_back(jeton);
        }
        SetEvent(uyan);
        return S_OK;
    }
    IFACEMETHODIMP SetStreamState(MF_STREAM_STATE h) override {
        if (h == MF_STREAM_STATE_RUNNING) {
            { Kilit k(m); if (hal == h) return S_OK; }
            return basla(nullptr);
        }
        return h == MF_STREAM_STATE_STOPPED ? dur() : MF_E_INVALID_STATE_TRANSITION;
    }
    IFACEMETHODIMP GetStreamState(MF_STREAM_STATE* h) override {
        if (!h) return E_POINTER;
        Kilit k(m);
        *h = hal;
        return S_OK;
    }
};

// ---- kaynak ----
class Kaynak : public RuntimeClass<RuntimeClassFlags<ClassicCom>, ChainInterfaces<IMFMediaSourceEx, IMFMediaSource, IMFMediaEventGenerator>, IMFGetService, IKsControl> {
    std::recursive_mutex m;
    ComPtr<IMFMediaEventQueue> kuyruk;
    ComPtr<IMFAttributes> oz, akisOz;
    ComPtr<IMFPresentationDescriptor> pd;
    ComPtr<Akis> akis;
    bool verildi = false, kapali = false;
public:
    HRESULT RuntimeClassInitialize(IMFAttributes* gelen) {
        DENE(MFCreateEventQueue(&kuyruk));
        DENE(MFCreateAttributes(&oz, 4));
        if (gelen) DENE(gelen->CopyAllItems(oz.Get()));
        ComPtr<IMFSensorProfileCollection> profiller; ComPtr<IMFSensorProfile> profil;
        DENE(MFCreateSensorProfileCollection(&profiller));
        DENE(MFCreateSensorProfile(KSCAMERAPROFILE_Legacy, 0, nullptr, &profil));
        DENE(profil->AddProfileFilter(0, L"((RES==;FRT<=30,1;SUT==))"));
        DENE(profiller->AddProfile(profil.Get()));
        DENE(oz->SetUnknown(MF_DEVICEMFT_SENSORPROFILE_COLLECTION, profiller.Get()));

        ComPtr<IMFMediaType> nv12, yuy2;
        DENE(turYap(MFVideoFormat_NV12, &nv12));
        DENE(turYap(MFVideoFormat_YUY2, &yuy2));
        IMFMediaType* turler[] = { nv12.Get(), yuy2.Get() };
        ComPtr<IMFStreamDescriptor> sd; ComPtr<IMFMediaTypeHandler> h;
        DENE(MFCreateStreamDescriptor(0, ARRAYSIZE(turler), turler, &sd));
        DENE(sd->GetMediaTypeHandler(&h));
        DENE(h->SetCurrentMediaType(nv12.Get()));
        DENE(MFCreateAttributes(&akisOz, 4));
        for (IMFAttributes* a : { akisOz.Get(), static_cast<IMFAttributes*>(sd.Get()) }) {
            DENE(a->SetGUID(MF_DEVICESTREAM_STREAM_CATEGORY, PINNAME_VIDEO_CAPTURE));
            DENE(a->SetUINT32(MF_DEVICESTREAM_STREAM_ID, 0));
            DENE(a->SetUINT32(MF_DEVICESTREAM_FRAMESERVER_SHARED, 1));
            DENE(a->SetUINT32(MF_DEVICESTREAM_ATTRIBUTE_FRAMESOURCE_TYPES, MFFrameSourceTypes_Color));
        }
        DENE(MFCreatePresentationDescriptor(1, sd.GetAddressOf(), &pd));
        DENE(pd->SelectStream(0));
        return MakeAndInitialize<Akis>(&akis, this, sd.Get());
    }
    ~Kaynak() { Shutdown(); }

    IFACEMETHODIMP BeginGetEvent(IMFAsyncCallback* c, IUnknown* s) override { return kuyruk->BeginGetEvent(c, s); }
    IFACEMETHODIMP EndGetEvent(IMFAsyncResult* r, IMFMediaEvent** e) override { return kuyruk->EndGetEvent(r, e); }
    IFACEMETHODIMP GetEvent(DWORD b, IMFMediaEvent** e) override { return kuyruk->GetEvent(b, e); }
    IFACEMETHODIMP QueueEvent(MediaEventType t, REFGUID g, HRESULT h, const PROPVARIANT* v) override { return kuyruk->QueueEventParamVar(t, g, h, v); }

    IFACEMETHODIMP GetCharacteristics(DWORD* c) override { if (!c) return E_POINTER; *c = MFMEDIASOURCE_IS_LIVE; return S_OK; }
    IFACEMETHODIMP CreatePresentationDescriptor(IMFPresentationDescriptor** c) override {
        if (!c) return E_POINTER;
        Kilit k(m);
        return kapali ? MF_E_SHUTDOWN : pd->Clone(c);
    }
    IFACEMETHODIMP Start(IMFPresentationDescriptor* p, const GUID* bicim, const PROPVARIANT*) override {
        if (!p) return E_INVALIDARG;
        if (bicim && *bicim != GUID_NULL) return MF_E_UNSUPPORTED_TIME_FORMAT;
        Kilit k(m);
        if (kapali) return MF_E_SHUTDOWN;
        BOOL secili; ComPtr<IMFStreamDescriptor> sd;
        DENE(p->GetStreamDescriptorByIndex(0, &secili, &sd));
        PROPVARIANT an{}; an.vt = VT_I8; an.hVal.QuadPart = MFGetSystemTime();
        if (secili) {
            // seçilen biçim çağıranın kopyasında durur: bizimkine de yazılır
            ComPtr<IMFMediaTypeHandler> h, bizim; ComPtr<IMFMediaType> t; ComPtr<IMFStreamDescriptor> bsd;
            DENE(sd->GetMediaTypeHandler(&h));
            DENE(h->GetCurrentMediaType(&t));
            DENE(akis->GetStreamDescriptor(&bsd));
            DENE(bsd->GetMediaTypeHandler(&bizim));
            DENE(bizim->SetCurrentMediaType(t.Get()));
            DENE(kuyruk->QueueEventParamUnk(verildi ? MEUpdatedStream : MENewStream, GUID_NULL, S_OK, static_cast<IMFMediaStream2*>(akis.Get())));
            verildi = true;
            DENE(akis->basla(&an));
        }
        return kuyruk->QueueEventParamVar(MESourceStarted, GUID_NULL, S_OK, &an);
    }
    IFACEMETHODIMP Stop() override {
        Kilit k(m);
        if (kapali) return MF_E_SHUTDOWN;
        DENE(akis->dur());
        return kuyruk->QueueEventParamVar(MESourceStopped, GUID_NULL, S_OK, nullptr);
    }
    IFACEMETHODIMP Pause() override { return MF_E_INVALID_STATE_TRANSITION; }
    IFACEMETHODIMP Shutdown() override {
        Kilit k(m);
        if (kapali) return MF_E_SHUTDOWN;
        kapali = true;
        if (akis) akis->kapan();
        if (kuyruk) kuyruk->Shutdown();
        return S_OK;
    }
    IFACEMETHODIMP GetSourceAttributes(IMFAttributes** c) override {
        if (!c) return E_POINTER;
        Kilit k(m);
        return kapali ? MF_E_SHUTDOWN : oz.CopyTo(c);
    }
    IFACEMETHODIMP GetStreamAttributes(DWORD no, IMFAttributes** c) override {
        if (!c) return E_POINTER;
        if (no) return MF_E_INVALIDSTREAMNUMBER;
        Kilit k(m);
        return kapali ? MF_E_SHUTDOWN : akisOz.CopyTo(c);
    }
    IFACEMETHODIMP SetD3DManager(IUnknown*) override { return S_OK; }      // kareler hep ana bellekte
    IFACEMETHODIMP GetService(REFGUID, REFIID, void** c) override { if (c) *c = nullptr; return MF_E_UNSUPPORTED_SERVICE; }
    IFACEMETHODIMP KsProperty(PKSPROPERTY, ULONG, void*, ULONG, ULONG*) override { return HRESULT_FROM_WIN32(ERROR_SET_NOT_FOUND); }
    IFACEMETHODIMP KsMethod(PKSMETHOD, ULONG, void*, ULONG, ULONG*) override { return HRESULT_FROM_WIN32(ERROR_SET_NOT_FOUND); }
    IFACEMETHODIMP KsEvent(PKSEVENT, ULONG, void*, ULONG, ULONG*) override { return HRESULT_FROM_WIN32(ERROR_SET_NOT_FOUND); }
};

// ---- Windows'un istediği etkinleştirici: öznitelikleri `oz`da tutar, kaynağı yapar ----
class Etkin : public RuntimeClass<RuntimeClassFlags<ClassicCom>, ChainInterfaces<IMFActivate, IMFAttributes>> {
    ComPtr<IMFAttributes> oz;
    ComPtr<Kaynak> kaynak;
    std::recursive_mutex m;
public:
    HRESULT RuntimeClassInitialize() { return MFCreateAttributes(&oz, 4); }
    IFACEMETHODIMP ActivateObject(REFIID iid, void** c) override {
        if (!c) return E_POINTER;
        *c = nullptr;
        Kilit k(m);
        if (!kaynak) DENE(MakeAndInitialize<Kaynak>(&kaynak, oz.Get()));
        return kaynak.CopyTo(iid, c);
    }
    IFACEMETHODIMP ShutdownObject() override { return E_NOTIMPL; }
    IFACEMETHODIMP DetachObject() override { Kilit k(m); kaynak.Reset(); return S_OK; }

    IFACEMETHODIMP GetItem(REFGUID g, PROPVARIANT* v) override { return oz->GetItem(g, v); }
    IFACEMETHODIMP GetItemType(REFGUID g, MF_ATTRIBUTE_TYPE* t) override { return oz->GetItemType(g, t); }
    IFACEMETHODIMP CompareItem(REFGUID g, REFPROPVARIANT v, BOOL* s) override { return oz->CompareItem(g, v, s); }
    IFACEMETHODIMP Compare(IMFAttributes* a, MF_ATTRIBUTES_MATCH_TYPE t, BOOL* s) override { return oz->Compare(a, t, s); }
    IFACEMETHODIMP GetUINT32(REFGUID g, UINT32* v) override { return oz->GetUINT32(g, v); }
    IFACEMETHODIMP GetUINT64(REFGUID g, UINT64* v) override { return oz->GetUINT64(g, v); }
    IFACEMETHODIMP GetDouble(REFGUID g, double* v) override { return oz->GetDouble(g, v); }
    IFACEMETHODIMP GetGUID(REFGUID g, GUID* v) override { return oz->GetGUID(g, v); }
    IFACEMETHODIMP GetStringLength(REFGUID g, UINT32* n) override { return oz->GetStringLength(g, n); }
    IFACEMETHODIMP GetString(REFGUID g, LPWSTR s, UINT32 b, UINT32* n) override { return oz->GetString(g, s, b, n); }
    IFACEMETHODIMP GetAllocatedString(REFGUID g, LPWSTR* s, UINT32* n) override { return oz->GetAllocatedString(g, s, n); }
    IFACEMETHODIMP GetBlobSize(REFGUID g, UINT32* n) override { return oz->GetBlobSize(g, n); }
    IFACEMETHODIMP GetBlob(REFGUID g, UINT8* v, UINT32 b, UINT32* n) override { return oz->GetBlob(g, v, b, n); }
    IFACEMETHODIMP GetAllocatedBlob(REFGUID g, UINT8** v, UINT32* n) override { return oz->GetAllocatedBlob(g, v, n); }
    IFACEMETHODIMP GetUnknown(REFGUID g, REFIID i, LPVOID* v) override { return oz->GetUnknown(g, i, v); }
    IFACEMETHODIMP SetItem(REFGUID g, REFPROPVARIANT v) override { return oz->SetItem(g, v); }
    IFACEMETHODIMP DeleteItem(REFGUID g) override { return oz->DeleteItem(g); }
    IFACEMETHODIMP DeleteAllItems() override { return oz->DeleteAllItems(); }
    IFACEMETHODIMP SetUINT32(REFGUID g, UINT32 v) override { return oz->SetUINT32(g, v); }
    IFACEMETHODIMP SetUINT64(REFGUID g, UINT64 v) override { return oz->SetUINT64(g, v); }
    IFACEMETHODIMP SetDouble(REFGUID g, double v) override { return oz->SetDouble(g, v); }
    IFACEMETHODIMP SetGUID(REFGUID g, REFGUID v) override { return oz->SetGUID(g, v); }
    IFACEMETHODIMP SetString(REFGUID g, LPCWSTR v) override { return oz->SetString(g, v); }
    IFACEMETHODIMP SetBlob(REFGUID g, const UINT8* v, UINT32 n) override { return oz->SetBlob(g, v, n); }
    IFACEMETHODIMP SetUnknown(REFGUID g, IUnknown* v) override { return oz->SetUnknown(g, v); }
    IFACEMETHODIMP LockStore() override { return oz->LockStore(); }
    IFACEMETHODIMP UnlockStore() override { return oz->UnlockStore(); }
    IFACEMETHODIMP GetCount(UINT32* n) override { return oz->GetCount(n); }
    IFACEMETHODIMP GetItemByIndex(UINT32 i, GUID* g, PROPVARIANT* v) override { return oz->GetItemByIndex(i, g, v); }
    IFACEMETHODIMP CopyAllItems(IMFAttributes* a) override { return oz->CopyAllItems(a); }
};

class Fabrika : public RuntimeClass<RuntimeClassFlags<ClassicCom>, IClassFactory> {
public:
    IFACEMETHODIMP CreateInstance(IUnknown* dis, REFIID iid, void** c) override {
        if (!c) return E_POINTER;
        *c = nullptr;
        if (dis) return CLASS_E_NOAGGREGATION;
        ComPtr<Etkin> e;
        DENE(MakeAndInitialize<Etkin>(&e));
        return e.CopyTo(iid, c);
    }
    IFACEMETHODIMP LockServer(BOOL) override { return S_OK; }
};

STDAPI DllGetClassObject(REFCLSID clsid, REFIID iid, void** c) {
    if (!c) return E_POINTER;
    *c = nullptr;
    if (clsid != KAMERA_CLSID) return CLASS_E_CLASSNOTAVAILABLE;
    auto f = Make<Fabrika>();
    return f ? f.CopyTo(iid, c) : E_OUTOFMEMORY;
}
STDAPI DllCanUnloadNow() { return Module<InProc>::GetModule().GetObjectCount() ? S_FALSE : S_OK; }
BOOL WINAPI DllMain(HINSTANCE h, DWORD neden, LPVOID) {
    if (neden == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(h);
    return TRUE;
}
