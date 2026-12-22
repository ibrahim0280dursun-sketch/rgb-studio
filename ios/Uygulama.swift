// RGB Studio kumandasının iPhone kabuğu: android/…/MainActivity.java'nın karşılığı (aynı window.Kabuk, aynı açılış ekranı).
// Farklar: iOS ağa yayın (broadcast) yaptırmaz (Apple'dan özel izin ister), bu yüzden bilgisayar ağdaki adreslere tek tek
// sorularak bulunur ve uyandırma paketi yalnızca bilgisayarın son adresine gider. Ses tuşları ve hızlı düğme yoktur.
import CryptoKit
import UIKit
import WebKit

let PORT: UInt16 = 46771                                   // studio/telefon.py PORT
let NOT_ARA: TimeInterval = 15

func ozelIp(_ ip: String) -> Bool {
    ip.range(of: #"^(10|127|192\.168|172\.(1[6-9]|2\d|3[01]))(\.\d{1,3}){2,3}$"#, options: .regularExpression) != nil && sayi(ip) != nil
}

func sayi(_ ip: String) -> UInt32? {
    var a = in_addr()
    return inet_pton(AF_INET, ip, &a) == 1 ? UInt32(bigEndian: a.s_addr) : nil
}

func yazi(_ n: UInt32) -> String { "\(n >> 24).\(n >> 16 & 255).\(n >> 8 & 255).\(n & 255)" }

/// Telefonun açık ağ kartları: (adres, ağ maskesi).
func aglar() -> [(UInt32, UInt32)] {
    var ilk: UnsafeMutablePointer<ifaddrs>?, l: [(UInt32, UInt32)] = []
    guard getifaddrs(&ilk) == 0 else { return [] }
    defer { freeifaddrs(ilk) }
    var p = ilk
    while let k = p {
        defer { p = k.pointee.ifa_next }
        guard let a = k.pointee.ifa_addr, let m = k.pointee.ifa_netmask, a.pointee.sa_family == sa_family_t(AF_INET),
              k.pointee.ifa_flags & UInt32(IFF_UP) != 0, k.pointee.ifa_flags & UInt32(IFF_LOOPBACK) == 0 else { continue }
        let al = { (s: UnsafeMutablePointer<sockaddr>) in
            s.withMemoryRebound(to: sockaddr_in.self, capacity: 1) { UInt32(bigEndian: $0.pointee.sin_addr.s_addr) }
        }
        l.append((al(a), al(m)))
    }
    return l
}

/// Telefon bu adresle aynı ağda mı? (Adres bilinmiyorsa evde sayılır.)
func ayniAg(_ ip: String) -> Bool {
    guard ozelIp(ip), let h = sayi(ip) else { return true }
    return aglar().contains { $0.1 != 0 && $0.0 & $0.1 == h & $0.1 }
}

func udpYolla(_ s: Int32, _ veri: [UInt8], _ ip: UInt32, _ port: UInt16) {
    var h = sockaddr_in()
    h.sin_len = UInt8(MemoryLayout<sockaddr_in>.size)
    h.sin_family = sa_family_t(AF_INET)
    h.sin_port = port.bigEndian
    h.sin_addr.s_addr = ip.bigEndian
    withUnsafePointer(to: &h) {
        $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { _ = sendto(s, veri, veri.count, 0, $0, socklen_t(MemoryLayout<sockaddr_in>.size)) }
    }
}

/// Ağdaki RGB Studio'ların IP'leri: "rgbstudio?" ev ağındaki her adrese ayrı ayrı sorulur.
func ara() -> [String] {
    let s = socket(AF_INET, SOCK_DGRAM, 0)
    guard s >= 0 else { return [] }
    defer { close(s) }
    var sure = timeval(tv_sec: 0, tv_usec: 400_000)
    setsockopt(s, SOL_SOCKET, SO_RCVTIMEO, &sure, socklen_t(MemoryLayout<timeval>.size))
    var ipler: [String] = []
    for _ in 0..<2 {
        for (adres, maske) in aglar() where ozelIp(yazi(adres)) {
            let m = max(maske, 0xFFFF_FC00)                // shortcut: en çok 1024 adres taranır; daha büyük ağda IP elle yazılır
            let ag = adres & m
            for (i, h) in ((ag + 1)..<(ag | ~m)).enumerated() {
                udpYolla(s, Array("rgbstudio?".utf8), h, PORT)
                if i % 64 == 63 { usleep(3000) }           // gönderme kuyruğu dolmasın
            }
        }
        var t = [UInt8](repeating: 0, count: 256), kim = sockaddr_in(), boy = socklen_t(MemoryLayout<sockaddr_in>.size)
        while true {
            let n = withUnsafeMutablePointer(to: &kim) {
                $0.withMemoryRebound(to: sockaddr.self, capacity: 1) { recvfrom(s, &t, t.count, 0, $0, &boy) }
            }
            if n <= 0 { break }
            let ip = yazi(UInt32(bigEndian: kim.sin_addr.s_addr))
            if String(decoding: t[0..<n], as: UTF8.self).hasPrefix("rgbstudio!"), ozelIp(ip), !ipler.contains(ip) { ipler.append(ip) }
        }
        if !ipler.isEmpty { break }
    }
    return ipler
}

/// Yönlendirme izlenmez: anahtar başka adrese taşınmasın.
final class Yonlendirme: NSObject, URLSessionTaskDelegate {
    func urlSession(_ s: URLSession, task: URLSessionTask, willPerformHTTPRedirection r: HTTPURLResponse, newRequest: URLRequest,
                    completionHandler: @escaping (URLRequest?) -> Void) { completionHandler(nil) }
}
let ag = URLSession(configuration: .ephemeral, delegate: Yonlendirme(), delegateQueue: nil)

/// Bekleyerek okur (yalnızca arka plan iş parçacığında çağrılır); hata ya da 200 dışı yanıtta nil.
func oku(_ adres: String, anahtar: String = "", sure: TimeInterval) -> Data? {
    guard let u = URL(string: adres) else { return nil }
    var istek = URLRequest(url: u, timeoutInterval: sure), sonuc: Data?
    if !anahtar.isEmpty { istek.setValue(anahtar, forHTTPHeaderField: "X-Anahtar") }
    let bitti = DispatchSemaphore(value: 0)
    let is_ = ag.dataTask(with: istek) { d, y, _ in
        if (y as? HTTPURLResponse)?.statusCode == 200 { sonuc = d }
        bitti.signal()
    }
    is_.resume()
    bitti.wait()
    return sonuc
}

func sozluk(_ d: Data?) -> [String: Any]? { d.flatMap { try? JSONSerialization.jsonObject(with: $0) } as? [String: Any] }

/// RGB Studio'nun GET /adres yanıtı: {"ad", "mac", "ip"}; yanıt yoksa nil.
func sor(_ ip: String) -> [String: Any]? {
    sozluk(oku("http://\(ip):\(PORT)/adres", sure: 2))?.merging(["ip": ip]) { $1 }
}

/// Nottaki tünel adresi ("adres|zaman|HMAC", studio/uzak.py imzala); imza tutmuyorsa ya da not eskiyse nil.
func notuCoz(_ not: String, _ gizli: String) -> String? {
    let p = not.components(separatedBy: "|")
    guard p.count == 3, p[0].range(of: #"^https://[a-z0-9-]+\.trycloudflare\.com$"#, options: .regularExpression) != nil, let an = Double(p[1]) else { return nil }
    let imza = stride(from: 0, to: p[2].count - p[2].count % 2, by: 2).compactMap { UInt8(p[2].dropFirst($0).prefix(2), radix: 16) }
    guard HMAC<SHA256>.isValidAuthenticationCode(imza, authenticating: Data("\(p[0])|\(p[1])".utf8), using: SymmetricKey(data: Data(gizli.utf8))) else { return nil }
    return abs(Date().timeIntervalSince1970 - an) < 13 * 3600 ? p[0] : nil
}

let kayit = UserDefaults.standard
func kayitli(_ ad: String) -> String { kayit.string(forKey: ad) ?? "" }

/// Ev dışı arama: aynı anda en çok bir tane sürer, bitmiş yanıt sayfaya verilene kadar saklanır.
final class Uzak {
    static let tek = Uzak()
    private let kilit = NSLock()
    private var surer = false, sonuc: [String: Any]?, _adres = "", notAni = Date.distantPast
    private var bekle = DispatchGroup()
    var adres: String { kilit.lock(); defer { kilit.unlock() }; return _adres }      // imzası doğrulanmış tünel adresi

    func baslat() -> DispatchGroup {
        kilit.lock(); defer { kilit.unlock() }
        if surer || sonuc != nil { return bekle }
        surer = true
        bekle = DispatchGroup()
        DispatchQueue.global().async(group: bekle) {
            let s = self.sorgula()
            self.kilit.lock(); self.sonuc = s; self.surer = false; self.kilit.unlock()
        }
        return bekle
    }

    func al() -> [String: Any]? { kilit.lock(); defer { sonuc = nil; kilit.unlock() }; return sonuc }

    private func sorgula() -> [String: Any]? {
        let anahtar = kayitli("anahtar")
        guard !anahtar.isEmpty, let u = sozluk(Data(kayitli("uzak").utf8)), let konu = u["konu"] as? String, let gizli = u["anahtar"] as? String else { return nil }
        if Date().timeIntervalSince(notAni) > NOT_ARA {
            notAni = Date()
            guard let d = oku("https://ntfy.sh/\(konu)/json?poll=1&since=12h", sure: 5) else { return nil }
            let son = String(decoding: d, as: UTF8.self).split(separator: "\n")
                .compactMap { sozluk(Data($0.utf8))?["message"] as? String }.compactMap { notuCoz($0, gizli) }.last
            kilit.lock(); _adres = son ?? ""; kilit.unlock()
        }
        let a = adres
        return a.isEmpty ? nil : sozluk(oku(a + "/adres", anahtar: anahtar, sure: 8))?.merging(["ip": a, "uzak": true]) { $1 }
    }
}

final class Ekran: UIViewController, WKNavigationDelegate, WKUIDelegate {
    private var web: WKWebView!
    private let bas = Bundle.main.url(forResource: "index", withExtension: "html")!
    private var acik = false                               // açık zemin: durum çubuğu yazıları koyu

    // Kabuk'un yöntemleri hemen değer döndürmeli; WKWebView'de bunu yapabilen tek yol prompt()
    private static let kopru = """
    window.Kabuk = new Proxy({ ios: true }, { get: (o, ad) => ad in o ? o[ad] : typeof ad !== "string" ? undefined
      : (...a) => JSON.parse(prompt("kabuk:" + ad, JSON.stringify(a.map(String)))) });
    """
    // iPhone küçük yazılı kutuya dokununca sayfayı yakınlaştırıp öyle bırakıyor
    private static let gorunum = "document.querySelector('meta[name=viewport]')?.setAttribute('content', 'width=device-width, initial-scale=1, maximum-scale=1, viewport-fit=cover');"

    override func viewDidLoad() {
        super.viewDidLoad()
        let a = WKWebViewConfiguration()
        a.userContentController.addUserScript(WKUserScript(source: Self.kopru, injectionTime: .atDocumentStart, forMainFrameOnly: true))
        a.userContentController.addUserScript(WKUserScript(source: Self.gorunum, injectionTime: .atDocumentEnd, forMainFrameOnly: true))
        a.allowsInlineMediaPlayback = true                 // temanın duvar kağıdı videosu tam ekran açılmasın
        a.mediaTypesRequiringUserActionForPlayback = []
        web = WKWebView(frame: .zero, configuration: a)
        web.navigationDelegate = self
        web.uiDelegate = self
        web.isOpaque = false
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.translatesAutoresizingMaskIntoConstraints = false
        view.addSubview(web)
        let g = view.safeAreaLayoutGuide                   // alt kenar ekranın sonu: menü boşluğunu sayfa kendisi bırakır
        NSLayoutConstraint.activate([web.topAnchor.constraint(equalTo: g.topAnchor), web.bottomAnchor.constraint(equalTo: view.bottomAnchor),
                                     web.leadingAnchor.constraint(equalTo: g.leadingAnchor), web.trailingAnchor.constraint(equalTo: g.trailingAnchor)])
        renkle()
        basaDon()
    }

    override var preferredStatusBarStyle: UIStatusBarStyle { acik ? .darkContent : .lightContent }

    /// Sayfanın dışında kalan yerler bilgisayardaki temanın zemin renginde.
    private func renkle() {
        let hex = (sozluk(Data(kayitli("tema").utf8))?["--zemin"] as? String ?? "").dropFirst().prefix(6)
        let n = hex.count == 6 ? UInt32(hex, radix: 16) ?? 0x0D0817 : 0x0D0817
        let r = CGFloat(n >> 16 & 255) / 255, y = CGFloat(n >> 8 & 255) / 255, m = CGFloat(n & 255) / 255
        view.backgroundColor = UIColor(red: r, green: y, blue: m, alpha: 1)
        web.backgroundColor = view.backgroundColor
        acik = 0.2126 * r + 0.7152 * y + 0.0722 * m > 0.6
        setNeedsStatusBarAppearanceUpdate()
    }

    private func basaDon() { web.loadFileURL(bas, allowingReadAccessTo: bas) }

    private func bizim(_ u: URL) -> Bool {
        if u.isFileURL { return u.standardizedFileURL.path == bas.standardizedFileURL.path }
        let uzak = Uzak.tek.adres
        if !uzak.isEmpty && u.absoluteString.hasPrefix(uzak + "/") { return true }
        return u.scheme == "http" && u.port == Int(PORT) && ozelIp(u.host ?? "")
    }

    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        guard let u = a.request.url, a.targetFrame?.isMainFrame != false else { return decisionHandler(.allow) }
        if bizim(u) { return decisionHandler(.allow) }     // Kabuk yalnızca bilgisayarın sayfasına açık: başka her adres tarayıcıda
        decisionHandler(.cancel)
        if ["http", "https"].contains(u.scheme) { UIApplication.shared.open(u) }
    }

    func webView(_ w: WKWebView, decidePolicyFor y: WKNavigationResponse, decisionHandler: @escaping (WKNavigationResponsePolicy) -> Void) {
        let hata = y.isForMainFrame && ((y.response as? HTTPURLResponse)?.statusCode ?? 200) >= 400      // tünel ayakta, bilgisayar değil
        decisionHandler(hata ? .cancel : .allow)
        if hata { basaDon() }
    }

    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) {
        let k = (e as NSError).code
        if k != NSURLErrorCancelled && k != 102 { basaDon() }      // 102: yukarıda bilerek durduruldu
    }

    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { basaDon() }      // arka planda bellek için kapatılmış

    func webView(_ w: WKWebView, runJavaScriptTextInputPanelWithPrompt p: String, defaultText: String?, initiatedByFrame f: WKFrameInfo,
                 completionHandler: @escaping (String?) -> Void) {
        guard f.isMainFrame, p.hasPrefix("kabuk:"), let u = f.request.url, bizim(u),
              let a = try? JSONSerialization.jsonObject(with: Data((defaultText ?? "").utf8)) as? [String] else { return completionHandler(nil) }
        let sonuc = cagir(String(p.dropFirst(6)), a)
        let j = try? JSONSerialization.data(withJSONObject: sonuc, options: .fragmentsAllowed)
        completionHandler(j.map { String(decoding: $0, as: UTF8.self) })
    }

    // shortcut: anahtar, bulunan bilgisayarın sayfasına kimliği doğrulanmadan açıktır (Android'deki gibi); TLS gelirse sertifikaya bağla
    private func cagir(_ ad: String, _ a: [String]) -> Any {
        switch (ad, a.count) {
        case ("surum", 0): return Int(Bundle.main.infoDictionary?["CFBundleVersion"] as? String ?? "") ?? 0
        case ("oku", 1): return kayitli(a[0])
        case ("yaz", 2):
            if kayitli(a[0]) != a[1] { kayit.set(a[1], forKey: a[0]) }
            if a[0] == "tema" { renkle() }
        case ("basaDon", 0): DispatchQueue.main.async { self.basaDon() }
        case ("git", 1):
            let adres = ozelIp(a[0]) ? "http://\(a[0]):\(PORT)/" : a[0] == Uzak.tek.adres ? a[0] + "/" : ""
            if let u = URL(string: adres), !adres.isEmpty { DispatchQueue.main.async { self.web.load(URLRequest(url: u)) } }
        case ("bul", 2): bul(a[0], a[1])
        case ("evde", 1): return ayniAg(a[0])
        case ("uyandir", 1): uyandir(a[0])
        default: break
        }
        return NSNull()
    }

    /// RGB Studio'ları arar: son adres, ağ, ikisinde de yoksa tünel. Sonuç sayfadaki bulundu(liste)'ye gider.
    private func bul(_ sonIp: String, _ ad: String) {
        DispatchQueue.global().async {
            let uzak = Uzak.tek.baslat()
            var l: [[String: Any]] = []
            if ozelIp(sonIp), let son = sor(sonIp) { l.append(son) }
            if l.isEmpty || !(ad.isEmpty || ad == l[0]["ad"] as? String) {
                l += ara().filter { $0 != sonIp }.compactMap(sor)
            }
            if l.isEmpty { _ = uzak.wait(timeout: .now() + (ayniAg(sonIp) ? 1.5 : 20)) }
            if let u = Uzak.tek.al(), l.isEmpty { l.append(u) }
            guard let j = try? JSONSerialization.data(withJSONObject: l) else { return }
            DispatchQueue.main.async { self.web.evaluateJavaScript("window.bulundu&&bulundu(\(String(decoding: j, as: UTF8.self)))") }
        }
    }

    /// Sihirli paket: 6 x FF + 16 x MAC, UDP 9. Yayın çoğu iPhone'da engellenir; bilgisayarın son adresine giden, uyuyan bilgisayarı uyandırabilir.
    private func uyandir(_ mac: String) {
        let m = mac.split(separator: ":").compactMap { UInt8($0, radix: 16) }
        guard m.count == 6 else { return }
        let veri = [UInt8](repeating: 0xFF, count: 6) + (0..<16).flatMap { _ in m }
        let ip = sayi(sozluk(Data(kayitli("pc").utf8))?["ip"] as? String ?? "")
        DispatchQueue.global().async {
            let s = socket(AF_INET, SOCK_DGRAM, 0)
            guard s >= 0 else { return }
            defer { close(s) }
            var bir: Int32 = 1
            setsockopt(s, SOL_SOCKET, SO_BROADCAST, &bir, socklen_t(MemoryLayout<Int32>.size))
            for _ in 0..<3 {
                for h in aglar().map({ $0.0 | ~$0.1 }) + [ip].compactMap({ $0 }) { udpYolla(s, veri, h, 9) }
                usleep(200_000)
            }
        }
    }
}

@main
final class Uygulama: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(_ a: UIApplication, didFinishLaunchingWithOptions o: [UIApplication.LaunchOptionsKey: Any]? = nil) -> Bool {
        window = UIWindow(frame: UIScreen.main.bounds)
        window?.rootViewController = Ekran()
        window?.makeKeyAndVisible()
        return true
    }
}
