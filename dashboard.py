import streamlit as st
import pandas as pd
from login import DhanLogin
from option_chain import OptionChain
from instruments import get_underlying_security_id
import datetime

# Page config
st.set_page_config(page_title="Dhan Option Chain", layout="wide")

st.title("📊 DhanHQ Option Chain Dashboard")

# Initialize DhanHQ
@st.cache_resource
def get_dhan_client():
    try:
        dhan_login = DhanLogin()
        dhan = dhan_login.login()
        return dhan
    except Exception as e:
        st.error(f"Login failed: {e}")
        return None

dhan = get_dhan_client()

if not dhan:
    st.info("Please make sure your .env file is configured correctly.")
    st.stop()

# Sidebar controls
st.sidebar.header("Settings")

segment = st.sidebar.selectbox("Segment", ["NSE", "MCX"])

if segment == "NSE":
    symbols = ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "RELIANCE", "TCS", "INFY"]
    default_symbol = "NIFTY"
else:
    symbols = ["CRUDEOIL", "NATURALGAS", "GOLD", "SILVER"]
    default_symbol = "CRUDEOIL"

symbol = st.sidebar.selectbox("Symbol", symbols)

# Map segment for API
api_segment = segment
if segment == "NSE":
    if symbol in ["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"]:
        api_segment = "IDX_I"
    else:
        api_segment = "NSE_EQ"
elif segment == "MCX":
    api_segment = "COM_D"

# Fetch Security ID
security_id = get_underlying_security_id(dhan, symbol, segment)

if not security_id:
    st.error(f"Could not find Security ID for {symbol}")
    st.stop()

# Fetch Expiry List
oc_handler = OptionChain(dhan)
expiries = oc_handler.get_expiry_list(security_id, api_segment)

if not expiries:
    st.error("No expiries found for this symbol.")
    st.stop()

expiry = st.sidebar.selectbox("Expiry", expiries)

# Refresh button
if st.sidebar.button("Refresh Data"):
    st.cache_data.clear()

# Main Display
with st.spinner("Fetching Option Chain..."):
    chain_data = oc_handler.get_option_chain(security_id, api_segment, expiry)
    
    if chain_data and 'data' in chain_data:
        ltp = chain_data['data'].get('last_price', 0)
        top_left, top_mid, top_right = st.columns([1, 1, 1])
        top_left.metric(f"{symbol} LTP", f"₹{ltp:,.2f}")
        
        df = oc_handler.format_option_chain(chain_data)
        
        if not df.empty:
            # Compute synthetic forward (simple put-call parity; rate ignored)
            fwd = oc_handler.compute_implied_forward(df, ltp)
            if fwd:
                top_mid.metric("Implied Forward (synthetic)", f"₹{fwd['implied_forward']:,.2f}")
                top_right.metric("ATM Strike used", f"{fwd['atm_strike']:,.2f}")
            else:
                top_mid.metric("Implied Forward (synthetic)", "N/A")
                top_right.metric("ATM Strike used", "N/A")

            # Build forward curve (where CE_LTP and PE_LTP exist)
            if set(['Strike', 'CE_LTP', 'PE_LTP']).issubset(df.columns):
                fwd_curve = df[['Strike', 'CE_LTP', 'PE_LTP']].dropna().copy()
                if not fwd_curve.empty:
                    fwd_curve['Forward'] = fwd_curve['Strike'] + (fwd_curve['CE_LTP'] - fwd_curve['PE_LTP'])
                    with st.expander("Implied Forward Curve (K + C - P)", expanded=False):
                        st.line_chart(fwd_curve.set_index('Strike')['Forward'])

            # Highlight ITM strikes (based on currently displayed columns)
            def highlight_itm(row):
                strike = row.get('Strike', None)
                styles = [''] * len(row)

                if strike is None:
                    return styles

                # Work off the actual columns present in this styled row
                row_cols = list(row.index)

                # CE ITM: Strike < LTP
                if float(strike) < float(ltp):
                    for i, col in enumerate(row_cols):
                        if col.startswith('CE_'):
                            styles[i] = 'background-color: rgba(255, 255, 0, 0.1)'

                # PE ITM: Strike > LTP
                if float(strike) > float(ltp):
                    for i, col in enumerate(row_cols):
                        if col.startswith('PE_'):
                            styles[i] = 'background-color: rgba(255, 255, 0, 0.1)'

                return styles

            # Only show IV + greeks + bid/ask/spread (+ Strike in middle)
            # Sensibull-style IV: use OTM option's IV for the strike, and display it once in the middle.
            # Ref: https://sensibull.freshdesk.com/support/solutions/articles/43000115303-why-is-the-iv-on-the-call-and-put-the-same-in-your-option-chain-why-don-t-you-have-two-separate-ivs-
            if 'Strike' in df.columns and ('CE_IV' in df.columns or 'PE_IV' in df.columns):
                def _pick_otm_iv(r):
                    k = r.get('Strike')
                    ce_iv = r.get('CE_IV')
                    pe_iv = r.get('PE_IV')
                    if k is None:
                        return ce_iv if pd.notna(ce_iv) else pe_iv
                    # Below spot => Put is OTM; Above/at spot => Call is OTM
                    if float(k) < float(ltp):
                        return pe_iv if pd.notna(pe_iv) else ce_iv
                    return ce_iv if pd.notna(ce_iv) else pe_iv

                df['IV'] = df.apply(_pick_otm_iv, axis=1)

            display_cols = [
                'CE_Delta', 'CE_Gamma', 'CE_Theta', 'CE_Vega',
                'CE_Bid', 'CE_Ask', 'CE_Spread',
                'Strike',
                'IV',
                'PE_Spread', 'PE_Bid', 'PE_Ask',
                'PE_Vega', 'PE_Theta', 'PE_Gamma', 'PE_Delta',
            ]
            display_cols = [c for c in display_cols if c in df.columns]
            df_view = df[display_cols].copy()

            # Formatting
            styled_df = df_view.style.apply(highlight_itm, axis=1).format({
                'IV': '{:.2f}',
                'CE_Delta': '{:.3f}',
                'PE_Delta': '{:.3f}',
                'CE_Gamma': '{:.6f}',
                'PE_Gamma': '{:.6f}',
                'CE_Theta': '{:.2f}',
                'PE_Theta': '{:.2f}',
                'CE_Vega': '{:.2f}',
                'PE_Vega': '{:.2f}',
                'CE_Bid': '{:.2f}',
                'CE_Ask': '{:.2f}',
                'PE_Bid': '{:.2f}',
                'PE_Ask': '{:.2f}',
                'CE_Spread': '{:.2f}',
                'PE_Spread': '{:.2f}',
                'Strike': '{:.2f}'
            })
            
            st.dataframe(styled_df, use_container_width=True, height=600)

        else:
            st.warning("Formatted data is empty.")
    else:
        st.error("Failed to fetch option chain data.")

st.sidebar.markdown("---")
st.sidebar.info("DhanHQ Option Chain Dashboard v1.0")

