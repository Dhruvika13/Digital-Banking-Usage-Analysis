import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

st.set_page_config(layout="wide")

st.title("🏦 Banking Transactions Insights Dashboard")

# =========================
# 📂 DATA LOADING
# =========================
st.sidebar.header("📂 Upload Dataset")

uploaded_file = st.sidebar.file_uploader("Upload CSV", type=["csv"])

@st.cache_data
def load_data(file):
    df = pd.read_csv(file, parse_dates=['TransactionDate', 'CustomerDOB'], dayfirst=True)
    return df

if uploaded_file:
    df = load_data(uploaded_file)
else:
    try:
        df = load_data("cleaned_banking.csv")
        st.sidebar.success("Using default dataset")
    except:
        st.warning("Upload a dataset to proceed")
        st.stop()

# =========================
# 🧹 BASIC PREPROCESS
# =========================
df['TransactionDate'] = pd.to_datetime(df['TransactionDate'], errors='coerce')
df['Year'] = df['TransactionDate'].dt.year
df['Month'] = df['TransactionDate'].dt.month
df['Hour'] = df['TransactionDate'].dt.hour

# =========================
# 🎯 FILTERS
# =========================
st.sidebar.header("🔍 Filters")

channel_filter = st.sidebar.multiselect(
    "Channel",
    options=df['Channel'].dropna().unique(),
    default=df['Channel'].dropna().unique()
)

type_filter = st.sidebar.multiselect(
    "Transaction Type",
    options=df['TransactionType'].dropna().unique(),
    default=df['TransactionType'].dropna().unique()
)

date_range = st.sidebar.date_input(
    "Date Range",
    [df['TransactionDate'].min(), df['TransactionDate'].max()]
)

filtered_df = df[
    (df['Channel'].isin(channel_filter)) &
    (df['TransactionType'].isin(type_filter)) &
    (df['TransactionDate'].between(pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])))
]

# =========================
# 📊 KPI SECTION
# =========================
st.subheader("📊 Key Performance Indicators")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Transactions", len(filtered_df))
col2.metric("Total Amount (₹)", f"{filtered_df['TransactionAmount'].sum():,.0f}")
col3.metric("Avg Transaction", f"{filtered_df['TransactionAmount'].mean():,.2f}")
col4.metric("Unique Customers", filtered_df['AccountID'].nunique())

# =========================
# 🧭 TABS
# =========================
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📈 Trends", "💳 Transactions", "🌍 Demographics",
    "⚠️ Data Quality", "🚨 Suspicious Activity"
])

# =========================
# 📈 TRENDS TAB
# =========================
with tab1:
    st.subheader("📈 Monthly Trends")

    monthly = filtered_df.groupby(filtered_df['TransactionDate'].dt.to_period('M')).agg({
        'TransactionID': 'count',
        'TransactionAmount': 'sum'
    }).reset_index()

    monthly['TransactionDate'] = monthly['TransactionDate'].astype(str)

    fig, ax1 = plt.subplots(figsize=(12,4))
    ax2 = ax1.twinx()

    ax1.bar(monthly['TransactionDate'], monthly['TransactionID'])
    ax2.plot(monthly['TransactionDate'], monthly['TransactionAmount'], marker='o')

    st.pyplot(fig)

# =========================
# 💳 TRANSACTION TAB
# =========================
with tab2:
    st.subheader("💳 Transaction Insights")

    col1, col2 = st.columns(2)

    with col1:
        st.write("### Transaction Type Distribution")
        st.bar_chart(filtered_df['TransactionType'].value_counts())

    with col2:
        st.write("### Channel Usage")
        st.bar_chart(filtered_df['Channel'].value_counts())

    st.write("### Amount Distribution")
    fig, ax = plt.subplots()
    sns.histplot(filtered_df['TransactionAmount'], bins=50, ax=ax)
    st.pyplot(fig)

# =========================
# 🌍 DEMOGRAPHICS TAB
# =========================
with tab3:
    st.subheader("🌍 Customer Insights")

    col1, col2 = st.columns(2)

    with col1:
        st.write("### Gender Distribution")
        st.bar_chart(filtered_df['CustGender'].value_counts())

    with col2:
        st.write("### Occupation")
        st.bar_chart(filtered_df['CustomerOccupation'].value_counts())

    st.write("### Top Locations")
    st.bar_chart(filtered_df['CustLocation'].value_counts().head(10))

# =========================
# ⚠️ DATA QUALITY TAB
# =========================
with tab4:
    st.subheader("⚠️ Data Quality Report")

    missing = filtered_df.isnull().mean() * 100
    missing = missing[missing > 0].sort_values(ascending=False)

    st.write("### Missing Values (%)")
    st.bar_chart(missing)

    st.write("### Duplicate Rows")
    st.write(filtered_df.duplicated().sum())

    st.write("### Invalid Values")
    st.write("TransactionAmount <= 0:", (filtered_df['TransactionAmount'] <= 0).sum())
    st.write("AccountBalance < 0:", (filtered_df['AccountBalance'] < 0).sum())

# =========================
# 🚨 SUSPICIOUS ACTIVITY TAB
# =========================
with tab5:
    st.subheader("🚨 Suspicious Transactions")

    acct_mean = filtered_df.groupby('AccountID')['TransactionAmount'].transform('mean')
    acct_std = filtered_df.groupby('AccountID')['TransactionAmount'].transform('std').fillna(0)

    filtered_df['High_Value'] = (filtered_df['TransactionAmount'] > acct_mean + 3 * acct_std)
    filtered_df['Multi_Login'] = filtered_df['LoginAttempts'] >= 3

    suspicious = filtered_df[(filtered_df['High_Value']) | (filtered_df['Multi_Login'])]

    st.metric("Suspicious Transactions", len(suspicious))

    st.dataframe(suspicious.head(50))