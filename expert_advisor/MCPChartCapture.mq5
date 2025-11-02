//+------------------------------------------------------------------+
//|                                            MCPChartCapture.mq5   |
//|                                  MetaTrader MCP Chart Capture EA |
//|                                             For chart screenshots|
//+------------------------------------------------------------------+
#property copyright "MetaTrader MCP"
#property link      "https://github.com/yourusername/metatrader-mcp"
#property version   "1.00"
#property description "Expert Advisor for capturing chart screenshots via MCP"

// Input parameters
input string CommandFile = "mcp_command.txt";      // Command file name
input string ResponseFile = "mcp_response.txt";    // Response file name
input int CheckInterval = 100;                      // Check interval in milliseconds

// Global variables
string terminalDataPath;
string commandFilePath;
string responseFilePath;
datetime lastCommandCheck = 0;

//+------------------------------------------------------------------+
//| Expert initialization function                                    |
//+------------------------------------------------------------------+
int OnInit()
{
   // Get terminal data path
   terminalDataPath = TerminalInfoString(TERMINAL_DATA_PATH);
   commandFilePath = terminalDataPath + "\\MQL5\\Files\\" + CommandFile;
   responseFilePath = terminalDataPath + "\\MQL5\\Files\\" + ResponseFile;
   
   Print("MCP Chart Capture EA initialized");
   Print("Data path: ", terminalDataPath);
   Print("Command file: ", commandFilePath);
   Print("Response file: ", responseFilePath);
   Print("Listening for commands...");
   
   // Create timer for checking commands
   EventSetMillisecondTimer(CheckInterval);
   
   return(INIT_SUCCEEDED);
}

//+------------------------------------------------------------------+
//| Expert deinitialization function                                 |
//+------------------------------------------------------------------+
void OnDeinit(const int reason)
{
   EventKillTimer();
   Print("MCP Chart Capture EA stopped");
}

//+------------------------------------------------------------------+
//| Timer function - checks for commands                             |
//+------------------------------------------------------------------+
void OnTimer()
{
   CheckForCommands();
}

//+------------------------------------------------------------------+
//| Check for command file and process commands                      |
//+------------------------------------------------------------------+
void CheckForCommands()
{
   // Reset last error
   ResetLastError();
   
   // Check if command file exists
   int fileHandle = FileOpen(CommandFile, FILE_READ|FILE_TXT|FILE_COMMON);
   
   if(fileHandle == INVALID_HANDLE)
   {
      // No command file, nothing to do
      return;
   }
   
   // Read command
   string command = "";
   while(!FileIsEnding(fileHandle))
   {
      command += FileReadString(fileHandle);
   }
   FileClose(fileHandle);
   
   // Delete command file
   FileDelete(CommandFile, FILE_COMMON);
   
   if(StringLen(command) > 0)
   {
      Print("Received command: ", command);
      ProcessCommand(command);
   }
}

//+------------------------------------------------------------------+
//| Process command and execute appropriate action                   |
//+------------------------------------------------------------------+
void ProcessCommand(string command)
{
   string response = "";
   
   // Parse command format: ACTION|SYMBOL|TIMEFRAME|FILENAME
   string parts[];
   int count = StringSplit(command, '|', parts);
   
   if(count < 1)
   {
      WriteResponse("ERROR|Invalid command format");
      return;
   }
   
   string action = parts[0];
   
   if(action == "CAPTURE_CHART")
   {
      if(count < 4)
      {
         WriteResponse("ERROR|CAPTURE_CHART requires SYMBOL, TIMEFRAME, and FILENAME");
         return;
      }
      
      string symbol = parts[1];
      string timeframeStr = parts[2];
      string filename = parts[3];
      
      // Convert timeframe string to enum
      ENUM_TIMEFRAMES timeframe = StringToTimeframe(timeframeStr);
      
      if(timeframe == PERIOD_CURRENT)
      {
         WriteResponse("ERROR|Invalid timeframe: " + timeframeStr);
         return;
      }
      
      // Capture chart
      bool success = CaptureChart(symbol, timeframe, filename);
      
      if(success)
      {
         WriteResponse("SUCCESS|" + filename);
      }
      else
      {
         WriteResponse("ERROR|Failed to capture chart");
      }
   }
   else if(action == "PING")
   {
      WriteResponse("PONG|EA is running");
   }
   else if(action == "GET_CURRENT_CHART")
   {
      // Capture current chart
      string symbol = _Symbol;
      ENUM_TIMEFRAMES timeframe = _Period;
      string filename = "current_chart_" + TimeToString(TimeCurrent(), TIME_DATE|TIME_SECONDS);
      ::StringReplace(filename, ":", "");
      ::StringReplace(filename, " ", "_");
      filename += ".png";
      
      bool success = CaptureCurrentChart(filename);
      
      if(success)
      {
         WriteResponse("SUCCESS|" + filename);
      }
      else
      {
         WriteResponse("ERROR|Failed to capture current chart");
      }
   }
   else
   {
      WriteResponse("ERROR|Unknown command: " + action);
   }
}

