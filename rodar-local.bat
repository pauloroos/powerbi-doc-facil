@echo off
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File ".\rodar-local.ps1"
