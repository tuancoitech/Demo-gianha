# =========================================================
# HANOI HOUSE PRICE ANALYSIS APPLICATION
# FULL VERSION
# SQLite + Tkinter + CRUD + Search + Charts + AI + Tableau
# =========================================================

# INSTALL REQUIRED LIBRARIES:
# pip install pandas matplotlib scikit-learn openpyxl

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import sqlite3
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
import pickle
import numpy as np
import webbrowser

# ==========================
# DATABASE
# ==========================

conn = sqlite3.connect("house_data.db")
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS houses (
    id INTEGER PRIMARY KEY,
    title TEXT,
    price_raw TEXT,
    price_billion REAL,
    area_m2 REAL,
    district TEXT,
    address TEXT,
    bedrooms INTEGER,
    toilets INTEGER,
    post_time TEXT,
    link TEXT,
    description TEXT
)
""")

conn.commit()
# ==========================
# GET DISTRICT LIST
# ==========================

def get_districts():

    cursor.execute("""
    SELECT DISTINCT district
    FROM houses
    WHERE district IS NOT NULL
    AND district != ''
    """)

    rows = cursor.fetchall()

    return [row[0] for row in rows]

# ==========================
# AI MODEL
# ==========================

model = LinearRegression()
def train_model():

    query = """
    SELECT
        area_m2,
        bedrooms,
        toilets,
        district,
        price_billion
    FROM houses
    """

    df = pd.read_sql_query(query, conn)

    if len(df) < 5:
        return False

    # Encode district
    districts = df['district'].unique()

    district_map = {
        district: index
        for index, district in enumerate(districts)
    }

    df['district_code'] = df['district'].map(district_map)

    # Remove invalid rows
    df = df.dropna()

    X = df[
        [
            'area_m2',
            'bedrooms',
            'toilets',
            'district_code'
        ]
    ]

    y = df['price_billion']

    model.fit(X, y)

    with open("house_price_model.pkl", "wb") as f:

        pickle.dump(model, f)

    return True


def predict_price():

    try:

        area = float(ai_area_var.get())

        bedrooms = int(ai_bedroom_var.get())

        toilets = int(ai_toilet_var.get())

        district = ai_district_var.get()

        df = pd.read_sql_query(
            "SELECT DISTINCT district FROM houses",
            conn
        )

        districts = df['district'].unique()

        district_map = {
            district: index
            for index, district in enumerate(districts)
        }

        district_code = district_map[district]

        if not train_model():

            messagebox.showwarning(
                "Warning",
                "Need at least 5 records to train AI model!"
            )

            return

        with open("house_price_model.pkl", "rb") as f:

            loaded_model = pickle.load(f)

        prediction = loaded_model.predict([
            [
                area,
                bedrooms,
                toilets,
                district_code
            ]
        ])

        messagebox.showinfo(
            "AI Prediction",
            f"Giá ước tính: {prediction[0]:.2f} Billion VND"
        )

    except ValueError:

        messagebox.showerror(
            "Input Error",
            "Please enter valid numeric values!"
        )

    except Exception as e:

        messagebox.showerror("Error", str(e))

# ==========================
# FUNCTIONS
# ==========================

def refresh_table():

    # Xóa dữ liệu bảng
    for row in tree.get_children():
        tree.delete(row)

    # Load lại dữ liệu
    cursor.execute("""
    SELECT
        id,
        title,
        price_billion,
        area_m2,
        district,
        bedrooms,
        toilets
    FROM houses
    """)

    rows = cursor.fetchall()

    for row in rows:
        tree.insert("", tk.END, values=row)

    # Xóa form nhập
    clear_fields()

    # Bỏ chọn dòng đang select
    tree.selection_remove(tree.selection())


def clear_fields():

    title_var.set("")
    price_var.set("")
    area_var.set("")
    district_var.set("")
    bedroom_var.set("")
    toilet_var.set("")  


def add_data():

    try:

        cursor.execute("""
        INSERT INTO houses(
            title,
            price_billion,
            area_m2,
            district,
            bedrooms,
            toilets
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """, (

            title_var.get(),
            float(price_var.get()),
            float(area_var.get()),
            district_var.get(),
            int(bedroom_var.get()),
            int(toilet_var.get())

        ))

        global last_action, last_data

        last_action = "add"

        conn.commit()

        last_data = cursor.lastrowid

        refresh_table()

        clear_fields()

        messagebox.showinfo(
            "Success",
            "Data Added Successfully!"
        )

    except Exception as e:
        messagebox.showerror("Error", str(e))


def update_data():

    selected = tree.focus()

    if not selected:
        messagebox.showwarning(
            "Warning",
            "Select a row first!"
        )
        return

    values = tree.item(selected, "values")

    house_id = values[0]

    try:

        cursor.execute("""
        UPDATE houses
        SET
            title=?,
            price_billion=?,
            area_m2=?,
            district=?,
            bedrooms=?,
            toilets=?
        WHERE id=?
        """, (

            title_var.get(),
            float(price_var.get()),
            float(area_var.get()),
            district_var.get(),
            int(bedroom_var.get()),
            int(toilet_var.get()),
            house_id

        ))

        conn.commit()

        refresh_table()

        clear_fields()

        tree.selection_remove(tree.selection())

        messagebox.showinfo(
            "Success",
            "Data Updated Successfully!"
        )

    except Exception as e:
        messagebox.showerror("Error", str(e))

def delete_data():

    selected = tree.focus()

    if not selected:
        messagebox.showwarning("Warning", "Select a row first!")
        return

    values = tree.item(selected, "values")
    house_id = values[0]

    cursor.execute("DELETE FROM houses WHERE id=?", (house_id,))

    conn.commit()

    refresh_table()

    messagebox.showinfo("Success", "Data Deleted!")


def select_data(event):

    selected = tree.focus()

    values = tree.item(selected, "values")

    if values:

        title_var.set(values[1])
        price_var.set(values[2])
        area_var.set(values[3])
        district_var.set(values[4])
        bedroom_var.set(values[5])
        toilet_var.set(values[6])


def search_data():

    keyword = search_var.get()

    for row in tree.get_children():
        tree.delete(row)

    cursor.execute("""
    SELECT
        id,
        title,
        price_billion,
        area_m2,
        district,
        bedrooms,
        toilets
    FROM houses
    WHERE
        CAST(id AS TEXT) LIKE ?
        OR title LIKE ?
        OR district LIKE ?
    """, (

        f"%{keyword}%",
        f"%{keyword}%",
        f"%{keyword}%"

    ))

    rows = cursor.fetchall()

    for row in rows:
        tree.insert("", tk.END, values=row)

# ==========================
# IMPORT / EXPORT
# ==========================

def import_csv():

    file_path = filedialog.askopenfilename(
        filetypes=[("CSV files", "*.csv")]
    )

    if not file_path:
        return

    try:
        df = pd.read_csv(file_path)

        for _, row in df.iterrows():

            cursor.execute("""
            INSERT OR REPLACE INTO houses(
                id,
                title,
                price_raw,
                price_billion,
                area_m2,
                district,
                address,
                bedrooms,
                toilets,
                post_time,
                link,
                description
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (

                row['id'],
                row['Title'],
                row['Price_Raw'],
                row['Price_Billion'],
                row['Area_m2'],
                row['District'],
                row['Address'],
                row['Bedrooms'],
                row['Toilets'],
                row['Post_Time'],
                row['Link'],
                row['Description']

            ))

        conn.commit()

        refresh_table()

        messagebox.showinfo(
            "Success",
            "CSV Imported Successfully!"
        )

    except Exception as e:
        messagebox.showerror("Error", str(e))


def export_csv():

    file_path = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv")]
    )

    if not file_path:
        return

    df = pd.read_sql_query("SELECT * FROM houses", conn)

    df.to_csv(file_path, index=False)

    messagebox.showinfo("Success", "CSV Exported Successfully!")