//+------------------------------------------------------------------+
//| Capture chart for specific symbol and timeframe                  |
//+------------------------------------------------------------------+
bool CaptureChart(string symbol, ENUM_TIMEFRAMES timeframe, string filename)
{
   // Check if chart exists for this symbol/timeframe
   long chartId = ChartFirst();
   bool found = false;
   
   while(chartId >= 0)
   {
      if(ChartSymbol(chartId) == symbol && ChartPeriod(chartId) == timeframe)
      {
         found = true;
         break;
      }
      chartId = ChartNext(chartId);
   }
   
   // If chart doesn't exist, try to open it
   if(!found)
   {
      chartId = ChartOpen(symbol, timeframe);
      if(chartId == 0)
      {
         Print("Failed to open chart for ", symbol, " ", EnumToString(timeframe));
         return false;
      }
      Sleep(1000); // Give chart time to load
   }
   
   // Capture screenshot
   bool result = ChartScreenShot(chartId, filename, 1920, 1080, ALIGN_CENTER);
   
   if(result)
   {
      Print("Chart screenshot saved: ", filename);
   }
   else
   {
      Print("Failed to save chart screenshot: ", GetLastError());
   }
   
   return result;
}

//+------------------------------------------------------------------+
//| Capture current chart                                            |
//+------------------------------------------------------------------+
bool CaptureCurrentChart(string filename)
{
   long chartId = ChartID();
   
   // Capture screenshot of current chart
   bool result = ChartScreenShot(chartId, filename, 1920, 1080, ALIGN_CENTER);
   
   if(result)
   {
      Print("Current chart screenshot saved: ", filename);
   }
   else
   {
      Print("Failed to save current chart screenshot: ", GetLastError());
   }
   
   return result;
}

//+------------------------------------------------------------------+
//| Write response to file                                           |
//+------------------------------------------------------------------+
void WriteResponse(string response)
{
   int fileHandle = FileOpen(ResponseFile, FILE_WRITE|FILE_TXT|FILE_COMMON);
   
   if(fileHandle == INVALID_HANDLE)
   {
      Print("Failed to write response file: ", GetLastError());
      return;
   }
   
   FileWriteString(fileHandle, response);
   FileClose(fileHandle);
   
   Print("Response written: ", response);
}

//+------------------------------------------------------------------+
//| Convert string to timeframe enum                                 |
//+------------------------------------------------------------------+
ENUM_TIMEFRAMES StringToTimeframe(string tf)
{
   if(tf == "M1") return PERIOD_M1;
   if(tf == "M5") return PERIOD_M5;
   if(tf == "M15") return PERIOD_M15;
   if(tf == "M30") return PERIOD_M30;
   if(tf == "H1") return PERIOD_H1;
   if(tf == "H4") return PERIOD_H4;
   if(tf == "D1") return PERIOD_D1;
   if(tf == "W1") return PERIOD_W1;
   if(tf == "MN1") return PERIOD_MN1;
   
   return PERIOD_CURRENT;
}
