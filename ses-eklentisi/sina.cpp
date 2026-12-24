// Eklentiyi audiodg olmadan sınar: COM birleştirme, biçim, kilit ve sesin aynen geçmesi. Ses aygıtına dokunmaz.
#include "eklenti.h"
#include <mmreg.h>
#include <audioenginebaseapo.h>
#include <cstdio>
#include <cstring>

static int hata = 0;
#define BAK(k) do { if (!(k)) { ++hata; printf("KALDI satir %d: %s\n", __LINE__, #k); } } while (0)

struct Tur final : IAudioMediaType {        // yığında durur, sayacı yalnızca denetim için
    UNCOMPRESSEDAUDIOFORMAT f{}; LONG n = 1;
    Tur(DWORD tur, DWORD bayt, DWORD kanal, float hiz) {
        f.guidFormatType = {tur, 0x0000, 0x0010, {0x80, 0x00, 0x00, 0xaa, 0x00, 0x38, 0x9b, 0x71}};
        f.dwSamplesPerFrame = kanal; f.dwBytesPerSampleContainer = bayt; f.dwValidBitsPerSample = bayt * 8; f.fFramesPerSecond = hiz;
    }
    STDMETHODIMP QueryInterface(REFIID, void**) override { return E_NOINTERFACE; }
    STDMETHODIMP_(ULONG) AddRef() override { return ++n; }
    STDMETHODIMP_(ULONG) Release() override { return --n; }
    STDMETHODIMP IsCompressedFormat(BOOL* b) override { *b = FALSE; return S_OK; }
    STDMETHODIMP IsEqual(IAudioMediaType*, DWORD*) override { return E_NOTIMPL; }
    STDMETHODIMP_(const WAVEFORMATEX*) GetAudioFormat() override { return nullptr; }
    STDMETHODIMP GetUncompressedAudioFormat(UNCOMPRESSEDAUDIOFORMAT* p) override { *p = f; return S_OK; }
};

struct Dis final : IUnknown {               // audiodg'nin sarmalayıcısı gibi: eklentiyi içine alır
    IUnknown* ic = nullptr; LONG n = 1; int derinlik = 0;
    STDMETHODIMP QueryInterface(REFIID iid, void** pp) override {
        if (iid == __uuidof(IUnknown)) { *pp = this; AddRef(); return S_OK; }
        if (++derinlik > 5) { printf("KALDI: sonsuz QueryInterface\n"); ExitProcess(1); }
        HRESULT h = ic->QueryInterface(iid, pp);
        --derinlik;
        return h;
    }
    STDMETHODIMP_(ULONG) AddRef() override { return ++n; }
    STDMETHODIMP_(ULONG) Release() override { return --n; }
};

