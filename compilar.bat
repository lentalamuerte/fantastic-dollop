@echo off
cd /d "%~dp0"
pip install -U nuitka pillow

if not exist "recursos\icono.ico" (
  python -c "from PIL import Image; im=Image.open(r'recursos\logo.png').convert('RGBA'); bg=Image.new('RGBA', im.size, (10,10,10,255)); bg.alpha_composite(im); bg.convert('RGB').save(r'recursos\icono.ico', sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])"
)

python -m nuitka --standalone --assume-yes-for-downloads --enable-plugin=pyside6 ^
 --windows-console-mode=disable --windows-icon-from-ico=recursos\icono.ico ^
 --output-filename=ExtractorJSC0D3R.exe ^
 --include-data-dir=recursos=recursos --include-data-file=config.json=config.json ^
 --company-name="JSC0D3R" --product-name="Extractor JSC0D3R" ^
 --file-version=1.0.0 --product-version=1.0.0 --output-dir=dist main.py

if errorlevel 1 goto :error
if exist dist\ExtractorJSC0D3R rmdir /s /q dist\ExtractorJSC0D3R
move dist\main.dist dist\ExtractorJSC0D3R
if exist dist\ExtractorJSC0D3R\main.exe move /y dist\ExtractorJSC0D3R\main.exe dist\ExtractorJSC0D3R\ExtractorJSC0D3R.exe
echo Compilado en dist\ExtractorJSC0D3R
pause
exit /b 0
:error
echo Fallo la compilacion.
pause