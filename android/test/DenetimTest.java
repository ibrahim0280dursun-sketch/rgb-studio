package com.rgbstudio.kumanda;

/** Android'e bağlı olmayan işlevlerin denetimi; derle.sh her derlemeden önce çalıştırır (java -ea). */
class DenetimTest {
    // uzak.imzala(adres, 1700000000, "deneme-anahtari"): telefon_test aynı yazıyı Python'da da üretir
    private static final String NOT = "https://ornek-deneme.trycloudflare.com|1700000000|00813fec1c4353dc74ae0af5e460fdeaafcd34038efd2fdd2fa194cb4d8857b7";
    private static final String ANAHTAR = "deneme-anahtari", ADRES = "https://ornek-deneme.trycloudflare.com";
    private static final long AN = 1700000000;

    public static void main(String[] x) throws Exception {
        not();
        adresler();
        System.out.println("DenetimTest tamam");
    }

    private static void not() throws Exception {
        assert ADRES.equals(Denetim.notuCoz(NOT, ANAHTAR, AN + 60));
        assert Denetim.notuCoz(NOT, "baska-anahtar", AN) == null;
        assert Denetim.notuCoz(NOT.replace("ornek", "kotu"), ANAHTAR, AN) == null;      // imza bu adresin değil
        assert Denetim.notuCoz(NOT.replace("|17", "|18"), ANAHTAR, AN + 100000000) == null;      // zaman oynanmış
        assert Denetim.notuCoz(NOT.substring(0, NOT.length() - 1), ANAHTAR, AN) == null;
        assert Denetim.notuCoz(NOT.replace("trycloudflare.com", "ornek.com"), ANAHTAR, AN) == null;
        assert Denetim.notuCoz("", ANAHTAR, AN) == null;
        assert ADRES.equals(Denetim.notuCoz(NOT, ANAHTAR, AN + 13 * 3600 - 1));
        for (int fark : new int[] {13 * 3600, -13 * 3600}) assert Denetim.notuCoz(NOT, ANAHTAR, AN + fark) == null;      // eski ya da gelecekten
    }

    private static void adresler() {
        for (String ip : new String[] {"10.0.0.5", "127.0.0.1", "192.168.1.20", "172.16.0.1", "172.31.255.254"}) assert Denetim.ozelIp(ip) : ip;
        for (String ip : new String[] {null, "", "8.8.8.8", "172.15.0.1", "172.32.0.1", "192.169.1.1", "10.1.2", "192.168.1", "192.168.1.2.3", "10.1.2.3.4",
            "10.0.0.5.ornek.com", "10.0.0.5:80", "bilgisayar"}) assert !Denetim.ozelIp(ip) : ip;
        String[] d = Denetim.davet("rgbstudio://ornek-deneme.trycloudflare.com/ABCDefgh_123-456");
        assert ADRES.equals(d[0]) && "ABCDefgh_123-456".equals(d[1]);
        for (String b : new String[] {"null", "", "https://ornek-deneme.trycloudflare.com/ABCDefgh_123-456", "rgbstudio://ornek.com/ABCDefgh_123-456",
            "rgbstudio://trycloudflare.com.ornek.com/ABCDefgh_123-456", "rgbstudio://a@b.trycloudflare.com/ABCDefgh_123-456",
            "rgbstudio://ornek-deneme.trycloudflare.com/kisa", "rgbstudio://ornek-deneme.trycloudflare.com/ABCDefgh_123-456/ek"}) assert Denetim.davet(b) == null : b;
    }
}