# ==========================
# CHARTS
# ==========================

def show_charts():

    df = pd.read_sql_query("SELECT * FROM houses", conn)

    if df.empty:
        messagebox.showwarning("Warning", "No Data Available!")
        return

    plt.figure(figsize=(12, 8))

    # ==========================
    # 1. BAR CHART
    # =========================

    plt.subplot(2, 3, 1)

    district_avg = df.groupby('district')['price_billion'].mean()

    district_avg.plot(kind='bar')

    plt.title("Average Price by District")
    plt.ylabel("Price")

    # =========================
    # 2. PIE CHART
    # =========================

    plt.subplot(2, 3, 2)

    district_count = df['district'].value_counts().head(5)

    plt.pie(
        district_count,
        labels=district_count.index,
        autopct='%1.1f%%'
    )

    plt.title("Top District Distribution")

    # =========================
    # 3. HISTOGRAM
    # =========================

    plt.subplot(2, 3, 3)

    plt.hist(df['price_billion'], bins=10)

    plt.title("Price Distribution")
    plt.xlabel("Price")
    plt.ylabel("Frequency")

    # =========================
    # 4. SCATTER PLOT
    # =========================

    plt.subplot(2, 3, 4)

    plt.scatter(
        df['area_m2'],
        df['price_billion']
    )

    plt.title("Area vs Price")
    plt.xlabel("Area")
    plt.ylabel("Price")

    # =========================
    # 5. LINE CHART
    # =========================

    plt.subplot(2, 3, 5)

    bedroom_avg = df.groupby('bedrooms')['price_billion'].mean()

    plt.plot(
        bedroom_avg.index,
        bedroom_avg.values,
        marker='o'
    )

    plt.title("Bedrooms vs Average Price")
    plt.xlabel("Bedrooms")
    plt.ylabel("Average Price")

    plt.tight_layout()

    plt.show()

