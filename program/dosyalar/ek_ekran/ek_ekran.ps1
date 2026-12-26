# Ek ekranın sürücüsünü kurar / kaldırır. Yönetici ister; studio/ek_ekran.py çalıştırır.
# Sürücü kapalı bırakılır: RGB Studio telefon bağlanınca açar. Ayar klasörü Program Files'ta: yönetici olmayan değiştiremez.
# -Sonuc: sonucun yazılacağı dosya.
param(
    [Parameter(Mandatory)][ValidateSet("kur", "kaldir")][string]$Adim,
    [string]$Sonuc
)
$ErrorActionPreference = "Stop"
Set-StrictMode -Version 2
$Klasor = "$env:ProgramFiles\RGB Studio Ekran"
$Kayit = "HKLM:\SOFTWARE\MikeTheTech\VirtualDisplayDriver"      # sürücü ayar klasörünü buradan okur (VDDPATH)
$Kimlik = "Root\MttVDD"

function Get-Aygit { @(Get-PnpDevice -Class Display -ErrorAction SilentlyContinue | Where-Object { $_.HardwareID -contains $Kimlik }) }

function Remove-Hepsi {
    foreach ($a in Get-Aygit) {
        $inf = (Get-PnpDeviceProperty -InstanceId $a.InstanceId -KeyName DEVPKEY_Device_DriverInfPath -ErrorAction SilentlyContinue).Data
        pnputil /remove-device $a.InstanceId | Out-Null
        if ($LASTEXITCODE -and $LASTEXITCODE -ne 3010) { throw "Sürücü kaldırılamadı ($LASTEXITCODE)" }
        if ($inf -match '^oem\d+\.inf$') { pnputil /delete-driver $inf | Out-Null }
    }
    if (Test-Path $Kayit) { Remove-Item $Kayit -Recurse -Force }
    if (Test-Path $Klasor) { Remove-Item $Klasor -Recurse -Force }
}

Add-Type -TypeDefinition @'
using System; using System.Text; using System.ComponentModel; using System.Runtime.InteropServices;
public static class EkEkran {
  [StructLayout(LayoutKind.Sequential)] struct D { public int cb; public Guid g; public uint inst; public IntPtr r; }
  [DllImport("setupapi.dll", SetLastError=true)] static extern IntPtr SetupDiCreateDeviceInfoList(ref Guid g, IntPtr w);
  [DllImport("setupapi.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool SetupDiCreateDeviceInfoW(IntPtr h, string ad, ref Guid g, string acik, IntPtr w, uint f, ref D d);
  [DllImport("setupapi.dll", SetLastError=true)] static extern bool SetupDiSetDeviceRegistryPropertyW(IntPtr h, ref D d, uint p, byte[] b, uint n);
  [DllImport("setupapi.dll", SetLastError=true)] static extern bool SetupDiCallClassInstaller(uint f, IntPtr h, ref D d);
  [DllImport("setupapi.dll", SetLastError=true)] static extern bool SetupDiDestroyDeviceInfoList(IntPtr h);
  [DllImport("newdev.dll", SetLastError=true, CharSet=CharSet.Unicode)] static extern bool UpdateDriverForPlugAndPlayDevicesW(IntPtr w, string id, string inf, uint f, out bool yeniden);
  static void K(bool ok) { if (!ok) throw new Win32Exception(Marshal.GetLastWin32Error()); }
  public static void Aygit(string id) {
    Guid g = new Guid("4D36E968-E325-11CE-BFC1-08002BE10318");      // ekran bağdaştırıcısı
    IntPtr h = SetupDiCreateDeviceInfoList(ref g, IntPtr.Zero);
    if (h == new IntPtr(-1)) throw new Win32Exception(Marshal.GetLastWin32Error());
    try {
      D d = new D(); d.cb = Marshal.SizeOf(typeof(D));
      K(SetupDiCreateDeviceInfoW(h, "Display", ref g, null, IntPtr.Zero, 1, ref d));      // DICD_GENERATE_ID
      byte[] b = Encoding.Unicode.GetBytes(id + "\0\0");
      K(SetupDiSetDeviceRegistryPropertyW(h, ref d, 1, b, (uint)b.Length));               // SPDRP_HARDWAREID
      K(SetupDiCallClassInstaller(0x19, h, ref d));                                       // DIF_REGISTERDEVICE
    } finally { SetupDiDestroyDeviceInfoList(h); }
  }
  public static void Surucu(string id, string inf) { bool y; K(UpdateDriverForPlugAndPlayDevicesW(IntPtr.Zero, id, inf, 0, out y)); }
}
'@

$metin, $kod, $basladi = "tamam", 0, $false
try {
    if (-not ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole("Administrators")) { throw "Yönetici izni gerekli" }
    $bizim = Test-Path "$Klasor\aygit.txt"
    if ($Adim -eq "kur") {
        if (-not $bizim -and ((Get-Aygit).Count -or (Test-Path $Kayit))) { throw "Virtual Display Driver bu bilgisayarda başka bir programla kurulmuş. Önce onu kaldır." }
        foreach ($d in "MttVDD.cat", "MttVDD.dll") {
            if ((Get-AuthenticodeSignature "$PSScriptRoot\$d").Status -ne "Valid") { throw "Sürücünün imzası geçersiz: $d" }
        }
        $basladi = $true
        Remove-Hepsi
        New-Item -ItemType Directory -Force $Klasor | Out-Null
        [IO.File]::WriteAllText("$Klasor\vdd_settings.xml", "<?xml version='1.0' encoding='utf-8'?><vdd_settings><monitors><count>1</count></monitors><gpu><friendlyname>default</friendlyname></gpu><resolutions><resolution><width>1600</width><height>720</height><refresh_rate>60</refresh_rate></resolution></resolutions></vdd_settings>")
        New-Item -Force $Kayit | Out-Null
        Set-ItemProperty $Kayit VDDPATH $Klasor
        [EkEkran]::Aygit($Kimlik)
        [EkEkran]::Surucu($Kimlik, "$PSScriptRoot\MttVDD.inf")      # Windows yayıncıya güvenilip güvenilmediğini sorar
        $a = (Get-Aygit)[0].InstanceId
        pnputil /disable-device $a | Out-Null
        if ($LASTEXITCODE) { throw "Sürücü kapatılamadı ($LASTEXITCODE)" }
        [IO.File]::WriteAllText("$Klasor\aygit.txt", $a)
    } elseif ($bizim) { Remove-Hepsi }
} catch {
    $metin, $kod = "$($_.Exception.Message)", 1
    if ($basladi) { try { Remove-Hepsi } catch { $metin += " / $_" } }      # yarım kurulum kalmasın
}
if ($Sonuc) { [IO.File]::WriteAllText($Sonuc, $metin) }
exit $kod
