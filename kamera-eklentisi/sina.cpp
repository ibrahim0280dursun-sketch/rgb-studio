// kamera.dll sınaması: kaynağı Windows'un okuduğu yoldan (Source Reader) iki biçimde okur, paylaşılan bellekteki kareyi arar.
#include "kamera.h"
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <mferror.h>
#include <wrl.h>
#include <cstdio>
#include <cstdlib>
#include <initializer_list>
using namespace Microsoft::WRL;
#define OLSUN(x) do { HRESULT h_ = (x); if (FAILED(h_)) { printf("OLMADI %d: %s -> 0x%08lx\n", __LINE__, #x, h_); exit(1); } } while (0)
#define DOGRU(x) do { if (!(x)) { printf("OLMADI %d: %s\n", __LINE__, #x); exit(1); } } while (0)

static BYTE ilkBayt(IMFSourceReader* o, DWORD boy, BYTE beklenen) {      // en çok 20 kare bekler
    BYTE son = 0;
    for (int i = 0; i < 20; i++) {
        DWORD akis, bayrak; LONGLONG an; ComPtr<IMFSample> s;
        OLSUN(o->ReadSample(static_cast<DWORD>(MF_SOURCE_READER_FIRST_VIDEO_STREAM), 0, &akis, &bayrak, &an, &s));
        DOGRU(!(bayrak & MF_SOURCE_READERF_ERROR));
        if (!s) continue;
        ComPtr<IMFMediaBuffer> b; BYTE* p; DWORD n;
        OLSUN(s->ConvertToContiguousBuffer(&b));
        OLSUN(b->Lock(&p, nullptr, &n));
        DOGRU(n == boy);
        son = p[0];
        OLSUN(b->Unlock());
        if (son == beklenen) break;
    }
    return son;
}

int main() {
    OLSUN(CoInitializeEx(nullptr, COINIT_MULTITHREADED));
    OLSUN(MFStartup(MF_VERSION));
    HMODULE d = LoadLibraryW(L"kamera.dll");
    DOGRU(d);
    auto al = reinterpret_cast<HRESULT(STDAPICALLTYPE*)(REFCLSID, REFIID, void**)>(GetProcAddress(d, "DllGetClassObject"));
    DOGRU(al);
    {
        ComPtr<IClassFactory> f; ComPtr<IUnknown> yok;
        DOGRU(al(GUID_NULL, IID_PPV_ARGS(&yok)) == CLASS_E_CLASSNOTAVAILABLE);
        OLSUN(al(KAMERA_CLSID, IID_PPV_ARGS(&f)));
        for (const GUID& tur : { MFVideoFormat_NV12, MFVideoFormat_YUY2 }) {
            const DWORD boy = tur == MFVideoFormat_NV12 ? NV12_BOY : EN * BOY * 2;
            ComPtr<IMFActivate> e; ComPtr<IMFMediaSource> k; ComPtr<IMFSourceReader> o; ComPtr<IMFMediaType> t;
            OLSUN(f->CreateInstance(nullptr, IID_PPV_ARGS(&e)));
            OLSUN(e->ActivateObject(IID_PPV_ARGS(&k)));
            OLSUN(MFCreateSourceReaderFromMediaSource(k.Get(), nullptr, &o));
            OLSUN(MFCreateMediaType(&t));
            OLSUN(t->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video));
            OLSUN(t->SetGUID(MF_MT_SUBTYPE, tur));
            OLSUN(o->SetCurrentMediaType(static_cast<DWORD>(MF_SOURCE_READER_FIRST_VIDEO_STREAM), nullptr, t.Get()));
            DOGRU(ilkBayt(o.Get(), boy, 16) == 16);                  // henüz kare yok: siyah
            HANDLE h = OpenFileMappingW(FILE_MAP_READ | FILE_MAP_WRITE, FALSE, KAMERA_ADI);
            DOGRU(h);
            auto b = static_cast<Bellek*>(MapViewOfFile(h, FILE_MAP_READ | FILE_MAP_WRITE, 0, 0, sizeof(Bellek)));
            DOGRU(b);
            DOGRU(b->istek != 0);
            memset(b->kare[1], 99, NV12_BOY);
            b->sira = 1;
            DOGRU(ilkBayt(o.Get(), boy, 99) == 99);
            const DWORD bas = GetTickCount();                       // yeni kare yokken hız sınırlı
            for (int i = 0; i < 10; i++) ilkBayt(o.Get(), boy, 99);
            DOGRU(GetTickCount() - bas > 300);
            UnmapViewOfFile(b); CloseHandle(h);
            OLSUN(k->Shutdown());
            DOGRU(k->Stop() == MF_E_SHUTDOWN);
        }
    }
    auto bosalt = reinterpret_cast<HRESULT(STDAPICALLTYPE*)()>(GetProcAddress(d, "DllCanUnloadNow"));
    DOGRU(bosalt && bosalt() == S_OK);                              // hiçbir nesne sızmadı
    MFShutdown();
    puts("tamam");
    return 0;
}
