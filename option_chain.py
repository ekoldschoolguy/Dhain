"""
Option Chain Module for DhanHQ
Handles fetching and processing of option chain data
"""

import pandas as pd
import requests
from typing import Dict, List, Optional, Any


class OptionChain:
    """Handles DhanHQ Option Chain API calls"""
    
    def __init__(self, dhan):
        """
        Initialize with DhanHQ client
        
        Args:
            dhan: DhanHQ client instance
        """
        self.dhan = dhan
        self.base_url = "https://api.dhan.co/v2"
        self.headers = {
            'access-token': dhan.access_token,
            'client-id': dhan.client_id,
            'Content-Type': 'application/json'
        }

    def get_expiry_list(self, underlying_scrip: int, underlying_seg: str) -> List[str]:
        """
        Fetch expiry dates for a given underlying
        
        Args:
            underlying_scrip: Security ID of underlying
            underlying_seg: Segment of underlying
            
        Returns:
            List of expiry dates in YYYY-MM-DD format
        """
        url = f"{self.base_url}/optionchain/expirylist"
        payload = {
            "UnderlyingScrip": underlying_scrip,
            "UnderlyingSeg": underlying_seg
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            result = response.json()
            if result.get('status') == 'success':
                return result.get('data', [])
            return []
        except Exception as e:
            print(f"Error fetching expiry list: {e}")
            return []

    def get_option_chain(self, underlying_scrip: int, underlying_seg: str, expiry: str) -> Dict[str, Any]:
        """
        Fetch option chain for a given underlying and expiry
        
        Args:
            underlying_scrip: Security ID of underlying
            underlying_seg: Segment of underlying
            expiry: Expiry date in YYYY-MM-DD
            
        Returns:
            Option chain data
        """
        url = f"{self.base_url}/optionchain"
        payload = {
            "UnderlyingScrip": underlying_scrip,
            "UnderlyingSeg": underlying_seg,
            "Expiry": expiry
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            print(f"Error fetching option chain: {e}")
            return {}

    def format_option_chain(self, chain_data: Dict[str, Any]) -> pd.DataFrame:
        """
        Convert raw option chain data to a structured DataFrame
        
        Args:
            chain_data: Raw JSON response from API
            
        Returns:
            Pandas DataFrame formatted for visualization
        """
        if not chain_data or 'data' not in chain_data or 'oc' not in chain_data['data']:
            return pd.DataFrame()
        
        oc_data = chain_data['data']['oc']
        rows = []
        
        for strike, data in oc_data.items():
            row = {'Strike': float(strike)}
            
            if 'ce' in data:
                ce = data['ce']
                ce_g = ce.get('greeks', {}) or {}
                row.update({
                    'CE_IV': ce.get('implied_volatility'),
                    'CE_LTP': ce.get('last_price'),
                    'CE_Bid': ce.get('top_bid_price'),
                    'CE_BidQty': ce.get('top_bid_quantity'),
                    'CE_Ask': ce.get('top_ask_price'),
                    'CE_AskQty': ce.get('top_ask_quantity'),
                    'CE_Delta': ce_g.get('delta'),
                    'CE_Gamma': ce_g.get('gamma'),
                    'CE_Theta': ce_g.get('theta'),
                    'CE_Vega': ce_g.get('vega'),
                })
            
            if 'pe' in data:
                pe = data['pe']
                pe_g = pe.get('greeks', {}) or {}
                row.update({
                    'PE_LTP': pe.get('last_price'),
                    'PE_IV': pe.get('implied_volatility'),
                    'PE_Bid': pe.get('top_bid_price'),
                    'PE_BidQty': pe.get('top_bid_quantity'),
                    'PE_Ask': pe.get('top_ask_price'),
                    'PE_AskQty': pe.get('top_ask_quantity'),
                    'PE_Delta': pe_g.get('delta'),
                    'PE_Gamma': pe_g.get('gamma'),
                    'PE_Theta': pe_g.get('theta'),
                    'PE_Vega': pe_g.get('vega'),
                })
            
            rows.append(row)
        
        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values('Strike').reset_index(drop=True)

            # Compute spread + mid where bid/ask exist
            if 'CE_Bid' in df.columns and 'CE_Ask' in df.columns:
                df['CE_Spread'] = df['CE_Ask'] - df['CE_Bid']
                df['CE_Mid'] = (df['CE_Ask'] + df['CE_Bid']) / 2
            if 'PE_Bid' in df.columns and 'PE_Ask' in df.columns:
                df['PE_Spread'] = df['PE_Ask'] - df['PE_Bid']
                df['PE_Mid'] = (df['PE_Ask'] + df['PE_Bid']) / 2
            
            # Default column order for "Greeks + IV + quotes" view
            cols = [
                'CE_IV', 'CE_Delta', 'CE_Gamma', 'CE_Theta', 'CE_Vega',
                'CE_Bid', 'CE_Ask', 'CE_Spread',
                'Strike',
                'PE_Spread', 'PE_Bid', 'PE_Ask',
                'PE_Vega', 'PE_Theta', 'PE_Gamma', 'PE_Delta', 'PE_IV',
            ]
            # Include LTP + qty + mid if present (kept out of the core view)
            tail_cols = ['CE_LTP', 'PE_LTP', 'CE_BidQty', 'CE_AskQty', 'PE_BidQty', 'PE_AskQty', 'CE_Mid', 'PE_Mid']
            available_cols = [c for c in cols if c in df.columns] + [c for c in tail_cols if c in df.columns]
            df = df[available_cols]
            
        return df

    @staticmethod
    def compute_implied_forward(df: pd.DataFrame, underlying_ltp: float) -> Optional[Dict[str, float]]:
        """
        Compute a simple synthetic forward using put-call parity (rate ignored):
          F ≈ K + (C - P)

        Uses the strike closest to underlying_ltp where both CE_LTP and PE_LTP exist.
        """
        required = {'Strike', 'CE_LTP', 'PE_LTP'}
        if df is None or df.empty or not required.issubset(set(df.columns)):
            return None

        tmp = df.dropna(subset=['Strike', 'CE_LTP', 'PE_LTP']).copy()
        if tmp.empty:
            return None

        tmp['abs_moneyness'] = (tmp['Strike'] - float(underlying_ltp)).abs()
        atm = tmp.sort_values('abs_moneyness').iloc[0]
        k = float(atm['Strike'])
        c = float(atm['CE_LTP'])
        p = float(atm['PE_LTP'])
        fwd = k + (c - p)
        return {'atm_strike': k, 'implied_forward': fwd}


def fetch_live_option_chain(dhan, symbol: str, segment: str = "NSE", expiry: Optional[str] = None):
    """
    Convenience function to fetch and format live option chain
    """
    from instruments import get_underlying_security_id
    
    # Map segment for API
    # Dhan API expects specific segment names like IDX_I, NSE_EQ, etc.
    # This is a simplified mapping
    api_segment = segment
    if segment == "NSE":
        if symbol in ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"]:
            api_segment = "IDX_I"
        else:
            api_segment = "NSE_EQ"
    elif segment == "MCX":
        api_segment = "COM_D"
        
    security_id = get_underlying_security_id(dhan, symbol, segment)
    if not security_id:
        return None
        
    oc_handler = OptionChain(dhan)
    
    if not expiry:
        expiries = oc_handler.get_expiry_list(security_id, api_segment)
        if not expiries:
            return None
        expiry = expiries[0]  # Use nearest expiry
        
    chain_data = oc_handler.get_option_chain(security_id, api_segment, expiry)
    return oc_handler.format_option_chain(chain_data)
