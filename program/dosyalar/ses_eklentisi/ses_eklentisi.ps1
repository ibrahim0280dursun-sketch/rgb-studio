# Ses eklentisini (ekolayzır) kurar, çıkışlara takar, her şeyi geri alır. Yönetici ister. studio/ses_eklenti.py çalıştırır;
# "Sesi onar.bat" RGB Studio olmadan da geri alır.
# Değişen her kayıt değerinin ilk hâli önce HKLM\SOFTWARE\RGB Studio Ses\Yedek'e yazılır; geri alırken yalnızca bizim
# yazdığımız değerlere dokunulur (bu arada sürücü değiştirdiyse onunki kalır).
#   kur    kurar ya da yeniler, çökme sayacını sıfırlar, verilen çıkışlara takar (ilki takılamazsa hata; -Cikis virgülle ayrılır)
#   cikar  bütün çıkışlardan çıkarır, eklenti kapalı işaretlenir
#   onar   her şeyi eski hâline döndürür
# -Sonuc: sonucun yazılacağı dosya. -Kok: sınama için HKLM\SOFTWARE yerine bir HKCU anahtarı; dosyalara ve ses hizmetine dokunulmaz.
param(
    [Parameter(Mandatory)][ValidateSet("kur", "cikar", "onar")][string]$Adim,
    [string]$Cikis,
    [string]$Sonuc,
    [string]$Kok
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version 2
$Clsid = "{B6C1F0A2-5D3E-4C77-9A41-7E2D8F3B1C60}"           # eklenti.h ile aynı
$Fx, $Kip = "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d}", "{d3993a3f-99c2-4402-b5ec-a92a0367664b}"
$Varsayilan = "{C18E2F7E-933D-4965-B7D1-1EEF228D2AF3}"      # varsayılan ses işleme kipi
$Sinama = $PSBoundParameters.ContainsKey("Kok")
if ($Sinama -and $Kok -notlike "Software\?*") { throw "Sınama anahtarı geçersiz" }
$Taban = if ($Sinama) { [Microsoft.Win32.Registry]::CurrentUser } else { [Microsoft.Win32.RegistryKey]::OpenBaseKey("LocalMachine", "Registry64") }
$On = if ($Sinama) { $Kok } else { "SOFTWARE" }
$Ses, $Bizim = "$On\Microsoft\Windows\CurrentVersion", "$On\RGB Studio Ses"
$YedekYol, $Bekliyor = "$Bizim\Yedek", "$Bizim\Bekliyor"      # Bekliyor: yeniden başlatılana kadar duran (volatile) anahtar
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
function Wait-Hizmet($ad, $durum, $sn = 15) { (Get-Service $ad).WaitForStatus($durum, [TimeSpan]::FromSeconds($sn)) }
# Durdurunca bağlı hizmetler de (Realtek'inki gibi) durur: çalışanlar not edilir, sonunda geri açılır.
$script:Bagli = @()
function Stop-Ses {
    if ($Sinama) { return }
    $script:Bagli = @($script:Bagli) + @("Audiosrv", "AudioEndpointBuilder" | ForEach-Object { (Get-Service $_).DependentServices } |
        Where-Object { $_.Status -eq "Running" -and $_.Name -ne "Audiosrv" } | ForEach-Object { $_.Name }) | Select-Object -Unique
    foreach ($h in "Audiosrv", "AudioEndpointBuilder") { Stop-Service $h -Force -NoWait; Wait-Hizmet $h Stopped }
    Get-Process audiodg -ErrorAction SilentlyContinue | Wait-Process -Timeout 15 -ErrorAction SilentlyContinue       # eklentiyi o tutar
}
function Start-Ses {
    if ($Sinama) { return }
    try {
        foreach ($h in "AudioEndpointBuilder", "Audiosrv") {
            if ((Get-Service $h).Status -eq "StopPending") { Wait-Hizmet $h Stopped 90 }      # geç duran hizmet kapalı kalmasın
            $s = Get-Service $h
            if ($s.Status -eq "Stopped") { $s.Start() }
            Wait-Hizmet $h Running 30
        }
    } catch { throw "Windows'un ses hizmeti başlamadı, ses için bilgisayarı yeniden başlat ($_)" }
    foreach ($h in $script:Bagli) { try { Start-Service $h } catch { Write-Host "Bağlı hizmet başlamadı: $h $_" } }
    $script:Bagli = @()
}

function Get-FxYolu($c) {
    if ($c -notmatch '^\{[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}\}$') { throw "Ses çıkışının kimliği geçersiz" }
    $yol = "$Ses\MMDevices\Audio\Render\$c\FxProperties"
    $k = $Taban.OpenSubKey($yol)
    if (-not $k) { throw "Bu ses çıkışı eklenti desteklemiyor" }
    $k.Close()
    $yol
}
# Sürücünün eklentileri silinmez: birleşik yuvalı çıkışta (Realtek) listenin sonuna eklenir, ötekilerde boş olan 7. yuvaya takılır
function Add-Cikis($c) {
    $yol = Get-FxYolu $c
    $yedi, $liste = (Read-Deger $yol "$Fx,7"), (Read-Deger $yol "$Fx,15")
    if ($liste -or (Read-Deger $yol "$Fx,13") -or (Read-Deger $yol "$Fx,14")) {
        $var = @(if ($liste) { $liste.veri } elseif ($yedi) { $yedi.veri })
        if ($var -notcontains $Clsid) { Update-Deger $yol "$Fx,15" (New-Deger MultiString ($var + $Clsid)) }
    } elseif ($yedi -and $yedi.veri -notcontains $Clsid) { throw "Bu ses çıkışının sürücüsü eklenti yerini kullanıyor, dokunulmadı" }
    else { Update-Deger $yol "$Fx,7" (New-Deger String $Clsid) }
    if (-not (Read-Deger $yol "$Kip,7")) { Update-Deger $yol "$Kip,7" (New-Deger MultiString $Varsayilan) }
}
function Set-Sayac($kapali) {               # durum.bin: deneme, kapali (eklenti.h)
    if ($Sinama -or -not (Test-Path "$Veri\durum.bin")) { return }
    $f = [IO.File]::Open("$Veri\durum.bin", "Open", "Write", "ReadWrite, Delete")
    try { $f.Position = 40; $f.Write([byte[]](0, 0, 0, 0, $kapali, 0, 0, 0), 0, 8) } finally { $f.Close() }
}
# ProgramData'da herkes klasör açabilir: bağlantı ya da başkasının klasörüyse yönetici izniyle içine yazılmaz, içi silinmez
function Test-Veri {
    $k = Get-Item -LiteralPath $Veri -Force
    -not ($k.Attributes -band [IO.FileAttributes]::ReparsePoint) -and
        "$($k.GetAccessControl().GetOwner([Security.Principal.SecurityIdentifier]))" -in "S-1-5-32-544", "S-1-5-18"
}
function New-VeriKlasoru {                  # yönetici ve sistem yazar; kullanıcı, LOCAL SERVICE ve uygulama kutuları okur
    $izin = New-Object Security.AccessControl.DirectorySecurity
    $oku = "BU", "LS", "AC", "S-1-15-2-2" | ForEach-Object { "(A;OICI;0x1200a9;;;$_)" }
    $izin.SetSecurityDescriptorSddlForm("O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)$(-join $oku)")
    [IO.Directory]::CreateDirectory($Veri, $izin) | Out-Null
    if (-not (Test-Veri)) { throw "Bu klasörü RGB Studio açmamış, içine dokunulmadı. Silip yeniden dene: $Veri" }
}
function Install-Dosyalar {
    New-Item -ItemType Directory -Force $Onarim, $Klasor | Out-Null
    New-VeriKlasoru
    if ($PSScriptRoot -ne $Onarim) { Copy-Item -LiteralPath "$PSScriptRoot\ses_eklentisi.ps1", "$PSScriptRoot\Sesi onar.bat" $Onarim -Force }       # önce onarım, sonra eklenti
    $yeni, $eski = "$PSScriptRoot\eklenti.dll", "$Klasor\eklenti.dll"
    if (-not (Test-Path $eski)) { Copy-Item -LiteralPath $yeni $eski }
    elseif ((Get-FileHash -LiteralPath $yeni).Hash -ne (Get-FileHash -LiteralPath $eski).Hash) {      # yüklüyken üstüne yazılamaz
        Stop-Ses
        Copy-Item -LiteralPath $yeni $eski -Force
    }
    # audiodg: LOCAL SERVICE, kısıtlı uygulama kutusu olabilir (S-1-15-2-1 / -2). Ayarı yönetici olmayan RGB Studio da yazar (S-1-5-32-545):
    # yalnızca sayı taşır, eklenti hepsini sınırlar
    foreach ($d in @("durum.bin", "(M)", "(R)"), @("ayar.bin", "(R)", "(R,W)")) {
        $f = "$Veri\$($d[0])"
        if (-not (Test-Path $f)) { [IO.File]::WriteAllBytes($f, [byte[]]::new(4096)) }
        icacls $f /grant "*S-1-5-19:$($d[1])" "*S-1-15-2-1:$($d[1])" "*S-1-15-2-2:$($d[1])" "*S-1-5-32-545:$($d[2])" | Out-Null
        if ($LASTEXITCODE) { throw "Dosyaya izin verilemedi: $f" }
    }
}
function Install-Kayitlar {
    $k = $Taban.CreateSubKey("$($Kayitlar[0])\InprocServer32")
    $k.SetValue("", "$Klasor\eklenti.dll"); $k.SetValue("ThreadingModel", "Both"); $k.Close()
    $k = $Taban.CreateSubKey($Kayitlar[1])
    "FriendlyName", "Copyright" | ForEach-Object { $k.SetValue($_, "RGB Studio Ses") }
    $sayilar = [ordered]@{ MajorVersion = 1; MinorVersion = 0; Flags = 14; MinInputConnections = 1; MaxInputConnections = 1; MinOutputConnections = 1; MaxOutputConnections = 1; MaxInstances = -1; NumAPOInterfaces = 1 }
    $sayilar.Keys | ForEach-Object { $k.SetValue($_, $sayilar[$_], "DWord") }
    $k.SetValue("APOInterface0", "{FD7F2B29-24D0-4B5C-B177-592C39F9CA10}"); $k.Close()        # IAudioProcessingObject
    Update-Deger "$Ses\Audio" "DisableProtectedAudioDG" (New-Deger DWord 1)
}
function Remove-Hepsi {
    $kalan = Undo-Degerler { $true }            # önce kayıtlar: ses hizmeti takılmış olsa da eklenti yuvadan çıkar
    if ($kalan) { throw "$kalan değer geri alınamadı; bilgisayarı yeniden başlatıp yine dene" }
    try { Stop-Ses } catch { Write-Host "Ses hizmeti durmadı: $_" }
    try {
        $Kayitlar | ForEach-Object { $Taban.DeleteSubKeyTree($_, $false) }
        $Taban.DeleteSubKeyTree($Bizim, $false)
        if (-not $Sinama) {
            $Klasor, $(if ((Test-Path $Veri) -and (Test-Veri)) { $Veri }), $(if ($PSScriptRoot -ne $Onarim) { $Onarim }) | Where-Object { $_ -and (Test-Path $_) } | ForEach-Object {
                try { Remove-Item $_ -Recurse -Force } catch { Write-Host "Klasör kullanımda, yeniden başlatınca silinebilir: $_" }
            }
        }
    } finally { try { Start-Ses } catch { Write-Host "Ses hizmeti başlamadı: $_" } }      # silme yarım kalsa da ses dönsün
}

function Invoke-Adim {
    if (-not $Sinama -and -not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Yönetici izni gerekli" }
    switch ($Adim) {
        "kur" {
            $cikislar = @($Cikis -split "," | Where-Object { $_ })
            if (-not $cikislar) { throw "Ses çıkışı verilmedi" }
            $k = $Taban.OpenSubKey($Bizim); $ilk = -not $k; if ($k) { $k.Close() }
            try {
                $Taban.CreateSubKey($Bizim).Close()
                if (-not $Sinama) { Install-Dosyalar }
                Install-Kayitlar
                Add-Cikis $cikislar[0]
                $cikislar | Select-Object -Skip 1 | ForEach-Object { try { Add-Cikis $_ } catch { Write-Host "Atlandı: $_" } }
                Set-Sayac 0
                # Windows ses koruması ayarını açılışta okur. Bu anahtar kapanınca kendiliğinden silinir
                if ($ilk) { $Taban.CreateSubKey($Bekliyor, "ReadWriteSubTree", [Microsoft.Win32.RegistryOptions]::Volatile).Close() }
            } catch {
                $neden = $_
                if ($ilk) { try { Remove-Hepsi } catch { throw "$neden. Geri alma da tamamlanamadı: $_" } } else { Start-Ses }
                throw $neden
            }
            $k = $Taban.OpenSubKey($Bekliyor)
            if ($k) { $k.Close(); Start-Ses } else { try { Stop-Ses } finally { Start-Ses } }
        }
        "cikar" {
            $kalan = Undo-Degerler { $_.yol -like "*\MMDevices\*" }
            Set-Sayac 1
            try { Stop-Ses } finally { Start-Ses }
            if ($kalan) { throw "$kalan değer geri alınamadı" }
        }
        "onar" { Remove-Hepsi; "Eklenti kaldırıldı. Bilgisayarı yeniden başlat: Windows'un ses koruması o zaman açılır, ses gelmediyse o zaman gelir." }
    }
}

$metin, $kod = "", 0
try { Invoke-Adim } catch { $metin, $kod = "$_", 1; Write-Host "OLMADI: $metin" -ForegroundColor Red }
if ($Sonuc) { [IO.File]::WriteAllText($Sonuc, $(if ($kod) { $metin } else { "tamam" })) }
exit $kod
