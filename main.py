import threading
import requests
from cryptography.fernet import Fernet
from kivy.app import App
from kivy.clock import Clock
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

with open("link.txt", "r", encoding="utf-8") as f:
    BASE_URL = f.read().strip().rstrip("/")
URL = BASE_URL if BASE_URL.endswith(".json") else f"{BASE_URL}/sohbet/mesajlar.json"

with open("anahtar.txt", "rb") as f:
    CIPHER = Fernet(f.read().strip())

class SohbetArayuz(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=12, spacing=8, **kwargs)
        self.rumuz = TextInput(hint_text="Rumuz (bos kalirsa anonim)", multiline=False, size_hint_y=None, height=90)
        self.add_widget(self.rumuz)
        self.kaydirma = ScrollView()
        self.mesaj_alani = Label(text="Mesajlar yukleniyor...\n", size_hint_y=None, halign="left", valign="top")
        self.mesaj_alani.bind(
            width=lambda inst, val: setattr(inst, "text_size", (val - 16, None)),
            texture_size=lambda inst, val: setattr(inst, "height", val[1] + 16),
        )
        self.kaydirma.add_widget(self.mesaj_alani)
        self.add_widget(self.kaydirma)
        alt = BoxLayout(size_hint_y=None, height=100, spacing=8)
        self.girdi = TextInput(hint_text="Mesaj yaz...", multiline=False)
        self.girdi.bind(on_text_validate=self.gonder)
        gonder_btn = Button(text="Gonder", size_hint_x=0.28)
        gonder_btn.bind(on_press=self.gonder)
        alt.add_widget(self.girdi)
        alt.add_widget(gonder_btn)
        self.add_widget(alt)
        self.yenile()
        Clock.schedule_interval(lambda dt: self.yenile(), 3)

    def yenile(self):
        threading.Thread(target=self._cek, daemon=True).start()

    def _cek(self):
        try:
            r = requests.get(URL, timeout=10)
            satirlar = []
            if r.status_code == 200 and isinstance(r.json(), dict):
                for icerik in r.json().values():
                    if not isinstance(icerik, dict):
                        continue
                    sifreli = icerik.get("veri") or icerik.get("mesaj") or ""
                    if not sifreli:
                        continue
                    try:
                        satirlar.append(CIPHER.decrypt(sifreli.encode()).decode("utf-8"))
                    except Exception:
                        pass
            metin = "\n".join(satirlar) if satirlar else "Henuz mesaj yok."
            Clock.schedule_once(lambda dt: setattr(self.mesaj_alani, "text", metin))
        except Exception:
            pass

    def gonder(self, *_):
        icerik = self.girdi.text.strip()
        if not icerik:
            return
        ad = self.rumuz.text.strip() or "anonim"
        self.girdi.text = ""
        sifreli = CIPHER.encrypt(f"{ad}: {icerik}".encode("utf-8")).decode("utf-8")
        threading.Thread(target=self._yolla, args=(sifreli,), daemon=True).start()

    def _yolla(self, sifreli):
        try:
            requests.post(URL, json={"veri": sifreli}, timeout=10)
            self.yenile()
        except Exception:
            pass

class AnonimSohbetApp(App):
    def build(self):
        return SohbetArayuz()

if __name__ == "__main__":
    AnonimSohbetApp().run()