# ==========================
# TABLEAU
# ==========================

def open_tableau():

    # CHANGE TO YOUR TABLEAU LINK
    tableau_url = "https://public.tableau.com/app/profile/nguy.n.tu.n5080/viz/Book2_17782998779070/Dashboard1?publish=yes"

    webbrowser.open(tableau_url)

# ==========================
# GUI
# ==========================

root = tk.Tk()

root.title("Hanoi House Price Analysis System")

root.geometry("1400x800")

# ==========================
# VARIABLES
# ==========================

title_var = tk.StringVar()
price_var = tk.StringVar()
area_var = tk.StringVar()
district_var = tk.StringVar()
bedroom_var = tk.StringVar()
toilet_var = tk.StringVar()
search_var = tk.StringVar()

# AI VARIABLES
ai_area_var = tk.StringVar()
ai_bedroom_var = tk.StringVar()
ai_toilet_var = tk.StringVar()
ai_district_var = tk.StringVar()
# ==========================
# TITLE
# ==========================

title = tk.Label(
    root,
    text="HANOI HOUSE PRICE ANALYSIS APPLICATION",
    font=("Arial", 18, "bold")
)

title.pack(pady=10)

# ==========================
# TOP CONTAINER
# ==========================

top_frame = tk.Frame(root)
top_frame.pack(pady=15, fill="x")

top_frame.columnconfigure(0, weight=1)
top_frame.columnconfigure(1, weight=1)

# =====================================================
# LEFT SIDE - FORM INPUT
# =====================================================

form_frame = tk.Frame(
    top_frame,
    bd=3,
    relief="solid",
    padx=25,
    pady=20,
    bg="#F5F5F5"
)

form_frame.grid(
    row=0,
    column=0,
    padx=20,
    sticky="nsew"
)

tk.Label(
    form_frame,
    text="HOUSE INFORMATION",
    font=("Arial", 16, "bold"),
    bg="#F5F5F5",
    fg="#333"
).grid(
    row=0,
    column=0,
    columnspan=2,
    pady=(0, 20)
)

labels = [
    "Title",
    "Price",
    "Area",
    "District",
    "Bedrooms",
    "Toilets"
]

variables = [
    title_var,
    price_var,
    area_var,
    district_var,
    bedroom_var,
    toilet_var
]

for i, (label, var) in enumerate(zip(labels, variables)):

    tk.Label(
        form_frame,
        text=label,
        font=("Arial", 11),
        bg="#F5F5F5"
    ).grid(
        row=i+1,
        column=0,
        padx=10,
        pady=8,
        sticky="w"
    )

    tk.Entry(
        form_frame,
        textvariable=var,
        width=35,
        font=("Arial", 10)
    ).grid(
        row=i+1,
        column=1,
        padx=10,
        pady=8
    )

# =====================================================
# RIGHT SIDE - AI PREDICTION
# =====================================================

ai_frame = tk.Frame(
    top_frame,
    bd=3,
    relief="solid",
    padx=25,
    pady=20,
    bg="#E3F2FD"
)

ai_frame.grid(
    row=0,
    column=1,
    padx=20,
    sticky="nsew"
)

tk.Label(
    ai_frame,
    text="AI HOUSE PRICE PREDICTION",
    font=("Arial", 16, "bold"),
    bg="#E3F2FD",
    fg="#0D47A1"
).grid(
    row=0,
    column=0,
    columnspan=2,
    pady=(0, 20)
)

# AREA
tk.Label(
    ai_frame,
    text="Area (m²)",
    bg="#E3F2FD",
    font=("Arial", 11)
).grid(
    row=1,
    column=0,
    padx=10,
    pady=8,
    sticky="w"
)

