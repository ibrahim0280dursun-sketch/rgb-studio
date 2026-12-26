// RGB Studio Kamera: DLL ile RGB Studio'nun (studio/kamera.py) ortak düzeni. Belleği DLL açar, kareleri RGB Studio yazar.
#pragma once
#include <windows.h>

// {5E0B7C4E-93B1-4B0E-8C1D-6F6A2D7E4A11}: kamera.py ve kamera_eklentisi.ps1 ile aynı
constexpr CLSID KAMERA_CLSID = { 0x5e0b7c4e, 0x93b1, 0x4b0e, { 0x8c, 0x1d, 0x6f, 0x6a, 0x2d, 0x7e, 0x4a, 0x11 } };
constexpr UINT32 EN = 1280, BOY = 720, NV12_BOY = EN * BOY * 3 / 2, KARE_SAYISI = 3;

#ifndef KAMERA_ADI
#define KAMERA_ADI L"Global\\RGBStudioKamera"
#endif

struct Bellek {
    volatile LONG sira;             // son yazılan karenin numarası; yeri sira % 3. 0: henüz kare yok
    volatile LONG istek;            // DLL'in son kare verdiği an (GetTickCount): RGB Studio izleyen yokken kare çözmez
    BYTE bos[56];
    BYTE kare[KARE_SAYISI][NV12_BOY];
};
static_assert(sizeof(Bellek) == 64 + KARE_SAYISI * NV12_BOY);
