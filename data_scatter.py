# data_scatter.py
# Задание 2: Разработка системы первичной визуализации данных
# Студент: Кирьянов Никита Александрович, ID 70215745
# Рекурсивная сумма цифр ID: 7+0+2+1+5+7+4+5=31 -> 3+1=4 -> маркер стиль 4 (caretleft)

import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("Agg")  # Без GUI-бэкенда matplotlib, рисуем в буфер
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
import numpy as np
from datetime import datetime
from PIL import Image, ImageTk
import io
import os
import sys

# Импортируем датасет из модуля задания 1 (без вывода распечаток)
import datatest

# Ссылка на датафрейм
df = datatest.df

# --- Параметры индивидуализации ---
# Рекурсивная сумма цифр студ. ID 70215745:
# 7+0+2+1+5+7+4+5 = 31 -> 3+1 = 4
# Маркер matplotlib с числом 4 = caretleft (^< стрелка влево)
MARKER_STYLE = 4

# Только счётные (числовые) колонки, как указано в задании 2
NUMERIC_COLS = datatest.NUMERIC_COLS

# Размеры холста (пикселей)
CANVAS_WIDTH = 520
CANVAS_HEIGHT = 420

# Размер фигуры matplotlib в дюймах (DPI=96 -> 520x420px)
FIG_DPI = 96
FIG_W = CANVAS_WIDTH / FIG_DPI
FIG_H = CANVAS_HEIGHT / FIG_DPI


