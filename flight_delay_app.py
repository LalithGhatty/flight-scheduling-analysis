import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from fpdf import FPDF
from datetime import datetime

# -----------------------------
# Streamlit Page Config
# -----------------------------
st.set_page_config(page_title="Flight Operations Analysis", layout="wide")
st.title("✈ Flight Operations Analysis")

# -----------------------------
# File Upload
# -----------------------------
uploaded_file = st.file_uploader("Upload Flight Data Excel (.xlsx/.xls)", type=["xlsx", "xls"])
if not uploaded_file:
    st.info("Please upload your Excel file to proceed.")
    st.stop()

# -----------------------------
# Load and Process Data
# -----------------------------
try:
    # Read the Excel file
    df = pd.read_excel(uploaded_file, engine="openpyxl")
    
    # Display the raw data for inspection
    st.subheader("Raw Data from Excel File")
    st.dataframe(df)
    st.write(f"File shape: {df.shape}")
    st.write(f"Columns: {df.columns.tolist()}")
    
    # Based on your sample data, let's find the actual data rows
    # Look for the row that contains "DateTime" or similar
    data_start_row = 0
    for i, row in df.iterrows():
        if any('date' in str(cell).lower() or 'time' in str(cell).lower() for cell in row):
            data_start_row = i
            break
    
    st.write(f"Data starts at row: {data_start_row}")
    
    # Read the file again, skipping the header rows
    df_data = pd.read_excel(uploaded_file, skiprows=data_start_row, engine="openpyxl")
    
    # Clean column names
    df_data.columns = [str(col).strip().lower() for col in df_data.columns]
    st.write(f"Data columns: {df_data.columns.tolist()}")
    
    # Manual column mapping - let user select if needed
    st.subheader("Column Mapping")
    
    # Try to auto-detect columns
    date_col = None
    scheduled_col = None
    tracked_col = None
    
    for col in df_data.columns:
        col_lower = str(col).lower()
        if 'date' in col_lower or 'time' in col_lower:
            date_col = col
        elif 'scheduled' in col_lower:
            scheduled_col = col
        elif 'tracked' in col_lower:
            tracked_col = col
    
    # If auto-detection failed, let user select manually
    col1, col2, col3 = st.columns(3)
    with col1:
        date_col = st.selectbox("Date/Time Column", 
                               options=df_data.columns, 
                               index=df_data.columns.get_loc(date_col) if date_col in df_data.columns else 0)
    with col2:
        scheduled_col = st.selectbox("Scheduled Flights Column", 
                                    options=df_data.columns, 
                                    index=df_data.columns.get_loc(scheduled_col) if scheduled_col in df_data.columns else 1)
    with col3:
        tracked_col = st.selectbox("Tracked Flights Column", 
                                  options=df_data.columns, 
                                  index=df_data.columns.get_loc(tracked_col) if tracked_col in df_data.columns else 2)
    
    # Process the data
    processed_data = []
    
    for index, row in df_data.iterrows():
        try:
            # Extract values from the selected columns
            date_val = row[date_col]
            scheduled_val = row[scheduled_col]
            tracked_val = row[tracked_col]
            
            # Convert to proper types
            date_val = pd.to_datetime(date_val, errors='coerce')
            scheduled_val = pd.to_numeric(scheduled_val, errors='coerce')
            tracked_val = pd.to_numeric(tracked_val, errors='coerce')
            
            # Only add valid rows
            if not pd.isna(date_val) and not pd.isna(scheduled_val) and not pd.isna(tracked_val):
                cancellations = scheduled_val - tracked_val
                cancellation_rate = (cancellations / scheduled_val) * 100 if scheduled_val > 0 else 0
                
                processed_data.append({
                    'Date': date_val,
                    'Scheduled': scheduled_val,
                    'Tracked': tracked_val,
                    'Cancellations': cancellations,
                    'CancellationRate': cancellation_rate,
                    'DayOfWeek': date_val.strftime('%A')
                })
        except:
            continue
    
    if not processed_data:
        st.error("No valid data could be processed. Please check your column selections.")
        st.stop()
    
    # Create final dataframe
    df_final = pd.DataFrame(processed_data)
    df_final['DayOfWeek'] = pd.Categorical(df_final['DayOfWeek'], 
                                          categories=["Monday", "Tuesday", "Wednesday", "Thursday", 
                                                     "Friday", "Saturday", "Sunday"],
                                          ordered=True)
    
    st.success(f"✅ Successfully processed {len(df_final)} days of data!")
    st.subheader("Processed Data")
    st.dataframe(df_final)
    
except Exception as e:
    st.error(f"Error processing file: {str(e)}")
    st.info("Please make sure your Excel file has the correct format with columns for Date, Scheduled flights, and Tracked flights.")
    st.stop()

