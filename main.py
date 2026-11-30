"""Сравнение прайсов. Run with: python main.py"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from zipfile import BadZipFile

from automation import prices as task
from automation.common import InputError
from automation.export import export_report

ROOT = Path(__file__).resolve().parent


def main(argv=None):
    if os.name == 'nt':
        for stream in (sys.stdout, sys.stderr):
            if hasattr(stream, 'reconfigure'):
                stream.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser(description='Сравнение прайсов')
    parser.add_argument('--output', type=Path, default=ROOT / 'output', help='Папка результатов')
    parser.add_argument('--old', type=Path, default=ROOT / 'input' / 'old.csv', help='Старый прайс')
    parser.add_argument('--new', type=Path, default=ROOT / 'input' / 'new.csv', help='Новый прайс')
    args = parser.parse_args(argv)
    try:
        sources = [args.old, args.new]
        for source in sources:
            if not source.exists():
                raise InputError(f'Не найден источник: {source}')
            source_dir = source if source.is_dir() else source.parent
            if args.output.resolve() == source_dir.resolve():
                raise InputError('Папки исходников и результата должны различаться')
        
        report = task.build(args.old, args.new)
        export_report(report, args.output)
        print(report.title)
        for label, value in report.metrics.items():
            print(f'  {label}: {value if value is not None else "нет данных"}')
        print(f'Готово: {args.output.resolve() / "report.xlsx"}')
        if report.issues:
            print("Есть исключённые строки. См. лист 'На проверку'.")
        return 0
    except (InputError, OSError, BadZipFile) as exc:
        print(f'Ошибка: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
