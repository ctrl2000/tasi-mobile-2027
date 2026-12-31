import streamlit as st
import yfinance as yf
import pandas as pd
import os

st.set_page_config(page_title="TASI Mobile 2027", page_icon="📈", layout="wide")
st.markdown('''<style>
body, .stApp { direction: rtl; text-align: right; font-family: Tahoma, Arial, sans-serif; }
div[data-testid="stMetricValue"] { direction: ltr; text-align: right; }
</style>''', unsafe_allow_html=True)

st.title("📈 منصة تاسي الذكية — نسخة الجوال والآيباد (2027)")

DEFAULT_STOCKS = {
    "6020": "جاكو", "4323": "سمو", "1301": "أسلاك", "4061": "أنعام القابضة",
    "2286": "المطاحن الرابعة", "2283": "المطاحن الأولى", "4193": "نايس ون",
    "4018": "الموسى الصحية", "4084": "دراية المالية", "4326": "مسار",
    "4325": "أم القرى", "1120": "الراجحي", "2222": "أرامكو", "2010": "سابك",
    "7010": "اس تي سي", "1180": "الأهلي", "4003": "إكسترا", "4260": "بدجت",
    "4030": "البحري", "2280": "المراعي", "1830": "لجام", "4190": "جرير"
}

def fetch_stock(sym, name=""):
    try:
        tk = yf.Ticker(f"{sym}.SR")
        h_raw = tk.history(period="3mo")
        if len(h_raw) >= 1 and (pd.isna(h_raw["Close"].iloc[-1]) or float(h_raw["Close"].iloc[-1] or 0) <= 0):
            m5 = tk.history(period="2d", interval="5m").dropna(subset=["Close"])
            if len(m5) >= 1:
                t_m5 = m5[m5.index.date == m5.index[-1].date()]
                if len(t_m5) >= 1:
                    idx = h_raw.index[-1]
                    h_raw.loc[idx, "Close"] = float(t_m5["Close"].iloc[-1])
                    h_raw.loc[idx, "High"] = float(t_m5["High"].max())
                    h_raw.loc[idx, "Low"] = float(t_m5["Low"].min())
                    h_raw.loc[idx, "Volume"] = float(t_m5["Volume"].sum())
        h = h_raw.dropna(subset=["Close"])
        if len(h) < 15:
            return None
        p = float(h["Close"].iloc[-1])
        prev = float(h["Close"].iloc[-2])
        chg = ((p - prev) / prev) * 100.0
        vol = float(h["Volume"].iloc[-1])
        avg_vol = float(h["Volume"].iloc[-21:-1].mean()) if len(h) >= 21 else float(h["Volume"].iloc[:-1].mean())
        rvol = vol / avg_vol if avg_vol > 0 else 1.0
        sar = p * vol
        tr = pd.concat([h["High"] - h["Low"], (h["High"] - h["Close"].shift()).abs(), (h["Low"] - h["Close"].shift()).abs()], axis=1).max(axis=1)
        atr = float(tr.rolling(14).mean().iloc[-1])
        vwap_est = float((h["High"].iloc[-1] + h["Low"].iloc[-1] + p) / 3.0)
        above_vwap = p >= vwap_est
        raw_st = p - 1.5 * atr if atr > 0 else p * 0.97
        raw_tg = p + 2.5 * atr if atr > 0 else p * 1.06
        st_p = round(max(p * 0.95, min(p * 0.975, raw_st)), 2)
        tg_p = round(max(p * 1.045, min(p * 1.10, raw_tg)), 2)
        tag = "⏳ متابعة"
        rank = 1
        if 1.8 <= chg <= 4.2 and rvol >= 2.8 and sar >= 2_000_000 and above_vwap:
            tag = "🎯 بداية انطلاقة"
            rank = 4
        elif chg >= 1.5 and rvol >= 1.6 and sar >= 2_000_000 and above_vwap:
            tag = "🟢 دخول إيجابي"
            rank = 3
        elif chg > 0 and above_vwap:
            tag = "🟡 إيجابي"
            rank = 2
        return {"الترتيب": rank, "الرمز": sym, "الشركة": name or sym, "السعر": round(p, 2),
                "التغير %": round(chg, 2), "السيولة النسبية": round(rvol, 2),
                "السيولة (مليون)": round(sar / 1e6, 2), "الهدف": tg_p, "الوقف": st_p, "القرار": tag}
    except Exception:
        return None

tab1, tab2, tab3 = st.tabs(["🎯 رادار القنص والماسح", "🧮 حاسبة التمركز", "⭐ خطة الغد المحفوظة"])

with tab1:
    custom_syms = st.text_input("رموز إضافية للمسح (مفصولة بمسافة):", value="")
    if st.button("🔄 تشغيل المسح الحي الآن", use_container_width=True):
        scan_map = dict(DEFAULT_STOCKS)
        for s in custom_syms.split():
            if s.isdigit():
                scan_map[s] = scan_map.get(s, s)
        res = []
        prog = st.progress(0)
        items = list(scan_map.items())
        for i, (sym, nm) in enumerate(items):
            r = fetch_stock(sym, nm)
            if r:
                res.append(r)
            prog.progress((i + 1) / len(items))
        if res:
            df = pd.DataFrame(res).sort_values(by=["الترتيب", "السيولة النسبية", "التغير %"], ascending=False).drop(columns=["الترتيب"])
            st.dataframe(df, use_container_width=True, hide_index=True)

with tab2:
    c1, c2, c3 = st.columns(3)
    sym_in = c1.text_input("رمز السهم:", value="6020")
    cap_in = c2.number_input("إجمالي رأس المال (ريال):", value=50000.0, step=5000.0)
    risk_in = c3.number_input("المخاطرة المسموحة (%):", value=1.5, step=0.25)
    if st.button("فحص وحساب التمركز", use_container_width=True):
        info = fetch_stock(sym_in.strip(), DEFAULT_STOCKS.get(sym_in.strip(), sym_in.strip()))
        if info:
            max_loss = cap_in * (risk_in / 100.0)
            risk_per_share = max(0.05, info["السعر"] - info["الوقف"])
            qty = int(max_loss / risk_per_share)
            st.success(f"**{info['الشركة']} ({info['الرمز']})** — {info['القرار']}")
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("السعر الحالي", f"{info['السعر']}")
            m2.metric("الهدف", f"{info['الهدف']}")
            m3.metric("الوقف (ATR)", f"{info['الوقف']}")
            m4.metric("الكمية الإجمالية", f"{qty} سهم")
            st.info(f"التقسيم المقترح: **{qty // 2} سهم** دفعة أولى الآن @ **{info['السعر']}** + **{qty - (qty // 2)} سهم** عند الدعم.")
        else:
            st.warning("تعذر جلب بيانات الرمز حالياً.")

with tab3:
    if os.path.exists("signals_audit.csv"):
        df_plan = pd.read_csv("signals_audit.csv")
        st.dataframe(df_plan.tail(15), use_container_width=True, hide_index=True)
    else:
        st.info("لا يوجد ملف خطة محفوظ بعد.")
