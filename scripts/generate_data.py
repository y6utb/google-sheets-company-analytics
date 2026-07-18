# -*- coding: utf-8 -*-
"""
Генератор синтетических данных для проекта «Аналитика компании в Google Sheets».

Легенда: ООО «Офис-Профи» — дистрибьютор товаров для офиса (Россия).
Период: июль 2024 — июнь 2026 (24 месяца).

Четыре связанные таблицы:
  1. employees.csv — сотрудники (HR): найм, увольнения, оклады
  2. deals.csv     — сделки: менеджер (из HR), клиент, регион, категория, сумма, канал (из маркетинга)
  3. leads.csv     — лиды: канал, статус воронки, менеджер
  4. marketing.csv — расходы на рекламу по каналам и месяцам

Заложенные инсайты (должны читаться на дашбордах):
  - сезонность продаж: пики март / сентябрь-декабрь, провалы январь / лето
  - канал «Таргет VK» дорожает: CPL растёт, ROMI к 2026 падает ниже окупаемости
  - текучесть в отделе продаж заметно выше, чем по компании
  - новички первые 3 месяца не выполняют план (рамп-ап)

«Грязь» для этапа очистки (только в deals.csv):
  - ~60 полных дублей строк
  - варианты написания Санкт-Петербурга: «СПб», «санкт-петербург», « Санкт-Петербург »
  - лишние пробелы в названиях клиентов
  - ~0.5% сделок без менеджера (пустое поле)
"""

import random
from datetime import date, timedelta

import numpy as np
import pandas as pd
from faker import Faker

SEED = 42
random.seed(SEED)
np.random.seed(SEED)
fake = Faker("ru_RU")
Faker.seed(SEED)

OUT_DIR = "../data"

# ---------------------------------------------------------------- константы

MONTHS = pd.period_range("2024-07", "2026-06", freq="M")

SEASONALITY = {1: 0.72, 2: 0.90, 3: 1.12, 4: 1.00, 5: 0.92, 6: 0.85,
               7: 0.80, 8: 0.88, 9: 1.10, 10: 1.15, 11: 1.22, 12: 1.35}

REGIONS = ["Москва", "Санкт-Петербург", "Екатеринбург", "Новосибирск",
           "Казань", "Нижний Новгород", "Ростов-на-Дону", "Краснодар"]
REGION_WEIGHTS = [0.30, 0.20, 0.10, 0.09, 0.09, 0.08, 0.07, 0.07]

CATEGORIES = {  # категория: (средний чек, доля сделок)
    "Офисная мебель":       (185_000, 0.18),
    "Оргтехника":           (150_000, 0.22),
    "Канцелярия":           (45_000, 0.24),
    "Расходные материалы":  (55_000, 0.21),
    "Кофе и чай":           (65_000, 0.15),
}

MARGIN = 0.25  # маржинальность бизнеса: ROMI считаем по марже, не по выручке

CHANNELS = {  # канал: (доля лидов, CPL нач., CPL кон., конв. в квал., конв. квал.→сделка)
    "Яндекс.Директ":  (0.30, 2800, 3300, 0.45, 0.30),
    "Таргет VK":      (0.25, 2200, 7000, 0.40, 0.24),   # CPL растёт ×3 — канал выгорает, инсайт
    "SEO":            (0.20, 1000, 1200, 0.50, 0.32),
    "Email-рассылки": (0.15, 550, 700, 0.35, 0.22),
    "Партнёрка":      (0.10, 3300, 3600, 0.58, 0.42),   # дорогой лид, но конвертит лучше всех
}

# ---------------------------------------------------------------- сотрудники

DEPARTMENTS = {  # отдел: [(должность, оклад от, оклад до, человек)]
    "Продажи":       [("Руководитель отдела продаж", 180_000, 200_000, 1)],
    "Маркетинг":     [("Руководитель отдела маркетинга", 160_000, 180_000, 1),
                      ("Маркетолог", 90_000, 130_000, 4)],
    "Закупки":       [("Руководитель отдела закупок", 150_000, 170_000, 1),
                      ("Менеджер по закупкам", 90_000, 120_000, 5)],
    "Склад и логистика": [("Начальник склада", 110_000, 130_000, 1),
                          ("Кладовщик", 55_000, 70_000, 8),
                          ("Водитель-экспедитор", 70_000, 85_000, 6)],
    "Клиентский сервис": [("Руководитель поддержки", 120_000, 140_000, 1),
                          ("Специалист поддержки", 60_000, 80_000, 6)],
    "Администрация": [("Генеральный директор", 300_000, 350_000, 1),
                      ("Главный бухгалтер", 140_000, 160_000, 1),
                      ("Бухгалтер", 90_000, 110_000, 2),
                      ("HR-менеджер", 90_000, 110_000, 2)],
}

