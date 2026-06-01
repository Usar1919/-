import tkinter as tk
from tkinter import messagebox
import sqlite3
from datetime import datetime, timedelta
import re

DB = 'finance_bot.db'
BUDGET = 10000

def db_query(query, params=(), fetch=False):
    conn = sqlite3.connect(DB)
    cursor = conn.cursor()
    cursor.execute(query, params)
    result = cursor.fetchall() if fetch else None
    conn.commit() if not fetch else None
    conn.close()
    return result

def init_db():
    db_query('''CREATE TABLE IF NOT EXISTS operations 
                (id INTEGER PRIMARY KEY, amount REAL, category TEXT, date TEXT)''')

def get_week_data():
    week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    total = db_query("SELECT SUM(amount) FROM operations WHERE date >= ?", (week_ago,), fetch=True)[0][0] or 0
    return total, week_ago

def get_current_remainder():
    return BUDGET - get_week_data()[0]

def update_stats():
    total, _ = get_week_data()
    remainder = max(0, BUDGET - total)
    label_stats.config(text=f"Траты за неделю: {total} руб.\nОстаток бюджета: {remainder} руб.")

def reset_budget():
    if messagebox.askyesno("Подтверждение", "Вы уверены, что хотите обнулить все траты?"):
        db_query("DELETE FROM operations")
        update_stats()
        messagebox.showinfo("Готово", "История трат очищена!")

def save_to_db(amount, category):
    db_query("INSERT INTO operations (amount, category, date) VALUES (?, ?, ?)",
             (amount, category, datetime.now().strftime("%Y-%m-%d")))

def process_message():
    text, category = entry_msg.get(), selected_category.get()
    
    if not category:
        return messagebox.showwarning("Ошибка", "Сначала выберите категорию!")
    
    amounts = re.findall(r'\d+', text)
    if not amounts:
        return messagebox.showwarning("Ошибка", "Введите сумму цифрами!")
    
    amount = float(amounts[0])
    
    if get_current_remainder() <= 0:
        return messagebox.showerror("Ошибка!", "Лимит на неделю исчерпан!")
    
    save_to_db(amount, category)
    entry_msg.delete(0, tk.END)
    selected_category.set("")
    update_stats()
    messagebox.showinfo("Успех", f"Записано: {amount} руб. в категорию '{category}'")

def show_history():
    operations = db_query("SELECT date, category, amount FROM operations ORDER BY date DESC", fetch=True)
    if not operations:
        return messagebox.showinfo("Информация", "Нет сохраненных операций")
    
    win = tk.Toplevel(root)
    win.title("История операций")
    win.geometry("500x400")
    tk.Label(win, text="История операций", font=("Arial", 14, "bold")).pack(pady=10)
    
    frame = tk.Frame(win)
    frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
    
    scrollbar = tk.Scrollbar(frame)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    listbox = tk.Listbox(frame, yscrollcommand=scrollbar.set, font=("Courier", 10))
    listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    scrollbar.config(command=listbox.yview)
    
    for date, cat, amt in operations:
        listbox.insert(tk.END, f"{date} | {cat:12} | {amt:8.2f} руб.")
    
    tk.Button(win, text="Закрыть", command=win.destroy, bg="#ffcccb", width=15).pack(pady=10)

