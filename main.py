import sys
import json
import time
import hmac
import hashlib
import threading
import tkinter as tk
import requests
import pandas as pd
import customtkinter as ctk
from typing import Optional, TypedDict, Any

try:
    import websocket  # requires `websocket-client`
except Exception:  # keep UI usable even if dependency is missing
    websocket: Any = None


class Signal(TypedDict):
    type: str  # "BUY" | "SELL"
    entry: float
    sl: float
    size: float

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class AdvancedQuantumTerminal(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- Window Configuration ---
        self.title("NEON QUANTUM ALGO - ULTIMATE PRO TERMINAL")
        self.geometry("1000x850")
        self.resizable(False, False)
        
        # --- UI Styling Archetype ---
        self.bg_color = "#050811"
        self.card_bg = "#0E1326"
        self.neon_cyan = "#00F0FF"
        self.neon_magenta = "#FF007A"
        self.neon_green = "#39FF14"
        self.neon_yellow = "#FFD700"
        self.text_white = "#FFFFFF"
        self.text_gray = "#5C6B84"
        
        # --- Private Connectivity Credentials ---
        self.BINANCE_API_KEY = "YOUR_API_KEY"
        self.BINANCE_SECRET_KEY = "YOUR_SECRET_KEY"
        self.BASE_URL = "https://api.binance.com"  # REST base URL

        # --- System State Variables ---
        self.current_live_price = 0.0
        self.active_signal = None 
        self.highest_observed_price = 0.0
        self.lowest_observed_price = float('inf')
        self.is_trailing_active = False

        self.configure(fg_color=self.bg_color)
        self.build_ui()
        self.start_websocket_stream()

    def build_ui(self):
        """Constructs the high-density terminal interface layout."""
        # --- Status Header Bar ---
        self.status_bar = ctk.CTkFrame(self, fg_color="#12182D", height=45, corner_radius=0)
        self.status_bar.pack(fill="x", side="top")
        
        self.stream_indicator = ctk.CTkLabel(
            self.status_bar, text="● STREAM DISCONNECTED", 
            text_color=self.neon_magenta, font=ctk.CTkFont(size=11, weight="bold")
        )
        self.stream_indicator.pack(side="left", padx=15)

        self.live_ticker = ctk.CTkLabel(
            self.status_bar, text="BTC/USDT: FETCHING...", 
            text_color=self.text_white, font=ctk.CTkFont(family="Courier", size=15, weight="bold")
        )
        self.live_ticker.pack(side="right", padx=15)

        # --- Core App Title ---
        self.header_label = ctk.CTkLabel(
            self, text="⚡ NEON COGNITIVE RISK TERMINAL ⚡", 
            font=ctk.CTkFont(family="Courier", size=24, weight="bold"), text_color=self.neon_cyan
        )
        self.header_label.pack(pady=15)

        # --- Top Options Engine Framework ---
        self.control_panel = ctk.CTkFrame(self, fg_color="transparent")
        self.control_panel.pack(pady=10)

        # Timeframe
        ctk.CTkLabel(self.control_panel, text="GRID:", text_color=self.text_gray, font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=0, padx=5)

        self.tf_var = ctk.StringVar(value="1h")
        self.tf_menu = ctk.CTkOptionMenu(
            self.control_panel,
            values=["15m", "5m", "1h", "4h", "1d"],
            variable=self.tf_var,
            fg_color=self.card_bg,
            button_color=self.neon_cyan,
            width=90,
        )
        self.tf_menu.grid(row=0, column=1, padx=10)

        # Symbol
        ctk.CTkLabel(self.control_panel, text="SYMBOL:", text_color=self.text_gray, font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=2, padx=5)
        self.symbol_var = ctk.StringVar(value="BTCUSDT")
        self.symbol_menu = ctk.CTkOptionMenu(
            self.control_panel,
            values=["BTCUSDT", "XAUUSDT"],
            variable=self.symbol_var,
            fg_color=self.card_bg,
            button_color=self.neon_cyan,
            width=110,
        )
        self.symbol_menu.grid(row=0, column=3, padx=10)

        # Account Balance Parameter Override
        ctk.CTkLabel(self.control_panel, text="BAL ($):", text_color=self.text_gray, font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=4, padx=5)
        self.balance_input = ctk.CTkEntry(self.control_panel, width=90, fg_color=self.card_bg, border_color="#1F263E", text_color=self.text_white)
        self.balance_input.insert(0, "10000")
        self.balance_input.grid(row=0, column=5, padx=10)

        # Risk Parameter Input Percentage
        ctk.CTkLabel(self.control_panel, text="RISK %:", text_color=self.text_gray, font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=6, padx=5)
        self.risk_input = ctk.CTkEntry(self.control_panel, width=60, fg_color=self.card_bg, border_color="#1F263E", text_color=self.text_white)
        self.risk_input.insert(0, "1.5")
        self.risk_input.grid(row=0, column=7, padx=10)

        # Trailing Activation Threshold Percentage
        ctk.CTkLabel(self.control_panel, text="TRAIL %:", text_color=self.text_gray, font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=8, padx=5)
        self.trail_input = ctk.CTkEntry(self.control_panel, width=60, fg_color=self.card_bg, border_color="#1F263E", text_color=self.text_white)
        self.trail_input.insert(0, "1.0")
        self.trail_input.grid(row=0, column=9, padx=10)

        # --- Scan Activation Hub ---
        self.scan_btn = ctk.CTkButton(
            self, text="RUN STRATEGIC RISK OPTIMIZER", font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="transparent", text_color=self.neon_cyan, border_width=2, border_color=self.neon_cyan,
            hover_color="#112A45", height=42, width=320, command=self.analyze_market
        )
        self.scan_btn.pack(pady=15)

        # --- Dynamic Marvel Dashboard Structure Container ---
        self.card = ctk.CTkFrame(self, fg_color=self.card_bg, corner_radius=16, border_width=1, border_color="#1F263E", width=760, height=410)
        self.card.pack_propagate(False)
        self.card.pack(pady=10)

        self.signal_title = ctk.CTkLabel(self.card, text="CORE PROCESSING UNITS ONLINE // NO SIGNAL DATA", font=ctk.CTkFont(size=18, weight="bold"), text_color=self.text_gray)
        self.signal_title.pack(pady=15)

        # Main Performance Metrics Layout Subdivisions
        self.metrics_frame = ctk.CTkFrame(self.card, fg_color="transparent")
        self.metrics_frame.pack(fill="x", padx=60, pady=5)

        self.size_lbl = self.create_metric_row(self.metrics_frame, "CALCULATED POSITION SIZE:", "-", highlight=self.neon_yellow)
        self.entry_lbl = self.create_metric_row(self.metrics_frame, "OPTIMAL ENTRY PRICING:", "-")
        self.sl_lbl = self.create_metric_row(self.metrics_frame, "DYNAMIC TRAILING STOP LOSS:", "-")
        self.tp1_lbl = self.create_metric_row(self.metrics_frame, "TAKE PROFIT TARGET 1:", "-")
        self.tp2_lbl = self.create_metric_row(self.metrics_frame, "TAKE PROFIT TARGET 2:", "-")
        self.tp3_lbl = self.create_metric_row(self.metrics_frame, "TAKE PROFIT TARGET 3:", "-")

        # customtkinter CTkLabel may not support `italic=`; use font only
        self.rationale_lbl = ctk.CTkLabel(
            self.card,
            text="Awaiting data optimization execution pipeline initialization commands.",
            font=ctk.CTkFont(size=11),
            text_color=self.text_gray,
            wraplength=650,
        )
        self.rationale_lbl.pack(side="bottom", pady=15)

        # --- Live Multi-Directional Transaction Triggers ---
        self.execution_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.execution_frame.pack(pady=15, fill="x", padx=150)

        self.buy_btn = ctk.CTkButton(
            self.execution_frame,
            text="EXECUTE RISK BUY",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.neon_green,
            text_color="#000000",
            height=48,
            corner_radius=8,
            state="disabled",
            command=lambda: self.transmit_order("BUY"),
        )
        self.buy_btn.pack(side="left", expand=True, padx=15)

        self.sell_btn = ctk.CTkButton(
            self.execution_frame,
            text="EXECUTE RISK SELL",
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=self.neon_magenta,
            text_color=self.text_white,
            height=48,
            corner_radius=8,
            state="disabled",
            command=lambda: self.transmit_order("SELL"),
        )
        self.sell_btn.pack(side="right", expand=True, padx=15)

    def create_metric_row(self, parent, label_text, default_val, highlight=None):
        """Generates dynamic display rows for clear terminal data scannability."""
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", pady=3)
        lbl = ctk.CTkLabel(row, text=label_text, font=ctk.CTkFont(size=12, weight="bold"), text_color=self.text_gray)
        lbl.pack(side="left")
        
        c = self.text_white if not highlight else highlight
        val = ctk.CTkLabel(row, text=default_val, font=ctk.CTkFont(family="Courier", size=14, weight="bold"), text_color=c)
        val.pack(side="right")
        return val

    # ========================== ENGINE BACKEND NETWORK DRIVERS ==========================

    def start_websocket_stream(self):
        """Spawns an isolated high-priority tracking thread for streaming quotes."""
        if websocket is None:
            self.update_stream_status(False)
            return

        def run_stream():
            symbol = self.symbol_var.get()
            stream_symbol = symbol.lower()
            ws = websocket.WebSocketApp(
                f"wss://stream.binance.com:9443/ws/{stream_symbol}@trade",
                on_message=self.on_ws_message,
                on_close=lambda ws, c, m: self.update_stream_status(False),
            )
            ws.run_forever()

        threading.Thread(target=run_stream, daemon=True).start()

    def on_ws_message(self, ws, message):
        """Direct stream decoder for high-frequency pricing frames."""
        data = json.loads(message)
        # @trade stream provides price as `p`
        price_str = data.get("p")
        if price_str is None:
            return
        self.current_live_price = float(price_str)
        self.after(0, self.refresh_live_ticker_and_trailing_logic)

    def refresh_live_ticker_and_trailing_logic(self):
        """Handles real-time price updates and processes trailing stop loops."""
        self.update_stream_status(True)
        self.live_ticker.configure(text=f"BTC/USDT: ${self.current_live_price:,.2f}")
        
        if self.is_trailing_active and self.active_signal:
            self.process_trailing_stop_logic()

    def update_stream_status(self, is_connected):
        """Safely updates interface status indicators."""
        if is_connected:
            self.stream_indicator.configure(text="● LIVE MATRIX DATASTREAM CONNECTED", text_color=self.neon_green)
        else:
            self.stream_indicator.configure(text="● STREAM DISCONNECTED", text_color=self.neon_magenta)

    def process_trailing_stop_logic(self):
        """Main calculations block processing real-time trailing exits."""
        sig = self.active_signal
        if sig is None:
            return
        trail_pct = float(self.trail_input.get()) / 100.0
        updated_sl = None

        if sig['type'] == "BUY":
            if self.current_live_price > self.highest_observed_price:
                self.highest_observed_price = self.current_live_price
                new_sl = self.highest_observed_price * (1.0 - trail_pct)
                if new_sl > sig['sl']:
                    sig['sl'] = new_sl
                    updated_sl = new_sl
        elif sig['type'] == "SELL":
            if self.current_live_price < self.lowest_observed_price:
                self.lowest_observed_price = self.current_live_price
                new_sl = self.lowest_observed_price * (1.0 + trail_pct)
                if new_sl < sig['sl']:
                    sig['sl'] = new_sl
                    updated_sl = new_sl

        if updated_sl:
            self.sl_lbl.configure(text=f"${updated_sl:,.2f} [TRAILING ACTIVE]", text_color=self.neon_yellow)

    # ========================== FINANCIAL ENGINE SYSTEM CALCULATIONS ==========================

    def analyze_market(self):
        """Calculates indicators, position sizing, and updates the terminal view."""
        tf = self.tf_var.get()
        
        # Pull market candle arrays safely from endpoints
        symbol = self.symbol_var.get()
        url = f"{self.BASE_URL}/api/v3/klines?symbol={symbol}&interval={tf}&limit=100"
        try:
            res = requests.get(url, timeout=5).json()
            # Binance klines returns 12 fields per kline
            # [openTime, open, high, low, close, volume, closeTime, quoteAssetVolume,
            #  numberOfTrades, takerBuyBaseVolume, takerBuyQuoteVolume, ignore]
            df = pd.DataFrame(
                res,
                columns=[
                    "open_time",
                    "open",
                    "high",
                    "low",
                    "close",
                    "volume",
                    "close_time",
                    "quote_asset_volume",
                    "number_of_trades",
                    "taker_buy_base_volume",
                    "taker_buy_quote_volume",
                    "ignore",
                ],
            )
            for c in ["high", "low", "close"]:
                df[c] = df[c].astype(float)
        except Exception:
            self.signal_title.configure(text="❌ REMOTE PIPELINE FAULT", text_color=self.neon_magenta)
            return

        # 1. Indicator Calculations
        df["ema12"] = df["close"].ewm(span=12, adjust=False).mean()
        df["ema26"] = df["close"].ewm(span=26, adjust=False).mean()
        df["atr"] = (df["high"] - df["low"]).rolling(window=14).mean()

        fast, slow = df["ema12"].iloc[-1], df["ema26"].iloc[-1]

        entry_price = self.current_live_price if self.current_live_price > 0 else df["close"].iloc[-1]
        atr = df["atr"].iloc[-1] if not pd.isna(df["atr"].iloc[-1]) else (self.current_live_price * 0.005)

        # 2. Automated Rule-Based Decision Engine
        if fast > slow:
            # THE STRATEGY DECIDES: BULLISH TREND
            trade_type, direction, color = "BUY", "BUY / LONG", self.neon_green
            emoji = "🚀 [OPTIMISTIC BULL]"

            # Mathematical Bracket Placements
            sl = entry_price - (atr * 1.5)
            tp1, tp2, tp3 = entry_price + atr, entry_price + (atr * 2), entry_price + (atr * 3.5)

            # UI Control Updates
            self.buy_btn.configure(state="normal")
            self.sell_btn.configure(state="disabled")
        else:
            # THE STRATEGY DECIDES: BEARISH TREND
            trade_type, direction, color = "SELL", "SELL / SHORT", self.neon_magenta
            emoji = "📉 [AGGRESSIVE BEAR]"

            # Mathematical Bracket Placements
            sl = entry_price + (atr * 1.5)
            tp1, tp2, tp3 = entry_price - atr, entry_price - (atr * 2), entry_price - (atr * 3.5)

            # UI Control Updates
            self.buy_btn.configure(state="disabled")
            self.sell_btn.configure(state="normal")

        # Read risk parameters from the UI controls
        try:
            allocated_balance = float(self.balance_input.get())
            risk_percent = float(self.risk_input.get()) / 100.0
        except ValueError:
            self.signal_title.configure(text="❌ INVALID INPUT VALUES", text_color=self.neon_magenta)
            return

        # --- Position Sizing Engine ---
        # Formula: Position Size = (Balance * Risk%) / (Entry - Stop Loss)
        risk_per_trade_cash = allocated_balance * risk_percent
        distance_to_sl = abs(entry_price - sl)
        calculated_position_size_btc = risk_per_trade_cash / distance_to_sl if distance_to_sl > 0 else 0.001
        notional_value_usdt = calculated_position_size_btc * entry_price

        # Update core trade storage matrices
        self.active_signal = {'type': trade_type, 'entry': entry_price, 'sl': sl, 'size': calculated_position_size_btc}
        self.highest_observed_price = entry_price
        self.lowest_observed_price = entry_price
        self.is_trailing_active = True

        # Render complete visual payload adjustments into the central card
        self.card.configure(border_color=color)
        self.signal_title.configure(text=f"{emoji} {direction}", text_color=color)
        
        self.size_lbl.configure(text=f"{calculated_position_size_btc:.4f} BTC (~${notional_value_usdt:,.2f})")
        self.entry_lbl.configure(text=f"${entry_price:,.2f}")
        self.sl_lbl.configure(text=f"${sl:,.2f} [TRAILING READY]", text_color=self.neon_magenta)
        self.tp1_lbl.configure(text=f"${tp1:,.2f}", text_color=self.neon_green)
        self.tp2_lbl.configure(text=f"${tp2:,.2f}", text_color=self.neon_green)
        self.tp3_lbl.configure(text=f"${tp3:,.2f}", text_color=self.neon_green)

        self.rationale_lbl.configure(
            text=f"RATIONALE: EMA crossover confirms {direction} directional trend profile. Position size calibrated to cap total cash loss risk at ${risk_per_trade_cash:,.2f} via calculated ATR volatility matrix bounds."
        )

    # ========================== TRANSACTION EXECUTION CORE ==========================

    def transmit_order(self, side):
        """Packages cryptographic parameter arrays and routes transactions to exchange networks."""
        if not self.active_signal:
            return

        if self.BINANCE_API_KEY == "YOUR_API_KEY":
            self.rationale_lbl.configure(text="❌ EXECUTION PAUSED: Add valid exchange cryptographic keys to enable order routing.", text_color=self.neon_magenta)
            return

        sig = self.active_signal

        def dispatch():
            endpoint = f"{self.BASE_URL}/api/v3/order"
            timestamp = int(time.time() * 1000)

            # Format order payload using calculated size metrics rounded to step sizes
            qty = round(sig["size"], 4)
            if qty < 0.0001: qty = 0.0001 # Absolute exchange floor cutoff boundary parameter

            symbol = self.symbol_var.get()
            params = {
                "symbol": symbol,
                "side": side,
                "type": "MARKET",
                "quantity": qty,
                "timestamp": timestamp,
            }
            
            query = "&".join([f"{k}={v}" for k, v in params.items()])
            signature = hmac.new(self.BINANCE_SECRET_KEY.encode('utf-8'), query.encode('utf-8'), hashlib.sha256).hexdigest()
            params["signature"] = signature
            
            headers = {"X-MBX-APIKEY": self.BINANCE_API_KEY}
            
            try:
                res = requests.post(endpoint, data=params, headers=headers, timeout=10).json()
                if "orderId" in res:
                    self.after(0, lambda: self.rationale_lbl.configure(text=f"✅ TRANSACTION EXECUTED: Filled {side} {qty} BTC. ID: {res['orderId']}", text_color=self.neon_green))
                else:
                    self.after(0, lambda: self.rationale_lbl.configure(text=f"❌ GATEWAY EXCEPTION: {res.get('msg', 'Unknown validation reject')}", text_color=self.neon_magenta))
            except Exception as e:
                self.after(0, lambda: self.rationale_lbl.configure(text=f"❌ SYSTEM CONNECTIVITY EXCEPTION: {str(e)}", text_color=self.neon_magenta))

        threading.Thread(target=dispatch, daemon=True).start()

if __name__ == "__main__":
    app = AdvancedQuantumTerminal()
    app.mainloop()