PERIOD_START = date(2024, 7, 1)
PERIOD_END = date(2026, 6, 30)


def make_person():
    if random.random() < 0.5:
        return f"{fake.last_name_male()} {fake.first_name_male()} {fake.middle_name_male()}"
    return f"{fake.last_name_female()} {fake.first_name_female()} {fake.middle_name_female()}"


def rand_date(d1: date, d2: date) -> date:
    return d1 + timedelta(days=random.randint(0, max((d2 - d1).days, 0)))


employees = []


def add_employee(dept, role, s_lo, s_hi, hired, fired=None, region=None):
    employees.append({
        "id_сотрудника": f"EMP-{len(employees) + 1:03d}",
        "ФИО": make_person(),
        "отдел": dept,
        "должность": role,
        "регион": region or random.choices(REGIONS, REGION_WEIGHTS)[0],
        "дата_найма": hired,
        "дата_увольнения": fired,
        "оклад_руб": int(round(random.uniform(s_lo, s_hi), -3)),
    })
    return employees[-1]


# --- все отделы, кроме менеджеров по продажам: умеренная текучесть ---
for dept, roles in DEPARTMENTS.items():
    for role, s_lo, s_hi, n in roles:
        for _ in range(n):
            hired = rand_date(date(2018, 1, 1), date(2024, 6, 1))
            fired = None
            if "Руководитель" not in role and "директор" not in role.lower() and random.random() < 0.22:
                fired = rand_date(max(hired + timedelta(days=180), PERIOD_START), PERIOD_END)
                add_employee(dept, role, s_lo, s_hi,  # замена уволенному
                             rand_date(fired - timedelta(days=20), fired + timedelta(days=40)))
            add_employee(dept, role, s_lo, s_hi, hired, fired)

# --- менеджеры по продажам: высокая текучесть (инсайт для HR-дашборда) ---
sales_managers = []
for _ in range(15):  # стартовый состав
    hired = rand_date(date(2019, 1, 1), date(2024, 4, 1))
    sales_managers.append(add_employee("Продажи", "Менеджер по продажам", 80_000, 120_000, hired))

for m in MONTHS:  # помесячная симуляция: увольнения ~2.5%/мес + найм на замену и рост
    m_start, m_end = m.start_time.date(), m.end_time.date()
    active = [e for e in sales_managers if e["дата_увольнения"] is None]
    for e in active:
        if random.random() < 0.025:
            e["дата_увольнения"] = rand_date(m_start, m_end)
    target = 15 + round((m - MONTHS[0]).n * 0.2)  # плавный рост штата до ~19
    for _ in range(max(0, target - len([e for e in sales_managers if e["дата_увольнения"] is None]))):
        sales_managers.append(add_employee("Продажи", "Менеджер по продажам",
                                           80_000, 120_000, rand_date(m_start, m_end)))

df_emp = pd.DataFrame(employees)

# ---------------------------------------------------------------- планы и сделки

skill = {e["id_сотрудника"]: random.uniform(0.88, 1.15) for e in sales_managers}
base_level = {e["id_сотрудника"]: random.uniform(1_500_000, 3_200_000) for e in sales_managers}

plans, deals = [], []
client_pool = [fake.company() for _ in range(600)]  # повторные клиенты берутся отсюда


def month_growth(m):  # лёгкий тренд роста бизнеса: ~+27% за 2 года
    return 1.0 + 0.01 * (m - MONTHS[0]).n


