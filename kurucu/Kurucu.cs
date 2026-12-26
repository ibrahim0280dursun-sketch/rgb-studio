// RGB-Studio-Kurulum.exe: içindeki dağıtım zip'ini klasöre açar ve Kurulum.bat'ı çalıştırır (yap.py derler).
// "--cikar <klasör>": soru sormadan yalnızca açar (test).
using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("RGB Studio Kurulum")]
[assembly: AssemblyProduct("RGB Studio")]
[assembly: AssemblyCompany("RGB Studio")]
[assembly: AssemblyVersion("@VER@")]

static class Kurucu
{
    const string AD = "RGB Studio kurulumu";

    static void Ac(string hedef)
    {
        string kok = Path.GetFullPath(hedef).TrimEnd('\\') + "\\";
        using (Stream s = Assembly.GetExecutingAssembly().GetManifestResourceStream("paket.zip"))
        using (ZipArchive zip = new ZipArchive(s, ZipArchiveMode.Read))
            foreach (ZipArchiveEntry e in zip.Entries)
            {
                string yol = Path.GetFullPath(kok + e.FullName.Substring(e.FullName.IndexOf('/') + 1));    // en üstteki "RGB Studio/" atılır
                if (!yol.StartsWith(kok, StringComparison.OrdinalIgnoreCase)) throw new InvalidDataException(e.FullName);
                if (e.Name.Length == 0) continue;                                                        // klasör kaydı
                Directory.CreateDirectory(Path.GetDirectoryName(yol));
                using (Stream kaynak = e.Open())
                using (FileStream f = File.Create(yol)) kaynak.CopyTo(f);
            }
    }

    static string KuruluYer()
    {
        using (RegistryKey k = Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\RGB Studio"))
        {
            string yer = k == null ? null : k.GetValue("InstallLocation") as string;
            return yer != null && File.Exists(Path.Combine(yer, @"dosyalar\Kurulum.bat")) ? yer.TrimEnd('\\') : null;
        }
    }

    [STAThread]
    static int Main(string[] args)
    {
        if (args.Length == 2 && args[0] == "--cikar")
        {
            try { Ac(args[1]); return 0; } catch (Exception) { return 1; }
        }
        Application.EnableVisualStyles();
        string hedef = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), @"Programs\RGB Studio");
        try
        {
            string kurulu = KuruluYer();
            if (kurulu != null && !kurulu.Equals(hedef, StringComparison.OrdinalIgnoreCase))
            {
                MessageBox.Show("RGB Studio zaten kurulu:\n" + kurulu + "\n\nProgram kendini günceller, yeniden kurman gerekmez.\n" +
                    "Onarmak için o klasördeki dosyalar\\Kurulum.bat dosyasını aç.", AD, MessageBoxButtons.OK, MessageBoxIcon.Information);
                return 0;
            }
            if (MessageBox.Show("RGB Studio kurulsun mu?\n\nKlasör: " + hedef + "\n\nPython ve OpenRGB yoksa internetten indirilip kurulur.\n" +
                    (kurulu != null ? "Kurulu programın dosyaları yenilenir, ayarların kalır." : "Kaldırmak için: Windows Ayarlar > Uygulamalar."),
                    AD, MessageBoxButtons.OKCancel, MessageBoxIcon.Question) != DialogResult.OK) return 0;
            Ac(hedef);
            ProcessStartInfo p = new ProcessStartInfo(Path.Combine(hedef, @"dosyalar\Kurulum.bat"));
            p.UseShellExecute = true;
            p.WorkingDirectory = Path.Combine(hedef, "dosyalar");
            Process.Start(p);
            return 0;
        }
        catch (Exception e)
        {
            MessageBox.Show("Kurulum başlatılamadı:\n" + e.Message + "\n\nRGB Studio açıksa kapatıp tekrar dene.", AD,
                MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