tk.Entry(
    ai_frame,
    textvariable=ai_area_var,
    width=35,
    font=("Arial", 10)
).grid(
    row=1,
    column=1,
    padx=10,
    pady=8
)

# BEDROOMS
tk.Label(
    ai_frame,
    text="Bedrooms",
    bg="#E3F2FD",
    font=("Arial", 11)
).grid(
    row=2,
    column=0,
    padx=10,
    pady=8,
    sticky="w"
)

tk.Entry(
    ai_frame,
    textvariable=ai_bedroom_var,
    width=35,
    font=("Arial", 10)
).grid(
    row=2,
    column=1,
    padx=10,
    pady=8
)

# TOILETS
tk.Label(
    ai_frame,
    text="Toilets",
    bg="#E3F2FD",
    font=("Arial", 11)
).grid(
    row=3,
    column=0,
    padx=10,
    pady=8,
    sticky="w"
)

tk.Entry(
    ai_frame,
    textvariable=ai_toilet_var,
    width=35,
    font=("Arial", 10)
).grid(
    row=3,
    column=1,
    padx=10,
    pady=8
)

# DISTRICT
tk.Label(
    ai_frame,
    text="District",
    bg="#E3F2FD",
    font=("Arial", 11)
).grid(
    row=4,
    column=0,
    padx=10,
    pady=8,
    sticky="w"
)

district_combo = ttk.Combobox(
    ai_frame,
    textvariable=ai_district_var,
    values=get_districts(),
    width=32,
    font=("Arial", 10)
)

district_combo.grid(
    row=4,
    column=1,
    padx=10,
    pady=8
)

# AI BUTTON
tk.Button(
    ai_frame,
    text="AI Predict Price",
    command=predict_price,
    width=25,
    height=2,
    bg="#1976D2",
    fg="white",
    font=("Arial", 11, "bold"),
    cursor="hand2"
).grid(
    row=5,
    column=0,
    columnspan=2,
    pady=20
)
tk.Button(
    ai_frame,
    text=" AI Predict Price",
    command=predict_price,
    width=25,
    height=2,
    bg="#1976D2",
    fg="white",
    font=("Arial", 11, "bold")
).grid(
    row=5,
    column=0,
    columnspan=2,
    pady=15
)

# ==========================
# BUTTONS
# ==========================

button_frame = tk.Frame(root)

button_frame.pack(pady=15)

buttons = [

    ("Add", add_data),
    ("Update", update_data),
    ("Delete", delete_data),
    ("Import CSV", import_csv),
    ("Export CSV", export_csv),
    ("Show Charts", show_charts),
    
    ("Open Tableau", open_tableau),
    ("Refresh", refresh_table)

]

for i, (text, command) in enumerate(buttons):

    tk.Button(
        button_frame,
        text=text,
        width=15,
        height=2,
        command=command,
        bg="#4CAF50",
        fg="white",
        font=("Arial", 10, "bold")
    ).grid(row=0, column=i, padx=5)

# ==========================
# SEARCH
# ==========================

search_frame = tk.Frame(root)

search_frame.pack(pady=10)

tk.Entry(
    search_frame,
    textvariable=search_var,
    width=30
).grid(row=0, column=0, padx=10)

tk.Button(
    search_frame,
    text="Search",
    command=search_data,
    width=15
).grid(row=0, column=1)

# ==========================
# TABLE
# ==========================

table_frame = tk.Frame(root)

table_frame.pack(fill="both", expand=True)

# Scrollbar dọc
scroll_y = tk.Scrollbar(
    table_frame,
    orient="vertical"
)

scroll_y.pack(side="right", fill="y")

# Scrollbar ngang
scroll_x = tk.Scrollbar(
    table_frame,
    orient="horizontal"
)

scroll_x.pack(side="bottom", fill="x")

columns = (
    "ID",
    "Title",
    "Price (Billion VND)",
    "Area (m²)",
    "District",
    "Bedrooms",
    "Toilets"
)

tree = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings",
    yscrollcommand=scroll_y.set,
    xscrollcommand=scroll_x.set,
    height=20
    
)

# Kết nối scrollbar
scroll_y.config(command=tree.yview)
scroll_x.config(command=tree.xview)

for col in columns:

    tree.heading(col, text=col)

    tree.column(
        col,
        width=180,
        anchor=tk.CENTER
    )

tree.pack(fill="both", expand=True)

tree.bind("<ButtonRelease-1>", select_data)


# ==========================
# LOAD DATA
# ==========================

refresh_table()

# ==========================
# RUN APP
# ==========================

root.mainloop()

conn.close()