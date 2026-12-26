// Eklenti, sınaması ve RGB Studio arasında ortak: kimlik ile iki dosyanın düzeni (studio/ses_eklenti.py aynı düzenle okur ve yazar).
#pragma once
#include <windows.h>

// {B6C1F0A2-5D3E-4C77-9A41-7E2D8F3B1C60}
static const CLSID EKLENTI_CLSID = {0xb6c1f0a2, 0x5d3e, 0x4c77, {0x9a, 0x41, 0x7e, 0x2d, 0x8f, 0x3b, 0x1c, 0x60}};
#define EKLENTI_ADI L"RGB Studio Ses"
#ifndef DURUM_YOLU
#define DURUM_YOLU L"C:\\ProgramData\\RGB Studio Ses\\durum.bin"
#endif
#ifndef AYAR_YOLU
#define AYAR_YOLU L"C:\\ProgramData\\RGB Studio Ses\\ayar.bin"
#endif

// Eklentinin yazdığı dosya
struct Durum {
    LONG surec, yuklenen, kurulan, hazirlanan, kilitlenen, hiz, kanal, blok, sesli;
    DWORD son;          // son bloğun GetTickCount değeri
    LONG deneme;        // yarım kalan başlangıç sayısı (çökme sayacı)
    LONG kapali;        // 1: üst üste çöktü, ses olduğu gibi geçiyor; RGB Studio ikisini 0 yapıp ses hizmetini yeniden başlatınca yine dener
    LONG hata;          // ses işlerken yakalanan hata sayısı
    LONG kimliksiz;     // hangi çıkışta olduğunu öğrenemeyen nesneler
};

// RGB Studio'nun yazdığı dosya. Eklenti yalnızca okur ve her değeri sınırlar. Yazma kuralları:
// - Yerinde yazılır (eşleme ya da "r+b"): yeni dosyayla değiştirilirse eklenti eskisine bağlı kalır.
// - s = dosyadaki sira | 1; sira = s, sonra içerik, en son sira = s + 1. Sayı hep dosyadakinden sürer: yarıda kalmış
//   yazmadan sonra da doğru olur, aynı sayıya dönülürse değişiklik görülmez.
// - İki dosya da eklenti yüklenmeden tam boyda ve ses hizmetinin izinleriyle durmalı: yalnızca yüklenirken eşlenir.
constexpr LONG AYAR_IMZA = 0x31455352;      // "RSE1"
struct AyarCikis {
    GUID cikis;         // çıkışın kimliğindeki ikinci {…}
    float bant[10];     // 14.49 ve öncesinin eklentisi okur: ana bantlar, dB, -12..12
    LONG yukselt;       // yine eski eklenti için
    LONG acik;
};
struct Ayar {
    LONG imza, sira, adet;
    LONG ara;           // 1: araBant dolu (eski eklenti için)
    AyarCikis cikislar[16];
    float araBant[16][9];       // eski eklenti için: aynı sıradaki çıkışın ara bantları; buradan sonrasını okumaz
    LONG yeni;                  // 1: aşağısı dolu (14.49 ve öncesi RGB Studio yazmaz)
    float guc[16];              // aynı sıradaki çıkışın ses gücü, dB, -12..12
    float suzgec[16][19];       // süzgeç kazançları, dB, -24..24 (ekolayzir.filtre)
};
static_assert(sizeof(AyarCikis) == 64 && sizeof(Ayar) == 1040 + 576 + 4 + 64 + 1216);
