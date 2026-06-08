# data_visual.py
# Задание 3: Разработка системы улучшенной визуализации данных
# Студент: Кирьянов Никита Александрович, ID 70215745
# Цветовая схема по умолчанию: 'Reds' (буква К)
# Маркер стиля 4 (caretleft): рекурсивная сумма цифр ID = 4

import tkinter as tk
from tkinter import ttk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import numpy as np
from datetime import datetime
from PIL import Image, ImageTk
import io
import os
import sys

import datatest

df = datatest.df

# --- Параметры индивидуализации ---
MARKER_STYLE = 4          # Рекурсивная сумма цифр ID 70215745 = 4
DEFAULT_CMAP = "Reds"     # Буква К -> 'Reds'

NUMERIC_COLS = datatest.NUMERIC_COLS
CATEGORICAL_COLS = datatest.CATEGORICAL_COLS

# Список из 29 цветовых схем (по МУ)
CMAP_LIST = [
    "viridis", "plasma", "inferno", "magma", "cividis",
    "Greys", "Purples", "Blues", "Greens", "Oranges",
    "Reds", "YlOrBr", "YlOrRd", "OrRd", "PuRd",
    "RdPu", "BuPu", "GnBu", "PuBu", "YlGnBu",
    "PuBuGn", "BuGn", "YlGn", "binary", "gist_yarg",
    "spring", "summer", "autumn", "winter",
]

CANVAS_WIDTH = 540
CANVAS_HEIGHT = 430
FIG_DPI = 96
FIG_W = CANVAS_WIDTH / FIG_DPI
FIG_H = CANVAS_HEIGHT / FIG_DPI

# Все колонки для кнопок: сначала числовые, потом категориальные
ALL_COLS = NUMERIC_COLS + CATEGORICAL_COLS


def _is_numeric(col):
    return col in NUMERIC_COLS


def _is_categorical(col):
    return col in CATEGORICAL_COLS


