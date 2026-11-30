"""Compare prices by exact text SKU, preserving leading zeroes."""
from decimal import Decimal
from pathlib import Path

from .common import InputError, MONEY, PERCENT, Report, Table, issue, key_groups, money, read_rows, required, text

COLS = ["sku", "product", "price"]


def build(old_path: Path, new_path: Path) -> Report:
    issues, blocked = [], set()
    datasets = []
    counts = []
    for path in (old_path, new_path):
        rows = read_rows(path, COLS)
        counts.append(len(rows))
        valid = {}
        for sku, group in key_groups(rows, "sku").items():
            for raw in group:
                try:
                    required(sku, "sku")
                    if len(group) > 1:
                        raise InputError("Артикул повторяется внутри прайса; вся группа исключена")
                    valid[sku] = (required(raw["product"], "product"), money(raw["price"], "price"), raw)
                except InputError as exc:
                    issues.append(issue(raw, str(exc)))
                    if sku:
                        blocked.add(sku)
        datasets.append(valid)
    old, new = datasets
    for dataset in datasets:
        for sku in sorted(blocked & dataset.keys()):
            issues.append(issue(dataset[sku][2], "Артикул исключён: ошибка в другом прайсе"))
            del dataset[sku]
    result = []
    statuses = {"Цена выросла": 0, "Цена снизилась": 0, "Без изменений": 0, "Новинка": 0, "Удалён": 0}
    for sku in sorted(old.keys() | new.keys()):
        before, after = old.get(sku), new.get(sku)
        if before and after:
            delta = after[1] - before[1]
            rate = delta / before[1] if before[1] else None
            status = "Цена выросла" if delta > 0 else "Цена снизилась" if delta < 0 else "Без изменений"
            note = "Базовая цена 0: процент не рассчитывается" if before[1] == 0 else ""
            if before[0] != after[0]:
                note = (note + "; " if note else "") + f"Ранее: {before[0]}"
        else:
            delta, rate, note = None, None, ""
            status = "Новинка" if after else "Удалён"
        statuses[status] += 1
        result.append([sku, (after or before)[0], before[1] if before else None,
                       after[1] if after else None, delta, rate, status, note])
    return Report("Сравнение прайс-листов", "Сопоставление по артикулу. Валюта обоих файлов: RUB.",
        {"Старый прайс, строк": counts[0], "Новый прайс, строк": counts[1], **statuses, "На проверку": len(issues)},
        [Table("Изменения цен", ["Артикул", "Товар", "Было, ₽", "Стало, ₽", "Разница, ₽", "Изменение, %", "Статус", "Примечание"], result, {2: MONEY, 3: MONEY, 4: MONEY, 5: PERCENT})],
        issues, "A54E16", ["Артикулы сравниваются как текст с учётом регистра. В XLSX храните их как текст, чтобы не потерять ведущие нули.",
        "Пустые цены не считаются нулевыми. Невалидный артикул не показывается как новинка или удалённый товар."])
