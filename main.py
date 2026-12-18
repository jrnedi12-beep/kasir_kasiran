"""Sistem Kasir Sederhana (Terminal) - versi Android (Kivy).
Konsep: algoritma, percabangan, perulangan, array (list)."""
from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import LabelBase
from kivy.core.window import Window
from kivy.metrics import dp
from kivy.resources import resource_find
from kivy.uix.anchorlayout import AnchorLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput

MONO = resource_find("data/fonts/RobotoMono-Regular.ttf")
if MONO:
    LabelBase.register(name="Mono", fn_regular=MONO)
FONT = "Mono" if MONO else "Roboto"

# Android (SDL2) tidak mendukung "resize". Mode "pan" menggeser layar ke atas
# sebesar tinggi keyboard, jadi baris terakhir terminal tidak tertutup.
Window.softinput_mode = "pan"


def rp(n):
    return "Rp" + f"{int(n):,}".replace(",", ".")


class Kasir:
    """Logika program (state machine), terpisah dari tampilan."""

    def __init__(self, tulis):
        self.tulis = tulis
        self.keranjang = []          # array: [nama, harga, qty]
        self.state = "MENU"
        self.tmp = {}
        self.menu()

    def menu(self):
        self.state = "MENU"
        self.tulis(
            "\n=== SISTEM KASIR SEDERHANA (TERMINAL) ===\n"
            "1. Tambah Item (Nama, Harga, Qty)\n"
            "2. Tampilkan Daftar Belanja & Total\n"
            "3. Proses Pembayaran & Cetak Struk\n"
            "4. Keluar\n"
            "Pilih menu [1-4]: "
        )

    def total(self):
        t = 0
        for _, harga, qty in self.keranjang:   # perulangan
            t += harga * qty
        return t

    def daftar(self):
        s = "No | Item".ljust(18) + "| Qty | Harga".ljust(21) + "| Subtotal\n"
        for i, (nama, harga, qty) in enumerate(self.keranjang, 1):
            s += f"{i} | {nama[:12]}".ljust(18) + f"| {qty}".ljust(6) \
                 + f"| {rp(harga)}".ljust(15) + f"| {rp(harga * qty)}\n"
        s += f"Total Bayar: {rp(self.total())}\n"
        return s

    def proses(self, teks):
        teks = teks.strip()
        self.tulis(teks + "\n")
        st = self.state

        if st == "MENU":                                   # percabangan
            if teks == "1":
                self.state = "NAMA"
                self.tulis("Nama item: ")
            elif teks == "2":
                if not self.keranjang:
                    self.tulis("Daftar belanja masih kosong.\n")
                else:
                    self.tulis(self.daftar())
                self.menu()
            elif teks == "3":
                if not self.keranjang:
                    self.tulis("Belum ada item untuk dibayar.\n")
                    self.menu()
                else:
                    self.tulis(self.daftar())
                    self.state = "BAYAR"
                    self.tulis("Uang diterima: Rp")
            elif teks == "4":
                self.tulis("Terima kasih. Program selesai.\n")
                App.get_running_app().stop()
            else:
                self.tulis("Pilihan tidak valid! Masukkan angka 1-4.\n")
                self.menu()

        elif st == "NAMA":
            if not teks:
                self.tulis("Nama tidak boleh kosong.\nNama item: ")
                return
            self.tmp = {"nama": teks}
            self.state = "HARGA"
            self.tulis("Harga (Rp): ")

        elif st == "HARGA":
            if not teks.isdigit() or int(teks) <= 0:
                self.tulis("Harga harus angka > 0.\nHarga (Rp): ")
                return
            self.tmp["harga"] = int(teks)
            self.state = "QTY"
            self.tulis("Qty: ")

        elif st == "QTY":
            if not teks.isdigit() or int(teks) <= 0:
                self.tulis("Qty harus angka > 0.\nQty: ")
                return
            self.keranjang.append([self.tmp["nama"], self.tmp["harga"], int(teks)])
            self.tulis(f"Item '{self.tmp['nama']}' ditambahkan.\n")
            self.menu()

        elif st == "BAYAR":
            if not teks.isdigit():
                self.tulis("Masukkan angka saja.\nUang diterima: Rp")
                return
            bayar, tot = int(teks), self.total()
            if bayar < tot:
                self.tulis(f"Uang kurang {rp(tot - bayar)}.\nUang diterima: Rp")
                return
            self.tulis("\n===== STRUK PEMBAYARAN =====\n" + self.daftar()
                       + f"Bayar    : {rp(bayar)}\nKembalian: {rp(bayar - tot)}\n"
                       "============================\n")
            self.keranjang = []                    # reset array
            self.menu()


