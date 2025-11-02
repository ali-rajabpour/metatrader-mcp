"""MT5 Handler - Manages MetaTrader 5 connection and data operations."""

import os
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import MetaTrader5 as mt5
import pandas as pd


class MT5Handler:
    """Handles all MetaTrader 5 operations including connection and data fetching."""

    # Timeframe mapping
    TIMEFRAMES = {
        "M1": mt5.TIMEFRAME_M1,
        "M5": mt5.TIMEFRAME_M5,
        "M15": mt5.TIMEFRAME_M15,
        "M30": mt5.TIMEFRAME_M30,
        "H1": mt5.TIMEFRAME_H1,
        "H4": mt5.TIMEFRAME_H4,
        "D1": mt5.TIMEFRAME_D1,
        "W1": mt5.TIMEFRAME_W1,
        "MN1": mt5.TIMEFRAME_MN1,
    }

    def __init__(self, mt5_path: Optional[str] = None):
        """
        Initialize MT5 handler.

        Args:
            mt5_path: Optional path to MT5 terminal. If None, auto-detect.
        """
        self.mt5_path = mt5_path
        self.initialized = False

    def initialize(self) -> Tuple[bool, str]:
        """
        Initialize connection to MetaTrader 5.

        Returns:
            Tuple of (success, message)
        """
        if self.initialized:
            return True, "Already initialized"

        # Initialize MT5
        if self.mt5_path and os.path.exists(self.mt5_path):
            # Use specified path
            terminal_path = os.path.join(self.mt5_path, "terminal64.exe")
            if not mt5.initialize(path=terminal_path):
                error_code = mt5.last_error()
                return False, f"MT5 initialization failed: {error_code}"
        else:
            # Auto-detect
            if not mt5.initialize():
                error_code = mt5.last_error()
                return False, f"MT5 initialization failed: {error_code}. Please ensure MT5 is installed."

        self.initialized = True
        terminal_info = mt5.terminal_info()
        if terminal_info:
            return True, f"Connected to MT5 v{terminal_info.build}"
        return True, "Connected to MT5"

    def shutdown(self) -> None:
        """Shutdown MT5 connection."""
        if self.initialized:
            mt5.shutdown()
            self.initialized = False

    def get_symbols(self, group: Optional[str] = None) -> List[Dict[str, str]]:
        """
        Get list of available symbols.

        Args:
            group: Optional filter by group (e.g., "Forex", "Crypto")

        Returns:
            List of symbol dictionaries with name and description
        """
        if not self.initialized:
            return []

        if group:
            symbols = mt5.symbols_get(group=f"*{group}*")
        else:
            symbols = mt5.symbols_get()

        if symbols is None:
            return []

        return [
            {
                "name": symbol.name,
                "description": symbol.description,
                "path": symbol.path,
            }
            for symbol in symbols
        ]

    def get_rates(
        self, symbol: str, timeframe: str, bars: int = 100
    ) -> Optional[pd.DataFrame]:
        """
        Get historical rate data for a symbol.

        Args:
            symbol: Trading symbol (e.g., "EURUSD")
            timeframe: Timeframe string (e.g., "H1", "M15")
            bars: Number of bars to retrieve

        Returns:
            DataFrame with OHLCV data or None if failed
        """
        if not self.initialized:
            return None

        # Validate timeframe
        if timeframe not in self.TIMEFRAMES:
            return None

        tf = self.TIMEFRAMES[timeframe]

        # Get rates
        rates = mt5.copy_rates_from_pos(symbol, tf, 0, bars)

        if rates is None or len(rates) == 0:
            return None

        # Convert to DataFrame
        df = pd.DataFrame(rates)

        # Convert time to datetime
        df["time"] = pd.to_datetime(df["time"], unit="s")

        # Set time as index
        df.set_index("time", inplace=True)

        # Rename columns to standard OHLCV format
        df.rename(
            columns={
                "open": "Open",
                "high": "High",
                "low": "Low",
                "close": "Close",
                "tick_volume": "Volume",
            },
            inplace=True,
        )

        # Select only OHLCV columns
        df = df[["Open", "High", "Low", "Close", "Volume"]]

        return df

    def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        """
        Get current symbol information.

        Args:
            symbol: Trading symbol

        Returns:
            Dictionary with symbol info or None if not found
        """
        if not self.initialized:
            return None

        symbol_info = mt5.symbol_info(symbol)
        if symbol_info is None:
            return None

        return {
            "name": symbol_info.name,
            "description": symbol_info.description,
            "path": symbol_info.path,
            "digits": symbol_info.digits,
            "point": symbol_info.point,
            "trade_contract_size": symbol_info.trade_contract_size,
        }

    def get_current_tick(self, symbol: str) -> Optional[Dict]:
        """
        Get current tick data for a symbol.

        Args:
            symbol: Trading symbol

        Returns:
            Dictionary with current tick data or None if failed
        """
        if not self.initialized:
            return None

        tick = mt5.symbol_info_tick(symbol)
        if tick is None:
            return None

        return {
            "symbol": symbol,
            "time": datetime.fromtimestamp(tick.time).isoformat(),
            "bid": tick.bid,
            "ask": tick.ask,
            "last": tick.last,
            "volume": tick.volume,
            "spread": tick.ask - tick.bid,
        }

    @staticmethod
    def get_supported_timeframes() -> Dict[str, str]:
        """
        Get dictionary of supported timeframes.

        Returns:
            Dictionary mapping timeframe codes to descriptions
        """
        return {
            "M1": "1 minute",
            "M5": "5 minutes",
            "M15": "15 minutes",
            "M30": "30 minutes",
            "H1": "1 hour",
            "H4": "4 hours",
            "D1": "Daily",
            "W1": "Weekly",
            "MN1": "Monthly",
        }
