// Sayfanın boştaki yükü: istek sayısı, ana iş parçacığı süresi, yerleşim / biçim sayısı
// --inprivate --enable-automation: yoksa Edge kullanıcının parolalarını, geçmişini ve yer imlerini yeni profile kopyalar; --disable-extensions: yoksa 730 MB eklenti indirir
import { spawn } from "node:child_process"; import { mkdtempSync, rmSync } from "node:fs"; import { tmpdir } from "node:os"; import { join } from "node:path";
const [,, takim, port, sayfaPort = 8791] = process.argv, U = "http://127.0.0.1:" + sayfaPort, bekle = (ms) => new Promise(r => setTimeout(r, ms));
const profil = mkdtempSync(join(tmpdir(), "olcum-"));
const edge = spawn("C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe", ["--headless=new", "--inprivate", "--enable-automation", "--disable-extensions", "--remote-debugging-port=" + port, "--user-data-dir=" + profil, "--no-first-run", "about:blank"], { stdio: "ignore", env: { ...process.env, TEMP: profil, TMP: profil } });
const isler = {
  telefon: [["telefon dikey (ana sayfa)", "/telefon", 412, 915, true, ""], ["telefon yatay ızgara (müzik widget'lı sayfa)", "/telefon", 915, 412, true, "desteSayfaya(0,'instant')"], ["telefon yatay ızgara (müziksiz sayfa)", "/telefon", 915, 412, true, "desteSayfaya(1,'instant')"]],
  masaustu: ["isiklar", "ses", "cihazlar", "fan", "telefon", "sistem"].map(s => [`PC ${s}`, "/index.html", 1400, 900, false, `sayfaAc('${s}')`]),
}[takim];
try {
  let ver; for (let i = 0; i < 40 && !ver; i++) { await bekle(200); ver = await fetch(`http://127.0.0.1:${port}/json/version`).then(r => r.json()).catch(() => 0); }
  const isle = async ([ad, yol, en, boy, dok, kod]) => {
    const t = await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, { method: "PUT" }).then(r => r.json()), ws = new WebSocket(t.webSocketDebuggerUrl);
    await new Promise(r => ws.onopen = r); let no = 0; const bek = new Map(), say = {}; let sayiyor = false, bayt = 0;
    ws.onmessage = (e) => { const m = JSON.parse(e.data); if (m.id) { bek.get(m.id)?.(m.result); bek.delete(m.id); }
      else if (sayiyor && m.method === "Network.requestWillBeSent") { const y = new URL(m.params.request.url).pathname; say[y] = (say[y] || 0) + 1; }
      else if (sayiyor && m.method === "Network.loadingFinished") bayt += m.params.encodedDataLength; };
    const cag = (method, params = {}) => new Promise(r => { bek.set(++no, r); ws.send(JSON.stringify({ id: no, method, params })); });
    await cag("Network.enable"); await cag("Performance.enable"); await cag("Page.enable"); await cag("Emulation.setFocusEmulationEnabled", { enabled: true });
    await cag("Emulation.setDeviceMetricsOverride", { width: en, height: boy, deviceScaleFactor: 1, mobile: dok, screenOrientation: { type: en > boy ? "landscapePrimary" : "portraitPrimary", angle: en > boy ? 90 : 0 } });
    if (dok) await cag("Emulation.setTouchEmulationEnabled", { enabled: true });
    await cag("Page.navigate", { url: U + yol }); await bekle(3500);
    if (kod) { const s = await cag("Runtime.evaluate", { expression: kod, awaitPromise: true }); if (s?.exceptionDetails) console.log("  !", ad, s.exceptionDetails.exception?.description?.slice(0, 120)); } await bekle(1500);
    const olc = async () => Object.fromEntries((await cag("Performance.getMetrics")).metrics.map(m => [m.name, m.value]));
    const a = await olc(); sayiyor = true; await bekle(10000); sayiyor = false; const b = await olc(), f = k => b[k] - a[k];
    console.log(`${ad}\n   ana iş %${(f("TaskDuration") * 10).toFixed(1)}  JS %${(f("ScriptDuration") * 10).toFixed(1)}  yerleşim ${f("LayoutCount")}  biçim ${f("RecalcStyleCount")}  | 10 sn'de istek ${Object.values(say).reduce((x, y) => x + y, 0)} (${bayt} bayt)  ${JSON.stringify(say)}`);
    await fetch(`http://127.0.0.1:${port}/json/close/${t.id}`);
  };
  for (const i of isler) await isle(i);
} catch (h) { console.error(h); process.exitCode = 1; } finally { edge.kill(); rmSync(profil, { recursive: true, force: true, maxRetries: 10, retryDelay: 200 }); process.exit(); }
