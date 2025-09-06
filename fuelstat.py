import calendar
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from datetime import datetime, timedelta, date
import csv
import os
from collections import defaultdict
import math
from tkcalendar import Calendar, DateEntry
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Константы
TRANSFER_PER_COORD_CAR = 495
REFUEL_BASE = 100
REFUEL_WITH_NORM = 200
OUTSIDE_NORM_PER_WEEK = 45

def get_last_tuesday_of_month(dt):
    """Возвращает последний вторник месяца для указанной даты."""
    year = dt.year
    month = dt.month
    c = calendar.Calendar(firstweekday=calendar.MONDAY)
    monthcal = c.monthdatescalendar(year, month)
    tuesdays = [day for week in monthcal for day in week if day.weekday() == calendar.TUESDAY and day.month == month]
    return tuesdays[-1]

class SalaryCalculator:
    def __init__(self, root):
        self.root = root
        self.root.title("Расчет зарплаты водителей")
        self.root.geometry("1100x800")

        # Загрузка данных
        self.shifts = []
        self.reports = []  # Изменил fines на reports
        self.payments = []
        self.expenses = []  # Изменил withdrawals на expenses
        self.goals = []
        self.goal_payments = []  # Платежи по целям
        self.balance_history = []  # История баланса
        self.expense_categories = []  # Категории трат
        self.load_data()

        # Создаем элементы интерфейса
        self.create_widgets()

    def load_data(self):
        """Загружает данные из CSV-файлов"""
        files = {
            "shifts.csv": self.shifts,
            "reports.csv": self.reports,
            "payments.csv": self.payments,
            "expenses.csv": self.expenses,
            "goals.csv": self.goals,
            "goal_payments.csv": self.goal_payments,
            "balance_history.csv": self.balance_history,
            "expense_categories.csv": self.expense_categories
        }

        for filename, data_list in files.items():
            if not os.path.exists(filename):
                continue

            try:
                with open(filename, "r", encoding="utf-8") as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # Преобразование данных
                        if "date" in row:
                            row["date"] = datetime.strptime(row["date"], "%d.%m.%Y").date()
                        if "due_date" in row:
                            row["due_date"] = datetime.strptime(row["due_date"], "%d.%m.%Y").date()
                        if "amount" in row:
                            row["amount"] = float(row["amount"])
                        if "balance" in row:
                            row["balance"] = float(row["balance"])
                        # В части кода, где загружаются смены
                        if "in_city" in row:
                            row["in_city"] = int(row["in_city"])
                            row["outside"] = int(row["outside"])
                            # Добавляем обработку для urgent
                            if "urgent" in row:
                                row["urgent"] = int(row["urgent"])
                            else:
                                row["urgent"] = 0  # Значение по умолчанию для старых записей
                            if "salary" in row:
                                row["salary"] = float(row["salary"])
                        # Добавляем обработку для count (репорты)
                        if "count" in row:
                            row["count"] = int(row["count"])  # Добавлено преобразование для count
                        # Для категорий трат
                        if "category" in row:
                            row["category"] = row["category"]
                        # Для репортов
                        if "car_number" in row:
                            row["car_number"] = row["car_number"]
                        if "paid" in row:
                            row["paid"] = row["paid"].lower() == "true"
                        if "week_start" in row and row["week_start"]:
                            row["week_start"] = datetime.strptime(row["week_start"], "%d.%m.%Y").date()
                        data_list.append(row)
            except Exception as e:
                messagebox.showerror("Ошибка", f"Ошибка загрузки {filename}: {str(e)}")
    def save_data(self, filename, data, fieldnames):
        """Сохраняет данные в CSV-файл"""
        try:
            with open(filename, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for item in data:
                    save_item = item.copy()
                    if "date" in save_item:
                        save_item["date"] = save_item["date"].strftime("%d.%m.%Y")
                    if "due_date" in save_item:
                        save_item["due_date"] = save_item["due_date"].strftime("%d.%m.%Y")
                    if "week_start" in save_item and save_item["week_start"]:
                        save_item["week_start"] = save_item["week_start"].strftime("%d.%m.%Y")
                    writer.writerow(save_item)
        except Exception as e:
            messagebox.showerror("Ошибка", f"Ошибка сохранения {filename}: {str(e)}")

    def add_shift(self, shift_date, in_city, outside, urgent, salary):
        """Добавляет новую смену"""
        new_shift = {
            "date": shift_date,
            "in_city": in_city,
            "outside": outside,
            "urgent": urgent,
            "salary": salary
        }
        self.shifts.append(new_shift)
        self.save_data("shifts.csv", self.shifts, ["date", "in_city", "outside", "urgent", "salary"])
        messagebox.showinfo("Сохранено", "Смена успешно сохранена!")

    def add_report(self, report_date, count):
        """Добавляет новый репорт"""
        new_report = {
            "date": report_date,
            "count": count,
            "paid": False,
            "week_start": None
        }
        self.reports.append(new_report)
        self.save_data("reports.csv", self.reports, ["date", "count", "paid", "week_start"])
        messagebox.showinfo("Сохранено", "Репорт успешно сохранен!")

    def calculate_pay_date(self, week_end=None):
        """Рассчитывает дату выплаты зарплаты за неделю"""
        if week_end is None:
            today = datetime.now().date()
            start_of_week = today - timedelta(days=today.weekday())
            week_end = start_of_week + timedelta(days=6)
        
        pay_date = week_end + timedelta(days=9)
        return pay_date
    
    def calculate_rate(self, total):
        """Рассчитывает ставку на основе общего количества машин"""
        if total <= 9:
            return 50
        elif 10 <= total <= 14:
            return 70
        elif 15 <= total <= 19:
            return 110
        elif 20 <= total <= 24:
            return 130
        else:
            return 150
    
    def calculate_salary_for_shift(self, in_city, outside, urgent):
        """Рассчитывает зарплату для заданного количества машин"""
        total = in_city + outside
        rate = self.calculate_rate(total)
        base_salary = (in_city * rate + outside * rate) + (urgent * 367)
        return base_salary

    def get_shift_week_range(self, shift_date):
        """Возвращает начало и конец недели для заданной даты"""
        start_of_week = shift_date - timedelta(days=shift_date.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        return start_of_week, end_of_week
    
    def get_weekly_outside_stats(self, week_start=None, week_end=None):
        """Возвращает статистику по машинам за МКАДом за указанную неделю"""
        if week_start is None or week_end is None:
            today = datetime.now().date()
            week_start = today - timedelta(days=today.weekday())
            week_end = week_start + timedelta(days=6)
        
        weekly_outside = 0
        for shift in self.shifts:
            if week_start <= shift["date"] <= week_end:
                weekly_outside += shift["outside"]
        
        return weekly_outside, week_start, week_end

    def create_widgets(self):
        # Создаем вкладки
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Стандартные вкладки
        calc_tab = ttk.Frame(self.notebook)
        stats_tab = ttk.Frame(self.notebook)
        plan_tab = ttk.Frame(self.notebook)
        rec_tab = ttk.Frame(self.notebook)
        
        # Новые вкладки
        account_tab = ttk.Frame(self.notebook)
        reports_tab = ttk.Frame(self.notebook)  # Изменил fines_tab на reports_tab

        self.notebook.add(calc_tab, text="Расчет зарплаты")
        self.notebook.add(stats_tab, text="Статистика смен")
        self.notebook.add(plan_tab, text="Планирование")
        self.notebook.add(rec_tab, text="Рекомендации")
        self.notebook.add(reports_tab, text="Репорты")  # Изменил текст вкладки
        
        # Заполняем вкладки
        self.create_account_tab(account_tab)
        self.create_calculation_tab(calc_tab)
        self.create_statistics_tab(stats_tab)
        self.create_planning_tab(plan_tab)
        self.create_recommendations_tab(rec_tab)
        self.create_reports_tab(reports_tab)  # Изменил метод

    def calculate_for_target(self):
        try:
            target_salary = float(self.weekly_target_entry.get())
            if target_salary <= 0:
                messagebox.showerror("Ошибка", "Цель должна быть положительной!")
                return
                
            remaining_shifts = int(self.remaining_shifts_entry.get())
            if remaining_shifts <= 0:
                messagebox.showerror("Ошибка", "Количество смен должно быть положительным!")
                return

            today = datetime.now().date()
            week_start = today - timedelta(days=today.weekday())
            week_end = week_start + timedelta(days=6)
            
            already_earned = 0.0
            already_outside = 0
            for shift in self.shifts:
                if week_start <= shift["date"] <= week_end:
                    already_earned += shift["salary"]
                    already_outside += shift["outside"]
            
            remaining = target_salary - already_earned
            if remaining <= 0:
                messagebox.showinfo("Цель достигнута", 
                                  f"Цель уже достигнута!\n"
                                  f"Заработано: {already_earned:.2f} руб\n"
                                  f"Цель: {target_salary:.2f} руб")
                return
            
            salary_per_shift = remaining / remaining_shifts
            
            total_outside = 0
            total_shifts = len(self.shifts)
            for shift in self.shifts:
                total_outside += shift["outside"]
            
            avg_outside = total_outside / total_shifts if total_shifts > 0 else 0
            
            min_cars = 1
            max_cars = 40
            solution = None
            
            for total_cars in range(min_cars, max_cars + 1):
                outside = min(round(avg_outside), total_cars)
                in_city = total_cars - outside
                
                shift_salary = self.calculate_salary_for_shift(in_city, outside)
                
                if shift_salary >= salary_per_shift:
                    solution = {
                        "in_city": in_city,
                        "outside": outside,
                        "total_cars": total_cars,
                        "shift_salary": shift_salary,
                        "total_weekly_outside": already_outside + (outside * remaining_shifts)
                    }
                    break
            
            if solution:
                bonus_condition = solution['total_weekly_outside'] >= 45
                bonus = 100 * solution['outside'] * remaining_shifts if bonus_condition else 0
                
                result_text = (
                    f"▪ Уже заработано: {already_earned:.2f} руб\n"
                    f"▪ Осталось до цели: {remaining:.2f} руб\n"
                    f"▪ Оставшихся смен: {remaining_shifts}\n"
                    f"▪ Средний заработок за смену: {salary_per_shift:.2f} руб\n"
                    f"▪ Машин за МКАДом уже: {already_outside}\n"
                    f"▪ Среднее по истории: {avg_outside:.1f} машин/смену\n\n"
                    f"Для достижения цели в оставшиеся смены:\n"
                    f"▪ Машин в городе за смену: {solution['in_city']}\n"
                    f"▪ Машин за МКАД за смену: {solution['outside']}\n"
                    f"▪ Общее количество за смену: {solution['total_cars']}\n"
                    f"▪ Зарплата за смену: {solution['shift_salary']:.2f} руб\n\n"
                    f"Прогноз на неделю:\n"
                    f"▪ Всего за МКАД: {solution['total_weekly_outside']} из 45\n"
                )
                
                if bonus_condition:
                    result_text += (
                        f"▪ Бонус за МКАД: {bonus:.2f} руб\n"
                        f"▪ Итого за оставшиеся смены: {solution['shift_salary'] * remaining_shifts + bonus:.2f} руб\n"
                        f"▪ Общий заработок: {already_earned + solution['shift_salary'] * remaining_shifts + bonus:.2f} руб\n"
                    )
                else:
                    needed = 45 - solution['total_weekly_outside']
                    result_text += (
                        f"▪ До бонуса не хватает: {needed} машин\n"
                        f"▪ Итого за оставшиеся смены: {solution['shift_salary'] * remaining_shifts:.2f} руб\n"
                        f"▪ Общий заработок: {already_earned + solution['shift_salary'] * remaining_shifts:.2f} руб\n"
                    )
            else:
                max_in_city = max_cars
                max_outside = min(round(avg_outside), max_cars)
                max_shift_salary = self.calculate_salary_for_shift(max_in_city, max_outside)
                total_weekly_outside = already_outside + (max_outside * remaining_shifts)
                
                result_text = (
                    f"▪ Уже заработано: {already_earned:.2f} руб\n"
                    f"▪ Осталось до цели: {remaining:.2f} руб\n"
                    f"▪ Оставшихся смен: {remaining_shifts}\n"
                    f"▪ Средний заработок за смену: {salary_per_shift:.2f} руб\n"
                    f"▪ Машин за МКАДом уже: {already_outside}\n"
                    f"▪ Среднее по истории: {avg_outside:.1f} машин/смену\n\n"
                    f"⚠ Цель недостижима в текущих условиях!\n"
                    f"Максимально возможное за смену:\n"
                    f"▪ Машин в городе: {max_in_city}\n"
                    f"▪ Машин за МКАД: {max_outside}\n"
                    f"▪ Зарплата: {max_shift_salary:.2f} руб\n\n"
                    f"Прогноз:\n"
                    f"▪ Итого за оставшиеся смены: {max_shift_salary * remaining_shifts:.2f} руб\n"
                    f"▪ Общий заработок: {already_earned + max_shift_salary * remaining_shifts:.2f} руб\n"
                    f"▪ Машин за МКАД: {total_weekly_outside} из 45\n"
                )
            
            self.result_text.config(state=tk.NORMAL)
            self.result_text.delete(1.0, tk.END)
            self.result_text.insert(tk.END, result_text)
            self.result_text.config(state=tk.DISABLED)
            
            if solution:
                self.current_shift = {
                    "in_city": solution['in_city'],
                    "outside": solution['outside'],
                    "salary": solution['shift_salary']
                }
                self.save_btn.config(state=tk.NORMAL)
            else:
                self.save_btn.config(state=tk.DISABLED)
                
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный ввод! Используйте числа.")
    
    def create_calculation_tab(self, parent):
        
        # Фрейм для информации о датах
        date_frame = ttk.LabelFrame(parent, text="Даты расчетного периода")
        date_frame.pack(fill="x", padx=10, pady=10)
        
        today = datetime.now().date()
        start_of_week = today - timedelta(days=today.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        pay_date = self.calculate_pay_date()
        
        ttk.Label(date_frame, text=f"Текущая дата: {today.strftime('%d.%m.%Y')}").pack(anchor="w", padx=10, pady=5)
        ttk.Label(date_frame, text=f"Начало недели: {start_of_week.strftime('%d.%m.%Y')}").pack(anchor="w", padx=10, pady=5)
        ttk.Label(date_frame, text=f"Конец недели: {end_of_week.strftime('%d.%m.%Y')}").pack(anchor="w", padx=10, pady=5)
        ttk.Label(date_frame, text=f"Дата выплаты: {pay_date.strftime('%d.%m.%Y')}", 
                font=("Arial", 10, "bold"), foreground="blue").pack(anchor="w", padx=10, pady=5)
        
        # Фрейм для недельной статистики по машинам за МКАДом
        outside_frame = ttk.LabelFrame(parent, text="Статистика за неделю")
        outside_frame.pack(fill="x", padx=10, pady=10)
        
        weekly_outside, _, _ = self.get_weekly_outside_stats()
        self.weekly_outside_label = ttk.Label(
            outside_frame, 
            text=f"Машин за МКАДом за неделю: {weekly_outside} (норма: 45 для бонуса)",
            font=("Arial", 10, "bold")
        )
        self.weekly_outside_label.pack(anchor="w", padx=10, pady=5)

        # Добавляем новый фрейм для цели
        target_frame = ttk.LabelFrame(parent, text="Недельная цель")
        target_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(target_frame, text="Желаемый заработок за неделю (руб):").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.weekly_target_entry = ttk.Entry(target_frame)
        self.weekly_target_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(target_frame, text="Оставшиеся смены:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.remaining_shifts_entry = ttk.Entry(target_frame)
        self.remaining_shifts_entry.grid(row=1, column=1, padx=5, pady=5)
        self.remaining_shifts_entry.insert(0, "1")
        
        target_btn = ttk.Button(target_frame, text="Рассчитать для цели", command=self.calculate_for_target)
        target_btn.grid(row=0, column=2, rowspan=2, padx=10, pady=5, sticky="ns")
        
        # Фрейм для ввода данных
        input_frame = ttk.LabelFrame(parent, text="Ввод данных")
        input_frame.pack(fill="x", padx=10, pady=10)
        
        # Выбор типа данных (машины или репорты)
        ttk.Label(input_frame, text="Тип данных:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.data_type_var = tk.StringVar(value="cars")
        data_type_combo = ttk.Combobox(input_frame, textvariable=self.data_type_var, values=["cars", "reports"], state="readonly", width=10)
        data_type_combo.grid(row=0, column=1, padx=5, pady=5)
        data_type_combo.bind("<<ComboboxSelected>>", self.update_input_fields)
        
        # Поля для машин
        self.cars_frame = ttk.Frame(input_frame)
        self.cars_frame.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="we")
        
        ttk.Label(self.cars_frame, text="Машин в городе:").grid(row=0, column=0, padx=5, pady=5)
        self.in_city_entry = ttk.Entry(self.cars_frame, width=10)
        self.in_city_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(self.cars_frame, text="Машин за МКАД:").grid(row=0, column=2, padx=5, pady=5)
        self.outside_entry = ttk.Entry(self.cars_frame, width=10)
        self.outside_entry.grid(row=0, column=3, padx=5, pady=5)
        
        # Добавляем поле для срочных заправок
        ttk.Label(self.cars_frame, text="Срочные заправки:").grid(row=0, column=4, padx=5, pady=5)
        self.urgent_entry = ttk.Entry(self.cars_frame, width=10)
        self.urgent_entry.grid(row=0, column=5, padx=5, pady=5)
        self.urgent_entry.insert(0, "0")
        
        # Поля для репортов
        self.reports_frame = ttk.Frame(input_frame)
        self.reports_frame.grid(row=1, column=0, columnspan=2, padx=5, pady=5, sticky="we")
        
        ttk.Label(self.reports_frame, text="Количество репортов:").grid(row=0, column=0, padx=5, pady=5)
        self.reports_count_entry = ttk.Entry(self.reports_frame, width=10)
        self.reports_count_entry.grid(row=0, column=1, padx=5, pady=5)
        
        # Скрываем поля репортов по умолчанию
        self.reports_frame.grid_remove()
        
        calc_btn = ttk.Button(input_frame, text="Рассчитать", command=self.calculate)
        calc_btn.grid(row=2, columnspan=2, pady=10)
        
        # Фрейм для результатов
        result_frame = ttk.LabelFrame(parent, text="Результат расчета")
        result_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.result_text = tk.Text(result_frame, height=10, wrap="word")
        self.result_text.pack(fill="both", expand=True, padx=5, pady=5)
        self.result_text.insert(tk.END, "Введите данные и нажмите 'Рассчитать'")
        self.result_text.config(state=tk.DISABLED)
        
        # Кнопка сохранения
        self.save_btn = ttk.Button(parent, text="Сохранить", 
                                 command=self.save_data_dialog, 
                                 state=tk.DISABLED)
        self.save_btn.pack(pady=10)
    
    def update_input_fields(self, event=None):
        """Обновляет поля ввода в зависимости от выбранного типа данных"""
        if self.data_type_var.get() == "cars":
            self.cars_frame.grid()
            self.reports_frame.grid_remove()
        else:
            self.cars_frame.grid_remove()
            self.reports_frame.grid()
    
    def calculate(self):
        """Рассчитывает результат в зависимости от выбранного типа данных"""
        if self.data_type_var.get() == "cars":
            self.calculate_salary()
        else:
            self.calculate_reports()
    
    def calculate_salary(self):
        try:
            in_city = int(self.in_city_entry.get())
            outside = int(self.outside_entry.get())
            urgent = int(self.urgent_entry.get())
            
            if in_city < 0 or outside < 0 or urgent < 0:
                messagebox.showerror("Ошибка", "Количество не может быть отрицательным!")
                return
                
            total_worked = in_city + outside
            car_rate = self.calculate_rate(total_worked)
            base_salary = (in_city * car_rate + outside * car_rate) + (urgent * 367)
            
            weekly_outside, week_start, week_end = self.get_weekly_outside_stats()
            total_weekly_outside = weekly_outside + outside
            
            bonus_condition = total_weekly_outside >= 45
            bonus_salary = outside * 100 if bonus_condition else 0
            total_salary = base_salary + bonus_salary
            
            result_text = (
                f"▪ Общее количество машин: {total_worked}\n"
                f"▪ Рассчитанная ставка: {car_rate} руб/машина\n"
                f"▪ Машин в городе: {in_city} × {car_rate} руб = {in_city * car_rate} руб\n"
                f"▪ Машин за МКАД: {outside} × {car_rate} руб = {outside * car_rate} руб\n"
                f"▪ Срочные заправки: {urgent} × 367 руб = {urgent * 367} руб\n"
                f"▪ Бонус за МКАД: {bonus_salary} руб\n"
                f"───────────────────────────────\n"
                f"ИТОГО ЗА СМЕНУ: {total_salary} руб\n\n"
                f"▪ Машин за МКАДом за неделю ({week_start.strftime('%d.%m.%Y')}-{week_end.strftime('%d.%m.%Y')}): {total_weekly_outside} из 45\n"
                f"▪ Статус бонуса: {'✅ Норма выполнена! Бонус начислен' if bonus_condition else f'⚠ Норма не выполнена! До бонуса осталось: {45 - total_weekly_outside} машин'}\n\n"
            )
        
            self.current_data = {
                "type": "shift",
                "in_city": in_city,
                "outside": outside,
                "urgent": urgent,
                "salary": base_salary
            }
            
            self.result_text.config(state=tk.NORMAL)
            self.result_text.delete(1.0, tk.END)
            self.result_text.insert(tk.END, result_text)
            self.result_text.config(state=tk.DISABLED)
            
            self.weekly_outside_label.config(text=f"Машин за МКАДом за неделю: {weekly_outside} (+{outside}) = {total_weekly_outside} (норма: 45 для бонуса)")
            
            self.save_btn.config(state=tk.NORMAL)
            
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный ввод! Используйте целые числа.")
    
    def calculate_reports(self):
        try:
            count = int(self.reports_count_entry.get())
            
            if count < 0:
                messagebox.showerror("Ошибка", "Количество репортов не может быть отрицательным!")
                return
                
            # Каждый репорт стоит 200 рублей
            total_amount = count * 200
            
            result_text = (
                f"▪ Количество репортов: {count}\n"
                f"▪ Стоимость одного репорта: 200 руб\n"
                f"───────────────────────────────\n"
                f"ИТОГО: {total_amount} руб\n\n"
                f"Репорты выплачиваются в первый вторник месяца\n"
            )
        
            self.current_data = {
                "type": "report",
                "count": count,
                "amount": total_amount
            }
            
            self.result_text.config(state=tk.NORMAL)
            self.result_text.delete(1.0, tk.END)
            self.result_text.insert(tk.END, result_text)
            self.result_text.config(state=tk.DISABLED)
            
            self.save_btn.config(state=tk.NORMAL)
            
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный ввод! Используйте целые числа.")
    
    def save_data_dialog(self):
        save_dialog = tk.Toplevel(self.root)
        save_dialog.title("Сохранение данных")
        save_dialog.geometry("400x200")
        save_dialog.transient(self.root)
        save_dialog.grab_set()
        
        today = datetime.now().date()
        
        ttk.Label(save_dialog, text="Выберите дату:").pack(pady=10)
        
        date_entry = DateEntry(save_dialog, width=12, background='darkblue',
                             foreground='white', borderwidth=2, date_pattern='dd.mm.yyyy')
        date_entry.pack(pady=10)
        
        def save_action():
            selected_date = date_entry.get_date()
            
            if self.current_data["type"] == "shift":
                self.add_shift(
                    shift_date=selected_date,
                    in_city=self.current_data["in_city"],
                    outside=self.current_data["outside"],
                    urgent=self.current_data["urgent"],
                    salary=self.current_data["salary"]
                )
            else:
                self.add_report(
                    report_date=selected_date,
                    count=self.current_data["count"]
                )
            
            self.update_statistics()
            self.update_reports_table()
            save_dialog.destroy()
        
        save_btn = ttk.Button(save_dialog, text="Сохранить", command=save_action)
        save_btn.pack(pady=10)
        
        cancel_btn = ttk.Button(save_dialog, text="Отмена", command=save_dialog.destroy)
        cancel_btn.pack(pady=5)

    def create_statistics_tab(self, parent):
        # Фрейм для управления
        controls_frame = ttk.Frame(parent)
        controls_frame.pack(fill="x", padx=10, pady=10)
        
        refresh_btn = ttk.Button(controls_frame, text="Обновить статистику", command=self.update_statistics)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        filter_btn = ttk.Button(controls_frame, text="Фильтр по дате", command=self.show_date_filter)
        filter_btn.pack(side=tk.LEFT, padx=5)
        
        clear_btn = ttk.Button(controls_frame, text="Сбросить фильтр", command=self.clear_filter)
        clear_btn.pack(side=tk.LEFT, padx=5)
        
        delete_btn = ttk.Button(controls_frame, text="Удалить выбранную смену", command=self.delete_selected_shift)
        delete_btn.pack(side=tk.RIGHT, padx=5)
        
        # Таблица для отображения статистики
        columns = ("week_start", "week_end", "pay_date", "shifts_count", "total_outside", 
                   "total_salary", "tax", "net_salary")
        self.stats_tree = ttk.Treeview(parent, columns=columns, show="headings")
        
        self.stats_tree.heading("week_start", text="Начало недели")
        self.stats_tree.heading("week_end", text="Конец недели")
        self.stats_tree.heading("pay_date", text="Дата выплаты")
        self.stats_tree.heading("shifts_count", text="Кол-во смен")
        self.stats_tree.heading("total_outside", text="Машин за МКАДом")
        self.stats_tree.heading("total_salary", text="Сумма зарплат")
        self.stats_tree.heading("tax", text="Налог 6%")
        self.stats_tree.heading("net_salary", text="Чистая выплата")
        
        self.stats_tree.column("week_start", width=100, anchor="center")
        self.stats_tree.column("week_end", width=100, anchor="center")
        self.stats_tree.column("pay_date", width=100, anchor="center")
        self.stats_tree.column("shifts_count", width=80, anchor="center")
        self.stats_tree.column("total_outside", width=120, anchor="center")
        self.stats_tree.column("total_salary", width=120, anchor="center")
        self.stats_tree.column("tax", width=100, anchor="center")
        self.stats_tree.column("net_salary", width=120, anchor="center")
        
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=self.stats_tree.yview)
        self.stats_tree.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.stats_tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.stats_tree.bind("<Double-1>", self.show_week_shifts)
        
        self.update_statistics()
    
    def create_planning_tab(self, parent):
        input_frame = ttk.LabelFrame(parent, text="Параметры планирования")
        input_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(input_frame, text="Желаемая прибыль (руб):").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.target_salary_entry = ttk.Entry(input_frame)
        self.target_salary_entry.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(input_frame, text="Количество смен:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.shift_count_entry = ttk.Entry(input_frame)
        self.shift_count_entry.grid(row=1, column=1, padx=5, pady=5)
        
        ttk.Label(input_frame, text="Макс. машин за смену:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.max_per_shift_entry = ttk.Entry(input_frame)
        self.max_per_shift_entry.insert(0, "30")
        self.max_per_shift_entry.grid(row=2, column=1, padx=5, pady=5)
        
        calc_btn = ttk.Button(input_frame, text="Рассчитать варианты", command=self.calculate_plan)
        calc_btn.grid(row=3, columnspan=2, pady=10)
        
        result_frame = ttk.LabelFrame(parent, text="Варианты достижения цели")
        result_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.plan_notebook = ttk.Notebook(result_frame)
        self.plan_notebook.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.scenario_frames = {}
        scenarios = ["Минимум МКАД", "Сбалансированный", "Максимум МКАД"]
        for scenario in scenarios:
            frame = ttk.Frame(self.plan_notebook)
            self.plan_notebook.add(frame, text=scenario)
            
            text = tk.Text(frame, wrap="word", state=tk.DISABLED)
            text.pack(fill="both", expand=True, padx=5, pady=5)
            self.scenario_frames[scenario] = text
    
    def create_recommendations_tab(self, parent):
        main_frame = ttk.Frame(parent)
        main_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        rec_frame = ttk.LabelFrame(main_frame, text="Рекомендации по дням недели")
        rec_frame.pack(fill="x", padx=10, pady=10)
        
        self.rec_text = tk.Text(rec_frame, height=25, wrap="word")
        self.rec_text.pack(fill="both", expand=True, padx=10, pady=10)
        self.rec_text.insert(tk.END, "Нажмите 'Анализировать данные' для получения рекомендаций")
        self.rec_text.config(state=tk.DISABLED)
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        analyze_btn = ttk.Button(btn_frame, text="Анализировать данные", command=self.analyze_data)
        analyze_btn.pack(pady=5)

    def update_statistics(self, start_date=None, end_date=None):
        for item in self.stats_tree.get_children():
            self.stats_tree.delete(item)
        
        weekly_data = defaultdict(lambda: {"count": 0, "total": 0.0, "outside": 0})
        
        for shift in self.shifts:
            if start_date and shift["date"] < start_date:
                continue
            if end_date and shift["date"] > end_date:
                continue
                
            shift_week_start, shift_week_end = self.get_shift_week_range(shift["date"])
            pay_date = self.calculate_pay_date(shift_week_end)
            week_key = (shift_week_start, shift_week_end, pay_date)
            
            weekly_data[week_key]["count"] += 1
            weekly_data[week_key]["outside"] += shift["outside"]
            weekly_data[week_key]["total"] += shift["salary"]
        
        sorted_weeks = sorted(weekly_data.items(), key=lambda x: x[0][0], reverse=True)
        
        for week_key, data in sorted_weeks:
            week_start, week_end, pay_date = week_key
            
            bonus = 100 * data["outside"] if data["outside"] >= 45 else 0
            total_salary = data["total"] + bonus
            tax = total_salary * 0.06
            net_salary = total_salary - tax
            
            self.stats_tree.insert("", "end", values=(
                week_start.strftime("%d.%m.%Y"),
                week_end.strftime("%d.%m.%Y"),
                pay_date.strftime("%d.%m.%Y"),
                data["count"],
                data["outside"],
                f"{total_salary:.2f} руб",
                f"{tax:.2f} руб",
                f"{net_salary:.2f} руб"
            ))
        
        total_shifts = sum(data["count"] for _, data in weekly_data.items())
        total_outside = sum(data["outside"] for _, data in weekly_data.items())
        total_base = sum(data["total"] for _, data in weekly_data.items())
        total_bonus = 100 * total_outside if total_outside >= 45 else 0
        total_salary = total_base + total_bonus
        total_tax = total_salary * 0.06
        total_net = total_salary - total_tax
        
        self.stats_tree.insert("", "end", values=(
            "ИТОГО",
            "",
            "",
            total_shifts,
            total_outside,
            f"{total_salary:.2f} руб",
            f"{total_tax:.2f} руб",
            f"{total_net:.2f} руб"
        ), tags=("total",))
        
        self.stats_tree.tag_configure("total", background="#e0e0e0", font=("Arial", 10, "bold"))

    def show_week_shifts(self, event):
        selected = self.stats_tree.selection()
        if not selected:
            return
            
        item = self.stats_tree.item(selected[0])
        values = item["values"]
        
        if "ИТОГО" in values:
            return
            
        week_start = datetime.strptime(values[0], "%d.%m.%Y").date()
        week_end = datetime.strptime(values[1], "%d.%m.%Y").date()
        
        detail_dialog = tk.Toplevel(self.root)
        detail_dialog.title(f"Смены за неделю {values[0]} - {values[1]}")
        detail_dialog.geometry("800x500")
        detail_dialog.transient(self.root)
        detail_dialog.grab_set()
        
        columns = ("date", "in_city", "outside", "urgent", "base_salary", "bonus", "total_salary")
        tree = ttk.Treeview(detail_dialog, columns=columns, show="headings")
        
        tree.heading("date", text="Дата")
        tree.heading("in_city", text="В городе")
        tree.heading("outside", text="За МКАД")
        tree.heading("urgent", text="Срочные")
        tree.heading("base_salary", text="Базовая ЗП")
        tree.heading("bonus", text="Бонус")
        tree.heading("total_salary", text="Итого")
        
        tree.column("date", width=100, anchor="center")
        tree.column("in_city", width=80, anchor="center")
        tree.column("outside", width=80, anchor="center")
        tree.column("urgent", width=80, anchor="center")
        tree.column("base_salary", width=120, anchor="center")
        tree.column("bonus", width=100, anchor="center")
        tree.column("total_salary", width=120, anchor="center")
        
        scrollbar = ttk.Scrollbar(detail_dialog, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        weekly_outside, _, _ = self.get_weekly_outside_stats(week_start, week_end)
        week_shifts = []
        for shift in self.shifts:
            if week_start <= shift["date"] <= week_end:
                bonus = 100 * shift["outside"] if weekly_outside >= 45 else 0
                total_salary = shift["salary"] + bonus
                week_shifts.append((shift, bonus, total_salary))
        
        # В цикле где формируются данные для отображения
        for shift_data in week_shifts:
            shift, bonus, total = shift_data
            # Добавляем проверку наличия ключа 'urgent'
            urgent = shift.get("urgent", 0)  # Используем 0 по умолчанию, если ключа нет
            tree.insert("", "end", values=(
                shift["date"].strftime("%d.%m.%Y"),
                shift["in_city"],
                shift["outside"],
                urgent,  # Используем переменную urgent вместо shift["urgent"]
                f"{shift['salary']:.2f} руб",
                f"{bonus:.2f} руб",
                f"{total:.2f} руб"
            ), tags=("editable",))
        
        tree.tag_configure("editable", background="#f0f0f0")
        
        btn_frame = ttk.Frame(detail_dialog)
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        def edit_selected_shift():
            selected_shift = tree.selection()
            if not selected_shift:
                messagebox.showwarning("Предупреждение", "Выберите смену для редактирования")
                return
                
            item = tree.item(selected_shift[0])
            values = item["values"]
            date_str = values[0]
            
            shift_to_edit = None
            for shift in self.shifts:
                if shift["date"].strftime("%d.%m.%Y") == date_str:
                    shift_to_edit = shift
                    break
            
            if not shift_to_edit:
                return
                
            edit_dialog = tk.Toplevel(detail_dialog)
            edit_dialog.title("Редактирование смены")
            edit_dialog.geometry("300x200")
            edit_dialog.transient(detail_dialog)
            edit_dialog.grab_set()
            
            ttk.Label(edit_dialog, text="Дата:").pack(pady=(10, 0))
            date_label = ttk.Label(edit_dialog, text=date_str)
            date_label.pack()
            
            ttk.Label(edit_dialog, text="Машин в городе:").pack(pady=(10, 0))
            in_city_var = tk.StringVar(value=str(shift_to_edit["in_city"]))
            in_city_entry = ttk.Entry(edit_dialog, textvariable=in_city_var)
            in_city_entry.pack()
            
            ttk.Label(edit_dialog, text="Машин за МКАД:").pack(pady=(10, 0))
            outside_var = tk.StringVar(value=str(shift_to_edit["outside"]))
            outside_entry = ttk.Entry(edit_dialog, textvariable=outside_var)
            outside_entry.pack()
            
            # В части кода, где создается диалог редактирования
            ttk.Label(edit_dialog, text="Срочные заправки:").pack(pady=(10, 0))
            urgent_var = tk.StringVar(value=str(shift_to_edit.get("urgent", 0)))  # Используем get с значением по умолчанию
            urgent_entry = ttk.Entry(edit_dialog, textvariable=urgent_var)
            urgent_entry.pack()

            
            def save_changes():
                try:
                    new_in_city = int(in_city_var.get())
                    new_outside = int(outside_var.get())
                    new_urgent = int(urgent_var.get())
                    
                    if new_in_city < 0 or new_outside < 0 or new_urgent < 0:
                        messagebox.showerror("Ошибка", "Количество не может быть отрицательным!")
                        return
                    
                    shift_to_edit["in_city"] = new_in_city
                    shift_to_edit["outside"] = new_outside
                    shift_to_edit["urgent"] = new_urgent
                    shift_to_edit["salary"] = self.calculate_salary_for_shift(new_in_city, new_outside, new_urgent)

                    self.save_data("shifts.csv", self.shifts, ["date", "in_city", "outside", "salary"])
                    
                    for item in tree.get_children():
                        tree.delete(item)
                    
                    weekly_outside, _, _ = self.get_weekly_outside_stats(week_start, week_end)
                    week_shifts = []
                    for shift in self.shifts:
                        if week_start <= shift["date"] <= week_end:
                            bonus = 100 * shift["outside"] if weekly_outside >= 45 else 0
                            total = shift["salary"] + bonus
                            week_shifts.append((shift, bonus, total))
                    
                    for shift_data in week_shifts:
                        shift, bonus, total = shift_data
                        tree.insert("", "end", values=(
                            shift["date"].strftime("%d.%m.%Y"),
                            shift["in_city"],
                            shift["outside"],
                            f"{shift['salary']:.2f} руб",
                            f"{bonus:.2f} руб",
                            f"{total:.2f} руб"
                        ), tags=("editable",))
                    
                    self.update_statistics()
                    edit_dialog.destroy()
                    messagebox.showinfo("Успех", "Смена успешно обновлена!")
                    
                except ValueError:
                    messagebox.showerror("Ошибка", "Некорректный ввод! Используйте целые числа.")
            
            btn_frame = ttk.Frame(edit_dialog)
            btn_frame.pack(pady=10)
            
            ttk.Button(btn_frame, text="Сохранить", command=save_changes).pack(side=tk.LEFT, padx=5)
            ttk.Button(btn_frame, text="Отмена", command=edit_dialog.destroy).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(btn_frame, text="Редактировать выбранную смену", command=edit_selected_shift).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(btn_frame, text="Закрыть", command=detail_dialog.destroy).pack(side=tk.RIGHT, padx=5)
    
    def show_date_filter(self):
        filter_dialog = tk.Toplevel(self.root)
        filter_dialog.title("Фильтр по дате")
        filter_dialog.geometry("400x300")
        filter_dialog.transient(self.root)
        filter_dialog.grab_set()
        
        today = datetime.now().date()
        
        ttk.Label(filter_dialog, text="Начальная дата:").pack(pady=(10, 0))
        start_cal = Calendar(filter_dialog, selectmode="day", year=today.year, month=today.month, day=1,
                            date_pattern="dd.mm.yyyy")
        start_cal.pack(pady=5, padx=20, fill="both", expand=True)
        
        ttk.Label(filter_dialog, text="Конечная дата:").pack(pady=(10, 0))
        end_cal = Calendar(filter_dialog, selectmode="day", year=today.year, month=today.month, day=today.day,
                          date_pattern="dd.mm.yyyy")
        end_cal.pack(pady=5, padx=20, fill="both", expand=True)
        
        def apply_filter():
            start_date = datetime.strptime(start_cal.get_date(), "%d.%m.%Y").date()
            end_date = datetime.strptime(end_cal.get_date(), "%d.%m.%Y").date()
            
            if start_date > end_date:
                messagebox.showerror("Ошибка", "Начальная дата не может быть больше конечной!")
                return
                
            self.update_statistics(start_date, end_date)
            filter_dialog.destroy()
        
        apply_btn = ttk.Button(filter_dialog, text="Применить фильтр", command=apply_filter)
        apply_btn.pack(pady=10)
    
    def clear_filter(self):
        self.update_statistics()
    
    def delete_selected_shift(self):
        selected = self.stats_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите неделю для удаления смен")
            return
            
        item = self.stats_tree.item(selected[0])
        values = item["values"]
        
        if "ИТОГО" in values:
            messagebox.showwarning("Предупреждение", "Нельзя удалить итоговую строку!")
            return
            
        week_start = datetime.strptime(values[0], "%d.%m.%Y").date()
        week_end = datetime.strptime(values[1], "%d.%m.%Y").date()
        
        shifts_to_delete = []
        for shift in self.shifts:
            shift_week_start = shift["date"] - timedelta(days=shift["date"].weekday())
            shift_week_end = shift_week_start + timedelta(days=6)
            
            if shift_week_start == week_start and shift_week_end == week_end:
                shifts_to_delete.append(shift)
        
        if not shifts_to_delete:
            messagebox.showinfo("Информация", "Для выбранной недели нет сохраненных смен")
            return
            
        if not messagebox.askyesno("Подтверждение", 
                                 f"Вы уверены, что хотите удалить все смены за неделю {values[0]} - {values[1]}?\n"
                                 f"Будет удалено {len(shifts_to_delete)} смен."):
            return
            
        for shift in shifts_to_delete:
            self.shifts.remove(shift)
        
        self.save_data("shifts.csv", self.shifts, ["date", "in_city", "outside", "urgent", "salary"])
        self.update_statistics()
        messagebox.showinfo("Успех", "Смены успешно удалены!")
    
    def calculate_plan(self):
        try:
            target_salary = float(self.target_salary_entry.get())
            shift_count = int(self.shift_count_entry.get())
            max_per_shift = int(self.max_per_shift_entry.get())
            
            if target_salary <= 0 or shift_count <= 0 or max_per_shift <= 0:
                messagebox.showerror("Ошибка", "Все значения должны быть положительными!")
                return
                
            min_per_shift = math.ceil(target_salary / shift_count)
            
            scenarios = [
                {"name": "Минимум МКАД", "outside_ratio": 0.1},
                {"name": "Сбалансированный", "outside_ratio": 0.5},
                {"name": "Максимум МКАД", "outside_ratio": 0.9}
            ]
            
            for scenario in scenarios:
                result_text = f"Цель: {target_salary:.2f} руб за {shift_count} смен\n"
                result_text += f"Средняя зарплата за смену: {min_per_shift:.2f} руб\n"
                result_text += f"Бонус за МКАД: +100 руб/машина (при норме 45 машин/неделю)\n\n"
                
                cars_per_shift = 1
                found = False
                
                while cars_per_shift <= max_per_shift:
                    outside = int(cars_per_shift * scenario["outside_ratio"])
                    in_city = cars_per_shift - outside
                    
                    if in_city < 0 or outside < 0:
                        cars_per_shift += 1
                        continue
                    
                    salary = self.calculate_salary_for_shift(in_city, outside)
                    
                    if salary >= min_per_shift:
                        total_salary = salary * shift_count
                        total_cars = cars_per_shift * shift_count
                        total_outside = outside * shift_count
                        
                        result_text += f"Вариант с {cars_per_shift} машинами в смену:\n"
                        result_text += f"▪ Машин в городе: {in_city} ({in_city * shift_count} за все смены)\n"
                        result_text += f"▪ Машин за МКАД: {outside} ({outside * shift_count} за все смены)\n"
                        result_text += f"▪ Зарплата за смену: {salary:.2f} руб\n"
                        result_text += f"▪ Общая зарплата: {total_salary:.2f} руб\n"
                        result_text += f"▪ Общее количество машин: {total_cars}\n"
                        
                        if total_outside >= 45:
                            bonus = total_outside * 100
                            result_text += f"▪ Бонус за МКАД: {bonus:.2f} руб (норма выполнена)\n"
                            result_text += f"▪ Итого с бонусом: {total_salary + bonus:.2f} руб\n"
                        else:
                            result_text += f"▪ Бонус за МКАД: 0 руб (норма 45 машин, выполнено {total_outside})\n"
                        
                        result_text += "────────────────────────────────────\n"
                        found = True
                    
                    cars_per_shift += 1
                
                if not found:
                    result_text += "Не удалось найти подходящий вариант в заданных пределах.\n"
                    result_text += f"Попробуйте увеличить максимальное количество машин за смену (сейчас {max_per_shift})."
                
                text_widget = self.scenario_frames[scenario["name"]]
                text_widget.config(state=tk.NORMAL)
                text_widget.delete(1.0, tk.END)
                text_widget.insert(tk.END, result_text)
                text_widget.config(state=tk.DISABLED)
                
        except ValueError:
            messagebox.showerror("Ошибка", "Некорректный ввод! Используйте числа.")
    
    def analyze_data(self):
        if not self.shifts:
            messagebox.showinfo("Информация", "Нет данных для анализа. Сохраните несколько смен сначала.")
            return
            
        day_stats = defaultdict(lambda: {
            "total": 0, 
            "in_city": 0, 
            "outside": 0, 
            "count": 0,
            "total_cars": 0,
            "city_cars": 0,
            "outside_cars": 0
        })
        
        weekdays_ru = {
           0: "Понедельник",
            1: "Вторник",
            2: "Среда",
            3: "Четверг",
            4: "Пятница",
            5: "Суббота",
            6: "Воскресенье"
        }
        
        for shift in self.shifts:
            day_of_week = shift["date"].weekday()
            day_name = weekdays_ru[day_of_week]
            
            day_stats[day_name]["total"] += shift["salary"]
            day_stats[day_name]["in_city"] += shift["in_city"]
            day_stats[day_name]["outside"] += shift["outside"]
            day_stats[day_name]["count"] += 1
            day_stats[day_name]["total_cars"] += shift["in_city"] + shift["outside"]
            day_stats[day_name]["city_cars"] += shift["in_city"]
            day_stats[day_name]["outside_cars"] += shift["outside"]
        
        for day in day_stats:
            if day_stats[day]["count"] > 0:
                day_stats[day]["avg_salary"] = day_stats[day]["total"] / day_stats[day]["count"]
                day_stats[day]["avg_city"] = day_stats[day]["city_cars"] / day_stats[day]["count"]
                day_stats[day]["avg_outside"] = day_stats[day]["outside_cars"] / day_stats[day]["count"]
                day_stats[day]["avg_total"] = day_stats[day]["total_cars"] / day_stats[day]["count"]
        
        recommendations = "На основе анализа ваших прошлых смен:\n\n"
        
        best_city_day = max(day_stats.items(), key=lambda x: x[1]["avg_city"] if "avg_city" in x[1] else 0)
        recommendations += f"📌 Лучший день для работы в городе: {best_city_day[0]}\n"
        recommendations += f"   Среднее количество машин в городе: {best_city_day[1]['avg_city']:.1f}\n\n"
        
        best_outside_day = max(day_stats.items(), key=lambda x: x[1]["avg_outside"] if "avg_outside" in x[1] else 0)
        recommendations += f"📌 Лучший день для работы за МКАД: {best_outside_day[0]}\n"
        recommendations += f"   Среднее количество машин за МКАД: {best_outside_day[1]['avg_outside']:.1f}\n\n"
        
        best_total_day = max(day_stats.items(), key=lambda x: x[1]["avg_total"] if "avg_total" in x[1] else 0)
        recommendations += f"📌 Самый продуктивный день: {best_total_day[0]}\n"
        recommendations += f"   Среднее общее количество машин: {best_total_day[1]['avg_total']:.1f}\n\n"
        
        best_salary_day = max(day_stats.items(), key=lambda x: x[1]["avg_salary"] if "avg_salary" in x[1] else 0)
        recommendations += f"📌 Самый прибыльный день: {best_salary_day[0]}\n"
        recommendations += f"   Средняя зарплата: {best_salary_day[1]['avg_salary']:.2f} руб\n\n"
        
        weekly_outside = {}
        for shift in self.shifts:
            week_start = shift["date"] - timedelta(days=shift["date"].weekday())
            week_key = week_start.strftime("%d.%m.%Y")
            if week_key not in weekly_outside:
                weekly_outside[week_key] = 0
            weekly_outside[week_key] += shift["outside"]
        
        completed_weeks = sum(1 for total in weekly_outside.values() if total >= 45)
        completion_rate = completed_weeks / len(weekly_outside) * 100 if weekly_outside else 0
        
        recommendations += f"📊 Статистика выполнения норма для бонуса (45 машин/неделю):\n"
        recommendations += f"   Недель с выполнением нормы: {completed_weeks} из {len(weekly_outside)}\n"
        recommendations += f"   Процент выполнения: {completion_rate:.1f}%\n\n"
        
        recommendations += "💡 Рекомендации:\n"
        for day in sorted(day_stats.keys()):
            stats = day_stats[day]
            
            if stats["avg_outside"] > stats["avg_city"] * 1.5:
                rec = "Рекомендуется больше работать за МКАД"
            elif stats["avg_city"] > stats["avg_outside"] * 1.5:
                rec = "Рекомендуется больше работать в городе"
            else:
                rec = "Сбалансированная работа (город + МКАД)"
            
            recommendations += f"   - {day}: {rec}\n"
        
        self.rec_text.config(state=tk.NORMAL)
        self.rec_text.delete(1.0, tk.END)
        self.rec_text.insert(tk.END, recommendations)
        self.rec_text.config(state=tk.DISABLED)

    def create_account_tab(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Информация о балансе
        balance_frame = ttk.LabelFrame(frame, text="Баланс")
        balance_frame.pack(fill="x", padx=5, pady=5)
        
        self.balance_label = ttk.Label(
            balance_frame, 
            text="Текущий баланс: 0.00 руб",
            font=("Arial", 12, "bold")
        )
        self.balance_label.pack(padx=10, pady=10)
        
        # Кнопки управления
        btn_frame = ttk.Frame(balance_frame)
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Обновить баланс", command=self.update_balance).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Добавить траты", command=self.add_expense).pack(side="left", padx=5)
        
        # История операций
        history_frame = ttk.LabelFrame(frame, text="История операций")
        history_frame.pack(fill="both", expand=True, padx=5, pady=5)
        
        columns = ("date", "type", "amount", "details")
        self.history_tree = ttk.Treeview(
            history_frame, 
            columns=columns, 
            show="headings",
            height=8
        )
        
        self.history_tree.heading("date", text="Дата")
        self.history_tree.heading("type", text="Тип операции")
        self.history_tree.heading("amount", text="Сумма")
        self.history_tree.heading("details", text="Детали")
        
        self.history_tree.column("date", width=100, anchor="center")
        self.history_tree.column("type", width=150, anchor="w")
        self.history_tree.column("amount", width=100, anchor="center")
        self.history_tree.column("details", width=300, anchor="w")
        
        scrollbar = ttk.Scrollbar(history_frame, orient="vertical", command=self.history_tree.yview)
        self.history_tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.history_tree.pack(fill="both", expand=True)
        
        # ===== Цели накопления =====
        goals_frame = ttk.LabelFrame(frame, text="Цели накопления")
        goals_frame.pack(fill="x", padx=5, pady=5)

        # Упрощенная форма добавления цели
        ttk.Label(goals_frame, text="Описание:").grid(row=0, column=0, padx=5, pady=5)
        self.goal_desc_entry = ttk.Entry(goals_frame, width=20)
        self.goal_desc_entry.grid(row=0, column=1, padx=5, pady=5)

        ttk.Label(goals_frame, text="Сумма (руб):").grid(row=0, column=2, padx=5, pady=5)
        self.goal_amount_entry = ttk.Entry(goals_frame, width=10)
        self.goal_amount_entry.grid(row=0, column=3, padx=5, pady=5)

        ttk.Label(goals_frame, text="Дата цели:").grid(row=0, column=4, padx=5, pady=5)
        self.goal_date_entry = DateEntry(goals_frame, width=12, background='darkblue',
                                        foreground='white', borderwidth=2, date_pattern='dd.mm.yyyy')
        self.goal_date_entry.grid(row=0, column=5, padx=5, pady=5)

        ttk.Button(goals_frame, text="Добавить цель", command=self.add_goal).grid(row=0, column=6, padx=5, pady=5)

        # Упрощенная таблица целей
        columns = ("description", "target", "due_date", "progress")
        self.goals_tree = ttk.Treeview(
            goals_frame,
            columns=columns,
            show="headings",
            height=4
        )
        
        self.goals_tree.heading("description", text="Описание")
        self.goals_tree.heading("target", text="Цель")
        self.goals_tree.heading("due_date", text="Дата")
        self.goals_tree.heading("progress", text="Прогресс")
        
        self.goals_tree.column("description", width=200)
        self.goals_tree.column("target", width=100, anchor="e")
        self.goals_tree.column("due_date", width=100, anchor="center")
        self.goals_tree.column("progress", width=100, anchor="e")
        
        self.goals_tree.grid(row=1, column=0, columnspan=7, padx=5, pady=5, sticky="nsew")

        # Кнопка удаления цели
        ttk.Button(goals_frame, text="Удалить цель", command=self.delete_goal).grid(row=2, column=0, columnspan=7, pady=5)

        self.update_goals_table()
        
        # Привязка двойного клика к целям
        self.goals_tree.bind("<Double-1>", self.show_goal_details)

        self.update_balance()
        self.update_history()

    def add_goal(self):
        """Добавляет новую цель"""
        try:
            description = self.goal_desc_entry.get()
            amount = float(self.goal_amount_entry.get())
            due_date = self.goal_date_entry.get_date()

            if not description or amount <= 0:
                messagebox.showerror("Ошибка", "Заполните описание и сумму цели")
                return
                
            new_goal = {
                "description": description,
                "amount": amount,
                "due_date": due_date
            }
            
            self.goals.append(new_goal)
            self.save_data("goals.csv", self.goals, ["description", "amount", "due_date"])
            
            # Очистка полей
            self.goal_desc_entry.delete(0, tk.END)
            self.goal_amount_entry.delete(0, tk.END)
            
            self.update_goals_table()
            messagebox.showinfo("Успех", "Цель добавлена")
            
        except (ValueError, TypeError):
            messagebox.showerror("Ошибка", "Некорректные данные")

    def update_goals_table(self):
        """Обновляет таблицу целей"""
        for item in self.goals_tree.get_children():
            self.goals_tree.delete(item)
            
        for goal in self.goals:
            # Считаем прогресс
            total_paid = sum(p["amount"] for p in self.goal_payments if p["goal_description"] == goal["description"])
            progress = f"{total_paid:.2f}/{goal['amount']:.2f} руб"
            
            self.goals_tree.insert("", "end", values=(
                goal["description"],
                f'{goal["amount"]:.2f}',
                goal["due_date"].strftime("%d.%m.%Y"),
                progress
            ))

    def show_goal_details(self, event):
        """Показывает детали цели с динамическим расчетом платежа"""
        selected = self.goals_tree.selection()
        if not selected:
            return
            
        item = self.goals_tree.item(selected[0])
        goal_description = item["values"][0]
        
        # Находим цель
        goal = None
        for g in self.goals:
            if g["description"] == goal_description:
                goal = g
                break
        
        if not goal:
            return
            
        # Собираем все платежи по этой цели
        payments = [p for p in self.goal_payments if p["goal_description"] == goal_description]
        total_paid = sum(p["amount"] for p in payments)
        remaining = goal["amount"] - total_paid
        
        # Динамический расчет рекомендуемого платежа
        today = date.today()
        days_remaining = (goal["due_date"] - today).days
        days_remaining = max(0, days_remaining)
        
        if days_remaining > 0:
            daily_payment = remaining / days_remaining
            weekly_payment = daily_payment * 7
            monthly_payment = daily_payment * 30
        else:
            daily_payment = weekly_payment = monthly_payment = remaining
        
        # Создаем диалоговое окно
        dialog = tk.Toplevel(self.root)
        dialog.title(f"Детали цели: {goal_description}")
        dialog.geometry("500x400")
        
        # Основная информация
        info_frame = ttk.LabelFrame(dialog, text="Информация о цели")
        info_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(info_frame, text=f"Описание: {goal_description}").pack(anchor="w", padx=10, pady=5)
        ttk.Label(info_frame, text=f"Целевая сумма: {goal['amount']:.2f} руб").pack(anchor="w", padx=10, pady=5)
        ttk.Label(info_frame, text=f"Уже внесено: {total_paid:.2f} руб").pack(anchor="w", padx=10, pady=5)
        ttk.Label(info_frame, text=f"Осталось внести: {remaining:.2f} руб").pack(anchor="w", padx=10, pady=5)
        ttk.Label(info_frame, text=f"Дата цели: {goal['due_date'].strftime('%d.%m.%Y')}").pack(anchor="w", padx=10, pady=5)
        ttk.Label(info_frame, text=f"Осталось дней: {days_remaining}").pack(anchor="w", padx=10, pady=5)
        
        # Рекомендации по платежам
        rec_frame = ttk.LabelFrame(dialog, text="Рекомендуемые платежи")
        rec_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(rec_frame, text=f"Ежедневно: {daily_payment:.2f} руб/день").pack(anchor="w", padx=10, pady=2)
        ttk.Label(rec_frame, text=f"Еженедельно: {weekly_payment:.2f} руб/неделя").pack(anchor="w", padx=10, pady=2)
        ttk.Label(rec_frame, text=f"Ежемесячно: {monthly_payment:.2f} руб/месяц").pack(anchor="w", padx=10, pady=2)
        
        # Форма для внесения платежа
        payment_frame = ttk.LabelFrame(dialog, text="Внести платеж")
        payment_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Label(payment_frame, text="Сумма:").grid(row=0, column=0, padx=5, pady=5)
        payment_amount = ttk.Entry(payment_frame, width=10)
        payment_amount.grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(payment_frame, text="Дата:").grid(row=0, column=2, padx=5, pady=5)
        payment_date = DateEntry(payment_frame, width=12, background='darkblue',
                               foreground='white', borderwidth=2, date_pattern='dd.mm.yyyy')
        payment_date.grid(row=0, column=3, padx=5, pady=5)
        
        def add_payment():
            try:
                amount_val = float(payment_amount.get())
                date_val = payment_date.get_date()
                
                if amount_val <= 0:
                    messagebox.showerror("Ошибка", "Сумма должна быть положительной")
                    return
                    
                if amount_val > remaining:
                    messagebox.showerror("Ошибка", "Сумма платежа превышает оставшуюся сумму")
                    return
                    
                new_payment = {
                    "goal_description": goal_description,
                    "date": date_val,
                    "amount": amount_val
                }
                self.goal_payments.append(new_payment)
                self.save_data("goal_payments.csv", self.goal_payments, ["goal_description", "date", "amount"])
                
                # Обновляем баланс
                self.update_balance()
                
                messagebox.showinfo("Успех", "Платеж успешно добавлен")
                dialog.destroy()
                self.update_goals_table()
                
            except ValueError:
                messagebox.showerror("Ошибка", "Некорректные данные")
        
        ttk.Button(payment_frame, text="Добавить платеж", command=add_payment).grid(row=0, column=4, padx=5, pady=5)
        
        # Кнопка закрытия
        ttk.Button(dialog, text="Закрыть", command=dialog.destroy).pack(pady=10)

    def delete_goal(self):
        """Удаляет выбранную цель"""
        selected = self.goals_tree.selection()
        if not selected:
            return
            
        item = self.goals_tree.item(selected[0])
        description = item["values"][0]
        
        if messagebox.askyesno("Подтверждение", f"Удалить цель '{description}'?"):
            # Удаляем цель и связанные платежи
            self.goals = [g for g in self.goals if g["description"] != description]
            self.goal_payments = [p for p in self.goal_payments if p["goal_description"] != description]
            
            self.save_data("goals.csv", self.goals, ["description", "amount", "due_date"])
            self.save_data("goal_payments.csv", self.goal_payments, ["goal_description", "date", "amount"])
            
            self.update_goals_table()
            messagebox.showinfo("Успех", "Цель удалена")

    def add_expense(self):
        """Добавляет трату с выбором категории"""
        dialog = tk.Toplevel(self.root)
        dialog.title("Добавить трату")
        dialog.geometry("400x300")
        dialog.transient(self.root)
        dialog.grab_set()
        
        ttk.Label(dialog, text="Дата:").pack(pady=(10, 0))
        expense_date = DateEntry(dialog, width=12, background='darkblue',
                                foreground='white', borderwidth=2, date_pattern='dd.mm.yyyy')
        expense_date.pack(pady=5)
        
        ttk.Label(dialog, text="Сумма:").pack(pady=(10, 0))
        amount_entry = ttk.Entry(dialog, width=15)
        amount_entry.pack(pady=5)
        
        ttk.Label(dialog, text="Категория:").pack(pady=(10, 0))
        category_frame = ttk.Frame(dialog)
        category_frame.pack(pady=5)
        
        category_var = tk.StringVar()
        category_combo = ttk.Combobox(category_frame, textvariable=category_var, width=15)
        category_combo['values'] = self.expense_categories
        category_combo.pack(side=tk.LEFT, padx=5)
        
        def add_new_category():
            new_category = simpledialog.askstring("Новая категория", "Введите название новой категории:")
            if new_category and new_category not in self.expense_categories:
                self.expense_categories.append(new_category)
                category_combo['values'] = self.expense_categories
                category_var.set(new_category)
                self.save_data("expense_categories.csv", self.expense_categories, ["category"])
        
        ttk.Button(category_frame, text="+", width=3, command=add_new_category).pack(side=tk.LEFT, padx=5)
        
        ttk.Label(dialog, text="Описание:").pack(pady=(10, 0))
        description_entry = ttk.Entry(dialog, width=30)
        description_entry.pack(pady=5)
        
        def save_expense():
            try:
                amount = float(amount_entry.get())
                category = category_var.get()
                description = description_entry.get()
                
                if amount <= 0:
                    messagebox.showerror("Ошибка", "Сумма должна быть положительной")
                    return
                    
                if not category:
                    messagebox.showerror("Ошибка", "Выберите категорие")
                    return
                
                new_expense = {
                    "date": expense_date.get_date(),
                    "amount": amount,
                    "category": category,
                    "description": description
                }
                
                self.expenses.append(new_expense)
                self.save_data("expenses.csv", self.expenses, ["date", "amount", "category", "description"])
                
                self.update_balance()
                self.update_history()
                messagebox.showinfo("Успех", "Трата добавлена")
                dialog.destroy()
                
            except ValueError:
                messagebox.showerror("Ошибка", "Некорректная сумма")
        
        ttk.Button(dialog, text="Сохранить", command=save_expense).pack(pady=10)
        ttk.Button(dialog, text="Отмена", command=dialog.destroy).pack(pady=5)

    def update_balance(self):
        """Рассчитывает и обновляет баланс"""
        # Сумма выплат
        total_payments = sum(p["amount"] for p in self.payments)
        
        # Сумма трат (вычитается из баланса)
        total_expenses = sum(e["amount"] for e in self.expenses)
        
        balance = total_payments - total_expenses
        
        # Сохраняем текущий баланс в историю
        self.balance_history.append({
            "date": date.today(),
            "balance": balance
        })
        self.save_data("balance_history.csv", self.balance_history, ["date", "balance"])
        
        self.balance_label.config(text=f"Текущий баланс: {balance:.2f} руб")

    def update_history(self):
        """Обновляет истории операций"""
        for item in self.history_tree.get_children():
            self.history_tree.delete(item)
            
        # Добавляем выплаты
        for payment in self.payments:
            self.history_tree.insert("", "end", values=(
                payment["date"].strftime("%d.%m.%Y"),
                "Выплата зарплаты",
                f'+{payment["amount"]:.2f}',
                f'Неделя: {payment["week_start"]}'
            ))
                
        # Добавляем траты
        for expense in self.expenses:
            self.history_tree.insert("", "end", values=(
                expense["date"].strftime("%d.%m.%Y"),
                f'Трата ({expense["category"]})',
                f'-{expense["amount"]:.2f}',
                expense["description"]
            ))

    def create_reports_tab(self, parent):
        frame = ttk.Frame(parent)
        frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Фрейм для управления
        controls_frame = ttk.Frame(frame)
        controls_frame.pack(fill="x", padx=10, pady=10)
        
        refresh_btn = ttk.Button(controls_frame, text="Обновить", command=self.update_reports_table)
        refresh_btn.pack(side=tk.LEFT, padx=5)
        
        pay_btn = ttk.Button(controls_frame, text="Отметить выплаченными", command=self.pay_reports_for_month)
        pay_btn.pack(side=tk.LEFT, padx=5)
        
        delete_btn = ttk.Button(controls_frame, text="Удалить выбранное", command=self.delete_selected_report)
        delete_btn.pack(side=tk.RIGHT, padx=5)
        
        # Таблица для отображения репортов по месяцам
        columns = ("month", "reports_count", "total_amount", "paid")
        self.reports_tree = ttk.Treeview(frame, columns=columns, show="headings")
        
        self.reports_tree.heading("month", text="Месяц")
        self.reports_tree.heading("reports_count", text="Кол-во репортов")
        self.reports_tree.heading("total_amount", text="Сумма")
        self.reports_tree.heading("paid", text="Статус")
        
        self.reports_tree.column("month", width=100, anchor="center")
        self.reports_tree.column("reports_count", width=120, anchor="center")
        self.reports_tree.column("total_amount", width=120, anchor="center")
        self.reports_tree.column("paid", width=100, anchor="center")
        
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=self.reports_tree.yview)
        self.reports_tree.configure(yscrollcommand=scrollbar.set)
        
        scrollbar.pack(side="right", fill="y")
        self.reports_tree.pack(fill="both", expand=True, padx=10, pady=10)

        self.reports_tree.bind("<Double-1>", self.show_month_reports)
        
        self.update_reports_table()

    def update_reports_table(self):
        """Обновляет таблицу репортов с группировкой по месяцам"""
        for item in self.reports_tree.get_children():
            self.reports_tree.delete(item)
        
        monthly_data = defaultdict(lambda: {"count": 0, "paid": True})
        
        for report in self.reports:
            month_key = report["date"].strftime("%Y-%m")
            monthly_data[month_key]["count"] += report["count"]
            if not report.get("paid", False):
                monthly_data[month_key]["paid"] = False
        
        sorted_months = sorted(monthly_data.items(), key=lambda x: x[0], reverse=True)
        
        for month_key, data in sorted_months:
            year, month = month_key.split("-")
            month_name = datetime(int(year), int(month), 1).strftime("%B %Y")
            total_amount = data["count"] * 200
            
            self.reports_tree.insert("", "end", values=(
                month_name,
                data["count"],
                f"{total_amount:.2f} руб",
                "Оплачено" if data["paid"] else "Не оплачено"
            ))
        
        total_reports = sum(data["count"] for _, data in monthly_data.items())
        total_amount = total_reports * 200
        
        self.reports_tree.insert("", "end", values=(
            "ИТОГО",
            total_reports,
            f"{total_amount:.2f} руб",
            ""
        ), tags=("total",))
        
        self.reports_tree.tag_configure("total", background="#e0e0e0", font=("Arial", 10, "bold"))

    def show_month_reports(self, event):
        """Показывает детали репортов за выбранный месяц"""
        selected = self.reports_tree.selection()
        if not selected:
            return
            
        item = self.reports_tree.item(selected[0])
        values = item["values"]
        
        if "ИТОГО" in values:
            return
            
        month_name = values[0]
        month_date = datetime.strptime(month_name, "%B %Y")
        month_start = month_date.replace(day=1)
        
        if month_date.month == 12:
            month_end = month_date.replace(year=month_date.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = month_date.replace(month=month_date.month + 1, day=1) - timedelta(days=1)
        
        detail_dialog = tk.Toplevel(self.root)
        detail_dialog.title(f"Репорты за {month_name}")
        detail_dialog.geometry("600x400")
        detail_dialog.transient(self.root)
        detail_dialog.grab_set()
        
        columns = ("date", "count", "amount", "paid")
        tree = ttk.Treeview(detail_dialog, columns=columns, show="headings")
        
        tree.heading("date", text="Дата")
        tree.heading("count", text="Количество")
        tree.heading("amount", text="Сумма")
        tree.heading("paid", text="Статус")
        
        tree.column("date", width=100, anchor="center")
        tree.column("count", width=100, anchor="center")
        tree.column("amount", width=100, anchor="center")
        tree.column("paid", width=100, anchor="center")
        
        scrollbar = ttk.Scrollbar(detail_dialog, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        tree.pack(fill="both", expand=True, padx=10, pady=10)
        
        month_reports = []
        for report in self.reports:
            if month_start <= report["date"] <= month_end:
                amount = report["count"] * 200
                status = "Оплачено" if report.get("paid", False) else "Не оплачено"
                month_reports.append((report, amount, status))
        
        for report_data in month_reports:
            report, amount, status = report_data
            tree.insert("", "end", values=(
                report["date"].strftime("%d.%m.%Y"),
                report["count"],
                f"{amount:.2f} руб",
                status
            ))
        
        btn_frame = ttk.Frame(detail_dialog)
        btn_frame.pack(fill="x", padx=10, pady=10)
        
        ttk.Button(btn_frame, text="Закрыть", command=detail_dialog.destroy).pack(side=tk.RIGHT, padx=5)

    def pay_reports_for_month(self):
        """Отмечает репорты за выбранный месяц как выплаченные"""
        selected = self.reports_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите месяц для выплаты")
            return
            
        item = self.reports_tree.item(selected[0])
        values = item["values"]
        
        if "ИТОГО" in values:
            messagebox.showwarning("Предупреждение", "Нельзя выплатить итоговую строку!")
            return
            
        month_name = values[0]
        month_date = datetime.strptime(month_name, "%B %Y")
        month_start = month_date.replace(day=1)
        
        if month_date.month == 12:
            month_end = month_date.replace(year=month_date.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = month_date.replace(month=month_date.month + 1, day=1) - timedelta(days=1)
        
        # Находим все неоплаченные репорты за выбранный месяц
        unpaid_reports = []
        total_amount = 0
        for report in self.reports:
            if month_start <= report["date"] <= month_end and not report.get("paid", False):
                unpaid_reports.append(report)
                total_amount += report["count"] * 200
        
        if not unpaid_reports:
            messagebox.showinfo("Информация", "Нет неоплаченных репортов за выбранный месяц")
            return
        
        # Создаем выплату
        new_payment = {
            "date": date.today(),
            "amount": total_amount,
            "week_start": f"Репорты за {month_name}",
            "type": "reports"
        }
        
        self.payments.append(new_payment)
        self.save_data("payments.csv", self.payments, ["date", "amount", "week_start", "type"])
        
        # Помечаем репорты как оплаченные
        for report in unpaid_reports:
            report["paid"] = True
        
        self.save_data("reports.csv", self.reports, ["date", "count", "paid", "week_start"])
        
        self.update_reports_table()
        self.update_balance()
        self.update_history()
        
        messagebox.showinfo("Успех", f"Выплачены репорты за {month_name} на сумму {total_amount:.2f} руб")

    def delete_selected_report(self):
        """Удаляет выбранный репорт"""
        selected = self.reports_tree.selection()
        if not selected:
            messagebox.showwarning("Предупреждение", "Выберите месяц для удаления")
            return
            
        item = self.reports_tree.item(selected[0])
        values = item["values"]
        
        if "ИТОГО" in values:
            messagebox.showwarning("Предупреждение", "Нельзя удалить итоговую строку!")
            return
            
        month_name = values[0]
        month_date = datetime.strptime(month_name, "%B %Y")
        month_start = month_date.replace(day=1)
        
        if month_date.month == 12:
            month_end = month_date.replace(year=month_date.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = month_date.replace(month=month_date.month + 1, day=1) - timedelta(days=1)
        
        reports_to_delete = []
        for report in self.reports:
            if month_start <= report["date"] <= month_end:
                reports_to_delete.append(report)
        
        if not reports_to_delete:
            messagebox.showinfo("Информация", "Для выбранного месяца нет репортов")
            return
            
        if not messagebox.askyesno("Подтверждение", 
                                 f"Вы уверены, что хотите удалить все репорты за {month_name}?\n"
                                 f"Будет удалено {len(reports_to_delete)} записей."):
            return
            
        for report in reports_to_delete:
            self.reports.remove(report)
        
        self.save_data("reports.csv", self.reports, ["date", "count", "paid", "week_start"])
        self.update_reports_table()
        messagebox.showinfo("Успех", "Репорты успешно удалены!")

if __name__ == "__main__":
    root = tk.Tk()
    app = SalaryCalculator(root)
    root.mainloop()
