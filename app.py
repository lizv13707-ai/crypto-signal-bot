import time
from datetime import datetime, timezone

import pandas as pd
import requests
import streamlit as st

API = "https://data-api.binance.vision/api/v3/klines"
PAIRS = {"Bitcoin (BTC/USDT)": "BTCUSDT", "Ethereum (ETH/USDT)": "ETHUSDT"}

st.set_page_config(page_title="Crypto Signal Bot", page_icon="📈", layout="wide")

def get_candles(symbol: str, interval: str = "15m", limit: int = 250) -> pd.DataFrame:
    response = requests.get(
        API, params={"symbol": symbol, "interval": interval, "limit": limit},
        timeout=15
    )
    response.raise_for_status()
    rows = response.json()
    columns = [
        "open_time", "open", "high", "low", "close", "volume",
        "close_time", "quote_volume", "trades", "taker_buy_base",
        "taker_buy_quote", "ignore"
    ]
    df = pd.DataFrame(rows, columns=columns)
    for col in ["open", "high", "low", "close", "volume"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms", utc=True)
    # Exclude the still-forming candle to avoid signals that disappear before close.
    if len(df) > 1:
        df = df.iloc[:-1].copy()
    return df.reset_index(drop=True)

def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    close = df["close"]
    df["ema20"] = close.ewm(span=20, adjust=False).mean()
    df["ema50"] = close.ewm(span=50, adjust=False).mean()

    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    avg_loss = loss.ewm(alpha=1/14, adjust=False, min_periods=14).mean()
    rs = avg_gain / avg_loss.replace(0, float("nan"))
    df["rsi"] = 100 - (100 / (1 + rs))

    previous_close = close.shift(1)
    tr = pd.concat([
        df["high"] - df["low"],
        (df["high"] - previous_close).abs(),
        (df["low"] - previous_close).abs()
    ], axis=1).max(axis=1)
    df["atr"] = tr.rolling(14).mean()
    return df

def make_signal(df: pd.DataFrame) -> dict:
    last = df.iloc[-1]
    price = float(last["close"])
    rsi = float(last["rsi"])
    ema20, ema50 = float(last["ema20"]), float(last["ema50"])
    atr = float(last["atr"]) if pd.notna(last["atr"]) else 0.0

    # Simple educational rules, not a validated or profitable strategy.
    if price > ema20 > ema50 and 50 <= rsi <= 68:
        signal = "COMPRA"
        stop = price - 1.5 * atr if atr else None
        target = price + 3.0 * atr if atr else None
    elif price < ema20 < ema50 and 32 <= rsi <= 50:
        signal = "VENTA"
        stop = price + 1.5 * atr if atr else None
        target = price - 3.0 * atr if atr else None
    else:
        signal, stop, target = "ESPERAR", None, None

    return {
        "signal": signal, "price": price, "rsi": rsi,
        "ema20": ema20, "ema50": ema50, "atr": atr,
        "stop": stop, "target": target,
        "candle_time": last["open_time"]
    }

def money(value):
    return "—" if value is None else f"${value:,.2f}"

st.title("📈 Crypto Signal Bot")
st.caption("BTC y ETH · señales simuladas · actualización automática cada 5 minutos")

with st.sidebar:
    st.header("Configuración")
    selected = st.multiselect(
        "Activos", list(PAIRS.keys()), default=list(PAIRS.keys())
    )
    interval = st.selectbox("Temporalidad de las velas", ["15m", "1h", "4h"], index=0)
    st.info("El panel consulta datos públicos. No conecta con tu cuenta ni ejecuta órdenes.")
    st.caption("Las señales se calculan con velas cerradas.")

@st.fragment(run_every="5m")
def dashboard():
    if not selected:
        st.warning("Selecciona al menos un activo en la barra lateral.")
        return

    cols = st.columns(len(selected))
    for col, label in zip(cols, selected):
        symbol = PAIRS[label]
        with col:
            st.subheader(label)
            try:
                raw = get_candles(symbol, interval=interval)
                if len(raw) < 60:
                    st.error("No hay suficientes datos para calcular los indicadores.")
                    continue
                data = add_indicators(raw)
                result = make_signal(data)
                signal = result["signal"]
                if signal == "COMPRA":
                    st.success("SEÑAL: COMPRA")
                elif signal == "VENTA":
                    st.error("SEÑAL: VENTA")
                else:
                    st.info("SEÑAL: ESPERAR")

                st.metric("Último cierre", money(result["price"]))
                c1, c2 = st.columns(2)
                c1.metric("RSI (14)", f'{result["rsi"]:.1f}')
                c2.metric("ATR (14)", money(result["atr"]))
                c1.metric("EMA 20", money(result["ema20"]))
                c2.metric("EMA 50", money(result["ema50"]))
                st.write("**Stop Loss orientativo:**", money(result["stop"]))
                st.write("**Take Profit orientativo:**", money(result["target"]))
                st.caption(
                    "Vela analizada: "
                    + result["candle_time"].strftime("%d/%m/%Y %H:%M UTC")
                )
                chart = data.set_index("open_time")[["close", "ema20", "ema50"]].tail(100)
                st.line_chart(chart)
            except requests.RequestException as exc:
                st.error(f"No se pudieron obtener datos de Binance: {exc}")
            except Exception as exc:
                st.error(f"Error al calcular la señal: {exc}")

    st.caption("Última actualización: " + datetime.now(timezone.utc).strftime("%H:%M:%S UTC"))

dashboard()

st.divider()
st.subheader("Cómo interpreta las señales")
st.markdown("""
- **COMPRA:** cierre por encima de EMA 20 y EMA 50, con RSI entre 50 y 68.
- **VENTA:** cierre por debajo de EMA 20 y EMA 50, con RSI entre 32 y 50.
- **ESPERAR:** cualquier otra condición.
- Los niveles de stop y objetivo se estiman con ATR (1,5× y 3× respectivamente).
""")
st.warning(
    "Esto es un prototipo educativo, no asesoramiento financiero ni una señal "
    "validada. Puede generar señales erróneas y perder dinero. No uses estos "
    "niveles como órdenes reales sin pruebas retrospectivas, simulación y "
    "revisión independiente. No introduzcas claves API ni contraseñas aquí."
)
st.markdown("[Documentación oficial de datos públicos de Binance](https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md)")
