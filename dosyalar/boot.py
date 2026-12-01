# boot.py - Pico'yu bilgisayara su sekilde tanitir:
#   * USB klavye
#   * MUTLAK konumlu USB fare (telefonda dokunulan nokta = ekrandaki nokta)
# Bu dosya yalnizca Pico'ya guc verildiginde calisir; degistirdikten sonra Pico'yu cikarip tak.
import usb_hid

# Aygit Yoneticisi'nde gorunen ad: "URASIN" ("Pico 2 W" / "CircuitPython" yerine).
# Klavye, fare ve seri port Windows'un kendi genel adlariyla gorunur. Uretici kimligi (VID/PID)
# degistirilmez. Her biri ayri denenir: biri desteklenmezse Pico yine klavye/fare olarak acilir.
try:
    import supervisor
    supervisor.set_usb_identification(manufacturer="URASIN", product="URASIN")
except Exception as e:
    print("USB adi ayarlanamadi:", e)
try:
    usb_hid.set_interface_name("URASIN")
except Exception as e:
    print("HID adi ayarlanamadi:", e)
try:
    import usb_midi
    usb_midi.disable()      # kullanilmayan ses (MIDI) aygiti Aygit Yoneticisi'nde gorunmesin
except Exception as e:
    print("MIDI kapatilamadi:", e)

ABS_MOUSE_REPORT_ID = 4

# Mutlak fare: 5 tus, X/Y 0..32767 (ekranin sol-ustu 0,0 / sag-alti 32767,32767), tekerlek.
ABS_MOUSE_DESCRIPTOR = bytes((
    0x05, 0x01, 0x09, 0x02, 0xA1, 0x01,
    0x85, ABS_MOUSE_REPORT_ID,
    0x09, 0x01, 0xA1, 0x00,
    0x05, 0x09, 0x19, 0x01, 0x29, 0x05, 0x15, 0x00, 0x25, 0x01,
    0x95, 0x05, 0x75, 0x01, 0x81, 0x02,
    0x95, 0x01, 0x75, 0x03, 0x81, 0x01,
    0x05, 0x01, 0x09, 0x30, 0x09, 0x31,
    0x16, 0x00, 0x00, 0x26, 0xFF, 0x7F,
    0x75, 0x10, 0x95, 0x02, 0x81, 0x02,
    0x09, 0x38, 0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x95, 0x01, 0x81, 0x06,
    0xC0, 0xC0,
))

abs_mouse = usb_hid.Device(
    report_descriptor=ABS_MOUSE_DESCRIPTOR,
    usage_page=0x01,
    usage=0x02,
    report_ids=(ABS_MOUSE_REPORT_ID,),
    in_report_lengths=(6,),
    out_report_lengths=(0,),
)

usb_hid.enable((usb_hid.Device.KEYBOARD, abs_mouse))

# Bilgisayarda gorunen surucu adi: "USB" (CircuitPython'un varsayilani "CIRCUITPY").
# Yalnizca farkliysa bir kez yazilir; Pico cikarilip takilinca gecerli olur.
DRIVE_LABEL = "USB"
try:
    import storage
    if storage.getmount("/").label != DRIVE_LABEL:
        storage.remount("/", readonly=False)
        storage.getmount("/").label = DRIVE_LABEL
        storage.remount("/", readonly=True)
except Exception as e:
    print("Surucu adi degistirilemedi:", e)

# ------------------------------------------------------------------ guncelleme
# URASiN kendi dosyalarini yalnizca guncelleme acilisinda yazabilir; o acilista bilgisayar
# surucuyu "salt okunur" gorur. Ayrintilar code.py'de ("imzali guncelleme").
# Yeni surum 3 acilista da duzgun calismazsa eski dosyalar geri yuklenir.
try:
    import json
    import os
    import microcontroller

    def _nvm_read():
        m = microcontroller.nvm
        if bytes(m[0:4]) != b"URS1":
            return {}
        n = m[4] | (m[5] << 8)
        try:
            return json.loads(bytes(m[6:6 + n]).decode("utf-8"))
        except Exception:
            return {}

    def _nvm_write(d):
        raw = json.dumps(d).encode("utf-8")
        blob = b"URS1" + bytes((len(raw) & 0xFF, len(raw) >> 8)) + raw
        microcontroller.nvm[0:len(blob)] = blob

    def _restore(src, dst):
        for name in os.listdir(src):
            s, d = src + "/" + name, dst + "/" + name
            if os.stat(s)[0] & 0x4000:
                try:
                    os.mkdir(d)
                except OSError:
                    pass
                _restore(s, d)
            else:
                ikili = name.rsplit(".", 1)[-1] in ("mpy", "exe", "png", "jpg", "ico", "bin")
                if ikili:               # ikili dosya: satir sonuyla doldurmak bozar -> sil-degistir
                    try:
                        os.remove(d)
                    except OSError:
                        pass
                    with open(s, "rb") as fi, open(d, "wb") as fo:
                        while True:
                            b = fi.read(4096)
                            if not b:
                                break
                            fo.write(b)
                    continue
                try:                        # metin: yerinde yazilir ("gizli" isareti kalir)
                    old, mode = os.stat(d)[6], "r+b"
                except OSError:
                    old, mode = 0, "wb"
                size = 0
                with open(s, "rb") as fi, open(d, mode) as fo:
                    while True:
                        b = fi.read(4096)
                        if not b:
                            break
                        fo.write(b)
                        size += len(b)
                    while size < old:
                        n = min(4096, old - size)
                        fo.write(b"\n" * n)
                        size += n

    _st = _nvm_read()
    _c = _st.get("upd_confirm")
    if _c:
        _c["deneme"] = int(_c.get("deneme", 0)) + 1
        if _c["deneme"] > 3:
            storage.remount("/", readonly=False)
            try:
                _restore("/lib/.yedek", "")
                _st["upd_sonuc"] = {"ok": False, "surum": _c.get("surum"),
                                    "hata": "Yeni sürüm açılamadı; önceki sürüme dönüldü."}
            finally:
                storage.remount("/", readonly=True)
            _st.pop("upd_confirm", None)
        _nvm_write(_st)
    if _st.get("upd_apply"):
        # bu acilista URASiN yazar. (Burada print yok: boot_out.txt degisirse CircuitPython onu
        # yeniden olusturur ve "gizli" isareti kaybolur.)
        storage.remount("/", readonly=False)
except Exception as e:
    print("Guncelleme denetimi yapilamadi:", e)