class ScatterApp(tk.Tk):
    """Главное окно приложения точечной диаграммы."""

    def __init__(self):
        super().__init__()
        self.title("Точечная диаграмма — Кирьянов Н.А.")
        self.resizable(False, False)

        # Начальный выбор: X = первая числовая колонка, Y = вторая
        self.selected_x = tk.StringVar(value=NUMERIC_COLS[0])
        self.selected_y = tk.StringVar(value=NUMERIC_COLS[1] if len(NUMERIC_COLS) > 1 else NUMERIC_COLS[0])

        self._build_ui()
        self._draw_graph()

    def _build_ui(self):
        """Строит интерфейс: кнопки слева, график в центре, кнопки снизу."""

        # Верхняя метка с текущим выбором осей
        self.status_label = tk.Label(
            self,
            text=self._axis_status_text(),
            font=("Arial", 10),
            pady=4,
            bg="#f0f0f0"
        )
        self.status_label.grid(row=0, column=0, columnspan=3, sticky="ew")
        self.configure(bg="#f0f0f0")

        # --- Кнопки оси Y (слева) ---
        left_frame = tk.Frame(self, bg="#e8e8e8", padx=4, pady=4)
        left_frame.grid(row=1, column=0, sticky="ns", padx=(6, 0), pady=4)

        tk.Label(
            left_frame, text="Y-ось", font=("Arial", 9, "bold"), bg="#e8e8e8"
        ).pack(pady=(0, 4))

        for col in NUMERIC_COLS:
            btn = tk.Button(
                left_frame,
                text=col,
                width=13,
                font=("Arial", 8),
                relief="groove",
                command=lambda c=col: self._set_y(c)
            )
            btn.pack(pady=2)

        # --- Холст для графика ---
        self.canvas = tk.Canvas(
            self,
            width=CANVAS_WIDTH,
            height=CANVAS_HEIGHT,
            bg="white"
        )
        self.canvas.grid(row=1, column=1, padx=6, pady=4)

        # --- Кнопки оси X (снизу) ---
        bottom_frame = tk.Frame(self, bg="#e8e8e8", padx=4, pady=4)
        bottom_frame.grid(row=2, column=1, sticky="ew", pady=(0, 4))

        tk.Label(
            bottom_frame, text="X-ось:", font=("Arial", 9, "bold"), bg="#e8e8e8"
        ).pack(side="left", padx=(0, 6))

        for col in NUMERIC_COLS:
            btn = tk.Button(
                bottom_frame,
                text=col,
                font=("Arial", 8),
                relief="groove",
                command=lambda c=col: self._set_x(c)
            )
            btn.pack(side="left", padx=2)

        # --- Кнопка сохранения ---
        save_btn = tk.Button(
            self,
            text="💾 Сохранить",
            font=("Arial", 10),
            bg="#4a86c8",
            fg="white",
            relief="raised",
            padx=8,
            command=self._save_graph
        )
        save_btn.grid(row=2, column=0, padx=6, pady=(0, 6), sticky="ew")

    def _axis_status_text(self):
        """Возвращает строку с текущим выбором осей."""
        return f"X: {self.selected_x.get()}   |   Y: {self.selected_y.get()}"

    def _set_x(self, col):
        """Устанавливает колонку для оси X и перерисовывает."""
        self.selected_x.set(col)
        self.status_label.config(text=self._axis_status_text())
        self._draw_graph()

    def _set_y(self, col):
        """Устанавливает колонку для оси Y и перерисовывает."""
        self.selected_y.set(col)
        self.status_label.config(text=self._axis_status_text())
        self._draw_graph()

    def _render_figure(self, fig):
        """Конвертирует matplotlib Figure в ImageTk для вставки в Canvas."""
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=FIG_DPI, bbox_inches="tight")
        buf.seek(0)
        img = Image.open(buf)
        img = img.resize((CANVAS_WIDTH, CANVAS_HEIGHT), Image.LANCZOS)
        self._tk_image = ImageTk.PhotoImage(img)
        buf.close()
        return self._tk_image

    def _draw_graph(self):
        """Строит точечную диаграмму и отображает на Canvas."""
        x_col = self.selected_x.get()
        y_col = self.selected_y.get()

        # Создаём фигуру matplotlib
        fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=FIG_DPI)
        fig.patch.set_facecolor("#fafafa")
        ax.set_facecolor("#f5f5f5")

        # Берём данные без пропусков в обеих колонках
        data = df[[x_col, y_col]].dropna()
        x_vals = data[x_col].values
        y_vals = data[y_col].values

        # Строим точечный график с маркером стиля 4 (caretleft)
        ax.scatter(
            x_vals,
            y_vals,
            marker=MARKER_STYLE,
            s=40,
            color="#c0392b",
            alpha=0.55,
            linewidths=0.8
        )

        ax.set_xlabel(x_col, fontsize=9)
        ax.set_ylabel(y_col, fontsize=9)
        ax.set_title(f"{x_col}  vs  {y_col}", fontsize=10, pad=8)
        ax.grid(True, linestyle="--", alpha=0.5)

        fig.tight_layout(pad=1.2)

        # Сохраняем фигуру для последующего сохранения файла
        self._current_fig = fig

        # Отображаем на tkinter Canvas
        photo = self._render_figure(fig)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=photo)

        plt.close(fig)

    def _save_graph(self):
        """Сохраняет текущий график в файл graph{HH}_{MM}_{SS}.png."""
        now = datetime.now()
        filename = now.strftime("graph%H_%M_%S.png")
        save_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)

        # Перестраиваем фигуру заново для сохранения в полном качестве
        x_col = self.selected_x.get()
        y_col = self.selected_y.get()
        fig, ax = plt.subplots(figsize=(8, 6), dpi=100)

        data = df[[x_col, y_col]].dropna()
        ax.scatter(
            data[x_col].values,
            data[y_col].values,
            marker=MARKER_STYLE,
            s=40,
            color="#c0392b",
            alpha=0.55,
            linewidths=0.8
        )
        ax.set_xlabel(x_col, fontsize=11)
        ax.set_ylabel(y_col, fontsize=11)
        ax.set_title(f"{x_col}  vs  {y_col}", fontsize=12, pad=10)
        ax.grid(True, linestyle="--", alpha=0.5)
        fig.tight_layout()
        fig.savefig(save_path, dpi=100)
        plt.close(fig)

        # Небольшое уведомление в заголовке окна
        self.title(f"Сохранено: {filename}")
        self.after(2500, lambda: self.title("Точечная диаграмма — Кирьянов Н.А."))


if __name__ == "__main__":
    app = ScatterApp()
    app.mainloop()
