"""Gamma Squeeze Radar - 实时期权数据分析仪表盘 (中文版)

功能:
  - 任意美股期权链实时数据
  - Gamma Exposure (GEX), Gamma Flip, Max Pain
  - Gamma Squeeze 风险评分
  - 卖出看涨期权 (Covered Call) 最优行权价分析
  - 15 / 30 / 60 秒局部自动刷新 (只刷数据, 不刷整页)
"""

import math
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(
    page_title="Gamma Squeeze 雷达",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)


# =============================================================================
# Black-Scholes helpers
# =============================================================================
def norm_pdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)


def norm_cdf(x):
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def bs_d1(S, K, T, r, sigma):
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return 0.0
    return (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))


def bs_gamma(S, K, T, r, sigma):
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return 0.0
    try:
        d1 = bs_d1(S, K, T, r, sigma)
        return norm_pdf(d1) / (S * sigma * math.sqrt(T))
    except (ValueError, ZeroDivisionError):
        return 0.0


def bs_call_delta(S, K, T, r, sigma):
    if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
        return 0.0
    try:
        return norm_cdf(bs_d1(S, K, T, r, sigma))
    except (ValueError, ZeroDivisionError):
        return 0.0


# =============================================================================
# Data fetching (短缓存, 15s)
# =============================================================================
@st.cache_data(ttl=15)
def get_stock_info(ticker):
    tk = yf.Ticker(ticker)
    fi = tk.fast_info
    hist = tk.history(period="5d", interval="1m")

    def _get(obj, *keys):
        for k in keys:
            try:
                v = obj.get(k) if hasattr(obj, "get") else getattr(obj, k, None)
            except Exception:
                v = None
            if v not in (None, 0):
                return v
        return 0

    return {
        "price": float(_get(fi, "last_price", "lastPrice") or 0),
        "prev_close": float(_get(fi, "previous_close", "previousClose") or 0),
        "day_high": float(_get(fi, "day_high", "dayHigh") or 0),
        "day_low": float(_get(fi, "day_low", "dayLow") or 0),
        "volume": int(_get(fi, "last_volume", "lastVolume") or 0),
        "hist": hist,
    }


@st.cache_data(ttl=60)
def get_expirations(ticker):
    return list(yf.Ticker(ticker).options)


@st.cache_data(ttl=15)
def get_option_chain(ticker, expiration):
    chain = yf.Ticker(ticker).option_chain(expiration)
    calls = chain.calls.copy()
    puts = chain.puts.copy()
    calls["type"] = "call"
    puts["type"] = "put"
    return calls, puts


# =============================================================================
# Core analysis
# =============================================================================
def years_to_expiry(expiration):
    exp_dt = datetime.strptime(expiration, "%Y-%m-%d").replace(
        hour=21, tzinfo=timezone.utc
    )
    now = datetime.now(timezone.utc)
    return max((exp_dt - now).total_seconds() / (365.25 * 24 * 3600), 1 / 365 / 24)


def compute_gex(calls, puts, spot, expiration, r=0.045):
    T = years_to_expiry(expiration)
    rows = []
    for df in (calls, puts):
        for _, row in df.iterrows():
            iv = row.get("impliedVolatility", 0) or 0
            if iv <= 0 or iv > 5:
                continue
            gamma = bs_gamma(spot, row["strike"], T, r, iv)
            oi = row.get("openInterest", 0) or 0
            gex = gamma * oi * 100 * spot * spot * 0.01
            rows.append({
                "strike": row["strike"],
                "type": row["type"],
                "oi": oi,
                "volume": row.get("volume", 0) or 0,
                "gex": gex,
            })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    agg = df.pivot_table(
        index="strike", columns="type",
        values=["oi", "volume", "gex"], aggfunc="sum", fill_value=0,
    )
    agg.columns = [f"{b}_{a}" for a, b in agg.columns]
    for col in ["call_oi", "put_oi", "call_volume", "put_volume", "call_gex", "put_gex"]:
        if col not in agg.columns:
            agg[col] = 0
    agg["net_gex"] = agg["call_gex"] - agg["put_gex"]
    agg["total_oi"] = agg["call_oi"] + agg["put_oi"]
    return agg.reset_index().sort_values("strike")


