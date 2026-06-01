# webapp.py - FINAL FIX (Provider filter + HTML render)

import streamlit as st
import joblib
import numpy as np
import pandas as pd
import streamlit.components.v1 as components

st.set_page_config(page_title="Cloud Recommender Pro", layout="wide")

# ===== CSS =====
st.markdown("""
    <style>

        /* ===== TEXT SIZE ===== */
        h1 { font-size: 40px !important; }
        h2 { font-size: 30px !important; }
        h3 { font-size: 24px !important; }
        label, span, p { font-size: 18px !important; }

        /* ===== SELECTBOX LAYOUT ===== */
        .filter-container {
            display: flex;
            justify-content: space-between;
            gap: 20px;
            margin-bottom: 20px;
        }
        .filter-box {
            flex: 1;
            padding: 15px;
            border: 2px solid #e5e7eb;
            border-radius: 12px;
            background: #fffbe6;
        }

        /* ===== BUTTON ===== */
        .stButton>button {
            background-color: #facc15 !important;
            color: black !important;
            border-radius: 10px;
            padding: 12px 22px !important;
            font-size: 18px !important;
            font-weight: bold;
            border: 2px solid #eab308;
        }
        .stButton>button:hover { background-color: #ffe066 !important; }

        /* ===== RESULT BOX ===== */
        .result-box {
            padding: 25px;
            border: 2px solid #d1d5db;
            border-radius: 18px;
            margin: 18px 0;
            background: #fefce8;
            font-size: 18px !important;
        }
    </style>
""", unsafe_allow_html=True)

# ===== HEADER =====
st.markdown("""
    <h1 style='text-align: center;'>Cloud Pricing Recommender Pro</h1>
    <h3 style='text-align: center; color: #6b7280;'>Top 5 gói VM rẻ nhất • AWS • Azure • GCP</h3>
    <hr style='border-color: #3b82f6;'>
""", unsafe_allow_html=True)

# ===== LOAD MODEL =====
@st.cache_resource
def load_all():
    return (
        joblib.load('knn_model.pkl'),
        joblib.load('scaler.pkl'),
        joblib.load('imputer.pkl'),
        joblib.load('processed_data.pkl'),
        joblib.load('encoders.pkl'),
        joblib.load('features.pkl')
    )

model, scaler, imputer, df, encoders, feature_cols = load_all()

# ===== SAFE ENCODE =====
def safe_encode(le, value):
    if value in le.classes_:
        return le.transform([value])[0]
    return le.transform(['unknown'])[0]

# ===== INPUT =====
col1, col2 = st.columns(2)
vcpu = col1.slider("Số vCPU cần", 1, 256, 16, 4)
memory = col2.slider("RAM cần (GB)", 1, 4096, 64, 16)

region = st.selectbox("Khu vực triển khai", sorted(df['region'].dropna().unique()))
provider = st.selectbox("Nhà cung cấp", ["Tất cả"] + sorted(df['provider'].dropna().unique()))
price_type = st.selectbox("Loại giá", ["Tất cả"] + sorted(df['price_type'].dropna().unique()))

max_budget = st.slider("Ngân sách tối đa/giờ (USD)", 0.0, 50.0, 5.0, 0.5)
need_gpu = st.checkbox("Cần GPU (AI/ML, HPC)", value=False)
show_free = st.checkbox("Hiển thị cả gói FREE", value=True)

# ===== BUTTON =====
if st.button("TÌM TOP 5 GÓI PHÙ HỢP NHẤT", use_container_width=True):

    with st.spinner("Đang tính toán..."):

        input_dict = {
            'vcpu': vcpu,
            'memory': memory,
            'network_speed_gbps': np.nan,
            'has_gpu': 1.0 if need_gpu else 0.0,
            'provider_encoded': safe_encode(encoders['provider'], provider) if provider != "Tất cả" else safe_encode(encoders['provider'], 'unknown'),
            'region_encoded': safe_encode(encoders['region'], region),
            'price_type_encoded': safe_encode(encoders['price_type'], price_type) if price_type != "Tất cả" else safe_encode(encoders['price_type'], 'unknown'),
        }

        input_df = pd.DataFrame([input_dict])[feature_cols]
        input_scaled = scaler.transform(imputer.transform(input_df))

        # ===== LẤY KNN =====
        distances, indices = model.kneighbors(input_scaled)
        candidates = df.iloc[indices[0]].copy()

        # ===== FIX 1: LỌC THEO PROVIDER =====
        if provider != "Tất cả":
            candidates = candidates[candidates['provider'] == provider]

        # ===== LỌC PRICE-TYPE =====
        if price_type != "Tất cả":
            candidates = candidates[candidates['price_type'] == price_type]

        # ===== NGÂN SÁCH =====
        if not show_free:
            candidates = candidates[candidates['price_hourly'] > 0]

        candidates = candidates[candidates['price_hourly'] <= max_budget]

        if len(candidates) == 0:
            st.error("Không tìm thấy gói phù hợp!")
            st.stop()

        # ===== TOP 5 =====
        top5 = candidates.nsmallest(5, 'price_hourly')

        st.success(f"Tìm thấy {len(candidates)} gói phù hợp — Hiển thị Top 5")

        # ===== FIX 2: HTML RENDER =====
        for i, (_, row) in enumerate(top5.iterrows(), 1):

            price = "FREE" if row['is_free'] else f"${row['price_hourly']:.5f}/giờ"
            icon = "🟢" if row['is_free'] else "🟠"
            desc = str(row['product_description']) if pd.notna(row['product_description']) else "Không có mô tả"
            short_desc = desc[:180] + "..." if len(desc) > 180 else desc

            html_block = f"""
            <div class='result-box'>
                <h2>{icon} TOP {i} • {row['provider']}</h2>
                <h4 style="font-style: italic; font-weight: normal;">
                    {row.get('instance_type', row.get('product_name', 'Instance'))}
                </h4>

                <p><b>Service:</b> {row.get('service_name', 'Không có thông tin')}</p>


                <p><b>Loại giá:</b> 
                    <span style='background:#e2e8f0; padding:4px 8px; border-radius:6px;'>
                        {row['price_type']}
                    </span>
                </p>

                <p><b>Mô tả:</b> {short_desc}</p>

                <div style="display:flex; justify-content:space-between;">
                    <div>
                        <b>Giá/giờ:</b> {price}<br>
                        <b>Cost/vCPU:</b> ${row['cost_per_vcpu']:.6f}<br>
                        <b>Cost/GB RAM:</b> ${row['cost_per_ram']:.6f}
                    </div>

                    <div style="text-align:right;">
                        <b>Cấu hình:</b><br>
                        {vcpu} vCPU • {memory} GB RAM<br>
                        {row['region']}<br>
                        OS: {row.get('os_license', 'N/A')}
                    </div>
                </div>

                {f"<p style='color:green; font-weight:bold;'>GPU: {row['GPU_Type']}</p>" if row['has_gpu'] else ""}
            </div>
            """

            components.html(html_block, height=250)

        st.balloons()

# ===== FOOTER =====
st.markdown("<br><hr>", unsafe_allow_html=True)
st.caption("Đề án TH2 – Nhóm 5 – Cloud Recommender – 132.539 cấu hình")