for m in MONTHS:
    m_start, m_end = m.start_time.date(), m.end_time.date()
    for e in sales_managers:
        if e["дата_найма"] > m_end or (e["дата_увольнения"] and e["дата_увольнения"] < m_start):
            continue
        emp_id = e["id_сотрудника"]
        months_in = (m_start.year - e["дата_найма"].year) * 12 + m_start.month - e["дата_найма"].month
        ramp = [0.5, 0.7, 0.85][months_in] if 0 <= months_in <= 2 else 1.0

        plan = round(base_level[emp_id] * SEASONALITY[m.month] * month_growth(m) / 50_000) * 50_000
        plans.append({"месяц": m_start, "id_сотрудника": emp_id, "план_руб": int(plan)})

        fact_target = plan * skill[emp_id] * ramp * random.uniform(0.87, 1.13)
        got = 0
        while got < fact_target:
            cat = random.choices(list(CATEGORIES), [w for _, w in CATEGORIES.values()])[0]
            avg = CATEGORIES[cat][0]
            amount = int(round(min(np.random.lognormal(np.log(avg), 0.55), avg * 6), -3))
            is_new = random.random() < 0.40
            deals.append({
                "id_сделки": f"D-{len(deals) + 1:05d}",
                "дата": rand_date(m_start, min(m_end, PERIOD_END)),
                "id_менеджера": emp_id,
                "клиент": fake.company() if is_new else random.choice(client_pool),
                "регион": e["регион"] if random.random() < 0.7 else random.choices(REGIONS, REGION_WEIGHTS)[0],
                "категория": cat,
                "сумма_руб": amount,
                "тип_клиента": "Новый" if is_new else "Повторный",
                "канал": None,  # для новых проставим при генерации лидов
            })
            got += amount

df_plans = pd.DataFrame(plans)
df_deals = pd.DataFrame(deals).sort_values("дата").reset_index(drop=True)

# ---------------------------------------------------------------- лиды и маркетинг

def cpl(channel, m):  # линейная интерполяция CPL от начала к концу периода
    _, c0, c1, _, _ = CHANNELS[channel]
    t = (m - MONTHS[0]).n / (len(MONTHS) - 1)
    return c0 + (c1 - c0) * t


leads, marketing = [], []
deal_channels = {}  # id сделки -> канал

for m in MONTHS:
    m_start, m_end = m.start_time.date(), m.end_time.date()
    month_new = df_deals[(df_deals["дата"] >= m_start) & (df_deals["дата"] <= m_end)
                         & (df_deals["тип_клиента"] == "Новый")]
    new_ids = list(month_new["id_сделки"])
    random.shuffle(new_ids)

    # делим новые сделки месяца по каналам пропорционально доле лидов × конверсии
    conv_weight = {ch: v[0] * v[3] * v[4] for ch, v in CHANNELS.items()}
    total_w = sum(conv_weight.values())
    alloc, pos = {}, 0
    for i, (ch, w) in enumerate(conv_weight.items()):
        n = len(new_ids) - pos if i == len(conv_weight) - 1 else int(round(len(new_ids) * w / total_w))
        alloc[ch] = new_ids[pos:pos + n]
        pos += n

    active_mgr = [e["id_сотрудника"] for e in sales_managers
                  if e["дата_найма"] <= m_end and not (e["дата_увольнения"] and e["дата_увольнения"] < m_start)]

    for ch, (share, _, _, q_rate, d_rate) in CHANNELS.items():
        n_deals_ch = len(alloc[ch])
        for d_id in alloc[ch]:
            deal_channels[d_id] = ch
        n_qual = max(n_deals_ch, int(round(n_deals_ch / d_rate * random.uniform(0.9, 1.1))))
        n_total = max(n_qual, int(round(n_qual / q_rate * random.uniform(0.9, 1.1))))

        in_progress = int(n_total * 0.12) if m == MONTHS[-1] else 0  # свежие лиды ещё в работе
        for i in range(n_total):
            if i < n_deals_ch:
                qual, status = "Да", "Сделка"
            elif i < n_qual:
                qual, status = "Да", "Потерян" if i >= n_qual - (n_qual - n_deals_ch) else "Потерян"
            else:
                qual, status = "Нет", "Потерян"
            if status == "Потерян" and in_progress > 0:
                status, in_progress = "В работе", in_progress - 1
            leads.append({
                "id_лида": f"L-{len(leads) + 1:05d}",
                "дата_создания": rand_date(m_start, m_end),
                "канал": ch,
                "регион": random.choices(REGIONS, REGION_WEIGHTS)[0],
                "квалифицирован": qual,
                "статус": status,
                "id_менеджера": random.choice(active_mgr),
            })

        spend = int(round(n_total * cpl(ch, m) * random.uniform(0.95, 1.05), -3))
        clicks = int(n_total / random.uniform(0.025, 0.04))       # ~3% лидов с клика
        views = int(clicks / random.uniform(0.008, 0.02))         # CTR ~1-2%
        marketing.append({"месяц": m_start, "канал": ch, "расход_руб": spend,
                          "показы": views, "клики": clicks})

