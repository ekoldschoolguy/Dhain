"""
Main Application File
Demonstrates usage of DhanHQ API with login system
"""

from login import DhanLogin
from option_chain import OptionChain, fetch_live_option_chain
from instruments import InstrumentManager, get_underlying_security_id


def main():
    """Main application entry point"""
    print("=" * 50)
    print("DhanHQ Trading Dashboard")
    print("=" * 50)
    
    # Initialize login
    dhan_login = DhanLogin()
    
    try:
        # Login to DhanHQ
        dhan = dhan_login.login()
        
        # Example: Get user profile or account details
        print("\n" + "=" * 50)
        print("Available Operations:")
        print("=" * 50)
        print("1. Portfolio Management")
        print("2. Order Placement")
        print("3. Market Data")
        print("4. Account Details")
        print("5. Option Chain")
        print("6. Instrument List")
        print("=" * 50)
        
        # Example: Fetch live option chain
        print("\n" + "=" * 50)
        print("Example: Fetching NIFTY Option Chain")
        print("=" * 50)
        
        # Method 1: Using convenience function
        chain_data = fetch_live_option_chain(dhan, "NIFTY", "NSE")
        if chain_data is not None:
            print(chain_data.head())
        
        # Method 2: Using OptionChain class
        oc_handler = OptionChain(dhan)
        security_id = get_underlying_security_id(dhan, "NIFTY", "NSE")
        if security_id:
            expiries = oc_handler.get_expiry_list(security_id, "IDX_I")
            if expiries:
                chain_raw = oc_handler.get_option_chain(security_id, "IDX_I", expiries[0])
                formatted_df = oc_handler.format_option_chain(chain_raw)
                print(f"\nOption Chain for {expiries[0]}:")
                print(formatted_df.head())
        
        # Example: Manage instruments (master contract)
        # inst_manager = InstrumentManager()
        # inst_manager.update_instruments(dhan)  # Fetch and save latest
        
        print("\n✓ DhanHQ client initialized successfully!")
        print("You can now use 'dhan' object to make API calls")
        
        return dhan
        
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        return None


if __name__ == "__main__":
    dhan = main()

