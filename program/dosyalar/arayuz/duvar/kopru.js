// İndirilen web duvar kağıdının sayfasına eklenir (studio/duvar_studio/proje.py web_hazirla). Sayfa bir çerçevede çalıştığı için
// Wallpaper Engine'in ona vereceği ayar, ses, müzik ve fare bilgisi dıştaki sayfadan (cizim.js) iletiyle gelir.
(() => {
  const dinleyen = {}, son = {};
  for (const ad of ["Audio", "MediaStatus", "MediaProperties", "MediaThumbnail", "MediaPlayback", "MediaTimeline"])
    window[`wallpaperRegister${ad}Listener`] = f => { (dinleyen[ad] ||= []).push(f); if (ad in son) f(son[ad]); };
  window.wallpaperMediaIntegration ||= { PLAYBACK_STOPPED: 0, PLAYBACK_PLAYING: 1, PLAYBACK_PAUSED: 2 };
  window.wallpaperRequestRandomFileForProperty ||= () => {};

  let ayar = {};
  function uygula() {
    const d = window.wallpaperPropertyListener;
    if (!d?.applyUserProperties || !Object.keys(ayar).length) return;
    const a = ayar; ayar = {};
    d.applyUserProperties(a);
  }
  const bekle = setInterval(uygula, 200);                    // sayfa dinleyicisini geç tanımlayabilir
  setTimeout(() => clearInterval(bekle), 15000);

  addEventListener("message", e => {
    const m = e.source === parent && e.data?.duvarStudio;
    if (!m) return;
    if (m.ayar) { Object.assign(ayar, m.ayar); uygula(); }
    if (m.olay) { son[m.olay] = m.veri; for (const f of dinleyen[m.olay] || []) f(m.veri); }
    if (m.fare) {
      const { x, y } = m, hedef = document.elementFromPoint(x, y) || document.body;
      hedef?.dispatchEvent(new MouseEvent(m.fare, { clientX: x, clientY: y, bubbles: true, cancelable: true, view: window }));
    }
  });
  parent.postMessage({ duvarStudio: "hazir" }, "*");
})();
