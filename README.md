# Crypto Signal Bot (BTC/ETH)

Panel web educativo en Streamlit. Consulta velas públicas de Binance y calcula señales con EMA20, EMA50, RSI14 y ATR14. Se refresca cada cinco minutos.

## Ejecutar en tu ordenador

1. Instala Python 3.10 o superior.
2. Descomprime el proyecto y abre una terminal en esta carpeta.
3. Instala dependencias:

   ```bash
   python -m venv .venv
   # Windows: .venv\Scripts\activate
   # macOS/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```

4. Inicia la web:

   ```bash
   streamlit run app.py
   ```

5. Se abrirá el panel en el navegador (normalmente http://localhost:8501).

## Publicarlo en internet

Puedes desplegar esta carpeta en Streamlit Community Cloud o en otro servidor compatible con Streamlit. No subas claves API, contraseñas ni archivos `.env` al repositorio.

## Importante

- Solo usa datos públicos; no requiere cuenta ni API key.
- No ejecuta operaciones ni envía órdenes.
- Señales basadas en velas cerradas de 15m por defecto; el panel consulta cada 5m.
- Las reglas son demostrativas y no han sido validadas. Haz backtesting y paper trading antes de considerar cualquier uso real.
