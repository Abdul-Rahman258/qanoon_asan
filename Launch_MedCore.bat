@echo off
title MedCore AI Server
echo Starting MedCore AI...
echo Please wait while the server initializes. The browser will open automatically.

:: Wait for a couple of seconds to let the Next.js server start, then open the browser
start "" "http://localhost:3000"

:: Navigate to the directory containing the project
cd /d "%~dp0\medcore-ai"

:: Start the Next.js server
npm run dev
