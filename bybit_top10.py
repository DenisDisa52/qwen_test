#!/usr/bin/env python3
"""
Bybit Top10 Spot Tokens - Расширенная версия
Получает данные с Bybit API v5, сортирует по обороту, показывает гейнеров и лузеров.
"""

import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

import requests
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box


def fetch_tickers():
    """Получить все spot-тикеры с Bybit API v5."""
    url = "https://api.bybit.com/v5/market/tickers"
    params = {"category": "spot"}
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        if data.get("retCode") != 0:
            print(f"Ошибка API: {data.get('retMsg', 'Неизвестная ошибка')}")
            sys.exit(1)
        
        return data["result"]["list"]
    except requests.exceptions.RequestException as e:
        print(f"Ошибка запроса: {e}")
        sys.exit(1)


def parse_float(value):
    """Безопасное преобразование в float."""
    try:
        return float(value)
    except (ValueError, TypeError):
        return 0.0


def filter_and_sort_data(tickers, limit):
    """Отфильтровать и отсортировать тикеры."""
    # Фильтруем только USDT пары для чистоты данных
    usdt_tickers = [
        t for t in tickers 
        if t["symbol"].endswith("USDT")
    ]
    
    # Добавляем числовые поля
    for ticker in usdt_tickers:
        ticker["_turnover"] = parse_float(ticker.get("turnover24h", 0))
        ticker["_price"] = parse_float(ticker.get("lastPrice", 0))
        ticker["_change"] = parse_float(ticker.get("price24hPcnt", 0))
    
    # Сортировка по обороту
    sorted_by_turnover = sorted(
        usdt_tickers, 
        key=lambda x: x["_turnover"], 
        reverse=True
    )[:limit]
    
    # Сортировка по изменению цены (гейнеры)
    sorted_by_gain = sorted(
        usdt_tickers, 
        key=lambda x: x["_change"], 
        reverse=True
    )[:5]
    
    # Сортировка по изменению цены (лузеры)
    sorted_by_loss = sorted(
        usdt_tickers, 
        key=lambda x: x["_change"]
    )[:5]
    
    return sorted_by_turnover, sorted_by_gain, sorted_by_loss


def create_turnover_table(data, limit):
    """Создать таблицу ТОП по обороту."""
    table = Table(
        title=f"🏆 ТОП-{limit} по обороту (24ч)",
        box=box.DOUBLE_EDGE,
        border_style="blue",
        header_style="bold magenta"
    )
    
    table.add_column("#", style="dim", width=4)
    table.add_column("Символ", style="cyan", width=12)
    table.add_column("Цена", style="yellow", justify="right")
    table.add_column("Изменение 24ч", justify="right")
    table.add_column("Оборот (USDT)", style="green", justify="right")
    
    for i, t in enumerate(data, 1):
        price = f"${t['_price']:,.8f}".rstrip('0').rstrip('.')
        turnover = f"${t['_turnover']:,.2f}"
        
        change_val = t['_change'] * 100
        if change_val >= 0:
            change_str = f"[green]+{change_val:.2f}%[/green]"
        else:
            change_str = f"[red]{change_val:.2f}%[/red]"
        
        table.add_row(
            str(i),
            t["symbol"],
            price,
            change_str,
            turnover
        )
    
    return table


def create_gainers_table(data):
    """Создать таблицу ТОП-5 гейнеров."""
    table = Table(
        title="🚀 ТОП-5 Гейнеров (24ч)",
        box=box.ROUNDED,
        border_style="green",
        header_style="bold green"
    )
    
    table.add_column("#", style="dim", width=4)
    table.add_column("Символ", style="cyan", width=12)
    table.add_column("Цена", style="yellow", justify="right")
    table.add_column("Рост 24ч", style="bold green", justify="right")
    table.add_column("Оборот", justify="right")
    
    for i, t in enumerate(data, 1):
        price = f"${t['_price']:,.8f}".rstrip('0').rstrip('.')
        change_val = t['_change'] * 100
        turnover = f"${t['_turnover']:,.2f}"
        
        table.add_row(
            str(i),
            t["symbol"],
            price,
            f"+{change_val:.2f}%",
            turnover
        )
    
    return table