def compute_max_pain(calls, puts):
    strikes = sorted(set(calls["strike"]).union(set(puts["strike"])))
    if not strikes:
        return 0.0
    pain = {}
    for p in strikes:
        c_pain = ((p - calls["strike"]).clip(lower=0) * calls["openInterest"].fillna(0)).sum()
        p_pain = ((puts["strike"] - p).clip(lower=0) * puts["openInterest"].fillna(0)).sum()
        pain[p] = c_pain + p_pain
    return min(pain, key=pain.get)


def find_gamma_flip(gex_df):
    if gex_df.empty:
        return None
    df = gex_df.sort_values("strike").copy()
    df["cum_gex"] = df["net_gex"].cumsum()
    signs = np.sign(df["cum_gex"].values)
    for i in range(1, len(signs)):
        if (signs[i - 1] > 0 >= signs[i]) or (signs[i - 1] < 0 <= signs[i]):
            return float(df.iloc[i]["strike"])
    return None


def gamma_squeeze_score(gex_df, spot, calls, puts):
    if gex_df.empty:
        return {"score": 0, "signals": [], "direction": "未知", "net_gex": 0}
    signals, score = [], 0
    above = gex_df[gex_df["strike"] > spot]
    below = gex_df[gex_df["strike"] < spot]

    tco, tpo = gex_df["call_oi"].sum(), gex_df["put_oi"].sum()
    if tco > 0 and tpo > 0:
        r = tco / tpo
        if r > 1.5:
            score += 15
            signals.append(f"Call/Put OI 比 = {r:.2f} (偏看多)")
        elif r < 0.7:
            score -= 10
            signals.append(f"Call/Put OI 比 = {r:.2f} (偏看空)")
        else:
            signals.append(f"Call/Put OI 比 = {r:.2f} (均衡)")

    cv, pv = calls["volume"].fillna(0).sum(), puts["volume"].fillna(0).sum()
    if pv > 0:
        r = cv / pv
        if r > 2:
            score += 20
            signals.append(f"今日 Call/Put Volume = {r:.2f} (强烈看多, 新开多单)")
        elif r > 1.3:
            score += 10
            signals.append(f"今日 Call/Put Volume = {r:.2f} (偏看多)")
        elif r < 0.6:
            score -= 15
            signals.append(f"今日 Call/Put Volume = {r:.2f} (偏看空)")
        else:
            signals.append(f"今日 Call/Put Volume = {r:.2f}")

    if not above.empty:
        wall = above.loc[above["call_oi"].idxmax()]
        dist = (wall["strike"] - spot) / spot * 100
        if wall["call_oi"] > 1000 and 0 < dist < 3:
            score += 25
            signals.append(
                f"上方 Call Wall ${wall['strike']:.2f} (OI={int(wall['call_oi'])}), "
                f"距现价仅 {dist:.2f}% → 突破可能触发 Dealer 对冲买入"
            )
        elif wall["call_oi"] > 1000 and 3 <= dist < 6:
            score += 10
            signals.append(
                f"上方 Call Wall ${wall['strike']:.2f} (OI={int(wall['call_oi'])}), "
                f"距现价 {dist:.2f}%"
            )

    net = gex_df["net_gex"].sum()
    if net < 0:
        score += 15
        signals.append("Dealer Net GEX < 0 (加速型市场, 涨跌被放大)")
    else:
        signals.append("Dealer Net GEX > 0 (稳定型市场, 波动被抑制)")

    if not above.empty and not below.empty:
        ga = above["call_gex"].abs().sum()
        gb = below["put_gex"].abs().sum()
        if ga > gb * 1.5:
            score += 10
            signals.append("上方 Gamma 远大于下方 → 涨势可自我加速")

    if score >= 50:
        d = "🚀 强烈看多 / Gamma Squeeze 高风险"
    elif score >= 25:
        d = "📈 偏看多 / 关注上方 Call Wall"
    elif score <= -20:
        d = "📉 偏看空 / 关注下方 Put Wall"
    elif score <= -10:
        d = "⚠️ 轻度看空"
    else:
        d = "➡️ 中性 / 区间震荡"

    return {"score": max(-50, min(100, score)), "signals": signals,
            "direction": d, "net_gex": net}


