import asyncio
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
import requests
import pandas as pd
from datetime import datetime
import time
from typing import Dict, List
import talib
import numpy as np

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

class TradingSignalBot:
    def __init__(self, telegram_token: str):
        self.telegram_token = telegram_token
        self.symbols = ['XAU/USD', 'BTC/USD', 'ETH/USD', 'XRP/USD']
        self.timeframes = ['1m', '5m', '15m', '30m', '1h', '4h', '1d', '1w', '1M']
        
    def get_price_data(self, symbol: str, timeframe: str, limit: int = 100):
        """Fetch price data from API (you'll need to replace with your data source)"""
        try:
            # This is a placeholder - replace with your actual data source API
            # Example using Binance API for crypto pairs
            if 'USD' in symbol and not symbol.startswith('XAU'):
                # Crypto pairs
                base_symbol = symbol.split('/')[0]
                if base_symbol == 'BTC':
                    binance_symbol = 'BTCUSDT'
                elif base_symbol == 'ETH':
                    binance_symbol = 'ETHUSDT'
                elif base_symbol == 'XRP':
                    binance_symbol = 'XRPUSDT'
                else:
                    return None
                
                url = f"https://api.binance.com/api/v3/klines"
                params = {
                    'symbol': binance_symbol,
                    'interval': self.convert_timeframe(timeframe),
                    'limit': limit
                }
                response = requests.get(url, params=params)
                data = response.json()
                
                df = pd.DataFrame(data, columns=[
                    'timestamp', 'open', 'high', 'low', 'close', 'volume',
                    'close_time', 'quote_asset_volume', 'number_of_trades',
                    'taker_buy_base_asset_volume', 'taker_buy_quote_asset_volume', 'ignore'
                ])
                
                df['close'] = pd.to_numeric(df['close'])
                df['high'] = pd.to_numeric(df['high'])
                df['low'] = pd.to_numeric(df['low'])
                df['open'] = pd.to_numeric(df['open'])
                
                return df
            else:
                # For Forex/XAUUSD, you'll need a different data source
                # Placeholder implementation
                return self.get_mock_data()
                
        except Exception as e:
            logger.error(f"Error fetching data for {symbol}: {e}")
            return self.get_mock_data()
    
    def convert_timeframe(self, tf: str) -> str:
        """Convert timeframe to Binance format"""
        tf_mapping = {
            '1m': '1m',
            '5m': '5m',
            '15m': '15m',
            '30m': '30m',
            '1h': '1h',
            '4h': '4h',
            '1d': '1d',
            '1w': '1w',
            '1M': '1M'
        }
        return tf_mapping.get(tf, '1h')
    
    def get_mock_data(self):
        """Generate mock data for testing"""
        dates = pd.date_range(end=datetime.now(), periods=100, freq='1h')
        np.random.seed(42)
        prices = 1800 + np.cumsum(np.random.randn(100) * 10)
        
        df = pd.DataFrame({
            'timestamp': dates,
            'open': prices - np.random.rand(100) * 10,
            'high': prices + np.random.rand(100) * 5,
            'low': prices - np.random.rand(100) * 5,
            'close': prices
        })
        return df
    
    def calculate_technical_indicators(self, df):
        """Calculate technical indicators for signal generation"""
        if len(df) < 50:
            return None
            
        close_prices = df['close'].values
        high_prices = df['high'].values
        low_prices = df['low'].values
        
        # Calculate indicators
        sma_20 = talib.SMA(close_prices, timeperiod=20)
        sma_50 = talib.SMA(close_prices, timeperiod=50)
        rsi = talib.RSI(close_prices, timeperiod=14)
        macd, macd_signal, macd_hist = talib.MACD(close_prices)
        stoch_k, stoch_d = talib.STOCH(high_prices, low_prices, close_prices)
        
        return {
            'sma_20': sma_20[-1],
            'sma_50': sma_50[-1],
            'rsi': rsi[-1],
            'macd': macd[-1],
            'macd_signal': macd_signal[-1],
            'stoch_k': stoch_k[-1],
            'stoch_d': stoch_d[-1]
        }
    
    def generate_signal(self, symbol: str, timeframe: str):
        """Generate trading signals based on technical analysis"""
        df = self.get_price_data(symbol, timeframe)
        if df is None or len(df) < 50:
            return None
            
        indicators = self.calculate_technical_indicators(df)
        if indicators is None:
            return None
            
        current_price = df['close'].iloc[-1]
        
        # Simple signal logic (customize this based on your strategy)
        signal = "HOLD"
        if (indicators['sma_20'] > indicators['sma_50'] and 
            indicators['rsi'] < 70 and 
            indicators['macd'] > indicators['macd_signal']):
            signal = "BUY"
        elif (indicators['sma_20'] < indicators['sma_50'] and 
              indicators['rsi'] > 30 and 
              indicators['macd'] < indicators['macd_signal']):
            signal = "SELL"
        
        # Calculate support and resistance levels
        recent_high = df['high'].tail(20).max()
        recent_low = df['low'].tail(20).min()
        
        # Calculate entry, stop loss, and take profit levels
        if signal == "BUY":
            entry_price = current_price
            stop_loss = recent_low - (recent_high - recent_low) * 0.02
            take_profit_1 = entry_price + (entry_price - stop_loss) * 0.5
            take_profit_2 = entry_price + (entry_price - stop_loss) * 1.0
            take_profit_3 = entry_price + (entry_price - stop_loss) * 1.5
            take_profit_4 = entry_price + (entry_price - stop_loss) * 2.0
            take_profit_5 = entry_price + (entry_price - stop_loss) * 3.0
        elif signal == "SELL":
            entry_price = current_price
            stop_loss = recent_high + (recent_high - recent_low) * 0.02
            take_profit_1 = entry_price - (stop_loss - entry_price) * 0.5
            take_profit_2 = entry_price - (stop_loss - entry_price) * 1.0
            take_profit_3 = entry_price - (stop_loss - entry_price) * 1.5
            take_profit_4 = entry_price - (stop_loss - entry_price) * 2.0
            take_profit_5 = entry_price - (stop_loss - entry_price) * 3.0
        else:
            entry_price = current_price
            stop_loss = 0
            take_profit_1 = take_profit_2 = take_profit_3 = take_profit_4 = take_profit_5 = 0
        
        # Determine trading session
        current_hour = datetime.now().hour
        if 0 <= current_hour < 5:
            session = "🌙 Asian Session"
        elif 5 <= current_hour < 13:
            session = "🌍 European Session"
        elif 13 <= current_hour < 21:
            session = "🇺🇸 US Session"
        else:
            session = "🌙 Late US / Asian Session"
        
        return {
            'symbol': symbol,
            'timeframe': timeframe,
            'current_price': current_price,
            'signal': signal,
            'entry_price': entry_price,
            'stop_loss': stop_loss,
            'take_profit_1': take_profit_1,
            'take_profit_2': take_profit_2,
            'take_profit_3': take_profit_3,
            'take_profit_4': take_profit_4,
            'take_profit_5': take_profit_5,
            'trading_session': session,
            'indicators': indicators
        }
    
    def format_signal_message(self, signal_data: Dict) -> str:
        """Format the signal into a nice Telegram message"""
        if signal_data['signal'] == "HOLD":
            return f"""
❌ No clear signal for {signal_data['symbol']} ({signal_data['timeframe']})
💰 Current Price: {signal_data['current_price']:.4f}
💡 Recommendation: Wait for better entry
            """
        
        message = f"""
🎯 **TRADING SIGNAL ALERT** 🎯

📊 **Pair**: {signal_data['symbol']}
⏳ **Time Frame**: {signal_data['timeframe']}
🌍 **Trading Session**: {signal_data['trading_session']}

💰 **Current Price**: {signal_data['current_price']:.4f}

📌 **Trade Decision for {signal_data['symbol']}**: 
🚀 **{signal_data['signal']}**

📍 **Entry Price**: {signal_data['entry_price']:.4f}
🛑 **Stop Loss**: {signal_data['stop_loss']:.4f}

🎯 **Take Profit 1**: {signal_data['take_profit_1']:.4f}
🎯 **Take Profit 2**: {signal_data['take_profit_2']:.4f}
🎯 **Take Profit 3**: {signal_data['take_profit_3']:.4f}
🎯 **Take Profit 4**: {signal_data['take_profit_4']:.4f}
🎯 **Take Profit 5**: {signal_data['take_profit_5']:.4f}

📈 **Technical Overview**:
• RSI: {signal_data['indicators']['rsi']:.2f}
• MACD: {signal_data['indicators']['macd']:.4f}
• Stochastic: {signal_data['indicators']['stoch_k']:.2f}

⚠️ **Risk Warning**: Trade at your own risk. Use proper risk management.
        """
        return message
    
    async def start_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command"""
        welcome_message = """
