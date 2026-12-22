// Netleştirme: ekranı örtsün diye büyütülen arka planı ekran kartında kenarları koruyarak büyütür ve keskinleştirir.
// AMD FidelityFX FSR 1'in iki adımı (EASU + RCAS, MIT lisansı) WebGL2'ye uyarlandı. Her ekranın kendi tuvali vardır.
/* FSR 1: Copyright (c) 2021 Advanced Micro Devices, Inc. All rights reserved.
Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:
The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.
THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE. */

const NET_BAS = `#version 300 es
precision highp float; uniform sampler2D t; out vec4 c;
vec3 T(ivec2 p) { return texelFetch(t, clamp(p, ivec2(0), textureSize(t, 0) - 1), 0).rgb; }
`;
const NET_KOSE = `#version 300 es
void main() { vec2 p = vec2((gl_VertexID << 1) & 2, gl_VertexID & 2); gl_Position = vec4(p * 2. - 1., 0, 1); }`;
// Büyütme: 12 komşudan kenarın yönü bulunur, süzgeç o yönde uzatılır. kutu: kaynakta görünen yer (x, y, en, boy).
const NET_BUYUT = NET_BAS + `uniform vec4 kutu; uniform vec2 cikti;
float L(vec3 a) { return a.g + .5 * (a.r + a.b); }
void yon(inout vec2 d, inout float u, float w, float ust, float sol, float orta, float sag, float alt) {
  vec2 q = vec2(sag - sol, alt - ust), m = max(abs(vec2(sag, alt) - orta), abs(orta - vec2(sol, ust)));
  vec2 s = clamp(abs(q) / max(m, 1e-5), 0., 1.); s *= s; d += q * w; u += (s.x + s.y) * w;
}
void ekle(inout vec3 a, inout float W, vec2 o, vec2 d, vec2 n, float lob, vec3 k) {
  vec2 v = vec2(dot(o, d), dot(o, vec2(-d.y, d.x))) * n; float r = min(dot(v, v), 1. / lob), x = .4 * r - 1., y = lob * r - 1.;
  float w = (1.5625 * x * x - .5625) * y * y; a += k * w; W += w;
}
void main() {
  vec2 p = kutu.xy + vec2(gl_FragCoord.x, cikti.y - gl_FragCoord.y) * kutu.zw / cikti - .5; ivec2 z = ivec2(floor(p)); p -= floor(p);
#define AL(n, m, x, y) vec3 n = T(z + ivec2(x, y)); float m = L(n);
  AL(b, bl, 0, -1) AL(k, kl, 1, -1) AL(e, el, -1, 0) AL(f, fl, 0, 0) AL(g, gl, 1, 0) AL(h, hl, 2, 0)
  AL(i, il, -1, 1) AL(j, jl, 0, 1) AL(m, ml, 1, 1) AL(l, ll, 2, 1) AL(n, nl, 0, 2) AL(o, ol, 1, 2)
  vec2 d = vec2(0); float u = 0.;
  yon(d, u, (1. - p.x) * (1. - p.y), bl, el, fl, gl, jl); yon(d, u, p.x * (1. - p.y), kl, fl, gl, hl, ml);
  yon(d, u, (1. - p.x) * p.y, fl, il, jl, ml, nl); yon(d, u, p.x * p.y, gl, jl, ml, ll, ol);
  float r = dot(d, d); d = r < 1. / 32768. ? vec2(1, 0) : d / sqrt(r); u *= .5; u *= u;
  vec2 uz = vec2(1. + (1. / max(abs(d.x), abs(d.y)) - 1.) * u, 1. - .5 * u); float lob = .5 - .29 * u, W = 0.; vec3 a = vec3(0);
#define KAT(n, x, y) ekle(a, W, vec2(x, y) - p, d, uz, lob, n);
  KAT(b, 0, -1) KAT(k, 1, -1) KAT(e, -1, 0) KAT(f, 0, 0) KAT(g, 1, 0) KAT(h, 2, 0)
  KAT(i, -1, 1) KAT(j, 0, 1) KAT(m, 1, 1) KAT(l, 2, 1) KAT(n, 0, 2) KAT(o, 1, 2)
  c = vec4(clamp(a / W, min(min(f, g), min(j, m)), max(max(f, g), max(j, m))), 1);
}`;
// Keskinleştirme: gürültüde azalır; düz alanda hiç çalışmaz (gökyüzündeki renk basamakları ve sıkıştırma izi belirginleşmesin).
const NET_KESKIN = NET_BAS + `float L(vec3 a) { return a.g + .5 * (a.r + a.b); }
void main() {
  ivec2 p = ivec2(gl_FragCoord.xy); vec3 e = T(p), b = T(p - ivec2(0, 1)), h = T(p + ivec2(0, 1)), d = T(p - ivec2(1, 0)), f = T(p + ivec2(1, 0));
  vec3 az = min(min(b, d), min(f, h)), cok = max(max(b, d), max(f, h));
  vec3 A = min(az, e) / max(4. * cok, 1e-5), B = (1. - max(cok, e)) / min(4. * az - 4., -1e-5), q = max(-A, B);
  float el = L(e), bl = L(b), hl = L(h), dl = L(d), fl = L(f), fark = max(max(max(bl, hl), max(dl, fl)), el) - min(min(min(bl, hl), min(dl, fl)), el);
  float gurultu = 1. - .5 * clamp(abs(.25 * (bl + hl + dl + fl) - el) / max(fark, 1e-5), 0., 1.);
  float l = max(-.1875, min(max(q.r, max(q.g, q.b)), 0.)) * gurultu * smoothstep(.02, .1, fark);
  c = vec4((l * (b + d + h + f) + e) / (4. * l + 1.), 1);
}`;

