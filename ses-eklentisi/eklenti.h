// Eklenti ile sınaması arasında ortak: kimlik ve durum dosyasının düzeni (deneme.ps1 aynı sırayla okur).
#pragma once
#include <windows.h>

// {B6C1F0A2-5D3E-4C77-9A41-7E2D8F3B1C60}
static const CLSID EKLENTI_CLSID = {0xb6c1f0a2, 0x5d3e, 0x4c77, {0x9a, 0x41, 0x7e, 0x2d, 0x8f, 0x3b, 0x1c, 0x60}};
#define EKLENTI_ADI L"RGB Studio Ses"
#ifndef DURUM_YOLU
#define DURUM_YOLU L"C:\\ProgramData\\RGB Studio Ses\\durum.bin"
#endif

struct Durum {
    LONG surec, yuklenen, kurulan, hazirlanan, kilitlenen, hiz, kanal, blok, sesli;
    DWORD son;          // son bloğun GetTickCount değeri
};