def analyze_covered_calls(calls, spot, expiration, r=0.045):
    """评估每个 OTM Call 行权价的备兑开仓吸引力"""
    if calls.empty:
        return pd.DataFrame()
    T = years_to_expiry(expiration)
    days = max(T * 365.25, 0.01)
    rows = []
    for _, row in calls.iterrows():
        K = row["strike"]
        if K <= spot:
            continue
        iv = row.get("impliedVolatility", 0) or 0
        if iv <= 0 or iv > 5:
            continue
        bid = row.get("bid", 0) or 0
        ask = row.get("ask", 0) or 0
        last = row.get("lastPrice", 0) or 0
        oi = row.get("openInterest", 0) or 0
        vol = row.get("volume", 0) or 0

        if bid > 0 and ask > 0:
            premium = (bid + ask) / 2
        elif last > 0:
            premium = last
        else:
            continue

        delta = bs_call_delta(spot, K, T, r, iv)
        prob_otm = 1 - delta
        yield_pct = premium / spot * 100
        ann = yield_pct * 365 / days
        be = spot - premium
        cap = (K - spot) / spot * 100
        liq = min(1.0, oi / 500)
        score = premium * prob_otm * (0.5 + 0.5 * liq)

        rows.append({
            "行权价": K,
            "权利金": round(premium, 3),
            "bid": bid,
            "ask": ask,
            "IV%": round(iv * 100, 1),
            "Delta": round(delta, 3),
            "不被Call走概率%": round(prob_otm * 100, 1),
            "OI": int(oi),
            "成交量": int(vol),
            "周期收益率%": round(yield_pct, 2),
            "年化收益率%": round(ann, 1),
            "股票保本价": round(be, 2),
            "上涨空间%": round(cap, 2),
            "综合评分": round(score, 3),
        })
    return pd.DataFrame(rows).sort_values("行权价").reset_index(drop=True)


# =============================================================================
# Plots
# =============================================================================
def plot_gex(gex_df, spot, max_pain, gamma_flip, expiration):
    if gex_df.empty:
        return go.Figure()
    colors = ["#26a69a" if x >= 0 else "#ef5350" for x in gex_df["net_gex"]]
    fig = go.Figure()
    fig.add_bar(x=gex_df["strike"], y=gex_df["net_gex"], marker_color=colors,
                name="Net GEX")
    fig.add_vline(x=spot, line_color="yellow", line_width=2,
                  annotation_text=f"现价 ${spot:.2f}")
    fig.add_vline(x=max_pain, line_color="orange", line_dash="dash",
                  annotation_text=f"Max Pain ${max_pain:.2f}")
    if gamma_flip:
        fig.add_vline(x=gamma_flip, line_color="purple", line_dash="dot",
                      annotation_text=f"Gamma Flip ${gamma_flip:.2f}")
    fig.update_layout(title=f"Dealer 净 Gamma 敞口 — 到期 {expiration}",
                      xaxis_title="行权价", yaxis_title="Net GEX",
                      template="plotly_dark", height=450)
    return fig


def plot_oi_volume(gex_df, spot, expiration):
    if gex_df.empty:
        return go.Figure()
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True,
                        subplot_titles=("未平仓合约 (OI)", "今日成交量"),
                        vertical_spacing=0.1)
    fig.add_bar(x=gex_df["strike"], y=gex_df["call_oi"], name="Call OI",
                marker_color="#26a69a", row=1, col=1)
    fig.add_bar(x=gex_df["strike"], y=-gex_df["put_oi"], name="Put OI",
                marker_color="#ef5350", row=1, col=1)
    fig.add_bar(x=gex_df["strike"], y=gex_df["call_volume"], name="Call 成交",
                marker_color="#81c784", row=2, col=1)
    fig.add_bar(x=gex_df["strike"], y=-gex_df["put_volume"], name="Put 成交",
                marker_color="#e57373", row=2, col=1)
    for r in (1, 2):
        fig.add_vline(x=spot, line_color="yellow", line_width=2, row=r, col=1)
    fig.update_layout(template="plotly_dark", height=600, barmode="relative",
                      title=f"OI 与成交量 — 到期 {expiration}")
    return fig


