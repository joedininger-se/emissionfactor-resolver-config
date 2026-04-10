@echo off
REM Run this after closing Copy of Data Asset list with levels.csv in your editor.
copy /Y "%~dp0Data_Asset_list_with_levels.csv" "%~dp0Copy of Data Asset list with levels.csv"
if errorlevel 1 exit /b 1
echo OK: Copy of Data Asset list with levels.csv updated from Data_Asset_list_with_levels.csv
