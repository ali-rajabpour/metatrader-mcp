"""
Test connection to MT5 Expert Advisor.
Run this after installing the EA to verify it's working.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from metatrader_mcp.mt5_handler import MT5Handler
from metatrader_mcp.chart_generator import ChartGenerator


def print_status(step: str, success: bool, message: str):
    """Print formatted status message."""
    icon = "✅" if success else "❌"
    print(f"{step}")
    print(f"   {icon} {message}")
    print()


def main():
    """Test EA connection and functionality."""
    print("=" * 60)
    print("MetaTrader 5 Expert Advisor Connection Test")
    print("=" * 60)
    print()
    print("⚠️  IMPORTANT: Make sure the MCPChartCapture EA is running!")
    print("   (You should see a 😊 on a chart in MT5)")
    print()
    
    # Initialize MT5
    print("1. Connecting to MT5...")
    mt5 = MT5Handler(r"C:\Program Files\MetaTrader 5")
    success, message = mt5.initialize()
    
    if not success:
        print_status("", False, message)
        print("Troubleshooting:")
        print("- Verify MT5 is installed")
        print("- Check MT5 path in the script")
        return False
    
    print_status("", True, message)
    
    # Initialize chart generator
    print("2. Initializing Chart Generator...")
    chart_gen = ChartGenerator(output_dir="./output")
    
    if not chart_gen.mt5_data_path:
        print_status("", False, "Could not detect MT5 data path")
        return False
    
    print(f"   ✅ MT5 Data Path: {chart_gen.mt5_data_path}")
    print(f"   Command file: {chart_gen.command_file}")
    print(f"   Response file: {chart_gen.response_file}")
    print(f"   Screenshots dir: {chart_gen.screenshots_dir}")
    print()
    
    # Ping the EA
    print("3. Pinging Expert Advisor...")
    success, response = chart_gen.ping_ea()
    
    if not success:
        print_status("", False, response)
        print("Troubleshooting:")
        print("- Is the MCPChartCapture EA attached to a chart?")
        print("- Is AutoTrading enabled in MT5? (Ctrl+E)")
        print("- Check the Experts tab in MT5 for error messages")
        print("- Try removing and reattaching the EA")
        return False
    
    print_status("", True, f"EA Response: {response}")
    
    # Capture a test screenshot
    print("4. Capturing test screenshot (EURUSD H1)...")
    success, result = chart_gen.capture_mt5_screenshot("EURUSD", "H1")
    
    if not success:
        print_status("", False, result)
        print("Troubleshooting:")
        print("- Make sure EURUSD symbol exists in your MT5")
        print("- The EA will automatically open the chart if needed")
        print("- Check the Experts tab for EA log messages")
        return False
    
    print_status("", True, f"Screenshot saved: {result}")
    
    # Cleanup
    mt5.shutdown()
    
    print("=" * 60)
    print("All tests passed! ✅")
    print("=" * 60)
    print()
    print(f"📸 Check the screenshot at: {result}")
    print("   This screenshot was captured directly from MT5 chart!")
    print()
    print("Next steps:")
    print("1. The EA is working correctly")
    print("2. You can now use the MCP server")
    print("3. Reload your IDE to use MCP tools")
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
