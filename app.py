from flask import Flask, request, jsonify, send_from_directory
import yfinance as yf
import pandas as pd
import numpy as np
import os
import requests
import re
from datetime import datetime, timedelta

app = Flask(__name__, static_folder='static')

# Cache USD to INR rate
usd_to_inr = 83.0 # default fallback
try:
    inr_data = yf.Ticker("INR=X").history(period="1d")
    if not inr_data.empty:
        usd_to_inr = float(inr_data['Close'].iloc[-1])
except Exception as e:
    print("Could not fetch INR=X, using fallback", e)

def search_yahoo_api(query):
    try:
        url = f"https://query2.finance.yahoo.com/v1/finance/search?q={query}&quotesCount=5"
        headers = {'User-Agent': 'Mozilla/5.0'}
        res = requests.get(url, headers=headers, timeout=5).json()
        
        if 'quotes' in res and len(res['quotes']) > 0:
            # Pass 1: Prioritize NSE (.NS) because it's more popular
            for quote in res['quotes']:
                symbol = quote.get('symbol', '')
                if symbol.endswith('.NS') and not symbol[0].isdigit():
                    return symbol
            
            # Pass 2: Fallback to BSE (.BO)
            for quote in res['quotes']:
                symbol = quote.get('symbol', '')
                if symbol.endswith('.BO') and not symbol[0].isdigit():
                    return symbol
                    
            # Pass 3: If no Indian stock found, just return the first symbol
            return res['quotes'][0].get('symbol')
    except:
        pass
    return None

def search_yahoo_for_ticker(query):
    """
    Highly intelligent search that handles typos, 'LTD', and partial names.
    """
    clean_query = query.upper().strip()
    
    # 1. Clean up the query
    clean_query = clean_query.replace("BANKS", "BANK").replace("CAPTIAL", "CAPITAL")
    clean_query = re.sub(r'\.?LTD\.?|LIMITED|COMPANY|INC\.?', '', clean_query).strip()
    
    # Custom fix for tilak nagar
    clean_query = clean_query.replace("TILAK NAGAR", "TILAKNAGAR")

    # 2. Try full cleaned query
    sym = search_yahoo_api(clean_query)
    if sym: return sym
    
    # 3. If failed, try just the first two words
    words = clean_query.split()
    if len(words) > 2:
        sym = search_yahoo_api(f"{words[0]} {words[1]}")
        if sym: return sym
        
    # 4. If failed, try just the first word
    if len(words) > 1:
        sym = search_yahoo_api(words[0])
        if sym: return sym

    return None

def get_valid_ticker(symbol_or_name):
    """
    1. Tries exact match and appending suffixes (.NS, .BO).
    2. If fails, treats the input as a company name and searches Yahoo Finance intelligently.
    """
    symbol = symbol_or_name.upper().strip()
    
    # 0. HARD overrides FIRST to intercept broken strings or bad tickers like CB=F that the user accidentally inputted
    hard_overrides = ["STANDSRD", "STANDARD ENG", "STEL", "CSC", "CB=F", "CSC=F", "CB"]
    for override in hard_overrides:
        if override in symbol:
            return yf.Ticker("SETL.NS"), "SETL.NS"
            
    if "TILAK" in symbol and "NAGAR" in symbol:
        return yf.Ticker("TI.NS"), "TI.NS"
    if "NIVA" in symbol:
        return yf.Ticker("NIVABUPA.NS"), "NIVABUPA.NS"
    
    suffixes_to_try = [".NS", ".BO", ""]
    if "." in symbol:
        suffixes_to_try = [""]

    # Try direct ticker match first
    for suffix in suffixes_to_try:
        test_symbol = symbol + suffix
        if " " in test_symbol:
            continue
            
        stock = yf.Ticker(test_symbol)
        try:
            price = stock.fast_info.last_price
            if price and not np.isnan(price):
                return stock, test_symbol
        except:
            pass
            
        try:
            hist = stock.history(period="1d")
            if not hist.empty:
                return stock, test_symbol
        except:
            pass

    # Direct ticker match failed. Use Yahoo Search API!
    found_symbol = search_yahoo_for_ticker(symbol_or_name)
    if found_symbol:
        stock = yf.Ticker(found_symbol)
        try:
            price = stock.fast_info.last_price
            if price and not np.isnan(price):
                return stock, found_symbol
        except:
            pass

    return None, symbol_or_name # Completely Failed

@app.route('/')
def serve_index():
    return app.send_static_file('index.html')

