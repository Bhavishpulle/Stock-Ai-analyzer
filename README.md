# Stock Analyzer Pro (AI-Powered)

Stock Analyzer Pro is a full-stack, real-time stock portfolio analyzer built with a sleek, premium "Glassmorphism" interface. It is designed to track global and Indian (NSE/BSE) stock portfolios, offering highly intelligent AI-driven stock ticker resolution, live market tracking, and machine learning-powered 30-day forecasting.

## 📸 Screenshots

### 1. The Main Dashboard & AI Suggestions
![Dashboard Preview](screenshots/dashboard1.png)

### 2. Live Portfolio Holdings (NSE/BSE)
![Live Holdings](screenshots/dashboard2.png)

### 3. Machine Learning 30-Day Forecasting
![AI Prediction Chart](screenshots/prediction.png)

### 4. Native Currency Switching (INR/USD)
![Currency Preferences](screenshots/preferences.png)

## 🚀 Key Features

*   **Intelligent Ticker Resolution:** Say goodbye to looking up exact stock symbols! Built with a smart fallback search system using the Yahoo Finance API, simply upload your CSV with standard company names (e.g., "Niva Health", "Tilak Nagar Industries"), and the AI automatically determines the correct market ticker (e.g., `NIVABUPA.NS`) while resolving common typos.
*   **Real-time Live Market Data:** Instantly connects to the stock market to grab the live trading price for your assets so your net worth is accurate to the second.
*   **Native Multi-Currency & Indian Stock Support:** Automatically bypasses USD conversion for `.NS` and `.BO` Indian stocks. For foreign stocks (like AAPL or MSFT), it automatically checks live `INR=X` exchange rates and converts the value seamlessly into Indian Rupees.
*   **Predictive AI Forecasting:** Uses a linear regression model (`numpy.polyfit`) analyzing the last 365 days of historical data to project your portfolio's growth over the next 30 days.
*   **Smart AI Suggestions:** Scans the stocks you already own and recommends diverse, high-growth alternatives that are absent from your portfolio.
*   **Premium Glassmorphism UI:** Features a state-of-the-art dark mode design using CSS backdrops, dynamic hover animations, gradients, and glowing effects for an unmatched user experience.

## 🛠️ Technology Stack

*   **Backend:** Python, Flask, `yfinance`, Pandas, NumPy
*   **Frontend:** Vanilla JavaScript, HTML5, CSS3 (Glassmorphism design)
*   **Data Visualization:** Chart.js

## 📦 Installation & Setup

1.  **Clone the repository:**
    ```bash
    git clone https://github.com/Bhavishpulle/Stock-Ai-analyzer.git
    cd Stock-Ai-analyzer
    ```

2.  **Install the required Python dependencies:**
    ```bash
    pip install flask yfinance pandas numpy requests
    ```

3.  **Run the Flask Application:**
    ```bash
    python app.py
    ```

4.  **Access the Dashboard:**
    Open your web browser and navigate to: `http://127.0.0.1:5000`

## 📊 How to Use

1.  Click on **Load Sample Portfolio** or provide a direct URL to a RAW `.csv` file.
2.  Your CSV should have the following structure:
    ```csv
    Ticker,Shares,Average Cost
    Niva Health,4,75.53
    Tilak Nagar Industries,2,492.55
    AAPL,10,150.00
    ```
3.  Click **Analyze Portfolio**. The smart AI will resolve the names, grab the current prices, calculate your exact Profit/Loss, and generate your 30-day AI Growth Prediction.

## 📝 Troubleshooting

If you ever enter a highly specific or obscure string (like `CSC=F`) by accident instead of your actual stock, the system includes a manual hard-override matrix in `app.py` under `get_valid_ticker()` that intercepts typos and reroutes them to the proper asset!
