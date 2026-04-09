#!/usr/bin/env python3
"""
Bybit Top 10 Spot Tokens by 24h Turnover
Uses Bybit API v5 to fetch spot market data and display top 10 tokens.
"""

import requests
from rich.console import Console
from rich.table import Table
from rich import box


def fetch_spot_tickers():
    """Fetch all spot tickers from Bybit API v5."""
    url = "https://api.bybit.com/v5/market/tickers"
    params = {"category": "spot"}
    
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    
    data = response.json()
    
    if data.get("retCode") != 0:
        raise Exception(f"API Error: {data.get('retMsg', 'Unknown error')}")
    
    return data.get("result", {}).get("list", [])


def parse_ticker(ticker):
    """Parse ticker data into usable format."""
    try:
        turnover = float(ticker.get("turnover24h", 0))
        last_price = float(ticker.get("lastPrice", 0))
        price_change_pct = float(ticker.get("price24hPcnt", 0)) * 100  # Convert to percentage
        
        return {
            "symbol": ticker.get("symbol", ""),
            "lastPrice": last_price,
            "price24hPcnt": price_change_pct,
            "turnover24h": turnover
        }
    except (ValueError, TypeError):
        return None


def main():
    console = Console()
    
    console.print("[bold blue]Fetching Bybit spot market data...[/bold blue]\n")
    
    try:
        tickers = fetch_spot_tickers()
    except requests.exceptions.RequestException as e:
        console.print(f"[bold red]Network error:[/bold red] {e}")
        return
    except Exception as e:
        console.print(f"[bold red]Error:[/bold red] {e}")
        return
    
    # Parse and filter valid tickers
    parsed_tickers = []
    for ticker in tickers:
        parsed = parse_ticker(ticker)
        if parsed and parsed["symbol"].endswith("USDT"):
            parsed_tickers.append(parsed)
    
    # Sort by turnover24h descending
    sorted_tickers = sorted(parsed_tickers, key=lambda x: x["turnover24h"], reverse=True)
    
    # Get top 10
    top_10 = sorted_tickers[:10]
    
    # Create table
    table = Table(
        title="[bold green]🏆 Bybit Top 10 Spot Tokens by 24h Turnover[/bold green]",
        box=box.DOUBLE_EDGE,
        show_header=True,
        header_style="bold magenta"
    )
    
    # Add columns
    table.add_column("Rank", justify="center", style="cyan", width=6)
    table.add_column("Symbol", justify="left", style="yellow", width=15)
    table.add_column("Last Price (USDT)", justify="right", style="green", width=18)
    table.add_column("24h Change %", justify="right", width=14)
    table.add_column("Turnover 24h (USDT)", justify="right", style="blue", width=22)
    
    # Add rows
    for rank, ticker in enumerate(top_10, 1):
        change_color = "green" if ticker["price24hPcnt"] >= 0 else "red"
        change_str = f"{ticker['price24hPcnt']:+.2f}%"
        
        # Format turnover with K/M/B suffixes
        turnover = ticker["turnover24h"]
        if turnover >= 1_000_000_000:
            turnover_str = f"${turnover / 1_000_000_000:.2f}B"
        elif turnover >= 1_000_000:
            turnover_str = f"${turnover / 1_000_000:.2f}M"
        elif turnover >= 1_000:
            turnover_str = f"${turnover / 1_000:.2f}K"
        else:
            turnover_str = f"${turnover:.2f}"
        
        table.add_row(
            str(rank),
            ticker["symbol"],
            f"{ticker['lastPrice']:,.6f}".rstrip('0').rstrip('.'),
            f"[{change_color}]{change_str}[/{change_color}]",
            turnover_str
        )
    
    console.print(table)
    console.print(f"\n[dim]Total spot pairs analyzed: {len(parsed_tickers)}[/dim]")


if __name__ == "__main__":
    main()