class VisualApp(tk.Tk):
    """Окно улучшенной визуализации с несколькими типами графиков."""

    def __init__(self):
        super().__init__()
        self.title("Визуализация данных — Кирьянов Н.А.")
        self.resizable(False, False)
        self.configure(bg="#f0f0f0")

        # Начальный выбор колонок
        self.selected_x = tk.StringVar(value=NUMERIC_COLS[0])
        self.selected_y = tk.StringVar(value=NUMERIC_COLS[1] if len(NUMERIC_COLS) > 1 else NUMERIC_COLS[0])

        # Выбранная цветовая схема
        self.selected_cmap = tk.StringVar(value=DEFAULT_CMAP)

        self._build_ui()
        self._draw_graph()

    def _build_ui(self):
        """Строит интерфейс: выпадающий список цветовых схем, кнопки осей, холст."""

        # --- Строка выбора цветовой схемы (сверху) ---
        top_frame = tk.Frame(self, bg="#dce6f1", pady=5, padx=8)
        top_frame.grid(row=0, column=0, columnspan=3, sticky="ew")

        tk.Label(
            top_frame, text="Цветовая схема:", font=("Arial", 9, "bold"), bg="#dce6f1"
        ).pack(side="left", padx=(0, 6))

        cmap_combo = ttk.Combobox(
            top_frame,
            textvariable=self.selected_cmap,
            values=CMAP_LIST,
            state="readonly",
            width=14,
            font=("Arial", 9)
        )
        cmap_combo.pack(side="left")
        cmap_combo.bind("<<ComboboxSelected>>", lambda e: self._draw_graph())

        # Метка статуса выбора осей
        self.status_label = tk.Label(
            top_frame,
            text=self._axis_status(),
            font=("Arial", 9),
            bg="#dce6f1",
            padx=12
        )
        self.status_label.pack(side="left")

        # --- Кнопки оси Y (слева) ---
        left_frame = tk.Frame(self, bg="#e8e8e8", padx=4, pady=6)
        left_frame.grid(row=1, column=0, sticky="ns", padx=(6, 0), pady=4)

        tk.Label(
            left_frame, text="Y-ось", font=("Arial", 9, "bold"), bg="#e8e8e8"
        ).pack(pady=(0, 4))

        self._left_buttons = {}
        for col in ALL_COLS:
            color = "#d5e8d4" if _is_categorical(col) else "#dae8fc"
            btn = tk.Button(
                left_frame,
                text=col,
                width=13,
                font=("Arial", 8),
                relief="groove",
                bg=color,
                command=lambda c=col: self._set_y(c)
            )
            btn.pack(pady=2)
            self._left_buttons[col] = btn

        # --- Холст для графика ---
        self.canvas = tk.Canvas(
            self, width=CANVAS_WIDTH, height=CANVAS_HEIGHT, bg="white"
        )
        self.canvas.grid(row=1, column=1, padx=6, pady=4)

        # --- Кнопки оси X (снизу) ---
        bottom_frame = tk.Frame(self, bg="#e8e8e8", padx=4, pady=4)
        bottom_frame.grid(row=2, column=1, sticky="ew", pady=(0, 4))

        tk.Label(
            bottom_frame, text="X-ось:", font=("Arial", 9, "bold"), bg="#e8e8e8"
        ).pack(side="left", padx=(0, 6))

        self._bottom_buttons = {}
        for col in ALL_COLS:
            color = "#d5e8d4" if _is_categorical(col) else "#dae8fc"
            btn = tk.Button(
                bottom_frame,
                text=col,
                font=("Arial", 8),
                relief="groove",
                bg=color,
                command=lambda c=col: self._set_x(c)
            )
            btn.pack(side="left", padx=2)
            self._bottom_buttons[col] = btn

        # Легенда цветов кнопок
        legend_frame = tk.Frame(self, bg="#f0f0f0")
        legend_frame.grid(row=3, column=0, columnspan=3, sticky="w", padx=8, pady=(0, 4))
        tk.Label(legend_frame, text="  ", bg="#dae8fc", width=2).pack(side="left")
        tk.Label(legend_frame, text=" числовая", bg="#f0f0f0", font=("Arial", 8)).pack(side="left", padx=(0, 10))
        tk.Label(legend_frame, text="  ", bg="#d5e8d4", width=2).pack(side="left")
        tk.Label(legend_frame, text=" категориальная", bg="#f0f0f0", font=("Arial", 8)).pack(side="left")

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

    def _axis_status(self):
        return f"X: {self.selected_x.get()}   |   Y: {self.selected_y.get()}"

    def _set_x(self, col):
        self.selected_x.set(col)
        self.status_label.config(text=self._axis_status())
        self._draw_graph()

    def _set_y(self, col):
        self.selected_y.set(col)
        self.status_label.config(text=self._axis_status())
        self._draw_graph()

    def _get_colors_from_cmap(self, cmap_name, n):
        """Возвращает список из n цветов по выбранной схеме."""
        cmap = cm.get_cmap(cmap_name, max(n, 2))
        return [cmap(i / max(n - 1, 1)) for i in range(n)]

    def _detect_chart_type(self, x_col, y_col):
        """Определяет тип графика по выбранным колонкам."""
        x_num = _is_numeric(x_col)
        y_num = _is_numeric(y_col)
        x_cat = _is_categorical(x_col)
        y_cat = _is_categorical(y_col)

        if x_col == y_col and x_num:
            return "histogram"
        if x_col == y_col and x_cat:
            return "pie"
        if x_num and y_cat:
            return "boxplot"
        if x_cat and y_num:
            return "bar"
        # Обе числовые (разные) - точечная
        return "scatter"

    def _draw_graph(self):
        """Строит нужный тип графика в зависимости от выбранных колонок."""
        x_col = self.selected_x.get()
        y_col = self.selected_y.get()
        cmap_name = self.selected_cmap.get()
        chart_type = self._detect_chart_type(x_col, y_col)

        fig, ax = plt.subplots(figsize=(FIG_W, FIG_H), dpi=FIG_DPI)
        fig.patch.set_facecolor("#fafafa")
        ax.set_facecolor("#f7f7f7")

        if chart_type == "scatter":
            self._plot_scatter(ax, x_col, y_col, cmap_name)

        elif chart_type == "histogram":
            self._plot_histogram(ax, x_col, cmap_name)

        elif chart_type == "pie":
            self._plot_pie(ax, x_col, cmap_name)

        elif chart_type == "boxplot":
            self._plot_boxplot(ax, x_col, y_col, cmap_name, fig)

        elif chart_type == "bar":
            self._plot_bar(ax, x_col, cmap_name)

        fig.tight_layout(pad=1.2)
        self._current_fig = fig

        # Рендерим в tkinter Canvas
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=FIG_DPI, bbox_inches="tight")
        buf.seek(0)
        img = Image.open(buf)
        img = img.resize((CANVAS_WIDTH, CANVAS_HEIGHT), Image.LANCZOS)
        self._tk_image = ImageTk.PhotoImage(img)
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self._tk_image)
        buf.close()
        plt.close(fig)

    def _plot_scatter(self, ax, x_col, y_col, cmap_name):
        """Точечная диаграмма."""
        data = df[[x_col, y_col]].dropna()
        vals = data[x_col].values
        # Цвет точек по значению X (градиент)
        scatter = ax.scatter(
            vals,
            data[y_col].values,
            marker=MARKER_STYLE,
            c=vals,
            cmap=cmap_name,
            s=35,
            alpha=0.6,
            linewidths=0.5
        )
        plt.colorbar(scatter, ax=ax, shrink=0.8, pad=0.02)
        ax.set_xlabel(x_col, fontsize=8)
        ax.set_ylabel(y_col, fontsize=8)
        ax.set_title(f"{x_col}  vs  {y_col}", fontsize=9, pad=6)
        ax.grid(True, linestyle="--", alpha=0.45)

    def _plot_histogram(self, ax, col, cmap_name):
        """Гистограмма распределения числовой колонки (10 равных отрезков)."""
        data = df[col].dropna().values
        colors = self._get_colors_from_cmap(cmap_name, 10)
        n, bins, patches = ax.hist(data, bins=10, edgecolor="white", linewidth=0.8)
        for patch, color in zip(patches, colors):
            patch.set_facecolor(color)
        ax.set_xlabel(col, fontsize=8)
        ax.set_ylabel("Количество", fontsize=8)
        ax.set_title(f"Гистограмма: {col}", fontsize=9, pad=6)
        ax.grid(axis="y", linestyle="--", alpha=0.5)

    def _plot_pie(self, ax, col, cmap_name):
        """Круговая диаграмма категориальной колонки."""
        counts = df[col].value_counts()
        # Ограничиваем до 12 категорий для читаемости
        if len(counts) > 12:
            other = counts.iloc[12:].sum()
            counts = counts.iloc[:12]
            counts["Прочие"] = other
        n = len(counts)
        colors = self._get_colors_from_cmap(cmap_name, n)
        wedges, texts, autotexts = ax.pie(
            counts.values,
            labels=counts.index,
            autopct="%1.1f%%",
            colors=colors,
            startangle=90,
            pctdistance=0.8
        )
        for t in texts:
            t.set_fontsize(7)
        for at in autotexts:
            at.set_fontsize(6)
        ax.set_title(f"Круговая диаграмма: {col}", fontsize=9, pad=6)

    def _plot_bar(self, ax, x_col, cmap_name):
        """Столбчатая диаграмма: ось X — категориальная, ось Y — количество."""
        counts = df[x_col].value_counts()
        # Ограничиваем до 15 категорий
        if len(counts) > 15:
            counts = counts.iloc[:15]
        n = len(counts)
        colors = self._get_colors_from_cmap(cmap_name, n)
        bars = ax.bar(
            range(n),
            counts.values,
            color=colors,
            edgecolor="white",
            linewidth=0.8
        )
        ax.set_xticks(range(n))
        ax.set_xticklabels(counts.index, rotation=35, ha="right", fontsize=7)
        ax.set_xlabel(x_col, fontsize=8)
        ax.set_ylabel("Количество", fontsize=8)
        ax.set_title(f"Столбчатая диаграмма: {x_col}", fontsize=9, pad=6)
        ax.grid(axis="y", linestyle="--", alpha=0.5)

    def _plot_boxplot(self, ax, x_col, y_col, cmap_name, fig):
        """Коробочная диаграмма: ось X — числовая, ось Y — категориальная."""
        data_clean = df[[x_col, y_col]].dropna()
        categories = data_clean[y_col].value_counts().index.tolist()
        # Ограничиваем до 12 категорий
        categories = categories[:12]
        groups = [
            data_clean.loc[data_clean[y_col] == cat, x_col].values
            for cat in categories
        ]
        n = len(categories)
        colors = self._get_colors_from_cmap(cmap_name, n)

        bp = ax.boxplot(
            groups,
            vert=False,
            patch_artist=True,
            labels=[str(c) for c in categories]
        )
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.8)

        ax.set_xlabel(x_col, fontsize=8)
        ax.set_ylabel(y_col, fontsize=8)
        ax.set_title(f"Коробочная диаграмма: {x_col} по {y_col}", fontsize=9, pad=6)
        ax.grid(axis="x", linestyle="--", alpha=0.5)
        ax.tick_params(axis="y", labelsize=7)

    def _save_graph(self):
        """Сохраняет текущий график в файл graph{HH}_{MM}_{SS}.png."""
        now = datetime.now()
        filename = now.strftime("graph%H_%M_%S.png")
        save_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)

        x_col = self.selected_x.get()
        y_col = self.selected_y.get()
        cmap_name = self.selected_cmap.get()
        chart_type = self._detect_chart_type(x_col, y_col)

        # Перестраиваем в большем разрешении
        fig, ax = plt.subplots(figsize=(9, 6), dpi=120)

        if chart_type == "scatter":
            self._plot_scatter(ax, x_col, y_col, cmap_name)
        elif chart_type == "histogram":
            self._plot_histogram(ax, x_col, cmap_name)
        elif chart_type == "pie":
            self._plot_pie(ax, x_col, cmap_name)
        elif chart_type == "bar":
            self._plot_bar(ax, x_col, cmap_name)
        elif chart_type == "boxplot":
            self._plot_boxplot(ax, x_col, y_col, cmap_name, fig)

        fig.tight_layout()
        fig.savefig(save_path, dpi=120)
        plt.close(fig)

        self.title(f"Сохранено: {filename}")
        self.after(2500, lambda: self.title("Визуализация данных — Кирьянов Н.А."))


if __name__ == "__main__":
    app = VisualApp()
    app.mainloop()
