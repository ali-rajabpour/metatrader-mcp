"""Main MCP Server - Provides MetaTrader 5 chart snapshots and market data."""

import asyncio
import os
import sys
from typing import Any, Optional

from dotenv import load_dotenv
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .chart_generator import ChartGenerator
from .mt5_handler import MT5Handler

# Load environment variables
load_dotenv()

# Initialize handlers
mt5_path = os.getenv("MT5_PATH", r"C:\Program Files\MetaTrader 5")
output_dir = os.getenv("OUTPUT_DIR", "./output")
default_bars = int(os.getenv("DEFAULT_BARS", "100"))

mt5_handler = MT5Handler(mt5_path if os.path.exists(mt5_path) else None)
chart_generator = None  # Will be initialized after MT5 connection

# Create MCP server
app = Server("metatrader5-mcp")


@app.list_tools()
async def list_tools() -> list[Tool]:
    """List available MCP tools."""
    return [
        Tool(
            name="get_chart_snapshot",
            description=(
                "Generate a chart snapshot for a trading symbol and timeframe. "
                "Returns the path to the generated chart image. "
                "Supports candlestick and OHLC chart styles."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": 'Trading symbol (e.g., "EURUSD", "GBPUSD", "BTCUSD")',
                    },
                    "timeframe": {
                        "type": "string",
                        "description": 'Chart timeframe (e.g., "M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1", "MN1")',
                        "enum": ["M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1", "MN1"],
                    },
                    "bars": {
                        "type": "integer",
                        "description": "Number of bars to display (default: 100, max: 1000)",
                        "default": default_bars,
                        "minimum": 10,
                        "maximum": 1000,
                    },
                    "style": {
                        "type": "string",
                        "description": 'Chart style: "candle" for candlestick or "ohlc" for OHLC bars',
                        "enum": ["candle", "ohlc"],
                        "default": "candle",
                    },
                },
                "required": ["symbol", "timeframe"],
            },
        ),
        Tool(
            name="list_symbols",
            description=(
                "Get a list of available trading symbols from MetaTrader 5. "
                "Optionally filter by group (e.g., Forex, Crypto, Metals)."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "group": {
                        "type": "string",
                        "description": 'Optional filter by symbol group (e.g., "Forex", "Crypto", "Metals")',
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of symbols to return (default: 50)",
                        "default": 50,
                        "minimum": 1,
                        "maximum": 500,
                    },
                },
                "required": [],
            },
        ),
        Tool(
            name="get_current_price",
            description=(
                "Get current market data for a trading symbol including "
                "bid, ask, spread, and last trade information."
            ),
            inputSchema={
                "type": "object",
                "properties": {
                    "symbol": {
                        "type": "string",
                        "description": 'Trading symbol (e.g., "EURUSD")',
                    },
                },
                "required": ["symbol"],
            },
        ),
        Tool(
            name="get_timeframes",
            description="Get a list of all supported timeframes with descriptions.",
            inputSchema={
                "type": "object",
                "properties": {},
                "required": [],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> list[TextContent]:
    """Handle tool calls."""
    try:
        if name == "get_chart_snapshot":
            return await handle_get_chart_snapshot(arguments)
        elif name == "list_symbols":
            return await handle_list_symbols(arguments)
        elif name == "get_current_price":
            return await handle_get_current_price(arguments)
        elif name == "get_timeframes":
            return await handle_get_timeframes(arguments)
        else:
            return [TextContent(type="text", text=f"Unknown tool: {name}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def handle_get_chart_snapshot(arguments: dict) -> list[TextContent]:
    """Handle get_chart_snapshot tool call."""
    symbol = arguments.get("symbol", "").upper()
    timeframe = arguments.get("timeframe", "H1").upper()
    bars = arguments.get("bars", default_bars)
    style = arguments.get("style", "candle")

    if not symbol:
        return [TextContent(type="text", text="Error: Symbol is required")]

    if timeframe not in mt5_handler.TIMEFRAMES:
        supported = ", ".join(mt5_handler.TIMEFRAMES.keys())
        return [
            TextContent(
                type="text",
                text=f"Error: Invalid timeframe '{timeframe}'. Supported: {supported}",
            )
        ]

    # Capture MT5 terminal screenshot
    try:
        success, result = chart_generator.capture_mt5_screenshot(symbol, timeframe)
        
        if not success:
            return [TextContent(type="text", text=f"Error: {result}")]
        
        return [
            TextContent(
                type="text",
                text=f"Screenshot captured successfully!\n\n"
                f"Symbol: {symbol}\n"
                f"Timeframe: {timeframe}\n"
                f"Path: {result}\n\n"
                f"The screenshot shows the MetaTrader 5 terminal with all indicators and UI elements for {symbol} on {timeframe}.",
            )
        ]
    except Exception as e:
        return [TextContent(type="text", text=f"Error capturing screenshot: {str(e)}")]


async def handle_list_symbols(arguments: dict) -> list[TextContent]:
    """Handle list_symbols tool call."""
    group = arguments.get("group")
    limit = arguments.get("limit", 50)

    symbols = mt5_handler.get_symbols(group)

    if not symbols:
        return [
            TextContent(
                type="text",
                text="No symbols found. Please ensure MT5 is properly initialized and has access to market data.",
            )
        ]

    # Limit results
    symbols = symbols[:limit]

    # Format output
    output = f"Found {len(symbols)} symbols"
    if group:
        output += f" (filtered by '{group}')"
    output += ":\n\n"

    for symbol in symbols:
        output += f"• {symbol['name']}: {symbol['description']}\n"

    if len(symbols) == limit:
        output += f"\n(Showing first {limit} symbols. Use 'limit' parameter to see more)"

    return [TextContent(type="text", text=output)]


async def handle_get_current_price(arguments: dict) -> list[TextContent]:
    """Handle get_current_price tool call."""
    symbol = arguments.get("symbol", "").upper()

    if not symbol:
        return [TextContent(type="text", text="Error: Symbol is required")]

    tick = mt5_handler.get_current_tick(symbol)
    if tick is None:
        return [
            TextContent(
                type="text",
                text=f"Error: Could not fetch price data for {symbol}. "
                "Please check if the symbol exists.",
            )
        ]

    # Get symbol info for additional context
    info = mt5_handler.get_symbol_info(symbol)

    output = f"Current Market Data for {symbol}:\n\n"
    output += f"Bid: {tick['bid']:.{info['digits'] if info else 5}f}\n"
    output += f"Ask: {tick['ask']:.{info['digits'] if info else 5}f}\n"
    output += f"Spread: {tick['spread']:.{info['digits'] if info else 5}f}\n"
    output += f"Last: {tick['last']:.{info['digits'] if info else 5}f}\n"
    output += f"Volume: {tick['volume']}\n"
    output += f"Time: {tick['time']}\n"

    if info:
        output += f"\nSymbol Info:\n"
        output += f"Description: {info['description']}\n"
        output += f"Digits: {info['digits']}\n"

    return [TextContent(type="text", text=output)]


async def handle_get_timeframes(arguments: dict) -> list[TextContent]:
    """Handle get_timeframes tool call."""
    timeframes = mt5_handler.get_supported_timeframes()

    output = "Supported Timeframes:\n\n"
    for code, description in timeframes.items():
        output += f"• {code}: {description}\n"

    return [TextContent(type="text", text=output)]


async def main() -> None:
    """Main entry point for the MCP server."""
    global chart_generator
    
    # Initialize MT5 connection
    success, message = mt5_handler.initialize()

    if not success:
        print(f"Error initializing MT5: {message}", file=sys.stderr)
        print("Please ensure MetaTrader 5 is installed.", file=sys.stderr)
        sys.exit(1)

    print(f"MT5 initialized: {message}", file=sys.stderr)
    
    # Initialize chart generator AFTER MT5 is connected
    chart_generator = ChartGenerator(output_dir=output_dir)
    print(f"Output directory: {chart_generator.get_output_dir()}", file=sys.stderr)
    
    if chart_generator.screenshots_dir:
        print(f"Screenshots directory: {chart_generator.screenshots_dir}", file=sys.stderr)
    else:
        print("Warning: Could not detect MT5 data path for screenshots", file=sys.stderr)

    try:
        # Run the MCP server
        async with stdio_server() as (read_stream, write_stream):
            await app.run(read_stream, write_stream, app.create_initialization_options())
    finally:
        # Cleanup
        mt5_handler.shutdown()
        print("MT5 connection closed.", file=sys.stderr)


if __name__ == "__main__":
    asyncio.run(main())
