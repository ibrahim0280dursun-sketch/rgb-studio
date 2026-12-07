import os as _os, sys
sys.modules['openrgb'] = None
sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "program"))
import rgb_studio as r

p = r.pick_speaker
act = {"kulak": "Kulaklık", "hop": "Hoparlör", "mon": "Monitör"}
assert p(["kulak", "hop", "mon"], [], act, "kulak", True) == "kulak"          # kulaklık açık: en üstteki
assert p(["kulak", "hop", "mon"], [], act, "kulak", False) == "hop"           # kapalı: sıradaki
assert p(["kulak", "hop", "mon"], ["hop"], act, "kulak", False) == "mon"      # gizlenen atlanır
assert p(["usb", "hop"], [], act) == "hop"                                    # takılı olmayan atlanır
assert p(["kulak"], [], act, "kulak", False) is None                          # geçilecek cihaz yok

# adım: kullanılabilir cihazlar değişince geçer, kullanıcının elle seçtiğine dokunmaz
calls, changes = [], []
state = {"cur": "hop"}
r.list_speakers = lambda: dict(act)
r.default_speaker_id = lambda: state["cur"]
r.set_default_speaker = lambda i: (calls.append(i), state.update(cur=i))
r.HEADSET_SPEAKER = "Kulaklık"
s = {"audio_auto": True, "audio_order": ["kulak", "hop", "mon"], "audio_hidden": []}
o = r.OutputSwitch()
o.get_s, o.on_change = (lambda: s), (lambda: changes.append(1))
r.AUDIO.rebind = False
o.step()
assert calls == [] and o.view["head_on"] is False      # kulaklığın durumu bilinmiyor, ses onda değil: kapalı say
o.head_on = True; o.step()
assert calls == ["kulak"] and r.AUDIO.rebind and o.view["cur"] == "kulak"
state["cur"] = "mon"; o.step()                          # elle monitöre geçildi, cihazlar aynı
assert calls == ["kulak"] and o.view["cur"] == "mon"
o.head_on = False; o.step()
assert calls == ["kulak", "hop"]
s["audio_hidden"] = ["hop"]; o.step(forced=True)        # arayüzden gizlendi
assert calls == ["kulak", "hop", "mon"]
s["audio_auto"] = False; o.head_on = True; o.step()
assert calls == ["kulak", "hop", "mon"] and len(changes) >= 4
print("SES ÇIKIŞI TESTİ OK (öncelik sırası, gizleme, kulaklık açık / kapalı, elle seçime dokunmama)")
