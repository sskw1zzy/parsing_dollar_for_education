# курс доллара Банка России за 2026 год
# https://www.cbr.ru/currency_base/dynamics/

import math
import os
import sqlite3

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import requests
from bs4 import BeautifulSoup

url_cbr = "https://www.cbr.ru/currency_base/dynamics/?UniDbQuery.Posted=True&UniDbQuery.From=01.01.2026&UniDbQuery.To=20.12.2026&UniDbQuery.VAL_NM_RQ=R01235"
db_name = "dollar_2026.db"

def download_kurs():
    # скачиваем страницу и берем из таблицы дату и курс
    response = requests.get(url_cbr, timeout=20)
    soup = BeautifulSoup(response.text, "html.parser")
    table = soup.find("table")
    rows = []
    for tr in table.find_all("tr"):
        cells = tr.find_all("td")
        if len(cells) != 3:
            continue
        day, month, year = cells[0].get_text(strip=True).split(".")
        kurs = cells[2].get_text(strip=True).replace(",", ".")
        rows.append((year + "-" + month + "-" + day, float(kurs)))
    return rows

def save_to_db(rows):
    # один раз кладем курс в файл базы, дальше сайт не нужен
    conn = sqlite3.connect(db_name)
    cur = conn.cursor()
    cur.execute("drop table if exists kurs")
    cur.execute("create table kurs (date text, kurs real)")
    for row in rows:
        cur.execute("insert into kurs values (?, ?)", row)
    conn.commit()
    conn.close()
    print("сохранил", len(rows), "дней в", db_name)

def read_db():
    conn = sqlite3.connect(db_name)
    df = pd.read_sql("select date, kurs from kurs", conn)
    conn.close()
    return df.sort_values("date").reset_index(drop=True)

def show_table(df):
    print("дней:", len(df))
    for i in range(len(df)):
        print(df.loc[i, "date"], df.loc[i, "kurs"])

def is_number(text):
    text = text.replace(",", ".")
    return text.replace(".", "", 1).isdigit()

def filter_kurs(df):
    ot = input("курс от, можно пусто: ").strip()
    do = input("курс до, можно пусто: ").strip()
    res = df
    if ot != "":
        if not is_number(ot):
            print("курс от должен быть числом")
            return
        res = res[res["kurs"] >= float(ot.replace(",", "."))]
    if do != "":
        if not is_number(do):
            print("курс до должен быть числом")
            return
        res = res[res["kurs"] <= float(do.replace(",", "."))]
    res = res.reset_index(drop=True)
    if len(res) == 0:
        print("таких дней нет")
        return
    show_table(res)
    print("среднее по выборке:", round(float(res["kurs"].mean()), 4))

def show_stats(df):
    kurs = df["kurs"].to_numpy()
    print("дней", len(df))
    print("мин", round(float(np.min(kurs)), 4), "макс", round(float(np.max(kurs)), 4))
    print("среднее", round(float(np.mean(kurs)), 4), "медиана", round(float(np.median(kurs)), 4))
    print("дисперсия", round(float(np.var(kurs)), 4))

def draw_chart(df):
    # график курса по дням
    dates = pd.to_datetime(df["date"])
    plt.figure(figsize=(8, 5))
    plt.plot(dates, df["kurs"])
    plt.title("Курс доллара ЦБ в 2026 году")
    plt.xlabel("Дата")
    plt.ylabel("Курс, руб")
    plt.tight_layout()
    plt.savefig("kurs_dollara.png")
    plt.close()
    print("график записан в kurs_dollara.png")

def show_verdict(df):
    first = float(df.loc[0, "kurs"])
    last = float(df.loc[len(df) - 1, "kurs"])
    change = (last - first) / first * 100
    print("курс на", df.loc[0, "date"], ":", first)
    print("курс на", df.loc[len(df) - 1, "date"], ":", last)
    print("изменение:", round(change, 2), "%")
    if math.fabs(change) < 5:
        print("Вердикт: за 2026 год курс доллара изменился слабо.")
    elif change > 0:
        print("Вердикт: за 2026 год доллар заметно подорожал.")
    else:
        print("Вердикт: за 2026 год доллар заметно подешевел.")


def main():
    print("курс доллара ЦБ за 2026 год")
    if os.path.exists(db_name):
        print("база уже есть, читаю", db_name)
        df = read_db()
    else:
        print("базы нет, скачиваю таблицу один раз")
        rows = download_kurs()
        if len(rows) == 0:
            print("курс не собрался")
            return
        save_to_db(rows)
        df = read_db()

    while True:
        print()
        print("1 таблица  2 фильтр  3 статистика  4 график  5 вердикт  0 выход")
        choice = input("что делаем: ").strip()
        if choice == "1":
            show_table(df)
        elif choice == "2":
            filter_kurs(df)
        elif choice == "3":
            show_stats(df)
        elif choice == "4":
            draw_chart(df)
        elif choice == "5":
            show_verdict(df)
        elif choice == "0":
            break
        else:
            print("нет такого пункта")


if __name__ == "__main__":
    main()
