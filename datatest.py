# datatest.py
# Задание 1: Подготовка данных к работе
# Студент: Кирьянов Никита Александрович, ID 70215745
# Вариант 10 (буква К)

import pandas as pd
import sys
import os

# Определяем путь к dataset.csv рядом с этим файлом
_BASE_DIR = os.path.dirname(os.path.abspath(__file__))
_DATASET_PATH = os.path.join(_BASE_DIR, "dataset.csv")

# Загружаем датасет в глобальную переменную при импорте модуля
df = pd.read_csv(_DATASET_PATH)

# Колонки датасета (видеоигровые продажи, vgchartz):
#   Счётные (числовые): NA_Sales, EU_Sales, JP_Sales, Other_Sales, Global_Sales, Rank
#   Категориальные: Platform, Genre, Publisher, Name, Year
#     Year - хотя и число, смысла складывать годы нет -> категориальная
#     Rank - порядковый номер, суммирование рангов бессмысленно -> категориальная

# Список счётных колонок (по смыслу их можно суммировать)
NUMERIC_COLS = ["NA_Sales", "EU_Sales", "JP_Sales", "Other_Sales", "Global_Sales"]

# Список категориальных колонок (выбор из набора, суммирование бессмысленно)
CATEGORICAL_COLS = ["Platform", "Genre", "Publisher", "Name", "Year"]


def _print_and_write(text, file_handle):
    """Выводит строку в консоль и одновременно пишет в файл."""
    print(text)
    file_handle.write(text + "\n")


def run_analysis():
    """Выполняет полный анализ датасета и выводит результаты."""
    report_path = os.path.join(_BASE_DIR, "report.txt")

    with open(report_path, "w", encoding="utf-8") as report:

        # --- 1. Размер датасета (строки, колонки) ---
        shape_str = str(df.shape)
        _print_and_write(shape_str, report)
        _print_and_write("", report)

        # --- 2. Информация о типах данных ---
        buf = []
        buf.append(f"<class '{type(df).__module__}.{type(df).__qualname__}'>")
        buf.append(str(df.index))
        buf.append(f"Data columns (total {len(df.columns)} columns):")
        # Формируем таблицу вручную как pandas делает в df.info()
        col_width = max(len(c) for c in df.columns) + 2
        buf.append(f" {'#':<4} {'Column':<{col_width}} {'Non-Null Count':<16} Dtype")
        buf.append(f"---  {'------':<{col_width}} {'------':-<14}  -----")
        for idx, col in enumerate(df.columns):
            non_null = df[col].count()
            dtype = df[col].dtype
            buf.append(f" {idx:<4} {col:<{col_width}} {str(non_null) + ' non-null':<16} {dtype}")
        dtype_summary = "dtypes: " + ", ".join(
            f"{d}({(df.dtypes == d).sum()})" for d in df.dtypes.unique()
        )
        buf.append(dtype_summary)
        info_text = "\n".join(buf)
        _print_and_write(info_text, report)
        _print_and_write("", report)

        # --- 3. Количество незаполненных ячеек по каждой колонке ---
        null_counts = df.isnull().sum()
        null_str = null_counts.to_string()
        _print_and_write(null_str, report)
        _print_and_write("", report)

        # --- 4. Базовая статистика для счётных (числовых) колонок ---
        header = f"{'Колонка>':<20}\tсреднее\tмедиана\tотклонение"
        _print_and_write(header, report)
        for col in NUMERIC_COLS:
            if col not in df.columns:
                continue
            mean_val = df[col].mean()
            median_val = df[col].median()
            std_val = df[col].std()
            row = (
                f"{col + '>':<20}\t"
                f"{mean_val:.2f};\t"
                f"{median_val:.2f};\t"
                f"{std_val:.2f}"
            )
            _print_and_write(row, report)
        _print_and_write("", report)

        # --- 5. Уникальные значения и частоты для категориальных колонок ---
        for col in CATEGORICAL_COLS:
            if col not in df.columns:
                continue
            _print_and_write(col, report)
            counts = df[col].value_counts()
            _print_and_write(counts.to_string(), report)
            _print_and_write("", report)


# Блок прямого запуска: анализ выполняется только при python datatest.py
if __name__ == "__main__":
    run_analysis()