def plot_covered_call(cc_df, spot, expiration):
    if cc_df.empty:
        return go.Figure()
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_bar(x=cc_df["行权价"], y=cc_df["权利金"], name="权利金 ($)",
                marker_color="#42a5f5")
    fig.add_scatter(x=cc_df["行权价"], y=cc_df["不被Call走概率%"],
                    name="不被Call走概率%", yaxis="y2",
                    line=dict(color="#ffb74d", width=2), mode="lines+markers")
    fig.add_scatter(x=cc_df["行权价"], y=cc_df["年化收益率%"],
                    name="年化收益率%", yaxis="y2",
                    line=dict(color="#66bb6a", width=2, dash="dot"),
                    mode="lines+markers")
    fig.add_vline(x=spot, line_color="yellow", line_width=2,
                  annotation_text=f"现价 ${spot:.2f}")
    fig.update_layout(
        title=f"Sell Call 行权价分析 — 到期 {expiration}",
        xaxis_title="行权价", yaxis_title="权利金 ($)",
        yaxis2=dict(title="概率 / 年化收益 (%)", overlaying="y", side="right"),
        template="plotly_dark", height=500,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig


def plot_price(hist, ticker):
    if hist.empty:
        return go.Figure()
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=hist.index, open=hist["Open"], high=hist["High"],
        low=hist["Low"], close=hist["Close"], name=ticker,
    ))
    fig.update_layout(title=f"{ticker} 最近 5 天 1 分钟 K 线",
                      xaxis_rangeslider_visible=False,
                      template="plotly_dark", height=400)
    return fig