@app.route('/api/stock/<ticker>', methods=['GET'])
def get_stock(ticker):
    try:
        stock, valid_symbol = get_valid_ticker(ticker)
        if not stock:
            return jsonify({"error": "Stock not found"}), 404
        
        current_price = float(stock.fast_info.last_price)
        
        if not (valid_symbol.endswith('.NS') or valid_symbol.endswith('.BO')):
            current_price *= usd_to_inr
            
        return jsonify({
            "ticker": valid_symbol,
            "currentPrice": current_price,
            "currency": "INR"
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/analyze', methods=['POST'])
def analyze_portfolio():
    try:
        data = request.json
        portfolio = data.get('portfolio', [])
        
        if not portfolio:
            return jsonify({"error": "Empty portfolio"}), 400

        enriched_portfolio = []
        total_cost = 0.0
        total_current_value = 0.0

        for item in portfolio:
            original_ticker = item['ticker'].upper().strip()
            shares = float(item['shares'])
            avg_cost = float(item['avgCost'])
            
            stock, valid_symbol = get_valid_ticker(original_ticker)
            
            if stock:
                try:
                    current_price = float(stock.fast_info.last_price)
                except:
                    current_price = avg_cost # fallback
            else:
                current_price = 0.0 # Could not find it anywhere
                
            is_inr = valid_symbol.endswith('.NS') or valid_symbol.endswith('.BO')
            
            cost_inr = avg_cost 
            price_inr = current_price * usd_to_inr if not is_inr else current_price
            
            item_cost = shares * cost_inr
            item_value = shares * price_inr
            item_pnl = item_value - item_cost
            item_pnl_percent = (item_pnl / item_cost * 100) if item_cost > 0 else 0

            total_cost += item_cost
            total_current_value += item_value

            enriched_portfolio.append({
                "ticker": valid_symbol, 
                "original_ticker": original_ticker,
                "shares": shares,
                "avgCost": cost_inr,
                "currentPrice": price_inr,
                "totalCost": item_cost,
                "currentValue": item_value,
                "pnl": item_pnl,
                "pnlPercent": item_pnl_percent
            })

        total_pnl = total_current_value - total_cost
        total_pnl_percent = (total_pnl / total_cost * 100) if total_cost > 0 else 0

        return jsonify({
            "portfolio": enriched_portfolio,
            "summary": {
                "totalCost": total_cost,
                "totalValue": total_current_value,
                "totalPnl": total_pnl,
                "totalPnlPercent": total_pnl_percent
            }
        })

    except Exception as e:
        print("Analysis Error:", e)
        return jsonify({"error": str(e)}), 500

@app.route('/api/predict', methods=['POST'])
def predict_portfolio():
    try:
        data = request.json
        portfolio = data.get('portfolio', [])
        if not portfolio:
            return jsonify({"error": "Empty portfolio"}), 400
            
        valid_items = []
        for item in portfolio:
            stock, valid_symbol = get_valid_ticker(item['ticker'])
            if stock:
                valid_items.append({
                    "symbol": valid_symbol,
                    "shares": float(item['shares'])
                })
        
        if not valid_items:
             return jsonify({"error": "No valid stocks found for prediction"}), 400
             
        tickers_str = " ".join([i['symbol'] for i in valid_items])
        
        data_df = yf.download(tickers_str, period="1y")
        
        if data_df.empty:
            return jsonify({"error": "No historical data found"}), 400
            
        close_data = data_df['Close']
        if len(valid_items) == 1:
            close_data = pd.DataFrame({valid_items[0]['symbol']: close_data})
            
        close_data = close_data.ffill()
        
        daily_total_value = []
        dates = close_data.index.strftime('%Y-%m-%d').tolist()
        
        for i in range(len(close_data)):
            day_total = 0
            for item in valid_items:
                valid_symbol = item['symbol']
                shares = item['shares']
                is_inr = valid_symbol.endswith('.NS') or valid_symbol.endswith('.BO')
                
                try:
                    price = float(close_data[valid_symbol].iloc[i])
                    if np.isnan(price): price = 0
                except:
                    price = 0
                    
                price_inr = price * usd_to_inr if not is_inr else price
                day_total += (shares * price_inr)
            daily_total_value.append(day_total)
            
        x = np.arange(len(daily_total_value))
        y = np.array(daily_total_value)
        
        z = np.polyfit(x, y, 1)
        p = np.poly1d(z)
        
        future_x = np.arange(len(daily_total_value), len(daily_total_value) + 30)
        future_y = p(future_x)
        
        last_date = close_data.index[-1]
        future_dates = [(last_date + timedelta(days=int(i))).strftime('%Y-%m-%d') for i in range(1, 31)]
        
        return jsonify({
            "historical": {
                "dates": dates,
                "values": daily_total_value
            },
            "prediction": {
                "dates": future_dates,
                "values": future_y.tolist()
            }
        })
        
    except Exception as e:
        print("Prediction Error:", e)
        return jsonify({"error": str(e)}), 500

@app.route('/api/suggest', methods=['POST'])
def suggest_stocks():
    try:
        data = request.json
        portfolio_tickers = []
        for item in data.get('portfolio', []):
            _, valid_symbol = get_valid_ticker(item['ticker'])
            portfolio_tickers.append(valid_symbol if valid_symbol else item['ticker'].upper())
            
        suggestion_pool = [
            {"ticker": "NVDA", "name": "NVIDIA Corp", "reason": "High AI growth potential"},
            {"ticker": "RELIANCE.NS", "name": "Reliance Ind", "reason": "Strong conglomerate growth"},
            {"ticker": "TCS.NS", "name": "TCS", "reason": "Solid IT fundamentals"},
            {"ticker": "MSFT", "name": "Microsoft Corp", "reason": "Strong cloud & enterprise AI"},
            {"ticker": "HDFCBANK.NS", "name": "HDFC Bank", "reason": "Banking leadership in India"}
        ]

        recommendations = [s for s in suggestion_pool if s['ticker'] not in portfolio_tickers]
        recommendations = recommendations[:3]

        for rec in recommendations:
            stock = yf.Ticker(rec['ticker'])
            try:
                price = float(stock.fast_info.last_price)
            except:
                price = 0.0
                
            is_inr = rec['ticker'].endswith('.NS') or rec['ticker'].endswith('.BO')
            price_inr = price * usd_to_inr if not is_inr else price
            
            rec['currentPrice'] = price_inr
            rec['growthScore'] = 90 - (portfolio_tickers.index(rec['ticker']) if rec['ticker'] in portfolio_tickers else 0)

        return jsonify({"suggestions": recommendations})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)
