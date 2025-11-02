"""Chart Generator - Communicates with MT5 Expert Advisor for chart screenshots."""

import os
import time
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple
import MetaTrader5 as mt5


class ChartGenerator:
    """Generates chart screenshots via MT5 Expert Advisor."""

    def __init__(
        self,
        output_dir: str = "./output",
        mt5_data_path: Optional[str] = None,
    ):
        """
        Initialize chart generator.

        Args:
            output_dir: Directory to save chart images
            mt5_data_path: MT5 terminal data path (auto-detected if None)
        """
        self.output_dir = Path(output_dir)
        self.mt5_data_path = mt5_data_path
        
        # Create output directory if it doesn't exist
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Get MT5 data path
        if self.mt5_data_path is None:
            terminal_info = mt5.terminal_info()
            if terminal_info:
                self.mt5_data_path = terminal_info.data_path
        
        if self.mt5_data_path:
            # EA uses FILE_COMMON flag, so command/response files are in Common directory
            terminal_common_path = terminal_info.commondata_path if terminal_info else None
            if terminal_common_path:
                common_files_dir = os.path.join(terminal_common_path, "Files")
            else:
                # Fallback to standard location
                common_files_dir = os.path.join(os.environ.get('APPDATA', ''), 
                                               "MetaQuotes", "Terminal", "Common", "Files")
            
            self.command_file = os.path.join(common_files_dir, "mcp_command.txt")
            self.response_file = os.path.join(common_files_dir, "mcp_response.txt")
            
            # ChartScreenShot saves to terminal-specific MQL5/Files directory
            self.screenshots_dir = os.path.join(self.mt5_data_path, "MQL5", "Files")
        else:
            self.command_file = None
            self.response_file = None
            self.screenshots_dir = None

    def send_command(self, command: str, timeout: int = 10) -> Tuple[bool, str]:
        """
        Send command to MT5 Expert Advisor and wait for response.

        Args:
            command: Command string to send
            timeout: Maximum time to wait for response (seconds)

        Returns:
            Tuple of (success, response message)
        """
        if not self.command_file or not self.response_file:
            return False, "MT5 data path not configured"
        
        try:
            # Delete old response file if exists
            if os.path.exists(self.response_file):
                try:
                    os.remove(self.response_file)
                except:
                    pass
            
            # Write command file with UTF-16 LE encoding (what MQL5 uses)
            with open(self.command_file, 'w', encoding='utf-16-le') as f:
                f.write(command)
            
            # Wait for response
            start_time = time.time()
            while time.time() - start_time < timeout:
                if os.path.exists(self.response_file):
                    # Give it a moment to finish writing
                    time.sleep(0.1)
                    
                    # Read response - try multiple encodings
                    response = None
                    for encoding in ['utf-16-le', 'utf-8', 'ascii', 'latin-1']:
                        try:
                            with open(self.response_file, 'r', encoding=encoding) as f:
                                response = f.read().strip()
                                # Remove BOM if present
                                if response.startswith('\ufeff'):
                                    response = response[1:]
                                break
                        except:
                            continue
                    
                    if response is None:
                        return False, "Failed to read response file"
                    
                    # Delete response file
                    try:
                        os.remove(self.response_file)
                    except:
                        pass
                    
                    # Parse response
                    if response.startswith("SUCCESS|") or response.startswith("PONG|"):
                        return True, response.split("|", 1)[1]
                    elif response.startswith("ERROR|"):
                        return False, response.split("|", 1)[1]
                    else:
                        return False, response
                
                time.sleep(0.1)
            
            return False, "Timeout waiting for Expert Advisor response. Is the EA running?"
        
        except Exception as e:
            return False, f"Command failed: {e}"
    
    def capture_mt5_screenshot(
        self,
        symbol: str,
        timeframe: str,
        filename: Optional[str] = None,
    ) -> Tuple[bool, str]:
        """
        Capture a chart screenshot via MT5 Expert Advisor.

        Args:
            symbol: Trading symbol
            timeframe: Timeframe (e.g., "H1", "D1")
            filename: Optional custom filename (without extension)

        Returns:
            Tuple of (success, filepath or error message)
        """
        # Generate filename if not provided
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{symbol}_{timeframe}_{timestamp}"
        
        filename_png = f"{filename}.png"
        
        # Send command to EA
        command = f"CAPTURE_CHART|{symbol}|{timeframe}|{filename_png}"
        success, response = self.send_command(command)
        
        if not success:
            return False, response
        
        # Get the screenshot from MT5 Files directory and copy to output
        source_path = os.path.join(self.screenshots_dir, filename_png)
        dest_path = self.output_dir / filename_png
        
        # Wait for file to be created
        max_wait = 5
        waited = 0
        while not os.path.exists(source_path) and waited < max_wait:
            time.sleep(0.5)
            waited += 0.5
        
        if not os.path.exists(source_path):
            return False, f"Screenshot file not created: {source_path}"
        
        # Copy to output directory
        try:
            import shutil
            shutil.copy2(source_path, dest_path)
            return True, str(dest_path)
        except Exception as e:
            return False, f"Failed to copy screenshot: {e}"
    
    def ping_ea(self) -> Tuple[bool, str]:
        """
        Ping the Expert Advisor to check if it's running.

        Returns:
            Tuple of (success, message)
        """
        return self.send_command("PING", timeout=5)

    def generate_chart(
        self,
        symbol: str,
        timeframe: str,
        filename: Optional[str] = None,
    ) -> str:
        """
        Capture MT5 chart screenshot (legacy interface).

        Args:
            symbol: Trading symbol
            timeframe: Timeframe
            filename: Optional custom filename (without extension)

        Returns:
            Path to the screenshot image

        Raises:
            RuntimeError: If screenshot capture fails
        """
        success, result = self.capture_mt5_screenshot(symbol, timeframe, filename)
        if not success:
            raise RuntimeError(result)
        return result

    def get_output_dir(self) -> str:
        """Get the output directory path."""
        return str(self.output_dir)

    def clear_old_charts(self, keep_last: int = 10) -> int:
        """
        Clear old chart files, keeping only the most recent ones.

        Args:
            keep_last: Number of recent charts to keep

        Returns:
            Number of files deleted
        """
        files = sorted(
            self.output_dir.glob("*.png"),
            key=os.path.getmtime,
            reverse=True,
        )

        deleted = 0
        for file in files[keep_last:]:
            try:
                file.unlink()
                deleted += 1
            except Exception:
                pass

        return deleted
