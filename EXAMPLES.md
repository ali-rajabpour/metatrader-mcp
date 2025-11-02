# Usage Examples

## Quick Test Scripts

### Basic Screenshot Capture

```python
from metatrader_mcp.mt5_handler import MT5Handler
from metatrader_mcp.chart_generator import ChartGenerator

# Initialize MT5
mt5 = MT5Handler(r"C:\Program Files\MetaTrader 5")
mt5.initialize()

# Capture screenshot
chart_gen = ChartGenerator(output_dir="./output")
success, path = chart_gen.capture_mt5_screenshot("EURUSD", "H1")

if success:
    print(f"Screenshot saved: {path}")

mt5.shutdown()
```

### Capture Multiple Charts

```python
from metatrader_mcp.mt5_handler import MT5Handler
from metatrader_mcp.chart_generator import ChartGenerator

mt5 = MT5Handler(r"C:\Program Files\MetaTrader 5")
mt5.initialize()

chart_gen = ChartGenerator(output_dir="./output")

# Capture multiple charts
symbols = [
    ("EURUSD", "H1"),
    ("GBPUSD", "H4"),
    ("XAUUSD", "M15"),
]

for symbol, timeframe in symbols:
    success, result = chart_gen.capture_mt5_screenshot(symbol, timeframe)
    print(f"{symbol} {timeframe}: {result}")

mt5.shutdown()
```

### Get Market Data

```python
from metatrader_mcp.mt5_handler import MT5Handler

mt5 = MT5Handler(r"C:\Program Files\MetaTrader 5")
mt5.initialize()

# Get current price
tick = mt5.get_symbol_tick("EURUSD")
print(f"EURUSD: Bid={tick['bid']}, Ask={tick['ask']}")

# List symbols
symbols = mt5.get_symbols(group="Forex")
for sym in symbols[:5]:
    print(f"{sym['name']}: {sym['description']}")

mt5.shutdown()
```

## Claude Desktop Usage

Once configured, you can use natural language with Claude:

### Chart Screenshots

```
Claude, show me a screenshot of EURUSD H1 chart
```

```
Capture XAUUSD 15-minute chart with my indicators
```

```
Take screenshots of EURUSD H1, GBPUSD H4, and USDJPY D1
```

### Market Data

```
What's the current price of EURUSD?
```

```
Show me the bid-ask spread for XAUUSD
```

```
Get current prices for all major forex pairs
```

### Symbol Information

```
List all available gold symbols
```

```
Show me all forex pairs
```

```
What cryptocurrencies are available?
```

## Command Line Testing

### Test EA Connection
```powershell
python test_ea_connection.py
```

### Capture Specific Chart
```powershell
python take_screenshot.py
```

### Capture XAUUSD
```powershell
python capture_xauusd.py
```

### Full Integration Test
```powershell
python test_integration.py
```

## Tips

1. **Keep MT5 Open**: The EA must be running in MT5
2. **AutoTrading Enabled**: Press `Ctrl+E` in MT5 to enable
3. **Check for 😊**: The smiley face on the chart shows the EA is active
4. **Custom Indicators**: Any indicators on your charts will be captured
5. **Multiple Timeframes**: You can capture any timeframe without opening it first
