import streamlit as st
import pandas as pd
from fuzzywuzzy import fuzz
import numpy as np
from datetime import datetime, timedelta
import plotly.express as px
import plotly.graph_objects as go

# Page config
st.set_page_config(
    page_title="QANTAS LOST AND FOUND MATCHING SYSTEM",
    page_icon="✈️",
    layout="wide"
)

# Simple, clean Qantas styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #E0001B 0%, #B00014 100%);
        padding: 1.5rem;
        border-radius: 12px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
        box-shadow: 0px 4px 12px rgba(0,0,0,0.2);
    }
    
    .stButton button {
        background: #E0001B;
        color: white;
        border-radius: 8px;
        border: none;
        padding: 0.8rem 1.5rem;
        font-weight: bold;
    }
    
    .stButton button:hover {
        background: #B00014;
    }
    
    .stDownloadButton button {
        background: #E0001B;
        color: white;
        border-radius: 8px;
        border: none;
        padding: 0.8rem 1.5rem;
        font-weight: bold;
        width: 100%;
    }
    
    .stDownloadButton button:hover {
        background: #B00014;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="main-header">
    <h1>Qantas Lost & Found Matching System</h1>
    <p>Automated AI-powered matching for lost and found items</p>
</div>
""", unsafe_allow_html=True)

def calculate_match_score(lost_item, found_item):
    """Calculate matching score between lost and found items"""
    score = 0
    details = {}
    
    # Flight number match (40 points)
    flight_lost = str(lost_item.get('flight_number', '')).upper()
    flight_found = str(found_item.get('flight_number', '')).upper()
    if flight_lost == flight_found and flight_lost != '':
        score += 40
        details['flight_match'] = "MATCH - Exact"
    else:
        details['flight_match'] = "NO MATCH - Different"
    
    # Brand match (30 points)
    brand_lost = lost_item.get('brand', '')
    brand_found = found_item.get('brand', '')
    if pd.notna(brand_lost) and pd.notna(brand_found):
        if str(brand_lost).lower() == str(brand_found).lower():
            score += 30
            details['brand_match'] = "MATCH FOUND"
        else:
            details['brand_match'] = "NO MATCH FOUND"
    else:
        details['brand_match'] = "WARNING - Missing data"
    
    # Color match (25 points)
    color_lost = str(lost_item.get('color', '')).lower()
    color_found = str(found_item.get('color', '')).lower()
    if color_lost == color_found and color_lost != '':
        score += 25
        details['color_match'] = "MATCH FOUND"
    else:
        details['color_match'] = "DIFFERENT COLOR"
    
    # Category match (20 points)
    cat_lost = str(lost_item.get('item_category', '')).lower()
    cat_found = str(found_item.get('item_category', '')).lower()
    if cat_lost == cat_found and cat_lost != '':
        score += 20
        details['category_match'] = "MATCH - Exact"
    else:
        details['category_match'] = "NO MATCH - Different"
    
    # Description similarity (30 points max)
    desc_lost = str(lost_item.get('item_description', ''))
    desc_found = str(found_item.get('item_description', ''))
    desc_similarity = fuzz.ratio(desc_lost, desc_found)
    desc_score = (desc_similarity / 100) * 30
    score += desc_score
    details['description_similarity'] = f"{desc_similarity}%"
    
    # Date proximity (10 points max)
    try:
        date_col_lost = lost_item.get('date', '')
        date_col_found = found_item.get('found_date', '')
        lost_date = pd.to_datetime(date_col_lost)
        found_date = pd.to_datetime(date_col_found)
        date_diff = abs((lost_date - found_date).days)
        if date_diff <= 1:
            score += 10
            details['date_proximity'] = "MATCH - Same/Next day"
        elif date_diff <= 3:
            score += 5
            details['date_proximity'] = f"PARTIAL - {date_diff} days apart"
        else:
            details['date_proximity'] = f"NO MATCH - {date_diff} days apart"
    except:
        details['date_proximity'] = "ERROR - Date parsing issue"
    
    return score, details

def find_matches(lost_df, found_df, min_score=60):
    """Find matches between lost and found items"""
    matches = []
    
    for _, lost_item in lost_df.iterrows():
        item_matches = []
        
        for _, found_item in found_df.iterrows():
            score, details = calculate_match_score(lost_item, found_item)
            
            if score >= min_score:
                item_matches.append({
                    'lost_id': lost_item['lost_id'],
                    'found_id': found_item['found_id'],
                    'score': round(score, 1),
                    'confidence': 'High' if score >= 100 else 'Medium' if score >= 80 else 'Low',
                    'details': details,
                    'lost_item': lost_item.to_dict(),
                    'found_item': found_item.to_dict()
                })
        
        item_matches.sort(key=lambda x: x['score'], reverse=True)
        if item_matches and item_matches[0]['confidence'] == 'High':
            matches.append(item_matches[0])
        elif item_matches and item_matches[0]['score'] >= 80:
            matches.append(item_matches[0])
    
    return matches

def create_complete_results(lost_df, matches):
    """Create complete results with matched and non-matched items"""
    results = []
    matched_lost_ids = {m['lost_id'] for m in matches}
    
    # Add matched items
    for match in matches:
        results.append({
            'Lost_ID': match['lost_id'],
            'Passenger_Name': match['lost_item'].get('passenger_name', ''),
            'Contact_Email': match['lost_item'].get('contact_email', ''),
            'Lost_Description': match['lost_item'].get('item_description', ''),
            'Lost_Flight': match['lost_item'].get('flight_number', ''),
            'Lost_Date': match['lost_item'].get('date', ''),
            'Lost_Brand': match['lost_item'].get('brand', ''),
            'Lost_Color': match['lost_item'].get('color', ''),
            'Match_Status': 'MATCHED',
            'Found_ID': match['found_id'],
            'Found_Description': match['found_item'].get('item_description', ''),
            'Found_Location': match['found_item'].get('storage_location', ''),
            'Match_Score': match['score'],
            'Confidence': match['confidence']
        })
    
    # Add non-matched items
    for _, lost_item in lost_df.iterrows():
        if lost_item['lost_id'] not in matched_lost_ids:
            results.append({
                'Lost_ID': lost_item['lost_id'],
                'Passenger_Name': lost_item.get('passenger_name', ''),
                'Contact_Email': lost_item.get('contact_email', ''),
                'Lost_Description': lost_item.get('item_description', ''),
                'Lost_Flight': lost_item.get('flight_number', ''),
                'Lost_Date': lost_item.get('date', ''),
                'Lost_Brand': lost_item.get('brand', ''),
                'Lost_Color': lost_item.get('color', ''),
                'Match_Status': 'NO MATCH',
                'Found_ID': '',
                'Found_Description': '',
                'Found_Location': '',
                'Match_Score': 0,
                'Confidence': 'No Match'
            })
    
    return pd.DataFrame(results)

# --- Robust File Reader ---
def clean_columns(df):
    """Clean column names"""
    df.columns = [str(c).strip().lower() if pd.notna(c) else f"unnamed_{i}"
                  for i, c in enumerate(df.columns)]
    return df

def try_read_file(file):
    """Read CSV/Excel files"""
    file.seek(0)
    if file.name.endswith(('.xlsx', '.xls')):
        try:
            df = pd.read_excel(file, engine="openpyxl")
            return clean_columns(df)
        except Exception as e:
            st.error(f"Error reading Excel file: {e}")
            return None

    # Try CSV with different encodings
    for encoding in ["utf-8", "latin-1", "cp1252", "iso-8859-1"]:
        try:
            file.seek(0)
            df = pd.read_csv(file, encoding=encoding)
            return clean_columns(df)
        except:
            continue

    # Try separators
    for sep in [",", ";", "\t", "|"]:
        for encoding in ["utf-8", "latin-1", "cp1252"]:
            try:
                file.seek(0)
                df = pd.read_csv(file, sep=sep, encoding=encoding)
                if len(df.columns) > 1:
                    return clean_columns(df)
            except:
                continue

    raise Exception("Could not parse the file")

# Sidebar for file uploads
st.sidebar.header("📁 Upload Data Files")

lost_file = st.sidebar.file_uploader("Upload Lost Items File", type=['csv', 'xlsx'])
found_file = st.sidebar.file_uploader("Upload Found Items File", type=['csv', 'xlsx'])

# Matching parameters
st.sidebar.header("⚙️ Matching Parameters")
min_score = st.sidebar.slider("Minimum Match Score", 0, 150, 60)

if lost_file and found_file:
    try:
        lost_df = try_read_file(lost_file)
        found_df = try_read_file(found_file)

        st.success("✅ Data loaded successfully!")
        st.info(f"📊 **Summary:** {len(lost_df)} lost items • {len(found_df)} found items")

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Lost Items Preview")
            st.dataframe(lost_df.head(), use_container_width=True)
        with col2:
            st.subheader("Found Items Preview")
            st.dataframe(found_df.head(), use_container_width=True)

        if st.button("🔄 Run Automatic Matching", type="primary"):
            with st.spinner("🤖 AI matching in progress..."):
               matches = find_matches(lost_df, found_df, min_score)
            
            # Calculate metrics
            total_items = len(lost_df)
            matched_items = len(matches)
            unmatched_items = total_items - matched_items
            match_rate = (matched_items / total_items) * 100 if total_items > 0 else 0
            
            st.success(f"🎯 **Matching Complete!** {matched_items} matches found out of {total_items} total items")
            
            # Show metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Items", total_items)
            with col2:
                st.metric("Matched", matched_items, f"{match_rate:.1f}%")
            with col3:
                st.metric("No Match", unmatched_items)
            with col4:
                high_conf = len([m for m in matches if m['confidence'] == 'High'])
                st.metric("High Confidence", high_conf)
            
            # Create complete results
            complete_results = create_complete_results(lost_df, matches)
            
            # Show preview
            st.subheader("📋 Complete Results Preview")
            st.dataframe(complete_results.head(10), use_container_width=True)
            
            # Download button
            csv = complete_results.to_csv(index=False)
            st.download_button(
                "📥 Download Complete Results",
                csv,
                "qantas_matching_results.csv",
                "text/csv"
            )
    
    except Exception as e:
        st.error(f"❌ Error: {str(e)}")

else:
    # Welcome screen
    st.markdown("""
    ## 🚀 Welcome to the Qantas Lost & Found Matching System
    
    **How to use:**
    1. Upload your Lost Items file (CSV or Excel) in the sidebar
    2. Upload your Found Items file (CSV or Excel) in the sidebar  
    3. Adjust matching parameters if needed
    4. Click "Run Automatic Matching"
    5. Download the complete results
    
    **Features:**
    - Real-time matching with AI algorithms
    - Complete results including matched and non-matched items
    - Professional reporting for operational metrics
    - Supports CSV and Excel files
    """)