# DhanHQ Trading Dashboard

A Python-based trading dashboard for DhanHQ API, similar to Kite Connect structure.

## Features

- Simple login system with credential management
- Environment variable support for secure credential storage
- Easy-to-use DhanHQ API wrapper
- Modular structure for easy extension

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Credentials

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env` file:
```
DHAN_CLIENT_ID=your_client_id_here
DHAN_ACCESS_TOKEN=your_access_token_here
```

**Note:** Get your Client ID and Access Token from [DhanHQ Developer Portal](https://dhanhq.co/)

### 3. Run the Dashboard

To view the live option chain in your browser:

```bash
streamlit run dashboard.py
```

### 4. Run the Application (CLI)

```bash
python main.py
```

Or test login separately:

```bash
python login.py
```

## Usage

### Option Chain Dashboard

The dashboard provides a visual form of the option chain for NSE FNO (Indices and Stocks) and MCX FNO (Commodities).

- **Visual Highlighting**: In-the-money (ITM) strikes are highlighted for easy identification.
- **Greeks**: Delta and Theta are included in the view.
- **PCR Analysis**: Automatically calculates Put-Call Ratio for the selected expiry.

### Depth of Data

You can fetch option chains for:
- **Indices**: NIFTY, BANKNIFTY, FINNIFTY, MIDCPNIFTY, SENSEX.
- **Stocks**: All NSE-listed FNO stocks (e.g., RELIANCE, TCS, HDFCBANK).
- **Commodities**: MCX instruments (e.g., CRUDEOIL, GOLD, SILVER).

### Basic Usage (Library)

```python
from login import DhanLogin

# Initialize and login
dhan_login = DhanLogin()
dhan = dhan_login.login()

# Now you can use dhan object for API calls
# Example: Get holdings
holdings = dhan.get_holdings()
```

### Using in Your Code

```python
from login import login

# Quick login
dhan, login_handler = login()

# Use dhan for API operations
positions = dhan.get_positions()
```

## Project Structure

```
.
├── login.py          # Login and authentication module
├── main.py           # Main application file
├── requirements.txt  # Python dependencies
├── .env.example      # Environment variables template
└── README.md         # This file
```

## API Documentation

For complete API documentation, visit: https://dhanhq.co/docs/v2/

## Rate Limits

Be aware of DhanHQ API rate limits:
- Order APIs: 25/sec, 250/min, 1000/hour, 7000/day
- Data APIs: 5/sec, 100,000/day
- Quote APIs: 1/sec (unlimited per minute/hour/day)

## Security

- Never commit `.env` file to version control
- Keep your access tokens secure
- Use environment variables for production deployments

## License

This project is for educational purposes.

