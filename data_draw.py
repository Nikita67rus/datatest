# data_draw.py
# Задание 4: Разработка системы модификации визуализаций данных
# Студент: Кирьянов Никита Александрович, ID 70215745
# Толщина кисти по умолчанию: рек. сумма ID (=4) // 2 + 5 = 7
# Цвет кисти по умолчанию: последние 6 цифр ID 70215745 -> '215745'
#   R = 21, G = 57, B = 45 -> #15392D

import tkinter as tk
from tkinter import ttk, colorchooser
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.cm as cm
import numpy as np
from datetime import datetime
from PIL import Image, ImageTk, ImageDraw
import io
import os
import sys

import datatest

df = datatest.df

# --- Параметры индивидуализации ---
MARKER_STYLE = 4           # Рекурсивная сумма цифр ID = 4
DEFAULT_CMAP = "Reds"      # Буква К -> 'Reds'

# Толщина кисти: 4 // 2 + 5 = 7
DEFAULT_BRUSH_SIZE = 7

# Цвет кисти: последние 6 цифр ID '215745' -> R=21, G=57, B=45
DEFAULT_BRUSH_COLOR = "#15392D"

NUMERIC_COLS = datatest.NUMERIC_COLS
CATEGORICAL_COLS = datatest.CATEGORICAL_COLS
ALL_COLS = NUMERIC_COLS + CATEGORICAL_COLS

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


def _is_numeric(col):
    return col in NUMERIC_COLS


def _is_categorical(col):
    return col in CATEGORICAL_COLS


