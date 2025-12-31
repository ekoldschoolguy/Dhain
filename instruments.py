"""
DhanHQ Instrument List Module
Manages instrument list (similar to master contract in Kite)
"""

import json
import os
import requests
import csv
from datetime import datetime
from typing import Dict, List, Optional


class InstrumentManager:
    """Manages instrument list (master contract) for DhanHQ"""
    
    def __init__(self, data_dir: str = "data"):
        """
        Initialize Instrument Manager
        
        Args:
            data_dir: Directory to store instrument data files
        """
        self.data_dir = data_dir
        self.instruments_file = os.path.join(data_dir, "instruments.json")
        self.instruments_history_dir = os.path.join(data_dir, "instruments_history")
        
        # Create directories if they don't exist
        os.makedirs(data_dir, exist_ok=True)
        os.makedirs(self.instruments_history_dir, exist_ok=True)
        
        self.instruments = {}
        self.load_instruments()
    
    def download_master_contract_csv(self, detailed: bool = False) -> str:
        """
        Download master contract CSV from DhanHQ
        
        Args:
            detailed: If True, download detailed version
            
        Returns:
            Path to downloaded CSV file
        """
        urls = {
            False: "https://images.dhan.co/api-data/api-scrip-master.csv",
            True: "https://images.dhan.co/api-data/api-scrip-master-detailed.csv"
        }
        
        url = urls[detailed]
        filename = f"master_contract_{'detailed' if detailed else 'compact'}_{datetime.now().strftime('%Y%m%d')}.csv"
        filepath = os.path.join(self.data_dir, filename)
        
        try:
            print(f"Downloading master contract from {url}...")
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                f.write(response.content)
            
            print(f"✓ Master contract downloaded to {filepath}")
            return filepath
        except Exception as e:
            print(f"Error downloading master contract: {str(e)}")
            return ""
    
    def load_master_contract_csv(self, filepath: Optional[str] = None) -> Dict:
        """
        Load master contract from CSV file
        
        Args:
            filepath: Path to CSV file (auto-finds latest if None)
            
        Returns:
            Dictionary of instruments
        """
        if not filepath:
            # Find latest master contract file
            csv_files = [f for f in os.listdir(self.data_dir) if f.startswith('master_contract_') and f.endswith('.csv')]
            if csv_files:
                csv_files.sort(reverse=True)
                filepath = os.path.join(self.data_dir, csv_files[0])
            else:
                print("⚠ No master contract CSV found. Downloading...")
                filepath = self.download_master_contract_csv()
                if not filepath:
                    return {}
        
        try:
            instruments = {}
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    security_id = row.get('SEM_SMST_SECURITY_ID') or row.get('Security ID') or row.get('security_id')
                    if security_id:
                        instruments[str(security_id)] = row
            
            self.instruments = instruments
            print(f"✓ Loaded {len(instruments)} instruments from CSV")
            return instruments
        except Exception as e:
            print(f"Error loading master contract CSV: {str(e)}")
            return {}
    
    def fetch_instruments(self, dhan) -> Dict:
        """
        Fetch instruments from DhanHQ API or CSV
        
        Args:
            dhan: DhanHQ client instance
            
        Returns:
            Dictionary of instruments
        """
        # Try API first
        try:
            instruments = dhan.fetch_security_list()
            
            if instruments and 'data' in instruments:
                self.instruments = instruments['data']
                return self.instruments
            elif isinstance(instruments, list):
                # If response is directly a list
                self.instruments = {str(i.get('security_id', idx)): i for idx, i in enumerate(instruments)}
                return self.instruments
        except Exception as e:
            print(f"⚠ API fetch failed: {str(e)}")
            print("  Trying to download master contract CSV...")
        
        # Fallback to CSV download
        csv_path = self.download_master_contract_csv()
        if csv_path:
            return self.load_master_contract_csv(csv_path)

        print("Warning: No instruments data received")
        return {}
    
    def save_instruments(self, instruments: Optional[Dict] = None):
        """
        Save instruments to file
        
        Args:
            instruments: Instruments dictionary (uses self.instruments if None)
        """
        if instruments:
            self.instruments = instruments
        
        if not self.instruments:
            print("⚠ No instruments to save")
            return
        
        try:
            # Save current instruments
            with open(self.instruments_file, 'w') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'instruments': self.instruments
                }, f, indent=2)
            
            # Save historical copy
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            history_file = os.path.join(
                self.instruments_history_dir, 
                f"instruments_{timestamp}.json"
            )
            with open(history_file, 'w') as f:
                json.dump({
                    'timestamp': datetime.now().isoformat(),
                    'instruments': self.instruments
                }, f, indent=2)
            
            print(f"✓ Instruments saved to {self.instruments_file}")
            print(f"✓ Historical copy saved to {history_file}")
        except Exception as e:
            print(f"Error saving instruments: {str(e)}")
    
    def load_instruments(self) -> Dict:
        """
        Load instruments from file
        
        Returns:
            Dictionary of instruments
        """
        if not os.path.exists(self.instruments_file):
            print(f"ℹ No instruments file found at {self.instruments_file}")
            return {}
        
        try:
            with open(self.instruments_file, 'r') as f:
                data = json.load(f)
                self.instruments = data.get('instruments', {})
                timestamp = data.get('timestamp', 'Unknown')
                print(f"✓ Loaded instruments from {self.instruments_file}")
                print(f"  Last updated: {timestamp}")
                return self.instruments
        except Exception as e:
            print(f"✗ Error loading instruments: {str(e)}")
            return {}
    
    def get_instrument_by_symbol(self, symbol: str) -> Optional[Dict]:
        """
        Get instrument by symbol
        
        Args:
            symbol: Instrument symbol (e.g., 'NIFTY', 'BANKNIFTY')
            
        Returns:
            Instrument data or None
        """
        # Search in instruments
        for inst_id, inst_data in self.instruments.items():
            if inst_data.get('symbol', '').upper() == symbol.upper():
                return inst_data
        return None
    
    def get_instrument_by_id(self, instrument_id: str) -> Optional[Dict]:
        """
        Get instrument by ID
        
        Args:
            instrument_id: Instrument ID
            
        Returns:
            Instrument data or None
        """
        return self.instruments.get(instrument_id)
    
    def update_instruments(self, dhan):
        """
        Fetch and save latest instruments
        
        Args:
            dhan: DhanHQ client instance
        """
        print("\n" + "=" * 60)
        print("Updating Instrument List")
        print("=" * 60)
        
        # Backup old instruments if they exist
        if self.instruments:
            print(f"ℹ Backing up {len(self.instruments)} existing instruments")
        
        # Fetch new instruments
        new_instruments = self.fetch_instruments(dhan)
        
        if new_instruments:
            self.save_instruments(new_instruments)
            print(f"✓ Updated with {len(new_instruments)} instruments")
        else:
            print("⚠ No new instruments fetched. Keeping existing data.")
    
    def get_historical_instruments(self, date: Optional[str] = None) -> Dict:
        """
        Get historical instruments for a specific date
        
        Args:
            date: Date in format YYYYMMDD (default: latest)
            
        Returns:
            Historical instruments data
        """
        if date:
            # Find file matching date
            pattern = f"instruments_{date}"
            for filename in os.listdir(self.instruments_history_dir):
                if filename.startswith(pattern):
                    filepath = os.path.join(self.instruments_history_dir, filename)
                    with open(filepath, 'r') as f:
                        return json.load(f)
        else:
            # Get latest historical file
            files = sorted(os.listdir(self.instruments_history_dir), reverse=True)
            if files:
                filepath = os.path.join(self.instruments_history_dir, files[0])
                with open(filepath, 'r') as f:
                    return json.load(f)
        
        return {}


