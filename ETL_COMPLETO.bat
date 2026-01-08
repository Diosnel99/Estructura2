@echo off
cd /d "C:\Users\luis.garay\Desktop\adm\Scripts\Estructura2"

echo [%time%] Ejecutando primer script...
python "C:\Users\luis.garay\Desktop\adm\Scripts\Estructura2\main.py" --proceso compra_venta
echo [%time%] Primer script terminado. Codigo: %errorlevel%

echo.
echo [%time%] Ejecutando segundo script...
python "C:\Users\luis.garay\Desktop\adm\Scripts\Estructura2\main.py" --proceso tablas
echo [%time%] Segundo script terminado. Codigo: %errorlevel%

echo.
echo [%time%] Ejecutando tercer script...
python "C:\Users\luis.garay\Desktop\adm\Scripts\Estructura2\main.py" --proceso excel
echo [%time%] Tercer script terminado. Codigo: %errorlevel%

timeout /t 5 /nobreak >nul