class Layar(ScrollView):
    """ScrollView yang memanggil `ketuk` bila disentuh singkat (bukan digeser)."""

    def __init__(self, ketuk, **kw):
        super().__init__(**kw)
        self.ketuk = ketuk

    def on_touch_down(self, t):
        if self.collide_point(*t.pos):
            t.ud["awal"] = t.pos
        return super().on_touch_down(t)

    def on_touch_up(self, t):
        awal = t.ud.get("awal")
        if awal and abs(t.x - awal[0]) < dp(10) and abs(t.y - awal[1]) < dp(10):
            self.ketuk()
        return super().on_touch_up(t)


class KasirApp(App):
    title = "Kasir Terminal"

    def build(self):
        self.riwayat = "[Ketuk layar untuk membuka keyboard]\n"  # teks terminal
        self.kursor = "_"

        # Kolom input asli disembunyikan: hanya dipakai untuk memanggil keyboard.
        # Apa yang diketik langsung ditampilkan di baris terakhir terminal.
        self.inp = TextInput(multiline=False, write_tab=False,
                             keyboard_suggestions=False, text_validate_unfocus=False,
                             size_hint=(None, None), size=(1, 1), opacity=0)
        self.inp.bind(text=self.segarkan, on_text_validate=self.kirim,
                      focus=self.atur_anchor)

        self.out = Label(text="", font_name=FONT, font_size="14sp",
                         size_hint_y=None, halign="left", valign="top",
                         color=(0.2, 1, 0.4, 1))
        self.out.bind(width=lambda w, v: setattr(w, "text_size", (v, None)),
                      texture_size=lambda w, v: setattr(w, "height", v[1]))

        # Teks selalu menempel di bawah, tepat di atas keyboard
        self.wadah = AnchorLayout(anchor_x="left", anchor_y="top",
                                  size_hint_y=None)
        self.wadah.add_widget(self.out)
        self.scroll = Layar(self.fokus, bar_width=6, do_scroll_x=False,
                            scroll_type=["bars", "content"])
        self.scroll.add_widget(self.wadah)
        self.scroll.bind(height=self.atur_tinggi)
        self.out.bind(height=self.atur_tinggi)

        root = FloatLayout()
        root.add_widget(self.scroll)
        root.add_widget(self.inp)

        self.kasir = Kasir(self.tulis)
        Clock.schedule_interval(self.kedip, 0.5)
        return root

    def atur_tinggi(self, *_):
        self.wadah.height = max(self.out.height, self.scroll.height)

    def fokus(self, *_):
        """Munculkan keyboard. Bila sudah 'fokus' tapi keyboard tertutup
        (mis. ditutup tombol back), fokus dilepas dulu lalu dipasang lagi."""
        if self.inp.focus:
            self.inp.focus = False
            Clock.schedule_once(lambda dt: setattr(self.inp, "focus", True), 0.1)
        else:
            self.inp.focus = True

    def atur_anchor(self, *_):
        # Keyboard terbuka: teks menempel di bawah (layar bergeser naik).
        # Keyboard tertutup: teks mulai dari atas seperti terminal biasa.
        self.wadah.anchor_y = "bottom" if self.inp.focus else "top"
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.05)

    def kedip(self, *_):
        self.kursor = " " if self.kursor == "_" else "_"
        self.segarkan()

    def segarkan(self, *_):
        self.out.text = self.riwayat + self.inp.text + self.kursor
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.05)

    def tulis(self, s):
        self.riwayat += s
        self.segarkan()

    def kirim(self, *_):
        teks, self.inp.text = self.inp.text, ""
        self.kasir.proses(teks)


if __name__ == "__main__":
    KasirApp().run()
