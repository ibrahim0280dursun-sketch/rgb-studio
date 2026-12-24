# Ses eklentisi denemesi (1. aşama): kurar, bir çıkışa takar, durumunu okur, her şeyi geri alır. Yönetici ister.
# Değişen her kayıt değerinin ilk hâli önce HKLM\SOFTWARE\RGB Studio Ses\Yedek'e yazılır; "onar" yalnızca bizim
# yazdığımız değerleri geri alır (bu arada sürücü değiştirdiyse ona dokunmaz).
# -Kok: sınama için HKLM\SOFTWARE yerine başka bir HKCU anahtarı; o zaman dosyalara ve ses hizmetine dokunulmaz.
param(
    [Parameter(Mandatory)][ValidateSet("kur", "tak", "cikar", "servis", "durum", "onar")][string]$Adim,
    [string]$Cikis,
    [ValidateSet("efx", "mfx", "sfx", "birlesik")][string]$Yontem = "efx",
    [string]$Dll = "$PSScriptRoot\cikti\eklenti.dll",
    [string]$Kok
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version 2
$Clsid = "{B6C1F0A2-5D3E-4C77-9A41-7E2D8F3B1C60}"           # eklenti.h ile aynı
$Fx, $Kip = "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d}", "{d3993a3f-99c2-4402-b5ec-a92a0367664b}"
$Varsayilan = "{C18E2F7E-933D-4965-B7D1-1EEF228D2AF3}"      # varsayılan ses işleme kipi
$Cihaz = "LC27G5xT"         # 1. aşama yalnızca sesi kullanılmayan bu monitöre takılır
$Sinama = $PSBoundParameters.ContainsKey("Kok")
if ($Sinama -and $Kok -notlike "Software\?*") { throw "Sınama anahtarı geçersiz" }
$Taban = if ($Sinama) { [Microsoft.Win32.Registry]::CurrentUser } else { [Microsoft.Win32.RegistryKey]::OpenBaseKey("LocalMachine", "Registry64") }
$On = if ($Sinama) { $Kok } else { "SOFTWARE" }
$Ses, $YedekYol = "$On\Microsoft\Windows\CurrentVersion", "$On\RGB Studio Ses\Yedek"
$Kayitlar = "$On\Classes\CLSID\$Clsid", "$On\Classes\AudioEngine\AudioProcessingObjects\$Clsid"
$Klasor, $Veri = "$env:ProgramFiles\RGB Studio Ses", "$env:ProgramData\RGB Studio Ses"
$Onarim = "$env:ProgramFiles\RGB Studio Ses Onarim"          # "Sesi onar" kopyası: proje klasörü değişse de yerinde kalır

function Read-Deger($yol, $ad) {
    $k = $Taban.OpenSubKey($yol)
    if (-not $k) { return $null }
    try {
        if ($k.GetValueNames() -notcontains $ad) { return $null }
        [pscustomobject]@{ tur = "$($k.GetValueKind($ad))"; veri = @($k.GetValue($ad, $null, "DoNotExpandEnvironmentNames")) }
    } finally { $k.Close() }
}
function Set-Deger($yol, $ad, $deger) {     # $null: değeri siler. Yalnızca SetValue hakkı istenir: ses anahtarlarında yöneticinin fazlası yok
    $k = $Taban.OpenSubKey($yol, "ReadWriteSubTree", [System.Security.AccessControl.RegistryRights]"SetValue, QueryValues")
    if (-not $k) { throw "Kayıt anahtarı yok: $yol" }
    try {
        if ($null -eq $deger) { $k.DeleteValue($ad, $false); return }
        $v = switch ($deger.tur) {
            "MultiString" { , [string[]]$deger.veri }
            "DWord" { [int]$deger.veri[0] }
            "String" { [string]$deger.veri[0] }
            default { throw "Desteklenmeyen kayıt türü: $($deger.tur)" }
        }
        $k.SetValue($ad, $v, $deger.tur)
    } finally { $k.Close() }
}
function Test-Ayni($a, $b) { (ConvertTo-Json $a -Compress -Depth 4) -eq (ConvertTo-Json $b -Compress -Depth 4) }
function New-Deger($tur, $veri) { [pscustomobject]@{ tur = $tur; veri = @($veri) } }

function Get-Yedek {
    $k = $Taban.OpenSubKey($YedekYol)
    if (-not $k) { return }
    try { $k.GetValueNames() | Sort-Object { [int]$_ } | ForEach-Object { $y = ConvertFrom-Json $k.GetValue($_); $y | Add-Member no $_ -PassThru } } finally { $k.Close() }
}
function Save-Yedek($no, $yol, $ad, $ilk, $bizim) {
    $k = $Taban.CreateSubKey($YedekYol)
    try { $k.SetValue("$no", (ConvertTo-Json ([ordered]@{ yol = $yol; ad = $ad; ilk = $ilk; bizim = $bizim }) -Compress -Depth 5)); $k.Flush() } finally { $k.Close() }
}
function Update-Deger($yol, $ad, $yeni) {   # önce yedek, sonra değişiklik
    $simdi = Read-Deger $yol $ad
    if ($simdi -and (Test-Ayni $simdi $yeni)) { return }        # zaten böyle: başkasınınsa geri alırken dokunulmaz
    if ($simdi -and $simdi.tur -notin "String", "MultiString", "DWord") { throw "Geri yazılamayacak kayıt türü ($($simdi.tur)), dokunulmadı: $yol $ad" }
    $hepsi = @(Get-Yedek)
    $eski = $hepsi | Where-Object { $_.yol -eq $yol -and $_.ad -eq $ad }
    if ($eski -and (Test-Ayni $simdi $eski.bizim)) { Save-Yedek $eski.no $yol $ad $eski.ilk $yeni }
    elseif ($eski) { Save-Yedek $eski.no $yol $ad $simdi $yeni }       # arada başkası değiştirmiş: ilk hâl artık onunki
    else { Save-Yedek (1 + ($hepsi | ForEach-Object { [int]$_.no } | Measure-Object -Maximum).Maximum) $yol $ad $simdi $yeni }
    Set-Deger $yol $ad $yeni
}
function Undo-Degerler([scriptblock]$hangi) {       # dönüş: geri alınamayan sayısı
    $kalan = 0
    $liste = @(Get-Yedek | Where-Object $hangi)
    [array]::Reverse($liste)
    foreach ($y in $liste) {
        try {
            $simdi = Read-Deger $y.yol $y.ad
            if (Test-Ayni $simdi $y.bizim) {
                if ($Taban.OpenSubKey($y.yol)) { Set-Deger $y.yol $y.ad $y.ilk }
            } elseif ($simdi -and $simdi.veri -contains $Clsid) {      # sürücü listeyi değiştirmiş: yalnızca bizimki çıkar
                $gerisi = @($simdi.veri | Where-Object { $_ -ne $Clsid })
                Set-Deger $y.yol $y.ad $(if ($gerisi.Count) { New-Deger $simdi.tur $gerisi } else { $y.ilk })
            } elseif (-not (Test-Ayni $simdi $y.ilk)) { Write-Host "Başkası değiştirmiş, dokunulmadı: $($y.yol) $($y.ad)" }
            $k = $Taban.OpenSubKey($YedekYol, $true); try { $k.DeleteValue($y.no) } finally { $k.Close() }
        } catch { $kalan++; Write-Host "GERİ ALINAMADI: $($y.yol) $($y.ad): $_" -ForegroundColor Red }
    }
    $kalan
}

# AudioEndpointBuilder yuvaları önbellekte tutar: ikisi de yeniden başlamalı. Takılan hizmet beklenmez, hata verir.
function Wait-Hizmet($ad, $durum) { (Get-Service $ad).WaitForStatus($durum, [TimeSpan]::FromSeconds(15)) }
function Stop-Ses { if (-not $Sinama) { foreach ($h in "Audiosrv", "AudioEndpointBuilder") { Stop-Service $h -Force -NoWait; Wait-Hizmet $h Stopped } } }
function Start-Ses {
    if ($Sinama) { return }
    foreach ($h in "AudioEndpointBuilder", "Audiosrv") { if ((Get-Service $h).Status -eq "StopPending") { Wait-Hizmet $h Stopped }; $s = Get-Service $h; if ($s.Status -eq "Stopped") { $s.Start() }; Wait-Hizmet $h Running }
}

function Get-FxYolu {
    if ($Cikis -notmatch '^\{[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\}$') { throw "Çıkışın kimliği geçersiz" }
    $yol = "$Ses\MMDevices\Audio\Render\$Cikis\FxProperties"
    $k = $Taban.OpenSubKey($yol)
    if (-not $k) { throw "Bu çıkışın eklenti anahtarı yok" }
    $k.Close()
    $yol
}

if (-not $Sinama -and $Adim -ne "durum" -and -not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Yönetici olarak çalıştırılmalı" }

switch ($Adim) {
    "kur" {
        if (-not $Sinama) {
            if (-not (Test-Path $Dll)) { throw "Eklenti yok: $Dll" }
            New-Item -ItemType Directory -Force $Klasor, $Veri | Out-Null
            New-Item -ItemType Directory -Force $Onarim | Out-Null
            Copy-Item "$PSScriptRoot\deneme.ps1", "$PSScriptRoot\Sesi onar.bat" $Onarim -Force       # önce onarım, sonra eklenti
            Copy-Item $Dll "$Klasor\eklenti.dll" -Force
            if (-not (Test-Path "$Veri\durum.bin")) { [IO.File]::WriteAllBytes("$Veri\durum.bin", [byte[]]::new(4096)) }
            # audiodg: LOCAL SERVICE, kısıtlı uygulama kutusu olabilir (S-1-15-2-1 / -2)
            icacls "$Veri\durum.bin" /grant "*S-1-5-19:(M)" "*S-1-15-2-1:(M)" "*S-1-15-2-2:(M)" | Out-Null
            if ($LASTEXITCODE) { throw "Durum dosyasına izin verilemedi" }
        }
        $k = $Taban.CreateSubKey("$($Kayitlar[0])\InprocServer32")
        $k.SetValue("", "$Klasor\eklenti.dll"); $k.SetValue("ThreadingModel", "Both"); $k.Close()
        $k = $Taban.CreateSubKey($Kayitlar[1])
        "FriendlyName", "Copyright" | ForEach-Object { $k.SetValue($_, "RGB Studio Ses") }
        $sayilar = [ordered]@{ MajorVersion = 1; MinorVersion = 0; Flags = 14; MinInputConnections = 1; MaxInputConnections = 1; MinOutputConnections = 1; MaxOutputConnections = 1; MaxInstances = -1; NumAPOInterfaces = 1 }
        $sayilar.Keys | ForEach-Object { $k.SetValue($_, $sayilar[$_], "DWord") }
        $k.SetValue("APOInterface0", "{FD7F2B29-24D0-4B5C-B177-592C39F9CA10}"); $k.Close()        # IAudioProcessingObject
        Update-Deger "$Ses\Audio" "DisableProtectedAudioDG" (New-Deger DWord 1)
        "Kuruldu. Ses koruması ayarı bilgisayar yeniden başlayınca geçerli olur."
    }
    "tak" {
        $yol = Get-FxYolu
        $ad = Read-Deger ($yol -replace "FxProperties$", "Properties") "{a45c254e-df1c-4efd-8020-67d146a850e0},2"
        if (-not $ad -or $ad.veri[0] -ne $Cihaz) { throw "Bu deneme yalnızca $Cihaz çıkışına takılır" }
        if (@(Get-Yedek | Where-Object { $_.yol -eq $yol }).Count) { throw "Önce çıkar: bu çıkış zaten değiştirilmiş" }
        if (-not $Taban.OpenSubKey($Kayitlar[0])) { throw "Önce kur" }
        if ($Yontem -eq "birlesik") {               # birleşik yuvada sürücünün eklentisi de kalır, bizimki arkasına
            foreach ($c in @(13, 5), @(14, 6)) {
                $var = Read-Deger $yol "$Fx,$($c[0])"
                if (-not $var) { $var = Read-Deger $yol "$Fx,$($c[1])" }
                $liste = @(if ($var) { $var.veri }) + @(if ($c[0] -eq 14) { $Clsid })
                if ($liste.Count) { Update-Deger $yol "$Fx,$($c[0])" (New-Deger MultiString $liste) }
            }
        } else {
            $no = @{ sfx = 5; mfx = 6; efx = 7 }[$Yontem]
            Update-Deger $yol "$Fx,$no" (New-Deger String $Clsid)
            Update-Deger $yol "$Kip,$no" (New-Deger MultiString $Varsayilan)
        }
        "Takıldı ($Yontem)."
    }
    "cikar" { $yol = Get-FxYolu; if (Undo-Degerler { $_.yol -eq $yol }) { throw "Çıkarma tamamlanamadı" }; "Çıkarıldı." }
    "servis" { try { Stop-Ses } finally { Start-Ses }; "Ses hizmeti yeniden başladı." }
    "durum" {
        $d = Read-Deger "$Ses\Audio" "DisableProtectedAudioDG"
        "Ses koruması: $(if ($d -and $d.veri[0] -eq 1) { "kapalı" } else { "açık" })"
        "Yedekteki değer: $(@(Get-Yedek).Count)"
        if (-not $Sinama -and (Test-Path "$Veri\durum.bin")) {
            $f = [IO.File]::Open("$Veri\durum.bin", "Open", "Read", "ReadWrite, Delete")
            try { $b = [byte[]]::new(56); [void]$f.Read($b, 0, 56) } finally { $f.Close() }
            "surec yuklenen kurulan hazirlanan kilitlenen hiz kanal blok sesli son deneme kapali hata kimliksiz" -split " " | ForEach-Object { $i = 0 } { "{0,-11}{1}" -f $_, [BitConverter]::ToInt32($b, 4 * $i++) }
            "Yüklü olduğu süreçler:"; tasklist /m eklenti.dll        # yönetici değilken görünmeyebilir
        }
    }
    "onar" {
        $kalan = Undo-Degerler { $true }            # önce kayıtlar: ses hizmeti takılmış olsa da eklenti yuvadan çıkar
        if ($kalan) { throw "$kalan değer geri alınamadı; bilgisayarı yeniden başlatıp yine dene" }
        try { Stop-Ses } catch { Write-Host "Ses hizmeti durmadı: $_" }
        try {
            $Kayitlar | ForEach-Object { $Taban.DeleteSubKeyTree($_, $false) }
            $Taban.DeleteSubKeyTree("$On\RGB Studio Ses", $false)
            if (-not $Sinama) {
                $Klasor, $Veri, $(if ($PSScriptRoot -ne $Onarim) { $Onarim }) | Where-Object { $_ -and (Test-Path $_) } | ForEach-Object {
                    try { Remove-Item $_ -Recurse -Force } catch { Write-Host "Klasör kullanımda, yeniden başlatınca silinebilir: $_" }
                }
            }
        } finally { try { Start-Ses } catch { Write-Host "Ses hizmeti başlamadı: $_" } }      # silme yarım kalsa da ses dönsün
        "Kayıtlar eski hâline döndü. Bilgisayarı yeniden başlat: ses koruması o zaman açılır, ses gelmediyse o zaman gelir."
    }
}
