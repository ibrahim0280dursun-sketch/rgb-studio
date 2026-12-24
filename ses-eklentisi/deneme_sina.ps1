# deneme.ps1'in geri alma yollarını sahte kayıt anahtarında sınar: gerçek ses ayarlarına dokunmaz.
$ErrorActionPreference = "Stop"
$kok = "Software\RGBStudioDeneme$PID"
$c1, $c2 = "{11111111-1111-1111-1111-111111111111}", "{22222222-2222-2222-2222-222222222222}"      # eski yuvalı, birleşik yuvalı
$fx, $kip = "{d04e05a6-594b-4fb6-a80d-01af5eed7d1d}", "{d3993a3f-99c2-4402-b5ec-a92a0367664b}"
$adi = "{a45c254e-df1c-4efd-8020-67d146a850e0},2"
$taban, $hata = "HKCU:\$kok\Microsoft\Windows\CurrentVersion", 0
function Sina($ad, $k) { if (-not $k) { $script:hata++; Write-Host "KALDI: $ad" } }
function Adim { & "$PSScriptRoot\deneme.ps1" -Kok $kok @args }
function Dokum { (reg export "HKCU\$kok" "$env:TEMP\rgb_ses_$PID.reg" /y | Out-Null); Get-Content "$env:TEMP\rgb_ses_$PID.reg" -Raw }
function Yuva($c, $no) { (Get-Item "$taban\MMDevices\Audio\Render\$c\FxProperties").GetValue("$fx,$no") }
try {
    New-Item "$taban\Audio" -Force | Out-Null
    foreach ($c in $c1, $c2) {
        New-Item "$taban\MMDevices\Audio\Render\$c\FxProperties" -Force | Out-Null
        New-Item "$taban\MMDevices\Audio\Render\$c\Properties" -Force | Out-Null
        New-ItemProperty "$taban\MMDevices\Audio\Render\$c\Properties" $adi -Value "LC27G5xT" | Out-Null
    }
    $f1, $f2 = "$taban\MMDevices\Audio\Render\$c1\FxProperties", "$taban\MMDevices\Audio\Render\$c2\FxProperties"
    New-ItemProperty $f1 "$fx,5" -Value "{AAAA}" | Out-Null
    New-ItemProperty $f1 "$fx,6" -Value "{BBBB}" | Out-Null
    New-ItemProperty $f1 "$kip,6" -Value @("{K1}", "{K2}") -PropertyType MultiString | Out-Null
    New-ItemProperty $f2 "$fx,14" -Value @("{RTK}") -PropertyType MultiString | Out-Null
    New-Item "HKCU:\$kok\Classes\CLSID" -Force | Out-Null; New-Item "HKCU:\$kok\Classes\AudioEngine\AudioProcessingObjects" -Force | Out-Null
    $ilk = Dokum
    foreach ($y in "efx", "mfx", "sfx", "birlesik") {
        foreach ($c in $c1, $c2) {
            Adim -Adim kur | Out-Null; Adim -Adim tak -Cikis $c -Yontem $y | Out-Null
            Sina "$y takıldı" ((Dokum) -ne $ilk)
            $iki = $false; try { Adim -Adim tak -Cikis $c -Yontem $y | Out-Null } catch { $iki = $true }
            Sina "$y ikinci kez takılmaz" $iki
            if ($y -eq "birlesik" -and $c -eq $c2) { Sina "Realtek yerinde" (((Yuva $c2 14) -join " ") -eq "{RTK} {B6C1F0A2-5D3E-4C77-9A41-7E2D8F3B1C60}") }
            if ($y -eq "birlesik" -and $c -eq $c1) { Sina "eskiler taşındı" (((Yuva $c1 14) -join " ") -like "{BBBB} {B6C1*" -and ((Yuva $c1 13) -join " ") -eq "{AAAA}") }
            Adim -Adim onar | Out-Null
            Sina "$y geri alındı ($c)" ((Dokum) -eq $ilk)
        }
    }
    Adim -Adim kur | Out-Null; Adim -Adim tak -Cikis $c1 -Yontem mfx | Out-Null; Adim -Adim cikar -Cikis $c1 | Out-Null
    Adim -Adim tak -Cikis $c1 -Yontem birlesik | Out-Null; Adim -Adim kur | Out-Null; Adim -Adim onar | Out-Null
    Sina "çıkar, başka yöntemle tak, yine kur, onar" ((Dokum) -eq $ilk)
    Adim -Adim onar | Out-Null
    Sina "boşken onar zararsız" ((Dokum) -eq $ilk)
    # Arada sürücü yuvayı değiştirirse onunki kalır; başka program korumayı zaten kapatmışsa öyle kalır
    Set-ItemProperty "$taban\Audio" DisableProtectedAudioDG 1 -Type DWord
    Adim -Adim kur | Out-Null; Adim -Adim tak -Cikis $c1 -Yontem mfx | Out-Null
    Set-ItemProperty $f1 "$fx,6" "{SURUCU}"
    Adim -Adim onar | Out-Null
    Sina "sürücünün yenisi kaldı" ((Yuva $c1 6) -eq "{SURUCU}")
    Sina "başkasının koruma ayarı kaldı" ((Get-ItemProperty "$taban\Audio").DisableProtectedAudioDG -eq 1)
    # Sürücü bizim de bulunduğumuz listeye ekleme yapar: yalnızca bizimki çıkar
    Adim -Adim kur | Out-Null; Adim -Adim tak -Cikis $c2 -Yontem birlesik | Out-Null
    Set-ItemProperty $f2 "$fx,14" @("{RTK}", "{B6C1F0A2-5D3E-4C77-9A41-7E2D8F3B1C60}", "{YENI}")
    Adim -Adim onar | Out-Null
    Sina "listeden yalnızca bizimki çıktı" (((Yuva $c2 14) -join " ") -eq "{RTK} {YENI}")
    # Geri yazamayacağımız türe ve başka çıkışa hiç dokunulmaz
    Adim -Adim kur | Out-Null
    New-ItemProperty $f2 "$fx,7" -Value ([byte[]](1, 2)) -PropertyType Binary | Out-Null
    $red = $false; try { Adim -Adim tak -Cikis $c2 -Yontem efx | Out-Null } catch { $red = $true }
    Sina "bilinmeyen tür" ($red -and ((Yuva $c2 7) -join " ") -eq "1 2")
    Set-ItemProperty "$taban\MMDevices\Audio\Render\$c2\Properties" $adi "Realtek Digital Output"
    $red = $false; try { Adim -Adim tak -Cikis $c2 -Yontem mfx | Out-Null } catch { $red = $true }
    Sina "başka çıkışa takılmaz" ($red -and $null -eq (Yuva $c2 6))
    Adim -Adim onar | Out-Null
    # Çıkış arada kaybolursa kalanı yine geri alınır
    Remove-ItemProperty "$taban\Audio" DisableProtectedAudioDG
    Adim -Adim kur | Out-Null; Adim -Adim tak -Cikis $c1 -Yontem mfx | Out-Null
    Remove-Item "$taban\MMDevices\Audio\Render\$c1" -Recurse; Adim -Adim onar | Out-Null
    Sina "çıkış yokken onar" ($null -eq (Get-Item "$taban\Audio").GetValue("DisableProtectedAudioDG") -and -not (Test-Path "HKCU:\$kok\RGB Studio Ses"))
} finally {
    Remove-Item "HKCU:\$kok" -Recurse -Force -ErrorAction SilentlyContinue
    Remove-Item "$env:TEMP\rgb_ses_$PID.reg" -ErrorAction SilentlyContinue
}
if ($hata) { Write-Host "$hata denetim kaldı"; exit 1 } else { "Geri alma: bütün denetimler geçti" }