# -----------------------------
# Overview
# -----------------------------
st.header("📊 Overview")

total_scheduled = df_final['Scheduled'].sum()
total_tracked = df_final['Tracked'].sum()
total_cancellations = total_scheduled - total_tracked
cancellation_rate = (total_cancellations / total_scheduled) * 100 if total_scheduled > 0 else 0

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Scheduled", f"{total_scheduled:,}")
col2.metric("Total Tracked", f"{total_tracked:,}")
col3.metric("Total Cancellations", f"{total_cancellations:,}")
col4.metric("Cancellation Rate", f"{cancellation_rate:.1f}%")

# -----------------------------
# Time Series Analysis
# -----------------------------
st.header("📈 Time Series Analysis")

fig = go.Figure()
fig.add_trace(go.Scatter(x=df_final['Date'], y=df_final['Scheduled'], 
                         mode='lines+markers', name='Scheduled',
                         line=dict(color='blue')))
fig.add_trace(go.Scatter(x=df_final['Date'], y=df_final['Tracked'], 
                         mode='lines+markers', name='Tracked',
                         line=dict(color='green')))
fig.add_trace(go.Bar(x=df_final['Date'], y=df_final['Cancellations'], 
                     name='Cancellations', opacity=0.6,
                     marker_color='red'))

fig.update_layout(title='Flight Operations Over Time',
                  xaxis_title='Date',
                  yaxis_title='Number of Flights',
                  hovermode='x unified')
st.plotly_chart(fig)

# Cancellation rate over time
fig2 = px.line(df_final, x='Date', y='CancellationRate', 
               title='Cancellation Rate Trend',
               labels={'CancellationRate': 'Cancellation Rate (%)'})
st.plotly_chart(fig2)

# -----------------------------
# Analysis by Day of Week
# -----------------------------
st.header("📅 Analysis by Day of Week")

dow_stats = df_final.groupby('DayOfWeek').agg({
    'Scheduled': 'mean',
    'Tracked': 'mean',
    'Cancellations': 'mean',
    'CancellationRate': 'mean'
}).reset_index()

col1, col2 = st.columns(2)
with col1:
    fig3 = px.bar(dow_stats, x='DayOfWeek', y=['Scheduled', 'Tracked'],
                 title='Average Flights by Day',
                 labels={'value': 'Number of Flights'},
                 barmode='group')
    st.plotly_chart(fig3)

with col2:
    fig4 = px.bar(dow_stats, x='DayOfWeek', y='CancellationRate',
                 title='Average Cancellation Rate by Day',
                 labels={'CancellationRate': 'Rate (%)'})
    st.plotly_chart(fig4)

# -----------------------------
# Worst Performing Days
# -----------------------------
st.header("📉 Top 10 Worst Days")

worst_days = df_final.nlargest(10, 'CancellationRate').copy()
worst_days['Date'] = worst_days['Date'].dt.strftime('%Y-%m-%d')
st.dataframe(worst_days[['Date', 'Scheduled', 'Tracked', 'Cancellations', 'CancellationRate']]
             .style.format({'CancellationRate': '{:.1f}%'}))

# -----------------------------
# Additional Stats
# -----------------------------
st.header("📊 Additional Statistics")

col1, col2 = st.columns(2)
with col1:
    st.write("**Scheduled Flights Statistics**")
    st.write(df_final['Scheduled'].describe())
with col2:
    st.write("**Cancellation Rate Statistics**")
    st.write(df_final['CancellationRate'].describe())

# -----------------------------
# PDF Report
# -----------------------------
if st.button("📄 Generate PDF Report"):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, "Flight Operations Analysis Report", ln=True, align="C")
    pdf.set_font("Arial", '', 12)
    
    pdf.cell(0, 10, f"Report Date: {datetime.now().strftime('%Y-%m-%d')}", ln=True)
    pdf.cell(0, 10, f"Total Days Analyzed: {len(df_final)}", ln=True)
    pdf.cell(0, 10, f"Period: {df_final['Date'].min().strftime('%Y-%m-%d')} to {df_final['Date'].max().strftime('%Y-%m-%d')}", ln=True)
    
    pdf.ln(10)
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, "Key Metrics", ln=True)
    pdf.set_font("Arial", '', 12)
    
    metrics = [
        f"Total Scheduled Flights: {total_scheduled:,}",
        f"Total Tracked Flights: {total_tracked:,}",
        f"Total Cancellations: {total_cancellations:,}",
        f"Overall Cancellation Rate: {cancellation_rate:.1f}%"
    ]
    
    for metric in metrics:
        pdf.cell(0, 8, metric, ln=True)
    
    # Convert to bytes for download
    pdf_output = pdf.output(dest='S').encode('latin1')
    st.download_button("Download PDF Report", pdf_output, "flight_report.pdf", "application/pdf")