@echo off
title RutaOro Colima - Observatorio Gig Economy (TRUSTED DATA LAB)
cd /d "%~dp0"
echo ====================================================================
echo   INICIANDO PLATAFORMA WEB RUTAORO COLIMA (FastAPI + OSM + TDL)
echo   URL Local: http://127.0.0.1:8050
echo   Demo Repartidor Pro: repartidor@colima.gig.mx / Colima2026!
echo   Demo Docente/Auditor: docente@colima.tecnm.mx / TrustedLab2026!
echo ====================================================================
start "" "http://127.0.0.1:8050"
python -m uvicorn tablero.app:app --host 127.0.0.1 --port 8050
pause