int main() {
    if (HANDLE d = CreateFileW(DURUM_YOLU, GENERIC_WRITE, 0, nullptr, CREATE_ALWAYS, 0, nullptr); d != INVALID_HANDLE_VALUE) {
        char bos[4096] = {}; DWORD y;
        WriteFile(d, bos, sizeof bos, &y, nullptr);
        CloseHandle(d);
    }
    HMODULE m = LoadLibraryW(L"eklenti.dll");
    BAK(m);
    if (!m) return 1;
    auto al = reinterpret_cast<HRESULT(STDAPICALLTYPE*)(REFCLSID, REFIID, void**)>(GetProcAddress(m, "DllGetClassObject"));
    auto bosal = reinterpret_cast<HRESULT(STDAPICALLTYPE*)()>(GetProcAddress(m, "DllCanUnloadNow"));
    BAK(al && bosal);
    IClassFactory* fab = nullptr;
    BAK(al(__uuidof(IUnknown), __uuidof(IClassFactory), (void**)&fab) == CLASS_E_CLASSNOTAVAILABLE);
    BAK(al(EKLENTI_CLSID, __uuidof(IClassFactory), (void**)&fab) == S_OK);

    const IID iidler[] = {__uuidof(IAudioProcessingObject), __uuidof(IAudioProcessingObjectRT),
                          __uuidof(IAudioProcessingObjectConfiguration), __uuidof(IAudioSystemEffects)};
    // Birleştirme: her arayüzün IUnknown'u dıştaki, sayaç dıştakinde
    {
        Dis dis; void* p = nullptr;
        BAK(fab->CreateInstance(&dis, __uuidof(IAudioProcessingObject), &p) == CLASS_E_NOAGGREGATION && !p);
        BAK(fab->CreateInstance(&dis, __uuidof(IUnknown), (void**)&dis.ic) == S_OK && dis.ic != &dis && dis.n == 1);
        for (auto& iid : iidler) {
            IUnknown *u = nullptr, *k = nullptr, *t = nullptr;
            BAK(dis.QueryInterface(iid, (void**)&u) == S_OK && dis.n == 2);
            BAK(u->QueryInterface(__uuidof(IUnknown), (void**)&k) == S_OK && k == &dis);
            for (auto& j : iidler) { BAK(u->QueryInterface(j, (void**)&t) == S_OK); t->Release(); }
            BAK(u->QueryInterface(__uuidof(IClassFactory), (void**)&t) == E_NOINTERFACE && !t);
            k->Release(); u->Release();
            BAK(dis.n == 1);
        }
        BAK(bosal() == S_FALSE);
        BAK(dis.ic->Release() == 0);
        BAK(bosal() == S_FALSE);        // fabrika hâlâ elimizde
    }
    // Tek başına
    IAudioProcessingObject* apo = nullptr; IAudioProcessingObjectRT* rt = nullptr; IAudioProcessingObjectConfiguration* ay = nullptr;
    BAK(fab->CreateInstance(nullptr, iidler[0], (void**)&apo) == S_OK);
    BAK(apo->QueryInterface(iidler[1], (void**)&rt) == S_OK && apo->QueryInterface(iidler[2], (void**)&ay) == S_OK);
    APO_REG_PROPERTIES* oz = nullptr;
    BAK(apo->GetRegistrationProperties(&oz) == S_OK && oz->clsid == EKLENTI_CLSID && oz->iidAPOInterfaceList[0] == iidler[0] && oz->Flags == APO_FLAG_DEFAULT);
    CoTaskMemFree(oz);

    Tur f48(3, 4, 2, 48000), f44(3, 4, 2, 44100), f8(3, 4, 8, 48000), pcm(1, 2, 2, 48000), *hepsi[] = {&f48, &f44, &f8, &pcm};
    IAudioMediaType* o = nullptr;
    BAK(apo->IsInputFormatSupported(nullptr, &f44, &o) == S_OK && o == &f44); o->Release();
    BAK(apo->IsInputFormatSupported(&f48, &f48, &o) == S_OK && o == &f48); o->Release();
    BAK(apo->IsOutputFormatSupported(&f48, &f8, &o) == S_FALSE && o == &f48); o->Release();
    BAK(apo->IsInputFormatSupported(&f48, &pcm, &o) == S_FALSE && o == &f48); o->Release();
    BAK(FAILED(apo->IsInputFormatSupported(nullptr, &pcm, &o)) && !o);

    alignas(16) float a[960 * 2], b[960 * 2];
    APO_CONNECTION_DESCRIPTOR dg{}, dc{}, *pdg = &dg, *pdc = &dc;
    dg.Type = dc.Type = APO_CONNECTION_BUFFER_TYPE_EXTERNAL; dg.pBuffer = (UINT_PTR)a; dc.pBuffer = (UINT_PTR)b;
    dg.u32MaxFrameCount = dc.u32MaxFrameCount = 960; dg.pFormat = dc.pFormat = &f48;
    dg.u32Signature = dc.u32Signature = APO_CONNECTION_DESCRIPTOR_SIGNATURE;
    BAK(FAILED(ay->LockForProcess(1, &pdg, 1, &pdc)));      // Initialize'dan önce
    BAK(apo->Initialize(0, nullptr) == S_OK && FAILED(apo->Initialize(0, nullptr)));
    dc.pFormat = &f44; BAK(FAILED(ay->LockForProcess(1, &pdg, 1, &pdc))); dc.pFormat = &f48;
    BAK(ay->LockForProcess(1, &pdg, 1, &pdc) == S_OK && FAILED(ay->LockForProcess(1, &pdg, 1, &pdc)));

    APO_CONNECTION_PROPERTY g{}, c{}, *pg = &g, *pc = &c;
    g.pBuffer = (UINT_PTR)a; c.pBuffer = (UINT_PTR)b; g.u32ValidFrameCount = 480; g.u32BufferFlags = BUFFER_VALID;
    g.u32Signature = c.u32Signature = APO_CONNECTION_PROPERTY_SIGNATURE;
    for (int i = 0; i < 960 * 2; i++) { a[i] = (float)i * .001f - .5f; b[i] = 7; }
    rt->APOProcess(1, &pg, 1, &pc);
    BAK(!memcmp(a, b, 480 * 8) && b[960] == 7 && c.u32ValidFrameCount == 480 && c.u32BufferFlags == BUFFER_VALID);
    g.u32ValidFrameCount = 5000;                            // kilitlenenden büyük: tampon taşmaz
    rt->APOProcess(1, &pg, 1, &pc);
    BAK(c.u32ValidFrameCount == 960 && !memcmp(a, b, sizeof a));
    g.u32ValidFrameCount = 480;
    for (float& x : b) x = 7;
    g.u32BufferFlags = BUFFER_SILENT;
    rt->APOProcess(1, &pg, 1, &pc);
    BAK(b[0] == 0 && b[959] == 0 && b[960] == 7 && c.u32BufferFlags == BUFFER_SILENT);
    g.u32BufferFlags = BUFFER_VALID; c.pBuffer = g.pBuffer;     // yerinde
    rt->APOProcess(1, &pg, 1, &pc);
    BAK(a[0] == -.5f && c.u32BufferFlags == BUFFER_VALID);
    BAK(ay->UnlockForProcess() == S_OK && FAILED(ay->UnlockForProcess()));

    Durum d{}; DWORD y = 0;
    HANDLE dos = CreateFileW(DURUM_YOLU, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, nullptr, OPEN_EXISTING, 0, nullptr);
    BAK(dos != INVALID_HANDLE_VALUE && ReadFile(dos, &d, sizeof d, &y, nullptr) && y == sizeof d);
    CloseHandle(dos);
    BAK(d.yuklenen == 1 && d.kurulan == 2 && d.hazirlanan == 1 && d.kilitlenen == 1 && d.blok == 4 && d.sesli == 3 && d.hiz == 48000 && d.kanal == 2);
    BAK(d.surec == (LONG)GetCurrentProcessId());

    rt->Release(); ay->Release();
    BAK(apo->Release() == 0);
    for (auto* t : hepsi) BAK(t->n == 1);       // biçim başvuruları sızmıyor
    fab->Release();
    BAK(bosal() == S_OK);
    BAK(FreeLibrary(m));
    printf(hata ? "%d denetim kaldi\n" : "Eklenti: butun denetimler gecti\n", hata);
    return hata != 0;
}