def create_losers_table(data):
    """Создать таблицу ТОП-5 лузеров."""
    table = Table(
        title="📉 ТОП-5 Лузеров (24ч)",
        box=box.ROUNDED,
        border_style="red",
        header_style="bold red"
    )
    
    table.add_column("#", style="dim", width=4)
    table.add_column("Символ", style="cyan", width=12)
    table.add_column("Цена", style="yellow", justify="right")
    table.add_column("Падение 24ч", style="bold red", justify="right")
    table.add_column("Оборот", justify="right")
    
    for i, t in enumerate(data, 1):
        price = f"${t['_price']:,.8f}".rstrip('0').rstrip('.')
        change_val = t['_change'] * 100
        turnover = f"${t['_turnover']:,.2f}"
        
        table.add_row(
            str(i),
            t["symbol"],
            price,
            f"{change_val:.2f}%",
            turnover
        )
    
    return table


def export_data(data, filename, format_type):
    """Экспорт данных в JSON или CSV."""
    export_list = []
    
    for t in data:
        export_list.append({
            "symbol": t["symbol"],
            "lastPrice": t["_price"],
            "price24hPcnt": t["_change"],
            "price24hPcnt_percent": round(t["_change"] * 100, 2),
            "turnover24h": t["_turnover"],
            "volume24h": t.get("volume24h", "0"),
            "timestamp": datetime.now().isoformat()
        })
    
    if format_type == "json":
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(export_list, f, indent=2, ensure_ascii=False)
        print(f"\n[bold green]✓ Данные экспортированы в {filename} (JSON)[/bold green]")
    
    elif format_type == "csv":
        import csv
        with open(filename, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=export_list[0].keys())
            writer.writeheader()
            writer.writerows(export_list)
        print(f"\n[bold green]✓ Данные экспортированы в {filename} (CSV)[/bold green]")


def save_cache(data, filename="bybit_cache.json"):
    """Сохранить данные в кэш файл."""
    cache_data = {
        "timestamp": datetime.now().isoformat(),
        "tickers": data
    }
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, indent=2, ensure_ascii=False)
    print(f"[dim]Кэш сохранён в {filename}[/dim]")


def load_cache(filename="bybit_cache.json"):
    """Загрузить данные из кэш файла."""
    path = Path(filename)
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    return None


def main():
    parser = argparse.ArgumentParser(
        description="Bybit Spot Tokens Analyzer - ТОП по обороту, гейнеры и лузеры",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Примеры использования:
  python bybit_top10.py                          # По умолчанию: limit=10, без экспорта
  python bybit_top10.py --limit 20               # Показать ТОП-20
  python bybit_top10.py --limit 15 --export json # Экспорт в JSON
  python bybit_top10.py --export csv --cache     # Экспорт в CSV + сохранение кэша
  python bybit_top10.py --cache                  # Только сохранить кэш
        """
    )
    
    parser.add_argument(
        "--limit", "-l",
        type=int,
        default=10,
        help="Количество токенов в ТОП по обороту (по умолчанию: 10)"
    )
    
    parser.add_argument(
        "--export", "-e",
        type=str,
        choices=["json", "csv"],
        help="Экспортировать данные в файл (json или csv)"
    )
    
    parser.add_argument(
        "--cache", "-c",
        action="store_true",
        help="Сохранить последние данные в bybit_cache.json"
    )
    
    args = parser.parse_args()
    
    console = Console()
    
    # Заголовок
    console.print(Panel.fit(
        "[bold blue]Bybit Spot Market Analyzer[/bold blue]\n"
        f"[dim]Время запроса: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/dim]",
        border_style="blue",
        padding=(1, 2)
    ))
    
    # Получение данных
    with console.status("[bold green]Загрузка данных с Bybit API...", spinner="dots"):
        tickers = fetch_tickers()
    
    console.print(f"[dim]Получено тикеров: {len(tickers)}[/dim]\n")
    
    # Обработка данных
    turnover_data, gainers_data, losers_data = filter_and_sort_data(tickers, args.limit)
    
    # Отображение таблиц
    console.print(create_turnover_table(turnover_data, args.limit))
    console.print()
    console.print(create_gainers_table(gainers_data))
    console.print()
    console.print(create_losers_table(losers_data))
    
    # Экспорт данных
    if args.export:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"bybit_export_{timestamp}.{args.export}"
        export_data(turnover_data, filename, args.export)
    
    # Кэширование
    if args.cache:
        save_cache(turnover_data)


if __name__ == "__main__":
    main()
