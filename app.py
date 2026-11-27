
import streamlit as st
import yfinance as yf
import pandas as pd
import urllib.request
import io

st.set_page_config(page_title="日本株スクリーナー")
st.title("📈 日本株スクリーナー")
st.caption("株価データの分析・学習用")

st.write("検索対象：TOPIX100")
st.write("判定期間：10営業日")
st.write("200日線乖離率：2〜5%")

if st.button("🔍 スクリーニング開始"):
    with st.spinner("データ取得中..."):
        url = "https://www.jpx.co.jp/markets/statistics-equities/misc/tvdivq0000001vg2-att/data_j.xlsx"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        jp = pd.read_excel(io.BytesIO(urllib.request.urlopen(req).read()), dtype=str)
        jp = jp[jp["規模区分"].isin(["TOPIX Core30", "TOPIX Large70"])]
        names = dict(zip(jp["コード"], jp["銘柄名"]))
        data = yf.download([f"{c}.T" for c in names], period="2y", group_by="ticker", auto_adjust=False, progress=False)
        res = []
        failed = 0
        for c, name in names.items():
            try:
                df = data[f"{c}.T"].dropna()
                if len(df) < 210:
                    failed += 1
                    continue
                cl = df["Close"]
                op = df["Open"]
                m25 = cl.rolling(25).mean()
                m75 = cl.rolling(75).mean()
                m200 = cl.rolling(200).mean()
                dev = (cl.iloc[-1] / m200.iloc[-1] - 1) * 100
                flags = {
                    "位置": bool(cl.iloc[-1] > m25.iloc[-1] > m200.iloc[-1] and m75.iloc[-1] > m200.iloc[-1]),
                    "乖離": bool(2 <= dev <= 5),
                    "2連陽": bool(cl.iloc[-1] > op.iloc[-1] and cl.iloc[-2] > op.iloc[-2]),
                    "上抜け": bool(all(((m > m200) & (m.shift(1) <= m200.shift(1))).tail(10).any() for m in (m25, m75)))
                }
                res.append({"コード": c, "銘柄": name, "終値": round(float(cl.iloc[-1]), 1), "乖離率": round(float(dev), 2), **flags})
            except Exception:
                failed += 1
        st.write(f"取得成功：{len(res)}銘柄")
        st.write(f"取得失敗・不足：{failed}銘柄")
        if res:
            st.dataframe(pd.DataFrame(res))
        else:
            st.warning("データを取得できませんでした。")