df_deals["канал"] = df_deals.apply(
    lambda r: deal_channels.get(r["id_сделки"], "Повторная продажа")
    if r["тип_клиента"] == "Новый" else "Повторная продажа", axis=1)
df_leads = pd.DataFrame(leads).sort_values("дата_создания").reset_index(drop=True)
df_mkt = pd.DataFrame(marketing)

# ---------------------------------------------------------------- «грязь» в deals

dirty = df_deals.copy()
dirty["дата"] = pd.to_datetime(dirty["дата"])

dup_idx = dirty.sample(60, random_state=SEED).index          # полные дубли
dirty = pd.concat([dirty, dirty.loc[dup_idx]], ignore_index=True)

spb = dirty[dirty["регион"] == "Санкт-Петербург"].sample(frac=0.12, random_state=SEED).index
variants = ["СПб", "санкт-петербург", " Санкт-Петербург "]
dirty.loc[spb, "регион"] = [random.choice(variants) for _ in range(len(spb))]

sp_idx = dirty.sample(frac=0.03, random_state=SEED + 1).index  # пробелы в клиентах
dirty.loc[sp_idx, "клиент"] = dirty.loc[sp_idx, "клиент"].apply(lambda s: " " + s + " ")

na_idx = dirty.sample(frac=0.005, random_state=SEED + 2).index  # пустой менеджер
dirty.loc[na_idx, "id_менеджера"] = ""

dirty = dirty.sample(frac=1, random_state=SEED).sort_values("дата").reset_index(drop=True)

# ---------------------------------------------------------------- сохранение

df_emp.to_csv(f"{OUT_DIR}/employees.csv", index=False, encoding="utf-8-sig")
df_plans.to_csv(f"{OUT_DIR}/plans.csv", index=False, encoding="utf-8-sig")
dirty.to_csv(f"{OUT_DIR}/deals.csv", index=False, encoding="utf-8-sig")
df_leads.to_csv(f"{OUT_DIR}/leads.csv", index=False, encoding="utf-8-sig")
df_mkt.to_csv(f"{OUT_DIR}/marketing.csv", index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- сводка

fact = df_deals["сумма_руб"].sum()
plan_total = df_plans["план_руб"].sum()
print(f"Сотрудники:  {len(df_emp)} (менеджеров продаж: {len(sales_managers)})")
print(f"Сделки:      {len(df_deals)} чистых, {len(dirty)} с «грязью», выручка {fact/1e6:.1f} млн ₽")
print(f"Планы:       {len(df_plans)} строк, план {plan_total/1e6:.1f} млн ₽, выполнение {fact/plan_total*100:.1f}%")
print(f"Лиды:        {len(df_leads)}, конверсия в сделку {(df_leads['статус'] == 'Сделка').mean()*100:.1f}%")
print(f"Маркетинг:   {len(df_mkt)} строк, расход {df_mkt['расход_руб'].sum()/1e6:.1f} млн ₽")
last6 = MONTHS[-6].start_time.date()
for ch in CHANNELS:
    ch_deals = df_deals[df_deals["канал"] == ch]["сумма_руб"].sum()
    ch_spend = df_mkt[df_mkt["канал"] == ch]["расход_руб"].sum()
    m6 = df_mkt["месяц"] >= last6
    d6 = (df_deals["канал"] == ch) & (pd.to_datetime(df_deals["дата"]).dt.date >= last6)
    romi_late = df_deals[d6]["сумма_руб"].sum() * MARGIN / df_mkt[m6 & (df_mkt["канал"] == ch)]["расход_руб"].sum()
    print(f"  {ch:15s} расход {ch_spend/1e6:6.2f} млн, выручка новых {ch_deals/1e6:7.2f} млн, "
          f"ROMI по марже {ch_deals*MARGIN/ch_spend*100:5.0f}% (посл. 6 мес: {romi_late*100:5.0f}%)")