# =============================================================================
# 实时数据区 (fragment, 局部刷新)
# =============================================================================
def render_live_section(ticker, expiration, strike_range, risk_free_rate):
    """这一部分会被 fragment 独立刷新, 不会整页重载."""
    try:
        info = get_stock_info(ticker)
        calls, puts = get_option_chain(ticker, expiration)
    except Exception as e:
        st.error(f"数据抓取失败: {e}")
        return

    spot = info["price"]
    if spot <= 0:
        st.error("无法获取实时股价")
        return

    lo = spot * (1 - strike_range / 100)
    hi = spot * (1 + strike_range / 100)
    calls_f = calls[(calls["strike"] >= lo) & (calls["strike"] <= hi)]
    puts_f = puts[(puts["strike"] >= lo) & (puts["strike"] <= hi)]

    # 顶部关键指标卡
    c1, c2, c3, c4, c5 = st.columns(5)
    change = spot - info["prev_close"]
    change_pct = (change / info["prev_close"] * 100) if info["prev_close"] else 0
    c1.metric(f"{ticker} 现价", f"${spot:.2f}",
              f"{change:+.2f} ({change_pct:+.2f}%)")
    c2.metric("今日最高", f"${info['day_high']:.2f}")
    c3.metric("今日最低", f"${info['day_low']:.2f}")
    max_pain = compute_max_pain(calls, puts)
    c4.metric("Max Pain", f"${max_pain:.2f}",
              f"{(max_pain - spot) / spot * 100:+.2f}%")
    gex_df = compute_gex(calls_f, puts_f, spot, expiration, r=risk_free_rate)
    gamma_flip = find_gamma_flip(gex_df)
    c5.metric("Gamma Flip",
              f"${gamma_flip:.2f}" if gamma_flip else "N/A",
              f"{(gamma_flip - spot) / spot * 100:+.2f}%" if gamma_flip else "")

    # Squeeze 评分
    st.divider()
    st.subheader("🎯 Gamma Squeeze 风险评估")
    analysis = gamma_squeeze_score(gex_df, spot, calls_f, puts_f)
    col_a, col_b = st.columns([1, 2])
    with col_a:
        score = analysis["score"]
        icon = "🔴" if score >= 50 else ("🟡" if score >= 25 else "🟢")
        st.metric(f"{icon} 综合评分", f"{score} / 100")
        st.markdown(f"### {analysis['direction']}")
        st.caption(f"Dealer Net GEX 总和: {analysis['net_gex']:,.0f}")
    with col_b:
        st.markdown("**信号明细:**")
        for s in analysis["signals"]:
            st.write(f"- {s}")

    # 各 tab
    st.divider()
    tab_cc, tab_gex, tab_oi, tab_px, tab_raw = st.tabs([
        "💰 Sell Call (备兑)", "📊 GEX 分布", "📉 OI / 成交量",
        "💹 价格走势", "📋 原始期权链",
    ])

    with tab_cc:
        st.markdown(f"### 卖出看涨期权策略 (Covered Call) — 到期 {expiration}")
        st.caption(
            "适用场景: 持有 100 股, 卖出虚值 Call 收权利金. "
            "目标 = 收最多权利金 + 避免被 Call 走 (行权价 > 到期收盘价)."
        )
        cc_df = analyze_covered_calls(calls_f, spot, expiration, r=risk_free_rate)
        if cc_df.empty:
            st.warning("没有有效的 OTM Call 数据")
        else:
            ranked = cc_df.sort_values("综合评分", ascending=False).head(5).reset_index(drop=True)
            st.markdown("#### 🏆 Top 5 行权价 (按风险调整后权利金)")
            st.caption(
                "**评分 = 权利金 × 不被Call走概率 × 流动性** — "
                "既要收得多, 又要不容易被 Call 走, 还要挂单活跃."
            )
            cols = st.columns(min(3, len(ranked)))
            for i, col in enumerate(cols):
                if i >= len(ranked):
                    break
                r = ranked.iloc[i]
                with col:
                    st.metric(f"#{i+1} 行权价 ${r['行权价']:.2f}",
                              f"${r['权利金']:.2f} 权利金",
                              f"+{r['上涨空间%']:.1f}% 距现价")
                    st.caption(
                        f"**不被 Call 走: {r['不被Call走概率%']:.1f}%**  |  "
                        f"Δ: {r['Delta']:.2f}  |  IV: {r['IV%']:.0f}%"
                    )
                    st.caption(
                        f"年化: **{r['年化收益率%']:.1f}%**  |  OI: {int(r['OI'])}"
                    )

            st.markdown("#### 💡 推荐")
            days = max(int(years_to_expiry(expiration) * 365), 1)
            safe = cc_df[cc_df["不被Call走概率%"] >= 75].sort_values("权利金", ascending=False)
            aggr = cc_df[(cc_df["不被Call走概率%"] >= 60) & (cc_df["不被Call走概率%"] < 75)].sort_values("权利金", ascending=False)
            if not safe.empty:
                r = safe.iloc[0]
                st.success(
                    f"**🛡️ 保守派 (约 {r['不被Call走概率%']:.0f}% 不被 Call 走):** "
                    f"卖出 ${r['行权价']:.2f} Call, 每股收约 ${r['权利金']:.2f} → "
                    f"{days} 天收益 {r['周期收益率%']:.2f}% "
                    f"(年化 {r['年化收益率%']:.1f}%)"
                )
            if not aggr.empty:
                r = aggr.iloc[0]
                st.info(
                    f"**⚔️ 激进派 (约 {100 - r['不被Call走概率%']:.0f}% 被 Call 走风险):** "
                    f"卖出 ${r['行权价']:.2f} Call, 每股收约 ${r['权利金']:.2f} → "
                    f"收益 {r['周期收益率%']:.2f}% (年化 {r['年化收益率%']:.1f}%). "
                    f"若股价超过 ${r['行权价']:.2f}, 股票会被 Call 走 (上涨空间封顶 +{r['上涨空间%']:.1f}%)."
                )

            st.plotly_chart(plot_covered_call(cc_df, spot, expiration),
                            use_container_width=True)
            with st.expander("📊 所有行权价明细"):
                st.dataframe(cc_df, use_container_width=True, hide_index=True)
            st.markdown("#### 🧱 Call Walls (潜在阻力位)")
            walls = cc_df.nlargest(3, "OI")[["行权价", "OI", "权利金", "不被Call走概率%"]]
            st.table(walls.reset_index(drop=True))

    with tab_gex:
        st.plotly_chart(plot_gex(gex_df, spot, max_pain, gamma_flip, expiration),
                        use_container_width=True)
        st.caption("🟢 绿色 = Dealer 正 Gamma (波动被抑制)  |  "
                   "🔴 红色 = 负 Gamma (波动被放大, Squeeze 高发)")

    with tab_oi:
        st.plotly_chart(plot_oi_volume(gex_df, spot, expiration),
                        use_container_width=True)
        st.caption("OI 是上一交易日收盘 (OCC 每日盘前更新), 成交量是今日实时")

    with tab_px:
        st.plotly_chart(plot_price(info["hist"], ticker),
                        use_container_width=True)

    with tab_raw:
        sub1, sub2 = st.tabs(["Calls (看涨)", "Puts (看跌)"])
        cols_raw = ["strike", "lastPrice", "bid", "ask", "volume",
                    "openInterest", "impliedVolatility", "inTheMoney"]
        with sub1:
            st.dataframe(
                calls_f[[c for c in cols_raw if c in calls_f.columns]]
                .sort_values("strike").reset_index(drop=True),
                use_container_width=True,
            )
        with sub2:
            st.dataframe(
                puts_f[[c for c in cols_raw if c in puts_f.columns]]
                .sort_values("strike").reset_index(drop=True),
                use_container_width=True,
            )

    st.caption(
        f"⏱️ 数据更新时间: {datetime.now().strftime('%H:%M:%S')}  |  "
        "数据源: Yahoo Finance (~15 分钟延迟, OI 为昨收)  |  "
        "仅供研究参考, 不构成投资建议"
    )