class DrawApp(tk.Tk):
    """Окно с режимом рисования поверх графиков."""

    def __init__(self):
        super().__init__()
        self.title("Рисование — Кирьянов Н.А.")
        self.resizable(False, False)
        self.configure(bg="#f0f0f0")

        # Выбор колонок
        self.selected_x = tk.StringVar(value=NUMERIC_COLS[0])
        self.selected_y = tk.StringVar(value=NUMERIC_COLS[1] if len(NUMERIC_COLS) > 1 else NUMERIC_COLS[0])
        self.selected_cmap = tk.StringVar(value=DEFAULT_CMAP)

        # Состояние режима рисования
        self.draw_mode = False

        # Текущий слой рисования (PIL Image поверх графика)
        self._graph_image = None     # PIL Image с только графиком
        self._draw_layer = None      # PIL Image с нарисованными линиями
        self._prev_draw_layer = None # Слой до последнего штриха (для Ctrl+Z)
        self._stroke_active = False  # Идёт ли сейчас штрих (мышь нажата)
        self._last_xy = None         # Предыдущая позиция мыши при рисовании

        # Параметры кисти
        self.brush_size = tk.IntVar(value=DEFAULT_BRUSH_SIZE)
        self.brush_color = DEFAULT_BRUSH_COLOR

        self._build_ui()
        self._draw_graph()

    # ------------------------------------------------------------------ UI --

    def _build_ui(self):
        """Строит интерфейс."""

        # --- Верхняя панель: цветовая схема + режим рисования ---
        top_frame = tk.Frame(self, bg="#dce6f1", pady=5, padx=8)
        top_frame.grid(row=0, column=0, columnspan=3, sticky="ew")

        # Выбор цветовой схемы
        tk.Label(top_frame, text="Схема:", font=("Arial", 9, "bold"), bg="#dce6f1").pack(side="left")
        cmap_combo = ttk.Combobox(
            top_frame,
            textvariable=self.selected_cmap,
            values=CMAP_LIST,
            state="readonly",
            width=12,
            font=("Arial", 9)
        )
        cmap_combo.pack(side="left", padx=(2, 12))
        cmap_combo.bind("<<ComboboxSelected>>", self._on_cmap_change)

        # Кнопка включения/выключения режима рисования
        self.draw_btn = tk.Button(
            top_frame,
            text="✏ Рисовать",
            font=("Arial", 9),
            relief="raised",
            bg="#e8e8e8",
            command=self._toggle_draw_mode
        )
        self.draw_btn.pack(side="left", padx=(0, 8))

        # Кнопка выбора цвета кисти (цветной квадрат)
        self.color_btn = tk.Button(
            top_frame,
            text="  ",
            bg=self.brush_color,
            width=3,
            relief="raised",
            command=self._choose_color
        )
        self.color_btn.pack(side="left", padx=(0, 6))
        tk.Label(top_frame, text="Цвет", bg="#dce6f1", font=("Arial", 8)).pack(side="left", padx=(0, 10))

        # Толщина кисти
        tk.Label(top_frame, text="Толщина:", bg="#dce6f1", font=("Arial", 9, "bold")).pack(side="left")
        size_spin = tk.Spinbox(
            top_frame,
            from_=1, to=50,
            textvariable=self.brush_size,
            width=4,
            font=("Arial", 9)
        )
        size_spin.pack(side="left", padx=(2, 8))

        # Статус осей
        self.status_label = tk.Label(
            top_frame,
            text=self._axis_status(),
            font=("Arial", 9),
            bg="#dce6f1"
        )
        self.status_label.pack(side="left")

        # --- Кнопки оси Y (слева) ---
        left_frame = tk.Frame(self, bg="#e8e8e8", padx=4, pady=6)
        left_frame.grid(row=1, column=0, sticky="ns", padx=(6, 0), pady=4)
        tk.Label(left_frame, text="Y-ось", font=("Arial", 9, "bold"), bg="#e8e8e8").pack(pady=(0, 4))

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

        # --- Холст для графика ---
        self.canvas = tk.Canvas(
            self, width=CANVAS_WIDTH, height=CANVAS_HEIGHT, bg="white", cursor="arrow"
        )
        self.canvas.grid(row=1, column=1, padx=6, pady=4)

        # Привязываем события мыши для рисования
        self.canvas.bind("<ButtonPress-1>", self._on_mouse_press)
        self.canvas.bind("<B1-Motion>", self._on_mouse_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_mouse_release)
        self.canvas.bind("<ButtonPress-3>", self._on_right_click)

        # Привязываем Ctrl+Z к окну
        self.bind("<Control-z>", self._undo)

        # --- Кнопки оси X (снизу) ---
        bottom_frame = tk.Frame(self, bg="#e8e8e8", padx=4, pady=4)
        bottom_frame.grid(row=2, column=1, sticky="ew", pady=(0, 4))
        tk.Label(bottom_frame, text="X-ось:", font=("Arial", 9, "bold"), bg="#e8e8e8").pack(side="left", padx=(0, 6))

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

    # --------------------------------------------------------------- helpers --

    def _axis_status(self):
        return f"X: {self.selected_x.get()}   |   Y: {self.selected_y.get()}"

    def _set_x(self, col):
        self.selected_x.set(col)
        self.status_label.config(text=self._axis_status())
        self._exit_draw_mode()   # Выход из режима рисования при смене колонки
        self._draw_graph()

    def _set_y(self, col):
        self.selected_y.set(col)
        self.status_label.config(text=self._axis_status())
        self._exit_draw_mode()
        self._draw_graph()

    def _on_cmap_change(self, event=None):
        self._draw_graph()

    def _get_colors_from_cmap(self, cmap_name, n):
        cmap = cm.get_cmap(cmap_name, max(n, 2))
        return [cmap(i / max(n - 1, 1)) for i in range(n)]

    def _detect_chart_type(self, x_col, y_col):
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
        return "scatter"

    # --------------------------------------------------------------- drawing --

    def _toggle_draw_mode(self):
        """Включает или выключает режим рисования."""
        if self.draw_mode:
            self._exit_draw_mode()
        else:
            self._enter_draw_mode()

    def _enter_draw_mode(self):
        """Активирует режим рисования."""
        self.draw_mode = True
        self.draw_btn.config(relief="sunken", bg="#c8e6c9")
        self.canvas.config(cursor="pencil")

    def _exit_draw_mode(self):
        """Деактивирует режим рисования."""
        self.draw_mode = False
        self._stroke_active = False
        self._last_xy = None
        self.draw_btn.config(relief="raised", bg="#e8e8e8")
        self.canvas.config(cursor="arrow")

    def _on_right_click(self, event):
        """Правая кнопка мыши выключает режим рисования."""
        if self.draw_mode:
            self._exit_draw_mode()

    def _on_mouse_press(self, event):
        """Начало штриха: сохраняем текущий слой для отмены."""
        if not self.draw_mode or self._draw_layer is None:
            return
        # Сохраняем копию слоя ПЕРЕД штрихом (для Ctrl+Z)
        self._prev_draw_layer = self._draw_layer.copy()
        self._stroke_active = True
        self._last_xy = (event.x, event.y)
        # Рисуем точку в месте нажатия
        self._paint_square(event.x, event.y)
        self._refresh_canvas()

    def _on_mouse_drag(self, event):
        """Движение с зажатой кнопкой: продолжаем штрих."""
        if not self.draw_mode or not self._stroke_active or self._draw_layer is None:
            return
        # Рисуем квадраты вдоль пути от предыдущей точки до текущей
        if self._last_xy is not None:
            self._draw_line_squares(self._last_xy[0], self._last_xy[1], event.x, event.y)
        self._last_xy = (event.x, event.y)
        self._refresh_canvas()

    def _on_mouse_release(self, event):
        """Конец штриха."""
        if not self.draw_mode:
            return
        self._stroke_active = False
        self._last_xy = None

    def _paint_square(self, cx, cy):
        """Рисует квадрат пикселей заданного размера в точке (cx, cy)."""
        draw = ImageDraw.Draw(self._draw_layer)
        half = self.brush_size.get() // 2
        # Конвертируем hex цвет в RGB
        r = int(self.brush_color[1:3], 16)
        g = int(self.brush_color[3:5], 16)
        b = int(self.brush_color[5:7], 16)
        draw.rectangle(
            [cx - half, cy - half, cx + half, cy + half],
            fill=(r, g, b, 255)
        )

    def _draw_line_squares(self, x0, y0, x1, y1):
        """
        Интерполирует квадраты вдоль отрезка от (x0,y0) до (x1,y1).
        Шаг равен половине размера кисти, чтобы линия была непрерывной.
        """
        dx = x1 - x0
        dy = y1 - y0
        dist = max(1, int((dx ** 2 + dy ** 2) ** 0.5))
        step = max(1, self.brush_size.get() // 2)
        steps = max(1, dist // step)
        for i in range(steps + 1):
            t = i / steps
            x = int(x0 + dx * t)
            y = int(y0 + dy * t)
            self._paint_square(x, y)

    def _undo(self, event=None):
        """Ctrl+Z: отменяет последний нарисованный штрих."""
        if self._stroke_active:
            # Во время рисования штриха Ctrl+Z не работает
            return
        if self._prev_draw_layer is not None:
            self._draw_layer = self._prev_draw_layer
            self._prev_draw_layer = None
            self._refresh_canvas()

    def _choose_color(self):
        """Открывает стандартное окно выбора цвета tkinter."""
        color = colorchooser.askcolor(color=self.brush_color, title="Выбор цвета кисти")
        if color and color[1]:
            self.brush_color = color[1]
            self.color_btn.config(bg=self.brush_color)

    # ------------------------------------------------------- graph rendering --

    def _draw_graph(self):
        """Строит график, сбрасывает слой рисования, обновляет Canvas."""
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
        elif chart_type == "bar":
            self._plot_bar(ax, x_col, cmap_name)
        elif chart_type == "boxplot":
            self._plot_boxplot(ax, x_col, y_col, cmap_name)

        fig.tight_layout(pad=1.2)

        # Рендерим фигуру в PIL Image
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=FIG_DPI, bbox_inches="tight")
        buf.seek(0)
        base_img = Image.open(buf).convert("RGBA")
        base_img = base_img.resize((CANVAS_WIDTH, CANVAS_HEIGHT), Image.LANCZOS)
        self._graph_image = base_img
        buf.close()
        plt.close(fig)

        # Сбрасываем слой рисования (прозрачный)
        self._draw_layer = Image.new("RGBA", (CANVAS_WIDTH, CANVAS_HEIGHT), (0, 0, 0, 0))
        self._prev_draw_layer = None

        self._refresh_canvas()

    def _refresh_canvas(self):
        """Компонует graph + draw layer и отображает в tkinter Canvas."""
        if self._graph_image is None:
            return
        # Склеиваем базовый график и слой рисования
        composite = self._graph_image.copy()
        if self._draw_layer is not None:
            composite = Image.alpha_composite(composite, self._draw_layer)

        self._tk_image = ImageTk.PhotoImage(composite.convert("RGB"))
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self._tk_image)

    def _get_composite_image(self):
        """Возвращает итоговое изображение (график + рисунок) как PIL Image."""
        composite = self._graph_image.copy()
        if self._draw_layer is not None:
            composite = Image.alpha_composite(composite, self._draw_layer)
        return composite.convert("RGB")

    # -------------------------------------------------------- chart plotting --

    def _plot_scatter(self, ax, x_col, y_col, cmap_name):
        data = df[[x_col, y_col]].dropna()
        vals = data[x_col].values
        ax.scatter(vals, data[y_col].values, marker=MARKER_STYLE, c=vals,
                   cmap=cmap_name, s=35, alpha=0.6, linewidths=0.5)
        ax.set_xlabel(x_col, fontsize=8)
        ax.set_ylabel(y_col, fontsize=8)
        ax.set_title(f"{x_col}  vs  {y_col}", fontsize=9, pad=6)
        ax.grid(True, linestyle="--", alpha=0.45)

    def _plot_histogram(self, ax, col, cmap_name):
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
        counts = df[col].value_counts()
        if len(counts) > 12:
            other = counts.iloc[12:].sum()
            counts = counts.iloc[:12]
            counts["Прочие"] = other
        n = len(counts)
        colors = self._get_colors_from_cmap(cmap_name, n)
        wedges, texts, autotexts = ax.pie(
            counts.values, labels=counts.index, autopct="%1.1f%%",
            colors=colors, startangle=90, pctdistance=0.8
        )
        for t in texts:
            t.set_fontsize(7)
        for at in autotexts:
            at.set_fontsize(6)
        ax.set_title(f"Круговая диаграмма: {col}", fontsize=9, pad=6)

    def _plot_bar(self, ax, x_col, cmap_name):
        counts = df[x_col].value_counts()
        if len(counts) > 15:
            counts = counts.iloc[:15]
        n = len(counts)
        colors = self._get_colors_from_cmap(cmap_name, n)
        ax.bar(range(n), counts.values, color=colors, edgecolor="white", linewidth=0.8)
        ax.set_xticks(range(n))
        ax.set_xticklabels(counts.index, rotation=35, ha="right", fontsize=7)
        ax.set_xlabel(x_col, fontsize=8)
        ax.set_ylabel("Количество", fontsize=8)
        ax.set_title(f"Столбчатая диаграмма: {x_col}", fontsize=9, pad=6)
        ax.grid(axis="y", linestyle="--", alpha=0.5)

    def _plot_boxplot(self, ax, x_col, y_col, cmap_name):
        data_clean = df[[x_col, y_col]].dropna()
        categories = data_clean[y_col].value_counts().index.tolist()[:12]
        groups = [
            data_clean.loc[data_clean[y_col] == cat, x_col].values
            for cat in categories
        ]
        n = len(categories)
        colors = self._get_colors_from_cmap(cmap_name, n)
        bp = ax.boxplot(groups, vert=False, patch_artist=True,
                        labels=[str(c) for c in categories])
        for patch, color in zip(bp["boxes"], colors):
            patch.set_facecolor(color)
            patch.set_alpha(0.8)
        ax.set_xlabel(x_col, fontsize=8)
        ax.set_ylabel(y_col, fontsize=8)
        ax.set_title(f"Коробочная диаграмма: {x_col} по {y_col}", fontsize=9, pad=6)
        ax.grid(axis="x", linestyle="--", alpha=0.5)
        ax.tick_params(axis="y", labelsize=7)

    # ------------------------------------------------------------ save graph --

    def _save_graph(self):
        """Сохраняет итоговое изображение (с рисунком поверх) в файл."""
        now = datetime.now()
        filename = now.strftime("graph%H_%M_%S.png")
        save_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)

        img = self._get_composite_image()
        # Сохраняем в большом разрешении (масштабируем x2)
        big = img.resize((CANVAS_WIDTH * 2, CANVAS_HEIGHT * 2), Image.LANCZOS)
        big.save(save_path)

        self.title(f"Сохранено: {filename}")
        self.after(2500, lambda: self.title("Рисование — Кирьянов Н.А."))


if __name__ == "__main__":
    app = DrawApp()
    app.mainloop()