// Ekranda (px x py piksel) kaynağın hangi parçası görünür. a: arka planın yeri, s: ekranın yeri (ikisi de şablon biriminde).
function netKutu(a, s, px, py) { return [(s.x - a.x) / a.olcek, (s.y - a.y) / a.olcek, px / s.k / a.olcek, py / s.k / a.olcek]; }

class Net {
  // Ekran kartı yapamıyorsa hata verir. bozuldu: ekran kartı sürücüsü sıfırlandı, tuval artık boş.
  constructor(tuval, bozuldu) {
    const g = this.g = tuval.getContext("webgl2", { alpha: false, antialias: false, depth: false });
    if (!g) throw new Error("WebGL2 yok");
    this.tuval = tuval;
    tuval.addEventListener("webglcontextlost", bozuldu);
    const program = kod => {
      const p = g.createProgram();
      for (const [tur, k] of [[g.VERTEX_SHADER, NET_KOSE], [g.FRAGMENT_SHADER, kod]]) { const s = g.createShader(tur); g.shaderSource(s, k); g.compileShader(s); g.attachShader(p, s); }
      g.linkProgram(p);
      if (!g.getProgramParameter(p, g.LINK_STATUS)) throw new Error("Netleştirme kurulamadı");
      return p;
    };
    const doku = () => {
      const d = g.createTexture(); g.bindTexture(g.TEXTURE_2D, d);
      for (const [ad, v] of [["MIN_FILTER", g.NEAREST], ["MAG_FILTER", g.NEAREST], ["WRAP_S", g.CLAMP_TO_EDGE], ["WRAP_T", g.CLAMP_TO_EDGE]]) g.texParameteri(g.TEXTURE_2D, g["TEXTURE_" + ad], v);
      return d;
    };
    this.buyut = program(NET_BUYUT); this.keskin = program(NET_KESKIN);
    this.yerKutu = g.getUniformLocation(this.buyut, "kutu"); this.yerCikti = g.getUniformLocation(this.buyut, "cikti");
    this.kaynak = doku(); this.ara = doku(); this.cerceve = g.createFramebuffer();
    g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);      // şeffaf resim siyah zemine oturur
  }
  yukle(kaynak) {
    const g = this.g;
    if (Math.max(kaynak.videoWidth || kaynak.naturalWidth, kaynak.videoHeight || kaynak.naturalHeight) > g.getParameter(g.MAX_TEXTURE_SIZE)) throw new Error("Görüntü ekran kartına sığmıyor");
    g.bindTexture(g.TEXTURE_2D, this.kaynak); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA, g.RGBA, g.UNSIGNED_BYTE, kaynak);
  }
  boyutla(en, boy) {
    const g = this.g, t = this.tuval;
    if (this.en === en && this.boy === boy) return;
    this.en = t.width = en; this.boy = t.height = boy;
    g.bindTexture(g.TEXTURE_2D, this.ara); g.texImage2D(g.TEXTURE_2D, 0, g.RGBA8, en, boy, 0, g.RGBA, g.UNSIGNED_BYTE, null);
    g.bindFramebuffer(g.FRAMEBUFFER, this.cerceve); g.framebufferTexture2D(g.FRAMEBUFFER, g.COLOR_ATTACHMENT0, g.TEXTURE_2D, this.ara, 0);
    g.viewport(0, 0, en, boy);
  }
  ciz(kutu = this.kutu) {
    const g = this.g; this.kutu = kutu;
    g.bindFramebuffer(g.FRAMEBUFFER, this.cerceve); g.useProgram(this.buyut); g.bindTexture(g.TEXTURE_2D, this.kaynak);
    g.uniform4f(this.yerKutu, ...kutu); g.uniform2f(this.yerCikti, this.en, this.boy); g.drawArrays(g.TRIANGLES, 0, 3);
    g.bindFramebuffer(g.FRAMEBUFFER, null); g.useProgram(this.keskin); g.bindTexture(g.TEXTURE_2D, this.ara); g.drawArrays(g.TRIANGLES, 0, 3);
  }
  birak() { this.g.getExtension("WEBGL_lose_context")?.loseContext(); }
}