# =============================================================================
# Main UI
# =============================================================================
def main():
    st.title("📈 Gamma Squeeze 雷达")
    st.caption("实时期权数据 · GEX 分析 · Sell Call 最优行权价 · 价格方向预判")

    with st.sidebar:
        st.header("⚙️ 设置")
        ticker = st.text_input("股票代码", value="NVDA").upper().strip()
        if not ticker:
            st.stop()

        try:
            expirations = get_expirations(ticker)
        except Exception as e:
            st.error(f"加载到期日失败: {e}")
            st.stop()
        if not expirations:
            st.error(f"{ticker} 没有期权数据")
            st.stop()

        expiration = st.selectbox("到期日", expirations, index=0)
        strike_range = st.slider("显示范围 (现价 ± %)", 2, 50, 15, 1)
        risk_free_rate = st.number_input("无风险利率", 0.0, 0.15, 0.045,
                                         0.005, format="%.3f")

        st.divider()
        refresh_opt = st.selectbox(
            "🔄 自动刷新",
            ["关闭", "15 秒", "30 秒", "60 秒"],
            index=1,
            help="只刷新数据部分, 不刷新整个页面. Yahoo 有频率限制, 15 秒是实用下限.",
        )

        st.divider()
        with st.expander("📚 指标速查"):
            st.write("**GEX** — Dealer 对冲敞口. >0 抑制波动, <0 放大波动.")
            st.write("**Max Pain** — 到期日股价的磁吸点位.")
            st.write("**Gamma Flip** — Dealer 累积 Gamma 变号点.")
            st.write("**Call/Put Wall** — 最大 OI 堆积处 (阻力/支撑).")
            st.write("**Covered Call** — 持 100 股卖 1 个虚值 Call 收权利金.")

    # 用 fragment 让数据区独立自动刷新 (只刷这部分, 不刷整页)
    refresh_map = {"关闭": None, "15 秒": "15s", "30 秒": "30s", "60 秒": "60s"}
    run_every = refresh_map.get(refresh_opt)

    if run_every:
        @st.fragment(run_every=run_every)
        def _live():
            render_live_section(ticker, expiration, strike_range, risk_free_rate)
        _live()
        st.caption(f"🔄 数据区每 {refresh_opt} 自动刷新 (侧边栏和页面不动)")
    else:
        render_live_section(ticker, expiration, strike_range, risk_free_rate)


if __name__ == "__main__":
    main()
