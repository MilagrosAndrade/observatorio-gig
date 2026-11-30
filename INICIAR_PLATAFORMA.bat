@echo off
title RutaOro Colima - Observatorio Gig Economy (TRUSTED DATA LAB)
cd /d "%~dp0"
echo ====================================================================
echo   INICIANDO PLATAFORMA WEB RUTAORO COLIMA (FastAPI + OSM + TDL)
echo   URL Local: http://127.0.0.1:8050
echo   Demo Repartidor Pro: repartidor@colima.gig.mx / Colima2026!
echo   Demo Docente/Auditor: docente@colima.tecnm.mx / TrustedLab2026!
echo ====================================================================
where python >nul 2>&1
if errorlevel 1 (
  echo [ERROR] No se encontro Python en el PATH del sistema.
  pause
  exit /b 1
)
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8050"
python -m uvicorn tablero.app:app --host 127.0.0.1 --port 8050
if errorlevel 1 (
  echo [AVISO] Si el puerto 8050 ya esta ocupado, abre directamente http://127.0.0.1:8050
)
pause
