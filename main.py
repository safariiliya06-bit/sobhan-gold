# حسابداری سبحان - نسخه کامل گوشی و لپ‌تاپ
import flet as ft
import json, os, shutil, datetime, webbrowser

try:
    import jdatetime
    HAS_JDATE = True
except Exception:
    HAS_JDATE = False

try:
    from PIL import Image, ImageDraw, ImageFont
    import arabic_reshaper
    from bidi.algorithm import get_display
    HAS_IMG = True
except Exception:
    HAS_IMG = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "sobhan_data.json")
GOLD = "#D4AF37"; BG = "#121212"; CARD = "#1E1E1E"; BORDER = "#3A3320"
RED = "#C62828"; GREEN = "#2E7D32"; GREY = "#616161"

def fa(x):
    return f"{x:,.0f}".replace(",", "٬")

def today_str():
    return jdatetime.date.today().strftime("%Y/%m/%d") if HAS_JDATE else datetime.date.today().isoformat()

def gold_btn(text, on_click=None, icon=None):
    return ft.ElevatedButton(text, icon=icon, bgcolor=GOLD, color="black", on_click=on_click,
                             style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=12), padding=14))

def make_receipt_pdf(w, price, pct, total):
    if not HAS_IMG:
        return None
    def fa_text(t):
        return get_display(arabic_reshaper.reshape(str(t)))
    W, H = 900, 620
    img = Image.new("RGB", (W, H), (18, 18, 18))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([15, 15, W-15, H-15], radius=25, outline=(212, 175, 55), width=4)
    try:
        f_title = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 44)
        f_font = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 26)
        f_small = ImageFont.truetype(r"C:\Windows\Fonts\arial.ttf", 21)
    except Exception:
        f_title = f_font = f_small = ImageFont.load_default()

    def text_right(x, y, text, fnt, color=(255,255,255)):
        t = fa_text(text); box = d.textbbox((0,0), t, font=fnt)
        d.text((x-(box[2]-box[0]), y), t, font=fnt, fill=color)

    def center(y, text, fnt, color=(255,255,255)):
        t = fa_text(text); box = d.textbbox((0,0), t, font=fnt)
        d.text(((W-(box[2]-box[0]))/2, y), t, font=fnt, fill=color)

    center(40, "حسابداری سبحان", f_title, (212,175,55))
    center(105, "رسید فروش", f_font, (255,200,80))
    d.line([(60,165),(W-60,165)], fill=(212,175,55), width=2)

    rows = [("تاریخ", today_str()), ("وزن طلا", f"{w:.3f} گرم"),
            ("قیمت هر گرم", f"{fa(price)} تومان"), ("سود", f"{pct}%"),
            ("مبلغ نهایی", f"{fa(total)} تومان")]
    y = 195
    for label, value in rows:
        is_total = (label == "مبلغ نهایی")
        text_right(W-70, y, label + " :", f_font, (200,200,200))
        d.text((70, y), fa_text(value), font=f_font, fill=(212,175,55) if is_total else (255,255,255))
        y += 48
        if not is_total:
            for x in range(70, W-70, 14):
                d.point((x, y-12), fill=(90,80,40))

    d.line([(60,y+5),(W-60,y+5)], fill=(212,175,55), width=2)
    base_y = y + 35
    cx, cy, r = 150, base_y+85, 75
    d.ellipse([cx-r,cy-r,cx+r,cy+r], outline=(212,175,55), width=3)
    d.ellipse([cx-r+12,cy-r+12,cx+r-12,cy+r-12], outline=(212,175,55), width=1)
    t = fa_text("محل مهر"); box = d.textbbox((0,0), t, font=f_small)
    d.text((cx-(box[2]-box[0])//2, cy-12), t, font=f_small, fill=(212,175,55))

    d.rounded_rectangle([330,base_y+10,560,base_y+160], radius=15, outline=(120,120,120), width=2)
    t = fa_text("امضای فروشنده"); box = d.textbbox((0,0), t, font=f_small)
    d.text((445-(box[2]-box[0])//2, base_y+22), t, font=f_small, fill=(200,200,200))
    d.line([(370,base_y+120),(520,base_y+120)], fill=(100,100,100), width=1)

    d.rounded_rectangle([W-270,base_y+10,W-70,base_y+160], radius=15, outline=(120,120,120), width=2)
    t = fa_text("امضای خریدار"); box = d.textbbox((0,0), t, font=f_small)
    d.text(((W-170)-(box[2]-box[0])//2, base_y+22), t, font=f_small, fill=(200,200,200))
    d.line([(W-230,base_y+120),(W-110,base_y+120)], fill=(100,100,100), width=1)

    path = os.path.join(BASE_DIR, "receipt.pdf")
    img.save(path, "PDF")
    return path

class App:
    def __init__(self, page: ft.Page):
        self.page = page
        page.title = "حسابداری سبحان"
        page.theme_mode = ft.ThemeMode.DARK
        page.bgcolor = BG; page.padding = 16; page.rtl = True
        page.scroll = ft.ScrollMode.AUTO
        page.window_width = 900; page.window_height = 800
        self.cash = 0.0; self.gold = 0.0; self.debts = {}; self.notes = []; self.history = []
        self.last_price = 0; self.manual_gold_profit = 0.0; self.selected_debt = None; self.search_text = ""
        self.load_data()

        self.lbl_date = ft.Text("", color="white70", text_align=ft.TextAlign.CENTER, size=13)
        self.lbl_stock = ft.Text("", size=17, weight=ft.FontWeight.BOLD, color=GOLD, text_align=ft.TextAlign.CENTER)
        self.btn_convert = ft.ElevatedButton("⇄  تبدیل پول به طلا", icon=ft.Icons.SWAP_HORIZ, bgcolor=GOLD, color="black", on_click=self.convert_all_cash_to_gold, style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=20), padding=14))
        self.lbl_price = ft.Text("", size=13, color="white54", text_align=ft.TextAlign.CENTER)
        header = ft.Container(content=ft.Column([
            ft.Text("✨ حسابداری سبحان ✨", size=27, weight=ft.FontWeight.BOLD, color=GOLD, text_align=ft.TextAlign.CENTER),
            self.lbl_date, self.lbl_stock, self.lbl_price,
            ft.Row([self.btn_convert], alignment=ft.MainAxisAlignment.CENTER),
        ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6),
            bgcolor=CARD, padding=18, border_radius=18, border=ft.border.all(1, BORDER))

        self.tab_buttons = {}; tabs = ft.Row(wrap=True, alignment=ft.MainAxisAlignment.CENTER, spacing=8)
        for key, label in [("home","🏠 خانه"),("sale","🛒 فروش"),("debt","🤝 بدهی / طلب"),("note","📝 یادداشت"),("history","📜 تاریخچه"),("calc","🧮 ماشین‌حساب")]:
            b = ft.ElevatedButton(label, on_click=lambda e, k=key: self.switch(k),
                                  style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=20), padding=12))
            self.tab_buttons[key] = b; tabs.controls.append(b)

        self.content = ft.Column(spacing=12)
        page.add(header, tabs, ft.Divider(color="#333333"), self.content)
        self.switch("home")

    def switch(self, tab):
        for k, b in self.tab_buttons.items():
            b.bgcolor = GOLD if k == tab else "#2A2A2A"
            b.color = "black" if k == tab else "white"
        builders = {"home": self.view_home, "sale": self.view_sale, "debt": self.view_debt,
                    "note": self.view_note, "history": self.view_history, "calc": self.view_calc}
        self.content.controls = builders[tab](); self.refresh()

    def card(self, title, controls):
        return ft.Container(content=ft.Column([
            ft.Text(title, color=GOLD, weight=ft.FontWeight.BOLD, size=17),
            ft.Divider(color="#333333")] + controls, spacing=10,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            bgcolor=CARD, padding=16, border_radius=16, border=ft.border.all(1, BORDER))

    def view_home(self):
        self.search_field = ft.TextField(label="🔍 جستجو در بدهی و یادداشت", prefix_icon=ft.Icons.SEARCH, on_change=self.on_search)
        self.lbl_summary = ft.Text("", size=15)
        self.summary_row = ft.Row([
            ft.Container(self.lbl_summary, expand=1),
            ft.IconButton(ft.Icons.EDIT, tooltip="تنظیم دستی سود طلا", icon_color=GOLD, icon_size=26, on_click=self.adjust_gold_profit_dialog)
        ], vertical_alignment=ft.CrossAxisAlignment.START, spacing=2)
        return [
            self.card("📊 موجودی و خلاصه کل", [self.summary_row,
                ft.Row([ft.ElevatedButton("⚙️ تنظیم موجودی اولیه", icon=ft.Icons.SETTINGS, on_click=self.set_stock_dialog),
                        ft.ElevatedButton("💾 بکاپ بگیر", icon=ft.Icons.BACKUP, on_click=self.backup)], wrap=True)]),
            self.card("⚡ دسترسی سریع", [self.search_field,
                ft.Row([gold_btn("🛒 فروش جدید", lambda e: self.switch("sale")),
                        ft.ElevatedButton("🤝 بدهی / طلب", on_click=lambda e: self.switch("debt")),
                        ft.ElevatedButton("📝 یادداشت", on_click=lambda e: self.switch("note"))], wrap=True)])]

    def view_sale(self):
        self.ent_weight = ft.TextField(label="1) وزن طلا (گرم)", keyboard_type=ft.KeyboardType.NUMBER)
        self.ent_price = ft.TextField(label="2) قیمت هر گرم (تومان)", keyboard_type=ft.KeyboardType.NUMBER)
        self.ent_profit = ft.TextField(label="3) درصد سود (%)", value="5", keyboard_type=ft.KeyboardType.NUMBER)
        return [self.card("🛒 ثبت معامله فروش", [self.ent_weight, self.ent_price, self.ent_profit,
                gold_btn("🚀 ثبت فروش و صدور رسید PDF", self.process_sale)])]

    def view_debt(self):
        self.debt_list = ft.Column(spacing=6)
        return [self.card("🤝 بدهی / طلب", [
            ft.Text("شخص رو انتخاب کن ← بعد دکمه موردنظر رو بزن", size=13, color="white54"), self.debt_list,
            ft.Row([ft.ElevatedButton("➕ ثبت بدهی / طلب", bgcolor=GREEN, color="white", on_click=self.add_debt_dialog),
                    ft.ElevatedButton("💳 تسویه تکه‌ای", bgcolor=RED, color="white", on_click=self.settle_debt_dialog)], wrap=True),
            ft.Row([ft.ElevatedButton("👤 گردش شخص", on_click=self.view_customer),
                    ft.ElevatedButton("✏️ ویرایش مانده", on_click=self.edit_debt_dialog),
                    ft.OutlinedButton("🗑 حذف شخص", on_click=self.delete_debt)], wrap=True)])]

    def view_note(self):
        self.note_list = ft.Column(spacing=8)
        return [self.card("📝 یادداشت‌ها (نمایش کامل)", [self.note_list]),
                gold_btn("✍️ یادداشت جدید", self.add_note_dialog)]

    def view_history(self):
        self.history_list = ft.Column(spacing=6)
        return [self.card("📜 تاریخچه معاملات فروش", [self.history_list])]

    def view_calc(self):
        self.calc_price = ft.TextField(label="قیمت هر گرم (تومان)", keyboard_type=ft.KeyboardType.NUMBER)
        self.calc_weight = ft.TextField(label="وزن (گرم)", keyboard_type=ft.KeyboardType.NUMBER)
        self.calc_profit = ft.TextField(label="سود (%)", value="5", keyboard_type=ft.KeyboardType.NUMBER)
        self.lbl_calc = ft.Text("نتیجه: ---", size=16, weight=ft.FontWeight.BOLD, color=GOLD)
        return [self.card("🧮 ماشین‌حساب قیمت طلا", [self.calc_price, self.calc_weight, self.calc_profit,
                self.lbl_calc, gold_btn("حساب کن", self.calculate)])]

    def convert_all_cash_to_gold(self, e):
        if self.cash <= 0:
            return self.msg("تبدیل پول به طلا", "پولی در موجودی نیست که تبدیل کنی! 💵")
        def ok(v):
            try:
                price = float(v[0] or 0)
            except ValueError:
                return self.msg("خطا ❌", "قیمت هر گرم رو عدد درست وارد کن!")
            if price <= 0:
                return self.msg("خطا ❌", "قیمت هر گرم طلا رو وارد کن!")
            old_cash = self.cash
            gained = old_cash / price
            self.last_price = price
            self.gold += gained
            self.cash = 0.0
            self.save_data(); self.refresh()
            self.msg("تبدیل انجام شد ✅", f"💵 {fa(old_cash)} تومان کل پول تبدیل شد\n➜ 🟡 {gained:.3f} گرم طلا اضافه شد\n(هر گرم: {fa(price)} تومان)")
        self.ask("💵 تبدیل کل پول به طلا 🟡", [f"قیمت هر گرم طلا (تومان):\nکل پول موجود: {fa(self.cash)} تومان\nهمه‌ش تبدیل می‌شود:"], ok, keyboard=[ft.KeyboardType.NUMBER], defaults=[str(int(self.last_price)) if self.last_price else ""])

    def adjust_gold_profit_dialog(self, e):
        total_sout = self.gold_profit()[0] * 1000
        amount_field = ft.TextField(label="مقدار (صوت) - مثلا 102", keyboard_type=ft.KeyboardType.NUMBER)
        def apply(sign, ev):
            try:
                sout = float(amount_field.value or 0)
            except ValueError:
                self.page.close(dlg); return self.msg("خطا ❌", "عدد درست وارد کنید!")
            if sout <= 0:
                self.page.close(dlg); return self.msg("خطا ❌", "مقدار صوت رو وارد کن!")
            self.manual_gold_profit += sign * sout / 1000.0
            self.save_data(); self.refresh()
            self.page.close(dlg)
            act = "به جیب زدی 💸" if sign < 0 else "اضافه شد 📈"
            self.msg("سود طلا تنظیم شد ✅", f"{sout:.0f} صوت {act}\nسود فعلی: {self.gold_profit()[0]*1000:.0f} صوت ({self.gold_profit()[0]:.3f} گرم)")
        btn_sub = ft.ElevatedButton("📉 به جیب زدم - کم کن", bgcolor=RED, color="white", expand=1, on_click=lambda ev: apply(-1, ev))
        btn_add = ft.ElevatedButton("📈 اضافه کن", bgcolor=GREEN, color="white", expand=1, on_click=lambda ev: apply(1, ev))
        dlg = ft.AlertDialog(title=ft.Text("🏆 سود طلا (صوت)", color=GOLD),
            content=ft.Column([ft.Text(f"سود فعلی: {total_sout:.0f} صوت ({total_sout/1000:.3f} گرم)\n\nمثلا سودت 308 صوته، 102 صوت به جیب می‌زنی ← کم کن 📉\nیا می‌خوای اضافه کنی ← اضافه کن 📈", size=14), amount_field, ft.Row([btn_sub, btn_add], spacing=10)], tight=True, spacing=12),
            actions=[ft.TextButton("❌ لغو", on_click=lambda ev: self.page.close(dlg))])
        self.page.open(dlg)

    def gold_profit(self):
        sales_gold=sum(float(h.get("weight",0))*float(h.get("profit",0))/100 for h in self.history)
        net_gold=sum(float(r.get("gold",0)) if isinstance(r,dict) else 0 for r in self.debts.values())
        net_cash=sum(float(r.get("cash",0)) if isinstance(r,dict) else 0 for r in self.debts.values())
        net_cash_gold=(net_cash/self.last_price) if self.last_price else 0
        total = sales_gold+net_gold+net_cash_gold+self.manual_gold_profit
        return total, sales_gold, net_gold, net_cash_gold

    def load_data(self):
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, encoding="utf-8") as f: d = json.load(f)
                self.cash = float(d.get("cash", 0)); self.gold = float(d.get("gold", 0))
                self.notes = d.get("notes", []); self.history = d.get("history", [])
                self.last_price = float(d.get("last_price", 0)); self.manual_gold_profit = float(d.get("manual_gold_profit", 0)); self.debts = {}
                for name, v in d.get("debts", {}).items():
                    if isinstance(v, dict):
                        self.debts[name] = {"cash": float(v.get("cash", 0)), "gold": float(v.get("gold", 0)), "payments": v.get("payments", [])}
                    else:
                        self.debts[name] = {"cash": float(v), "gold": 0.0, "payments": []}
            except Exception:
                pass

    def save_data(self):
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump({"cash": self.cash, "gold": self.gold, "debts": self.debts, "notes": self.notes,
                       "history": self.history, "last_price": self.last_price, "manual_gold_profit": self.manual_gold_profit}, f, ensure_ascii=False)

    def msg(self, title, text, receipt=None):
        actions = [ft.TextButton("باشه", on_click=lambda e: self.page.close(dlg))]
        if receipt:
            def copy_it(e):
                self.page.clipboard.set(receipt); self.page.close(dlg)
                self.msg("کپی شد ✅", "رسید کپی شد! توی واتساپ پیست کن 📱")
            actions.insert(0, gold_btn("📋 کپی رسید برای واتساپ", copy_it))
        dlg = ft.AlertDialog(title=ft.Text(title, color=GOLD), content=ft.Text(text), actions=actions)
        self.page.open(dlg)

    def ask(self, title, labels, on_ok, keyboard=None, defaults=None):
        fields = []
        for i, l in enumerate(labels):
            kt = keyboard[i] if keyboard and i < len(keyboard) else None
            val = defaults[i] if defaults and i < len(defaults) else ""
            fields.append(ft.TextField(label=l, keyboard_type=kt, value=val, multiline=("یادداشت" in l or "متن" in l)))
        def ok(e):
            self.page.close(dlg); on_ok([f.value.strip() if f.value else "" for f in fields])
        dlg = ft.AlertDialog(title=ft.Text(title, color=GOLD),
            content=ft.Column(fields, tight=True, spacing=10),
            actions=[ft.TextButton("❌ لغو", on_click=lambda e: self.page.close(dlg)), gold_btn("✅ تایید", ok)])
        self.page.open(dlg)

    def process_sale(self, e):
        try:
            w = float(self.ent_weight.value); price = float(self.ent_price.value); pct = float(self.ent_profit.value or 0)
        except (TypeError, ValueError):
            return self.msg("خطا ❌", "لطفاً اعداد درست وارد کنید!")
        if w > self.gold:
            return self.msg("خطا ❌", "موجودی طلا کافی نیست!")
        total = w * price * (1 + pct/100); self.last_price = price; self.gold -= w; self.cash += total
        self.history.append({"date": today_str(), "weight": w, "price": price, "profit": pct, "total": total})
        self.ent_weight.value = ""; self.ent_price.value = ""; self.save_data(); self.refresh()
        receipt = (f"🧾 رسید فروش - حسابداری سبحان\n📅 تاریخ: {today_str()}\n🟡 وزن: {w:.3f} گرم\n"
                   f"💰 قیمت هر گرم: {fa(price)} تومان\n📈 سود: {pct}%\n✅ مبلغ نهایی: {fa(total)} تومان\nبا تشکر 🌹")
        pdf_path = make_receipt_pdf(w, price, pct, total)
        if pdf_path:
            try: webbrowser.open(pdf_path)
            except Exception: pass
            receipt += "\n\n📄 رسید PDF (با مهر و امضا) ساخته شد: receipt.pdf"
        self.msg("✅ معامله ثبت شد!", receipt, receipt=receipt)

    def delete_history(self, i):
        h = self.history.pop(i); self.gold += float(h["weight"]); self.cash -= float(h["total"])
        self.save_data(); self.refresh()

    def calculate(self, e):
        try:
            price = float(self.calc_price.value); w = float(self.calc_weight.value); pct = float(self.calc_profit.value or 0)
        except (TypeError, ValueError):
            self.lbl_calc.value = "❌ عدد درست وارد کن!"; return self.page.update()
        base = price*w
        self.lbl_calc.value = f"مبلغ خام: {fa(base)} تومان | با سود {pct}%: {fa(base*(1+pct/100))} تومان"
        self.page.update()

    def backup(self, e):
        self.save_data()
        dest = os.path.join(BASE_DIR, f"backup_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        shutil.copy(DATA_FILE, dest); self.msg("💾 بکاپ گرفته شد!", dest)

    def on_search(self, e):
        self.search_text = (e.control.value or "").strip(); self.refresh()

    def set_stock_dialog(self, e):
        def ok(v):
            try:
                self.gold = float(v[0] or 0); self.cash = float(v[1] or 0)
                if v[2]: self.last_price = float(v[2])
                self.save_data(); self.refresh()
            except ValueError:
                self.msg("خطا ❌", "عدد درست وارد کنید!")
        self.ask("تنظیم موجودی اولیه", ["موجودی طلا (گرم):", "موجودی نقد (تومان):", "قیمت امروز هر گرم طلا:"],
                 ok, keyboard=[ft.KeyboardType.NUMBER]*3,
                 defaults=["", "", str(int(self.last_price)) if self.last_price else ""])

    def add_debt_dialog(self, e):
        name_field = ft.TextField(label="نام شخص:")
        cash_field = ft.TextField(label="مبلغ نقدی (تومان) - نداری خالی بذار", keyboard_type=ft.KeyboardType.NUMBER)
        gold_field = ft.TextField(label="وزن طلا (گرم) - نداری خالی بذار", keyboard_type=ft.KeyboardType.NUMBER)
        state = {"type": "debt"}
        btn_debt = ft.ElevatedButton("🔴 بدهی", bgcolor=RED, color="white", expand=1)
        btn_claim = ft.ElevatedButton("🟢 طلب", bgcolor=GREY, color="white", expand=1)
        def pick_debt(ev): state["type"]="debt"; btn_debt.bgcolor=RED; btn_claim.bgcolor=GREY; self.page.update()
        def pick_claim(ev): state["type"]="claim"; btn_claim.bgcolor=GREEN; btn_debt.bgcolor=GREY; self.page.update()
        btn_debt.on_click=pick_debt; btn_claim.on_click=pick_claim
        def ok(ev):
            name = name_field.value.strip() if name_field.value else ""
            if not name: self.page.close(dlg); return self.msg("خطا ❌", "نام شخص رو بنویس!")
            try: cash=float(cash_field.value or 0); gold=float(gold_field.value or 0)
            except ValueError: self.page.close(dlg); return self.msg("خطا ❌", "عدد درست وارد کنید!")
            if cash==0 and gold==0: self.page.close(dlg); return self.msg("خطا ❌", "یا پول یا طلا رو وارد کن!")
            sign = 1 if state["type"]=="claim" else -1
            rec = self.debts.setdefault(name, {"cash":0.0,"gold":0.0,"payments":[]})
            rec["cash"]+=sign*cash; rec["gold"]+=sign*gold
            self.page.close(dlg); self.save_data(); self.refresh()
        dlg = ft.AlertDialog(title=ft.Text("ثبت بدهی / طلب", color=GOLD),
            content=ft.Column([ft.Text("اول نوع رو انتخاب کن:", weight=ft.FontWeight.BOLD, size=16),
                ft.Row([btn_debt,btn_claim], spacing=10),
                ft.Text("🔴 بدهی = ما بدهکاریم\n🟢 طلب = اون بدهکاره", size=13, color="white70"),
                name_field, cash_field, gold_field], tight=True, spacing=12),
            actions=[ft.TextButton("❌ لغو", on_click=lambda ev: self.page.close(dlg)), gold_btn("✅ ثبت کن", ok)])
        self.page.open(dlg)

    def settle_debt_dialog(self, e):
        if not self.selected_debt: return self.msg("تسویه", "اول روی یک شخص لمس کن 👆")
        name = self.selected_debt; rec = self.debts[name]
        def ok(v):
            try: cash_pay=float(v[0] or 0); gold_pay=float(v[1] or 0)
            except ValueError: return self.msg("خطا ❌", "عدد درست وارد کنید!")
            if cash_pay==0 and gold_pay==0: return self.msg("تسویه", "مقدار پول یا طلا وارد کن!")
            notes=[]
            if cash_pay>0:
                if rec["cash"]>0:
                    if cash_pay>rec["cash"]: return self.msg("خطا ❌", f"بیشتر از مانده پول ({fa(rec['cash'])}) نباید بدی!")
                    self.cash+=cash_pay; rec["cash"]-=cash_pay; notes.append(f"💰 پول گرفتی: {fa(cash_pay)} تومان")
                elif rec["cash"]<0:
                    if cash_pay>abs(rec["cash"]): return self.msg("خطا ❌", f"بیشتر از بدهی پول ({fa(abs(rec['cash']))}) نباید بدی!")
                    if cash_pay>self.cash: return self.msg("خطا ❌", "پول کافی در صندوق نیست!")
                    self.cash-=cash_pay; rec["cash"]+=cash_pay; notes.append(f"💰 پول دادی: {fa(cash_pay)} تومان")
                else: return self.msg("خطا ❌", "این شخص بدهی/طلب پول نداره!")
            if gold_pay>0:
                if rec["gold"]>0:
                    if gold_pay>rec["gold"]: return self.msg("خطا ❌", f"بیشتر از مانده طلا ({rec['gold']:.3f} گرم) نباید بدی!")
                    self.gold+=gold_pay; rec["gold"]-=gold_pay; notes.append(f"🟡 طلا گرفتی: {gold_pay:.3f} گرم")
                elif rec["gold"]<0:
                    if gold_pay>abs(rec["gold"]): return self.msg("خطا ❌", f"بیشتر از بدهی طلا ({abs(rec['gold']):.3f} گرم) نباید بدی!")
                    if gold_pay>self.gold: return self.msg("خطا ❌", "طلای کافی در انبار نیست!")
                    self.gold-=gold_pay; rec["gold"]+=gold_pay; notes.append(f"🟡 طلا دادی: {gold_pay:.3f} گرم")
                else: return self.msg("خطا ❌", "این شخص بدهی/طلب طلا نداره!")
            rec.setdefault("payments",[]).append({"date":today_str(),"cash":cash_pay,"gold":gold_pay,"text":" + ".join(notes)})
            msg_text="قسط ثبت شد ✅\n\n"+"\n".join(notes)+f"\n\n💰 مانده پول: {fa(rec['cash'])} تومان\n🟡 مانده طلا: {rec['gold']:.3f} گرم"
            if abs(rec["cash"])<0.5 and abs(rec["gold"])<0.001:
                del self.debts[name]; self.selected_debt=None; msg_text+="\n\n🎉 کامل تسویه شد!"
            self.save_data(); self.refresh(); self.msg("تسویه تکه‌ای ✅", msg_text)
        self.ask(f"تسویه {name}\n💰 مانده پول: {fa(rec['cash'])} تومان\n🟡 مانده طلا: {rec['gold']:.3f} گرم",
                 ["پول این قسط (تومان) - نداری 0:", "طلای این قسط (گرم) - نداری 0:"], ok, keyboard=[ft.KeyboardType.NUMBER]*2)

    def view_customer(self, e):
        if not self.selected_debt: return self.msg("گردش شخص", "اول روی یک شخص لمس کن 👆")
        rec=self.debts[self.selected_debt]; pays=rec.get("payments",[])
        text=f"👤 {self.selected_debt}\n💰 پول: {fa(rec['cash'])} تومان\n🟡 طلا: {rec['gold']:.3f} گرم\n\n📜 پرداخت‌ها:\n" + ("\n".join([f"{i+1}. {p['date']} - {p['text']}" for i,p in enumerate(pays)]) if pays else "— هنوز پرداختی ثبت نشده —")
        self.msg("گردش شخص", text)

    def edit_debt_dialog(self, e):
        if not self.selected_debt: return self.msg("ویرایش", "اول روی یک شخص لمس کن 👆")
        name=self.selected_debt; rec=self.debts[name]
        def ok(v):
            try: rec["cash"]=float(v[0] or 0); rec["gold"]=float(v[1] or 0)
            except ValueError: return self.msg("خطا ❌", "عدد درست وارد کنید!")
            self.save_data(); self.refresh()
            self.msg("ویرایش شد ✅", f"{name}\n💰 {fa(rec['cash'])} | 🟡 {rec['gold']:.3f}\n(مثبت=طلب 🟢، منفی=بدهی 🔴)")
        self.ask(f"ویرایش مانده {name}", ["مانده پول (مثبت=طلب، منفی=بدهی):", "مانده طلا (مثبت=طلب، منفی=بدهی):"],
                 ok, keyboard=[ft.KeyboardType.NUMBER]*2, defaults=[str(int(rec["cash"])), str(rec["gold"])])

    def delete_debt(self, e):
        if self.selected_debt in self.debts:
            del self.debts[self.selected_debt]; self.selected_debt=None; self.save_data(); self.refresh()
        else: self.msg("حذف", "اول یک شخص را انتخاب کن 👆")

    def add_note_dialog(self, e):
        def ok(v):
            if v[0]: self.notes.append(v[0]); self.save_data(); self.refresh()
        self.ask("یادداشت جدید", ["متن کامل یادداشت:"], ok)

    def delete_note_at(self, i):
        self.notes.pop(i); self.save_data(); self.refresh()

    def refresh(self):
        self.lbl_date.value=f"تاریخ: {today_str()}"
        self.lbl_stock.value=f"💵 نقد: {fa(self.cash)} تومان\n🟡 طلا: {self.gold:.3f} گرم"
        self.lbl_price.value=f"قیمت روز هر گرم: {fa(self.last_price)} تومان" if self.last_price else "قیمت روز طلا: ثبت نشده"
        q=self.search_text
        if hasattr(self,"lbl_summary"):
            tc=sum(r["cash"] for r in self.debts.values() if r["cash"]>0)
            tg=sum(r["gold"] for r in self.debts.values() if r["gold"]>0)
            dc=sum(-r["cash"] for r in self.debts.values() if r["cash"]<0)
            dg=sum(-r["gold"] for r in self.debts.values() if r["gold"]<0)
            gp, sg, ng, ncg = self.gold_profit()
            self.lbl_summary.value=(f"🟢 کل طلب ما: {fa(tc)} تومان | {tg:.3f} گرم\n"
                                    f"🔴 کل بدهی ما: {fa(dc)} تومان | {dg:.3f} گرم\n"
                                    f"🏆 سود طلا: {gp:.3f} گرم ({gp*1000:.0f} صوت)\n"
                                    f"(فروش: {sg*1000:.0f} صوت + خالص بدهی/طلب طلا: {ng*1000:.0f} صوت + خالص طلب/بدهی پول به طلا: {ncg*1000:.0f} صوت + تنظیم دستی: {self.manual_gold_profit*1000:.0f} صوت)")
        if hasattr(self,"debt_list"):
            self.debt_list.controls.clear()
            shown=[(n,r) for n,r in self.debts.items() if q in n]
            if not shown:
                self.debt_list.controls.append(ft.Text("— بدهی‌ای ندارید —" if not q else "🔍 چیزی پیدا نشد", color="white54"))
            for name,rec in shown:
                sel=(name==self.selected_debt); parts=[]; is_claim=rec["cash"]>0 or rec["gold"]>0
                if rec["cash"]>0: parts.append("🟢 طلب پول")
                elif rec["cash"]<0: parts.append("🔴 بدهی پول")
                if rec["gold"]>0: parts.append("🟢 طلب طلا")
                elif rec["gold"]<0: parts.append("🔴 بدهی طلا")
                sub=" | ".join(parts) or "تسویه شده"; pays=rec.get("payments",[])
                if pays: sub+=f"\nآخرین قسط {pays[-1]['date']}: {pays[-1]['text']} (قسط {len(pays)})"
                self.debt_list.controls.append(ft.Container(
                    content=ft.ListTile(leading=ft.Icon(ft.Icons.PERSON, color=GOLD),
                        title=ft.Text(f"{name} | 💰 {fa(abs(rec['cash']))} تومان | 🟡 {abs(rec['gold']):.3f} گرم",
                                      color=GOLD if sel else "white", weight=ft.FontWeight.BOLD if sel else None),
                        subtitle=ft.Text(sub), on_click=lambda e,n=name: self.select_debt(n)),
                    bgcolor="#333333" if sel else "#252525", padding=6, border_radius=12,
                    border=ft.border.all(1, GREEN if is_claim and not sel else RED if not sel else GOLD))) 
        if hasattr(self,"note_list"):
            self.note_list.controls.clear()
            shown_notes=[(i,n) for i,n in enumerate(self.notes) if q in n]
            if not shown_notes:
                self.note_list.controls.append(ft.Text("— یادداشتی ندارید —" if not q else "🔍 چیزی پیدا نشد", color="white54"))
            for i,n in shown_notes:
                self.note_list.controls.append(ft.Container(
                    content=ft.Row([ft.Text(f"{i+1}. {n}", expand=1),
                        ft.IconButton(ft.Icons.DELETE, icon_color="red400", on_click=lambda e,idx=i: self.delete_note_at(idx))],
                        vertical_alignment=ft.CrossAxisAlignment.START),
                    bgcolor="#252525", padding=12, border_radius=12, border=ft.border.all(1,"#333333")))
        if hasattr(self,"history_list"):
            self.history_list.controls.clear()
            if not self.history:
                self.history_list.controls.append(ft.Text("— هنوز معامله‌ای ثبت نشده —", color="white54"))
            for i in range(len(self.history)-1,-1,-1):
                h=self.history[i]
                self.history_list.controls.append(ft.Container(
                    content=ft.Row([ft.Text(f"📅 {h['date']} | 🟡 {h['weight']:.3f} گرم | 💰 هر گرم {fa(h['price'])} | 📈 {h['profit']}% | ✅ {fa(h['total'])} تومان", expand=1),
                        ft.IconButton(ft.Icons.DELETE, icon_color="red400", on_click=lambda e,idx=i: self.delete_history(idx))],
                        vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    bgcolor="#252525", padding=12, border_radius=12, border=ft.border.all(1,"#333333")))
        self.page.update()

    def select_debt(self, name):
        self.selected_debt=None if self.selected_debt==name else name; self.refresh()

def main(page: ft.Page):
    App(page)

if __name__ == "__main__":
    ft.app(main)