def show_detailed_report():
    week_ago = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")
    cat_totals = db_query("SELECT category, SUM(amount) FROM operations WHERE date >= ? GROUP BY category", (week_ago,), fetch=True)
    total_spent = sum(amt for _, amt in cat_totals) if cat_totals else 0
    
    if total_spent == 0:
        return messagebox.showinfo("Информация", "Нет данных за последнюю неделю")
    
    win = tk.Toplevel(root)
    win.title("Детальный отчет")
    win.geometry("500x450")
    tk.Label(win, text="Финансовый отчет за неделю", font=("Arial", 16, "bold")).pack(pady=10)
    
    remainder = max(0, BUDGET - total_spent)
    percent = (total_spent / BUDGET) * 100
    color = "green" if percent < 50 else "orange" if percent < 80 else "red"
    
    info = f"Всего потрачено: {total_spent:.2f} руб.\nОстаток: {remainder:.2f} руб.\nБюджет: {BUDGET} руб."
    tk.Label(win, text=info, font=("Arial", 11)).pack(pady=10)
    
    canvas = tk.Canvas(win, width=400, height=25, bg="white", highlightthickness=1)
    canvas.pack(pady=5)
    canvas.create_rectangle(0, 0, int(400 * percent / 100), 25, fill=color)
    canvas.create_text(200, 12, text=f"{percent:.1f}% ({total_spent:.0f}/{BUDGET} руб.)")
    
    tk.Label(win, text="Расходы по категориям:", font=("Arial", 12, "bold")).pack()
    cat_frame = tk.Frame(win)
    cat_frame.pack(pady=10)
    
    for cat, amt in cat_totals:
        cat_percent = (amt / total_spent) * 100
        tk.Label(cat_frame, text=f"{cat}: {amt:.2f} руб. ({cat_percent:.1f}%)").pack(anchor="w")
    
    def save_report():
        try:
            with open("finance_report.txt", "w", encoding="utf-8") as f:
                f.write(f"ФИНАНСОВЫЙ ОТЧЕТ\n{'='*40}\n\n")
                f.write(f"Дата: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"Всего потрачено: {total_spent:.2f} руб.\nОстаток: {remainder:.2f} руб.\n\n")
                f.write("Расходы по категориям:\n")
                for cat, amt in cat_totals:
                    f.write(f"  {cat}: {amt:.2f} руб. ({(amt/total_spent)*100:.1f}%)\n")
            messagebox.showinfo("Успех", "Отчет сохранен в 'finance_report.txt'")
        except:
            messagebox.showerror("Ошибка", "Не удалось сохранить отчет")
    
    tk.Button(win, text=" Сохранить отчет", command=save_report, bg="#90EE90", width=15).pack(pady=5)
    tk.Button(win, text="Закрыть", command=win.destroy, bg="#ffcccb", width=15).pack()

# Интерфейс
root = tk.Tk()
root.title("Бот-Копилка")
root.geometry("650x650")

input_frame = tk.Frame(root)
input_frame.pack(pady=(10, 2))

tk.Label(input_frame, text="Введите сумму", font=("Arial", 10, "bold")).pack()

black_border = tk.Frame(input_frame, bg="black", padx=2, pady=2)
black_border.pack(pady=4)

entry_msg = tk.Entry(black_border, width=20, font=("Arial", 14, "bold"), justify="center")
entry_msg.pack()

tk.Label(input_frame, text="Пример: 500 на продукты", font=("Arial", 9), fg="gray").pack()

# Категория 
tk.Label(root, text="Выберите категорию:").pack(pady=(15, 5))
selected_category = tk.StringVar(root)
selected_category.set("")

category_border = tk.Frame(root, bg="black", padx=2, pady=2)
category_border.pack()

category_menu = tk.OptionMenu(category_border, selected_category, "Еда", "Транспорт", "Развлечения", "Покупки", "Другое", "На Яна")
category_menu.config(width=20)
category_menu.pack()

btn_add = tk.Button(root, text="Добавить расход", bg="#90EE90", fg="black", command=process_message, width=25, height=2)
btn_add.pack(pady=5)

report_border = tk.Frame(root, bg="black", padx=1, pady=1)
report_border.pack(pady=5)
btn_report = tk.Button(report_border, text="Детальный отчет", bg="#F0F0F0", fg="black", command=show_detailed_report, width=25, height=2)
btn_report.pack()

history_border = tk.Frame(root, bg="black", padx=1, pady=1)
history_border.pack(pady=5)
btn_history = tk.Button(history_border, text="История операций", bg="#F0F0F0", fg="black", command=show_history, width=25, height=2)
btn_history.pack()

btn_reset = tk.Button(root, text="Обнулить бюджет", bg="#FFCCCC", fg="black", command=reset_budget, width=25, height=2)
btn_reset.pack(pady=5)

label_stats = tk.Label(root, text="", font=("Arial", 12, "bold"), fg="black")
label_stats.pack(pady=20)

init_db()
update_stats()
root.mainloop()