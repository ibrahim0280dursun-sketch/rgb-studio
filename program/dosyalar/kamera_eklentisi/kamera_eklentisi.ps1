# Kamera eklentisini kurar / kaldırır. Yönetici ister; studio/kamera.py çalıştırır.
# DLL Program Files'a konur: onu yükleyen kamera hizmeti kullanıcı klasörünü okuyamaz, yönetici olmayan da değiştiremez.
# -Sonuc: sonucun yazılacağı dosya.
param(
    [Parameter(Mandatory)][ValidateSet("kur", "kaldir")][string]$Adim,
    [string]$Sonuc
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version 2
$Kayit = "HKLM:\SOFTWARE\Classes\CLSID\{5E0B7C4E-93B1-4B0E-8C1D-6F6A2D7E4A11}"      # kamera.h ile aynı
$Klasor = "$env:ProgramFiles\RGB Studio Kamera"

function Stop-Kamera {                      # DLL'i kamera hizmetleri tutar; kamera istenince Windows yeniden başlatır
    foreach ($h in "FrameServer", "FrameServerMonitor") {
        $s = Get-Service $h -ErrorAction SilentlyContinue
        if ($s -and $s.Status -ne "Stopped") { Stop-Service $h -Force -NoWait; $s.WaitForStatus("Stopped", [TimeSpan]::FromSeconds(15)) }
    }
}
function Clear-Dll {                        # yüklü DLL silinemez ve üstüne yazılamaz ama adı değişir: yol hemen boşalır
    if (Test-Path "$Klasor\kamera.dll") {
        Rename-Item "$Klasor\kamera.dll" "$([guid]::NewGuid()).eski"
        try { Stop-Kamera } catch { Write-Host "Kamera hizmeti durmadı: $_" }
    }
    Remove-Item "$Klasor\*.eski" -Force -ErrorAction SilentlyContinue      # hâlâ yüklü olan kalır, sonraki kurma / kaldırma siler
}
$metin, $kod = "tamam", 0
try {
    if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Yönetici izni gerekli" }
    if ($Adim -eq "kur") {
        New-Item -ItemType Directory -Force $Klasor | Out-Null
        Clear-Dll
        [IO.File]::WriteAllBytes("$Klasor\kamera.dll", [IO.File]::ReadAllBytes("$PSScriptRoot\kamera.dll"))      # klasörün izinlerini alsın
        New-Item -Force "$Kayit\InprocServer32" | Out-Null
        Set-Item $Kayit "RGB Studio Kamera"
        Set-Item "$Kayit\InprocServer32" "$Klasor\kamera.dll"
        Set-ItemProperty "$Kayit\InprocServer32" ThreadingModel Both
    } else {
        Clear-Dll
        if (Test-Path $Kayit) { Remove-Item $Kayit -Recurse -Force }
        if (Test-Path $Klasor) { Remove-Item $Klasor -Recurse -Force -ErrorAction SilentlyContinue }
    }
} catch { $metin, $kod = "$_", 1 }
if ($Sonuc) { [IO.File]::WriteAllText($Sonuc, $metin) }
exit $kod
