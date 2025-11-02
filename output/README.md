# Output Directory

This directory contains captured MT5 chart screenshots.

## 📁 Chart Naming Convention

Charts are automatically named using the format:
```
{SYMBOL}_{TIMEFRAME}_{TIMESTAMP}.png
```

**Example**:
```
EURUSD_H1_20251101_024101.png
XAUUSD_M15_20251101_024343.png
```

Where:
- `EURUSD` / `XAUUSD` = Trading symbol
- `H1` / `M15` = Timeframe (1-hour / 15-minute)
- `20251101_024101` = Date and time (YYYYMMDD_HHMMSS)

## 📸 Screenshot Details

All screenshots are captured from the actual MetaTrader 5 terminal:
- **Resolution**: 1920x1080 pixels
- **Format**: PNG
- **Quality**: High (lossless)
- **Content**: Exact MT5 chart with all your custom indicators, drawings, and settings

## 🎨 What's Captured

The screenshots include:
- ✅ All custom indicators
- ✅ Drawing objects (lines, channels, etc.)
- ✅ Chart colors and theme
- ✅ Price data and candlesticks
- ✅ Timeframe and symbol information
- ✅ Current market price

## 🗑️ Cleanup

Files are not automatically deleted. You can manually clean up old screenshots:

```powershell
# Delete screenshots older than 7 days
Get-ChildItem *.png | Where-Object {$_.LastWriteTime -lt (Get-Date).AddDays(-7)} | Remove-Item

# Delete all screenshots
Remove-Item *.png
```

## 📝 Gitignore

This directory is configured to be ignored by git to avoid committing image files to the repository.

Only this README file is tracked in version control.