🤖 **Welcome to Trading Signal Bot!** 🤖

Available commands:
/start - Show this welcome message
/signal [symbol] [timeframe] - Get trading signal
/all_signals - Get signals for all symbols and timeframes
/help - Show help information

Supported symbols:
• XAU/USD (Gold)
• BTC/USD (Bitcoin)
• ETH/USD (Ethereum)
• XRP/USD (Ripple)

Time frames: 1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w, 1M
        """
        await update.message.reply_text(welcome_message)
    
    async def signal_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /signal command"""
        try:
            if len(context.args) < 2:
                await update.message.reply_text(
                    "Usage: /signal [symbol] [timeframe]\n"
                    "Example: /signal BTC/USD 1h"
                )
                return
            
            symbol = context.args[0].upper()
            timeframe = context.args[1].lower()
            
            if symbol not in self.symbols:
                await update.message.reply_text(
                    f"❌ Invalid symbol. Available: {', '.join(self.symbols)}"
                )
                return
            
            if timeframe not in self.timeframes:
                await update.message.reply_text(
                    f"❌ Invalid timeframe. Available: {', '.join(self.timeframes)}"
                )
                return
            
            await update.message.reply_text(f"⏳ Generating signal for {symbol} ({timeframe})...")
            
            signal_data = self.generate_signal(symbol, timeframe)
            if signal_data:
                message = self.format_signal_message(signal_data)
                await update.message.reply_text(message)
            else:
                await update.message.reply_text("❌ Could not generate signal. Please try again.")
                
        except Exception as e:
            logger.error(f"Error in signal command: {e}")
            await update.message.reply_text("❌ Error generating signal. Please try again.")
    
    async def all_signals_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /all_signals command"""
        try:
            await update.message.reply_text("⏳ Generating signals for all pairs and timeframes...")
            
            for symbol in self.symbols:
                for timeframe in ['1h', '4h', '1d']:  # Limit to major timeframes to avoid spam
                    try:
                        signal_data = self.generate_signal(symbol, timeframe)
                        if signal_data and signal_data['signal'] != "HOLD":
                            message = self.format_signal_message(signal_data)
                            await update.message.reply_text(message)
                            await asyncio.sleep(1)  # Avoid rate limiting
                    except Exception as e:
                        logger.error(f"Error generating signal for {symbol} {timeframe}: {e}")
                        continue
                        
            await update.message.reply_text("✅ All signals generated!")
            
        except Exception as e:
            logger.error(f"Error in all_signals command: {e}")
            await update.message.reply_text("❌ Error generating signals. Please try again.")
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command"""
        help_message = """
📖 **Trading Signal Bot Help** 📖

**Commands:**
/start - Welcome message
/signal [symbol] [timeframe] - Get specific signal
/all_signals - Get all active signals
/help - This help message

**Examples:**
/signal BTC/USD 1h
/signal XAU/USD 4h
/signal ETH/USD 1d

**Risk Disclaimer:**
This bot provides educational signals only. 
Always do your own research and use proper risk management. 
Trading involves substantial risk of loss.

**Note:** Signals are based on technical analysis and may not always be accurate.
        """
        await update.message.reply_text(help_message)
    
    def run(self):
        """Start the bot"""
        application = Application.builder().token(self.telegram_token).build()
        
        # Add command handlers
        application.add_handler(CommandHandler("start", self.start_command))
        application.add_handler(CommandHandler("signal", self.signal_command))
        application.add_handler(CommandHandler("all_signals", self.all_signals_command))
        application.add_handler(CommandHandler("help", self.help_command))
        
        # Start the bot
        print("🤖 Trading Signal Bot is running...")
        application.run_polling()

# Configuration
TELEGRAM_BOT_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN_HERE"

if __name__ == "__main__":
    bot = TradingSignalBot(TELEGRAM_BOT_TOKEN)
    bot.run()