def get_underlying_security_id(dhan, symbol: str, segment: str = "NSE") -> Optional[int]:
    """
    Helper function to get underlying security ID for option chain
    
    Args:
        dhan: DhanHQ client instance
        symbol: Underlying symbol (e.g., 'NIFTY', 'BANKNIFTY', 'RELIANCE')
        segment: Market segment (NSE, BSE, MCX)
        
    Returns:
        Security ID or None
    """
    # Note: This is a placeholder. You may need to:
    # 1. Use instrument list if available
    # 2. Use search API if available
    # 3. Or maintain a mapping of common symbols to IDs
    
    # Common symbols mapping (DhanHQ Security IDs)
    # Note: These are for the underlying instruments
    common_symbols = {
        'NSE': {
            'NIFTY': 13,        # IDX_I
            'BANKNIFTY': 25,    # IDX_I
            'FINNIFTY': 27,     # IDX_I
            'MIDCPNIFTY': 31,   # IDX_I
            'SENSEX': 1,        # IDX_I (BSE, but often requested)
            'RELIANCE': 2885,   # NSE_EQ
            'TCS': 11536,
            'INFY': 1594,
            'HDFCBANK': 1333,
            'ICICIBANK': 4963,
        },
        'MCX': {
            'CRUDEOIL': 110,    # COM_D
            'NATURALGAS': 115,
            'GOLD': 121,
            'SILVER': 126,
            'COPPER': 118,
            'ZINC': 135,
        }
    }
    
    if segment in common_symbols and symbol.upper() in common_symbols[segment]:
        return common_symbols[segment][symbol.upper()]
    
    # Try to search in instruments if available
    try:
        inst_manager = InstrumentManager()
        if not inst_manager.instruments:
            print("ℹ Instrument list empty, attempting to load/download...")
            inst_manager.load_master_contract_csv()
            
        inst = inst_manager.get_instrument_by_symbol(symbol)
        if inst:
            # Check if security_id is in any of the possible field names
            sid = inst.get('SEM_SMST_SECURITY_ID') or inst.get('Security ID') or inst.get('security_id')
            if sid:
                return int(sid)
    except Exception as e:
        print(f"Error searching instruments: {e}")
    
    print(f"Warning: Could not find security ID for {symbol} in {segment}")
    print("  You may need to provide the security ID directly")
    return None

