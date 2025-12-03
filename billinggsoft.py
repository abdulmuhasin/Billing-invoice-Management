import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import webbrowser, os

DB = "billing.db"

# ---------------- DATABASE ----------------
def init_db():
    conn = sqlite3.connect(DB)
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        price REAL
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        phone TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS invoices (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        cus_id INTEGER,
        total REAL,
        date TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS invoice_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        inv_id INTEGER,
        item_name TEXT,
        qty INTEGER,
        price REAL,
        subtotal REAL
    )""")

    conn.commit()
    conn.close()


# ---------------- MAIN APP ----------------
class BillingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Billing Software")
        self.cart = []

        self.setup_ui()
        self.refresh_products()
        self.refresh_customers()
        self.refresh_invoices()

    # ---------- UI ----------
    def setup_ui(self):
        frame = tk.Frame(self.root)
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        # PRODUCT SECTION
        tk.Label(frame, text="Products").grid(row=0, column=0, sticky="n")
        self.p_name = tk.Entry(frame)
        self.p_name.grid(row=1, column=0)
        tk.Label(frame, text="Name").grid(row=1, column=0, sticky="w")
        self.p_price = tk.Entry(frame)
        self.p_price.grid(row=2, column=0)
        tk.Label(frame, text="Price").grid(row=2, column=0, sticky="w")

        tk.Button(frame, text="Add Product", command=self.add_product).grid(row=3, column=0, pady=4)

        self.product_list = ttk.Treeview(frame, columns=("name", "price"), show="headings", height=8)
        self.product_list.heading("name", text="Name")
        self.product_list.heading("price", text="Price")
        self.product_list.grid(row=4, column=0, pady=6)
        tk.Button(frame, text="Add to Cart", command=self.add_to_cart).grid(row=5, column=0)

        # CART
        tk.Label(frame, text="Cart").grid(row=0, column=1)
        self.cart_list = ttk.Treeview(frame, columns=("name","qty","price","subtotal"), show="headings", height=8)
        for col in ("name","qty","price","subtotal"):
            self.cart_list.heading(col, text=col.title())
        self.cart_list.grid(row=1, column=1, rowspan=4)

        tk.Button(frame, text="Remove Item", command=self.remove_cart_item).grid(row=5, column=1, sticky="w")
        tk.Button(frame, text="Clear Cart", command=self.clear_cart).grid(row=6, column=1, sticky="w")

        # CUSTOMER

        tk.Label(frame, text="Customers").grid(row=0, column=3, sticky="n")

        self.cus_name = tk.Entry(frame)
        self.cus_name.grid(row=1, column=3)
        tk.Label(frame, text="Name").grid(row=1, column=2)

        self.cus_phone = tk.Entry(frame)
        self.cus_phone.grid(row=2, column=3)
        tk.Label(frame, text="phone").grid(row=2, column=2)

        tk.Button(frame, text="Add Customer", command=self.add_customer).grid(row=3, column=3)

       # SEARCH by phone
        tk.Label(frame, text="Search Phone").grid(row=4, column=4, sticky="w")
        self.search_phone = tk.Entry(frame)
        self.search_phone.grid(row=4, column=3, sticky="w")

        tk.Button(frame, text="Search", command=self.search_customer).grid(row=4, column=3, sticky="s")

        self.customer_box = ttk.Combobox(frame)
        self.customer_box.grid(row=6, column=3, pady=4)

        tk.Button(frame, text="Find Invoice By Phone", command=self.find_invoice_by_phone).grid(row=5, column=3, pady=10)

        # CHECKOUT
        tk.Button(frame, text="Checkout", command=self.checkout).grid(row=7, column=4, sticky="n")

        # INVOICE LIST
        tk.Label(frame, text="Invoices").grid(row=6, column=0)
        self.inv_list = tk.Listbox(frame, height=7)
        self.inv_list.grid(row=7, column=0, columnspan=3, sticky="we")
        self.inv_list.bind("<Double-Button-1>", self.open_invoice)

    # ---------- PRODUCT ----------
    def add_product(self):
        name = self.p_name.get()
        price = self.p_price.get()

        if not name or not price:
            messagebox.showwarning("Error", "Enter product details")
            return

        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("INSERT INTO products (name, price) VALUES (?, ?)", (name, float(price)))
        conn.commit()
        conn.close()

        self.refresh_products()
        self.p_name.delete(0, tk.END)
        self.p_price.delete(0, tk.END)
        messagebox.showinfo("Saved", "Product Added")

    def refresh_products(self):
        for item in self.product_list.get_children():
            self.product_list.delete(item)

        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("SELECT id, name, price FROM products")
        for row in c.fetchall():
            self.product_list.insert("", tk.END, iid=row[0], values=row[1:])
        conn.close()

    # ---------- CART ----------
    def add_to_cart(self):
        sel = self.product_list.selection()
        if not sel:
            messagebox.showerror("Error", "Select product")
            return

        pid = sel[0]
        name, price = self.product_list.item(pid, "values")

        qty = 1
        subtotal = float(price) * qty
        self.cart.append([name, qty, float(price), subtotal])

        self.update_cart_ui()

    def update_cart_ui(self):
        for item in self.cart_list.get_children():
            self.cart_list.delete(item)

        for item in self.cart:
            self.cart_list.insert("", tk.END, values=item)

    def remove_cart_item(self):
        sel = self.cart_list.selection()
        if sel:
            index = self.cart_list.index(sel[0])
            self.cart.pop(index)
            self.update_cart_ui()

    def clear_cart(self):
        self.cart = []
        self.update_cart_ui()

    # ---------- CUSTOMER ----------
    def add_customer(self):
        name = self.cus_name.get()
        phone = self.cus_phone.get()

        if not name:
            messagebox.showwarning("Error", "Customer name is required")
            return

        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("INSERT INTO customers (name, phone) VALUES (?, ?)", (name, phone))
        conn.commit()
        conn.close()

        self.refresh_customers()
        self.cus_name.delete(0, tk.END)
        self.cus_phone.delete(0, tk.END)
        messagebox.showinfo("Saved", "Customer Added")

    def refresh_customers(self):
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("SELECT id, name, phone FROM customers")
        self.customers = c.fetchall()
        conn.close()

        names = [f"{x[1]} ({x[2]})" for x in self.customers]
        self.customer_box["values"] = names

    def search_customer(self):
        phone = self.search_phone.get().strip()
        if not phone:
            messagebox.showwarning("Error", "Enter phone number to search")
            return
        
         # Find customer by phone
        matches = [c for c in self.customers if phone in c[2]]
        
        if len(matches) == 1:
            cus = matches[0]
            full = f"{cus[1]} ({cus[2]})"
            self.customer_box.set(full)
            return
        
        result = "\n".join([f"{c[1]} - {c[2]}" for c in matches])
        messagebox.showinfo("Multiple Matches", f"Select manually:\n\n{result}")

        if not matches:
            messagebox.showinfo("Not Found", "No customer found with this phone number")
            return
    
    def find_invoice_by_phone(self):
        phone = self.search_phone.get().strip()

        if not phone:
            messagebox.showwarning("Error", "Enter phone number")
            return

        conn = sqlite3.connect(DB)
        c = conn.cursor()

    # Find customer
        c.execute("SELECT id, name FROM customers WHERE phone LIKE ?", ('%' + phone + '%',))
        customers = c.fetchall()

        if not customers:
            messagebox.showinfo("Not Found", "No customer found with this phone number")
            conn.close()
            return

        if len(customers) > 1:
            names = "\n".join([f"{c[1]} (ID:{c[0]})" for c in customers])
            messagebox.showinfo("Multiple", f"Multiple Customers Found:\n\n{names}")
            conn.close()
            return

    # One customer found
        cus_id, name = customers[0]

    # Get invoices for this customer
        c.execute("SELECT id, date, total FROM invoices WHERE cus_id=?", (cus_id,))
        invoices = c.fetchall()
        conn.close()

        if not invoices:
            messagebox.showinfo("No Invoices", f"No invoices found for {name}")
            return

    # Display invoice list in new popup window
        win = tk.Toplevel(self.root)
        win.title(f"Invoices for {name}")
        win.geometry("400x300")

        tk.Label(win, text=f"Invoices for {name}", font=("Arial", 12, "bold")).pack(pady=5)

        lb = tk.Listbox(win, width=50, height=12)
        lb.pack(pady=10)

        for inv in invoices:
            lb.insert(tk.END, f"{inv[0]} | {inv[1]} | ₹{inv[2]}")

    # On double-click open invoice
        def open_selected_invoice(event):
            sel = lb.curselection()
            if sel:
                inv_text = lb.get(sel[0])
                inv_id = inv_text.split("|")[0].strip()
                webbrowser.open(f"invoice_{inv_id}.html")

        lb.bind("<Double-Button-1>", open_selected_invoice)

    # ---------- CHECKOUT ----------
    def checkout(self):
        if not self.cart:
            messagebox.showwarning("Error", "Cart is empty")
            return

        sel_cus = self.customer_box.get()
        if not sel_cus:
            messagebox.showwarning("Error", "Select customer")
            return

        # Get customer id
        idx = self.customer_box.current()
        cus_id = self.customers[idx][0]

        total = sum(i[3] for i in self.cart)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("INSERT INTO invoices (cus_id, total, date) VALUES (?, ?, ?)", (cus_id, total, now))
        inv_id = c.lastrowid

        for item in self.cart:
            c.execute("""
                INSERT INTO invoice_items (inv_id, item_name, qty, price, subtotal)
                VALUES (?, ?, ?, ?, ?)
            """, (inv_id, item[0], item[1], item[2], item[3]))

        conn.commit()
        conn.close()

        self.create_invoice_file(inv_id)
        self.cart = []
        self.update_cart_ui()
        self.refresh_invoices()
        messagebox.showinfo("Success", "Invoice saved & opened")

            # ---------- OPEN INVOICE FROM LEFT LIST (DOUBLE CLICK) ----------
    def open_invoice(self, event):
        sel = self.inv_list.curselection()
        if not sel:
            return

        text = self.inv_list.get(sel[0])
        
        # Invoice list is:  ID | Date | Total
        inv_id = text.split("|")[0].strip()

        file_path = f"invoice_{inv_id}.html"

        if os.path.exists(file_path):
            webbrowser.open(file_path)
        else:
            messagebox.showerror("Not Found", "Invoice file does not exist!") 
    
    # ---------- INVOICE ----------
    def refresh_invoices(self):
        self.inv_list.delete(0, tk.END)
        conn = sqlite3.connect(DB)
        c = conn.cursor()
        c.execute("SELECT id, date, total FROM invoices ORDER BY id DESC")
        for row in c.fetchall():
            self.inv_list.insert(tk.END, f"{row[0]} | {row[1]} | ₹{row[2]}")
        conn.close()

    def create_invoice_file(self, inv_id):
        conn = sqlite3.connect(DB)
        c = conn.cursor()

    # Fetch invoice
        c.execute("SELECT cus_id, total, date FROM invoices WHERE id=?", (inv_id,))
        cus_id, total, date = c.fetchone()

    # Fetch customer details
        c.execute("SELECT name, phone FROM customers WHERE id=?", (cus_id,))
        cus_name, cus_phone = c.fetchone()

    # Fetch invoice items
        c.execute("SELECT item_name, qty, price, subtotal FROM invoice_items WHERE inv_id=?", (inv_id,))
        items = c.fetchall()

        conn.close()
     

    # ---------- Create HTML ----------
        html = f"""
        <html>
        <head>
            <title>Invoice #{inv_id}</title>
            <style>
            body {{ font-family: Arial; padding: 20px; }}
            h1 {{ text-align: center; }}
            table {{ width: 50%; border-collapse: collapse; margin-top: 20px; }}
            th, td {{ border: 1px solid #000; padding: 8px; text-align: center; }}
            .info {{ margin-bottom: 20px; }}
            .info p {{ margin: 5px 0; }}
            .total {{ text-align: left; font-size: 20px; margin-top: 20px; }}
        </style>
        </head>
        <body>

        <h1>INVOICE</h1>

        <div class="info">
            <p><strong>Invoice No:</strong> {inv_id}</p>
            <p><strong>Date:</strong> {date}</p>
            <p><strong>Customer Name:</strong> {cus_name}</p>
            <p><strong>Phone Number:</strong> {cus_phone}</p>
        </div>

        <table>
            <tr>
                <th>Item Name</th>
                <th>Qty</th>
                <th>Price</th>
                <th>Subtotal</th>
            </tr>
    """

        for name, qty, price, sub in items:
           html += f"""
            <tr>
                <td>{name}</td>
                <td>{qty}</td>
                <td>{price}</td>
                <td>{sub}</td>
            </tr>
        """

        html += f"""
            </table>

            <h2 class="total">Total Amount: ₹{total}</h2>

        </body>
        </html>
    """

    # ---------- Save file ----------
        path = f"invoice_{inv_id}.html"
        with open(path, "w" , encoding="utf-8") as f:
            f.write(html)

        webbrowser.open(path)
        


# ---------------- RUN ----------------
init_db()
root = tk.Tk()
app = BillingApp(root)
root.mainloop()