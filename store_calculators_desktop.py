from __future__ import annotations

import math
import tkinter as tk
from tkinter import ttk, messagebox


class StoreCalculatorsApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("حاسبات المتاجر")
        self.root.geometry("980x820")
        self.root.minsize(900, 700)
        self.root.configure(bg="#f5f7fb")

        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass

        self.style.configure("TFrame", background="#f5f7fb")
        self.style.configure("Card.TFrame", background="#ffffff")
        self.style.configure("Header.TLabel", background="#f5f7fb", font=("Arial", 20, "bold"), foreground="#1f2937")
        self.style.configure("Section.TLabel", background="#ffffff", font=("Arial", 13, "bold"), foreground="#111827")
        self.style.configure("Body.TLabel", background="#ffffff", font=("Arial", 10), foreground="#374151")
        self.style.configure("Result.TLabel", background="#ffffff", font=("Arial", 11, "bold"), foreground="#2563eb")
        self.style.configure("TButton", font=("Arial", 10, "bold"))
        self.style.configure("TEntry", padding=5)

        header = ttk.Label(root, text="📊 حاسبات المتاجر", style="Header.TLabel")
        header.pack(pady=(18, 10))

        main = ttk.Frame(root)
        main.pack(fill="both", expand=True, padx=16, pady=8)

        left = ttk.Frame(main)
        right = ttk.Frame(main)
        left.pack(side="left", fill="both", expand=True, padx=(0, 8))
        right.pack(side="left", fill="both", expand=True, padx=(8, 0))

        self.entries: dict[str, ttk.Entry] = {}
        self.results: dict[str, ttk.Label] = {}

        self.build_cogs(left)
        self.build_break_even(left)
        self.build_conversion(left)
        self.build_cac(left)
        self.build_roas(left)

        self.build_sell_through(right)
        self.build_retention(right)
        self.build_bounce(right)
        self.build_gmroi(right)
        self.build_budget(right)

        summary_wrap = ttk.Frame(root, style="Card.TFrame")
        summary_wrap.pack(fill="x", padx=16, pady=(8, 16))
        summary_inner = ttk.Frame(summary_wrap, style="Card.TFrame")
        summary_inner.pack(fill="x", padx=14, pady=14)

        ttk.Label(summary_inner, text="الملخص السريع", style="Section.TLabel").pack(anchor="e", pady=(0, 10))
        self.summary_text = tk.Text(
            summary_inner,
            height=9,
            font=("Arial", 10),
            bg="#ffffff",
            fg="#111827",
            relief="flat",
            wrap="word"
        )
        self.summary_text.pack(fill="x", expand=True)
        self.summary_text.insert("1.0", "أدخل القيم في أي حاسبة ثم اضغط احسب.\n")
        self.summary_text.config(state="disabled")

        btn_row = ttk.Frame(summary_inner, style="Card.TFrame")
        btn_row.pack(anchor="w", pady=(10, 0))

        ttk.Button(btn_row, text="تحديث الملخص", command=self.update_summary).pack(side="left", padx=(0, 8))
        ttk.Button(btn_row, text="مسح جميع الحقول", command=self.clear_all).pack(side="left")

    def create_card(self, parent: ttk.Frame, title: str) -> ttk.Frame:
        outer = ttk.Frame(parent, style="Card.TFrame")
        outer.pack(fill="x", pady=8)
        inner = ttk.Frame(outer, style="Card.TFrame")
        inner.pack(fill="x", padx=14, pady=14)
        ttk.Label(inner, text=title, style="Section.TLabel").pack(anchor="e", pady=(0, 10))
        return inner

    def add_entry(self, parent: ttk.Frame, key: str, label_text: str) -> ttk.Entry:
        row = ttk.Frame(parent, style="Card.TFrame")
        row.pack(fill="x", pady=4)
        entry = ttk.Entry(row, justify="right")
        entry.pack(side="left", fill="x", expand=True)
        ttk.Label(row, text=label_text, style="Body.TLabel", width=24, anchor="e").pack(side="right", padx=(10, 0))
        self.entries[key] = entry
        return entry

    def add_result(self, parent: ttk.Frame, key: str) -> ttk.Label:
        lbl = ttk.Label(parent, text="", style="Result.TLabel", anchor="e", justify="right")
        lbl.pack(anchor="e", pady=(10, 0))
        self.results[key] = lbl
        return lbl

    def get_float(self, key: str) -> float:
        raw = self.entries[key].get().strip()
        if raw == "":
            return 0.0
        try:
            return float(raw)
        except ValueError:
            raise ValueError("الرجاء إدخال أرقام صحيحة فقط.")

    def set_result(self, key: str, text: str) -> None:
        self.results[key].config(text=text)
        self.update_summary()

    def show_error(self, text: str) -> None:
        messagebox.showerror("خطأ", text)

    def build_cogs(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "1) حاسبة تكلفة البضاعة المباعة (COGS)")
        self.add_entry(card, "cogs_product", "تكلفة المنتج")
        self.add_entry(card, "cogs_mfg", "تكلفة التصنيع")
        self.add_entry(card, "cogs_pack", "تكلفة التغليف")
        self.add_entry(card, "cogs_ship", "تكلفة الشحن")
        ttk.Button(card, text="احسب", command=self.calc_cogs).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "cogs")

    def calc_cogs(self) -> None:
        try:
            total = (
                self.get_float("cogs_product")
                + self.get_float("cogs_mfg")
                + self.get_float("cogs_pack")
                + self.get_float("cogs_ship")
            )
            self.set_result("cogs", f"إجمالي تكلفة البضاعة = {total:.2f}")
        except ValueError as e:
            self.show_error(str(e))

    def build_break_even(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "2) حاسبة نقطة التعادل")
        self.add_entry(card, "be_fixed", "التكاليف الثابتة")
        self.add_entry(card, "be_price", "سعر بيع الوحدة")
        self.add_entry(card, "be_variable", "التكلفة المتغيرة للوحدة")
        ttk.Button(card, text="احسب", command=self.calc_break_even).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "break_even")

    def calc_break_even(self) -> None:
        try:
            fixed = self.get_float("be_fixed")
            price = self.get_float("be_price")
            variable = self.get_float("be_variable")
            margin = price - variable
            if margin <= 0:
                self.show_error("يجب أن يكون سعر البيع أكبر من التكلفة المتغيرة.")
                return
            units = math.ceil(fixed / margin)
            revenue = units * price
            self.set_result("break_even", f"الوحدات = {units} | إيراد التعادل = {revenue:.2f}")
        except ValueError as e:
            self.show_error(str(e))

    def build_conversion(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "3) حاسبة معدل التحويل")
        self.add_entry(card, "conv_visitors", "عدد الزوار")
        self.add_entry(card, "conv_buyers", "عدد المشترين")
        ttk.Button(card, text="احسب", command=self.calc_conversion).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "conversion")

    def calc_conversion(self) -> None:
        try:
            visitors = self.get_float("conv_visitors")
            buyers = self.get_float("conv_buyers")
            if visitors <= 0:
                self.show_error("عدد الزوار يجب أن يكون أكبر من صفر.")
                return
            rate = (buyers / visitors) * 100
            self.set_result("conversion", f"معدل التحويل = {rate:.2f}%")
        except ValueError as e:
            self.show_error(str(e))

    def build_cac(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "4) حاسبة تكلفة الاستحواذ على العميل (CAC)")
        self.add_entry(card, "cac_marketing", "إجمالي تكلفة التسويق والإعلانات")
        self.add_entry(card, "cac_customers", "عدد العملاء الجدد")
        ttk.Button(card, text="احسب", command=self.calc_cac).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "cac")

    def calc_cac(self) -> None:
        try:
            marketing = self.get_float("cac_marketing")
            customers = self.get_float("cac_customers")
            if customers <= 0:
                self.show_error("عدد العملاء الجدد يجب أن يكون أكبر من صفر.")
                return
            value = marketing / customers
            self.set_result("cac", f"CAC = {value:.2f}")
        except ValueError as e:
            self.show_error(str(e))

    def build_roas(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "5) حاسبة العائد على الإنفاق الإعلاني (ROAS)")
        self.add_entry(card, "roas_revenue", "الإيراد الناتج من الإعلانات")
        self.add_entry(card, "roas_spend", "الإنفاق الإعلاني")
        ttk.Button(card, text="احسب", command=self.calc_roas).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "roas")

    def calc_roas(self) -> None:
        try:
            revenue = self.get_float("roas_revenue")
            spend = self.get_float("roas_spend")
            if spend <= 0:
                self.show_error("الإنفاق الإعلاني يجب أن يكون أكبر من صفر.")
                return
            value = revenue / spend
            self.set_result("roas", f"ROAS = {value:.2f}x")
        except ValueError as e:
            self.show_error(str(e))

    def build_sell_through(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "6) حاسبة معدل بيع المخزون")
        self.add_entry(card, "sell_sold", "عدد الوحدات المباعة")
        self.add_entry(card, "sell_received", "عدد الوحدات المستلمة أو المتاحة")
        ttk.Button(card, text="احسب", command=self.calc_sell_through).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "sell")

    def calc_sell_through(self) -> None:
        try:
            sold = self.get_float("sell_sold")
            received = self.get_float("sell_received")
            if received <= 0:
                self.show_error("عدد الوحدات المتاحة يجب أن يكون أكبر من صفر.")
                return
            rate = (sold / received) * 100
            self.set_result("sell", f"معدل بيع المخزون = {rate:.2f}%")
        except ValueError as e:
            self.show_error(str(e))

    def build_retention(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "7) حاسبة معدل الاحتفاظ بالعملاء")
        self.add_entry(card, "ret_start", "عدد العملاء في بداية الفترة")
        self.add_entry(card, "ret_end", "عدد العملاء في نهاية الفترة")
        self.add_entry(card, "ret_new", "عدد العملاء الجدد خلال الفترة")
        ttk.Button(card, text="احسب", command=self.calc_retention).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "retention")

    def calc_retention(self) -> None:
        try:
            start = self.get_float("ret_start")
            end = self.get_float("ret_end")
            new = self.get_float("ret_new")
            if start <= 0:
                self.show_error("عدد العملاء في بداية الفترة يجب أن يكون أكبر من صفر.")
                return
            rate = ((end - new) / start) * 100
            self.set_result("retention", f"معدل الاحتفاظ = {rate:.2f}%")
        except ValueError as e:
            self.show_error(str(e))

    def build_bounce(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "8) حاسبة معدل الارتداد")
        self.add_entry(card, "bounce_bounced", "عدد الزيارات المرتدة")
        self.add_entry(card, "bounce_total", "إجمالي عدد الزيارات")
        ttk.Button(card, text="احسب", command=self.calc_bounce).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "bounce")

    def calc_bounce(self) -> None:
        try:
            bounced = self.get_float("bounce_bounced")
            total = self.get_float("bounce_total")
            if total <= 0:
                self.show_error("إجمالي عدد الزيارات يجب أن يكون أكبر من صفر.")
                return
            rate = (bounced / total) * 100
            self.set_result("bounce", f"معدل الارتداد = {rate:.2f}%")
        except ValueError as e:
            self.show_error(str(e))

    def build_gmroi(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "9) حاسبة GMROI")
        self.add_entry(card, "gmroi_margin", "إجمالي الهامش الربحي")
        self.add_entry(card, "gmroi_inventory", "متوسط تكلفة المخزون")
        ttk.Button(card, text="احسب", command=self.calc_gmroi).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "gmroi")

    def calc_gmroi(self) -> None:
        try:
            margin = self.get_float("gmroi_margin")
            inventory = self.get_float("gmroi_inventory")
            if inventory <= 0:
                self.show_error("متوسط تكلفة المخزون يجب أن يكون أكبر من صفر.")
                return
            value = margin / inventory
            self.set_result("gmroi", f"GMROI = {value:.2f}")
        except ValueError as e:
            self.show_error(str(e))

    def build_budget(self, parent: ttk.Frame) -> None:
        card = self.create_card(parent, "10) حاسبة ميزانية الأعمال")
        self.add_entry(card, "budget_income", "إجمالي الدخل")
        self.add_entry(card, "budget_expenses", "إجمالي المصروفات")
        ttk.Button(card, text="احسب", command=self.calc_budget).pack(anchor="e", pady=(10, 0))
        self.add_result(card, "budget")

    def calc_budget(self) -> None:
        try:
            income = self.get_float("budget_income")
            expenses = self.get_float("budget_expenses")
            net = income - expenses
            self.set_result("budget", f"صافي الميزانية = {net:.2f}")
        except ValueError as e:
            self.show_error(str(e))

    def clear_all(self) -> None:
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        for label in self.results.values():
            label.config(text="")
        self.summary_text.config(state="normal")
        self.summary_text.delete("1.0", tk.END)
        self.summary_text.insert("1.0", "تم مسح جميع الحقول.\n")
        self.summary_text.config(state="disabled")

    def update_summary(self) -> None:
        lines = []
        mapping = [
            ("cogs", "COGS"),
            ("break_even", "Break-even"),
            ("conversion", "Conversion"),
            ("cac", "CAC"),
            ("roas", "ROAS"),
            ("sell", "Sell-through"),
            ("retention", "Retention"),
            ("bounce", "Bounce"),
            ("gmroi", "GMROI"),
            ("budget", "Budget"),
        ]
        for key, title in mapping:
            text = self.results.get(key).cget("text")
            if text:
                lines.append(f"• {title}: {text}")

        if not lines:
            lines = ["أدخل القيم في أي حاسبة ثم اضغط احسب."]

        self.summary_text.config(state="normal")
        self.summary_text.delete("1.0", tk.END)
        self.summary_text.insert("1.0", "\n".join(lines))
        self.summary_text.config(state="disabled")


def main() -> None:
    root = tk.Tk()
    StoreCalculatorsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
