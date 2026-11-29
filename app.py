"""Streamlit 주식 데이터 분석기"""

import warnings
from datetime import timedelta

# macOS 시스템 Python(LibreSSL) + urllib3 v2 호환성 경고 숨김
warnings.filterwarnings("ignore", message="urllib3 v2 only supports OpenSSL*")

import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="주식 데이터 분석기", layout="wide")
st.title("주식 데이터 분석기")

PERIOD_DAYS = {
    "1개월": 30,
    "3개월": 90,
    "6개월": 180,
    "1년": 365,
}

COMPARE_COLORS = [
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
    "#e377c2",
    "#7f7f7f",
]

MAX_COMPARE_SYMBOLS = 5

# (표시명, 종목코드, 검색 별칭들) — Yahoo는 한글 검색을 거부해서 로컬 사전을 우선 사용
NAME_TICKER_CATALOG = [
    ("삼성전자", "005930.KS", ["삼성", "samsung", "samsung electronics"]),
    ("SK하이닉스", "000660.KS", ["하이닉스", "sk하이닉스", "hynix", "sk hynix"]),
    ("LG에너지솔루션", "373220.KS", ["엘지엔솔", "lg엔솔", "lg energy"]),
    ("삼성바이오로직스", "207940.KS", ["삼바", "samsung biologics"]),
    ("현대차", "005380.KS", ["현대자동차", "hyundai", "hyundai motor"]),
    ("기아", "000270.KS", ["기아차", "kia"]),
    ("셀트리온", "068270.KS", ["celltrion"]),
    ("네이버", "035420.KS", ["naver"]),
    ("카카오", "035720.KS", ["kakao"]),
    ("삼성SDI", "006400.KS", ["삼성sdi", "samsung sdi"]),
    ("LG화학", "051910.KS", ["엘지화학", "lg chem", "lg chemical"]),
    ("포스코홀딩스", "005490.KS", ["포스코", "posco"]),
    ("KB금융", "105560.KS", ["kb", "kb financial"]),
    ("신한지주", "055550.KS", ["신한", "shinhan"]),
    ("삼성물산", "028260.KS", ["samsung c&t"]),
    ("현대모비스", "012330.KS", ["모비스", "mobis"]),
    ("카카오뱅크", "323410.KS", ["카뱅", "kakao bank"]),
    ("크래프톤", "259960.KS", ["krafton"]),
    ("한화에어로스페이스", "012450.KS", ["한화에어로", "hanwha aerospace"]),
    ("LG전자", "066570.KS", ["엘지전자", "lg electronics"]),
    ("삼성전기", "009150.KS", ["samsung electro"]),
    ("KT&G", "033780.KS", ["케이티앤지", "ktng"]),
    ("아모레퍼시픽", "090430.KS", ["아모레", "amorepacific"]),
    ("애플", "AAPL", ["apple"]),
    ("테슬라", "TSLA", ["tesla"]),
    ("엔비디아", "NVDA", ["nvidia"]),
    ("마이크로소프트", "MSFT", ["microsoft", "ms"]),
    ("구글", "GOOGL", ["google", "alphabet", "알파벳"]),
    ("아마존", "AMZN", ["amazon"]),
    ("메타", "META", ["meta", "facebook", "페이스북"]),
]

# 한글/별칭 → Yahoo 영문 검색어
ALIAS_TO_YAHOO_QUERY = {
    "삼성전자": "samsung electronics",
    "삼성": "samsung electronics",
    "하이닉스": "SK hynix",
    "sk하이닉스": "SK hynix",
    "엘지엔솔": "LG energy solution",
    "lg엔솔": "LG energy solution",
    "lg에너지솔루션": "LG energy solution",
    "삼바": "samsung biologics",
    "삼성바이오로직스": "samsung biologics",
    "애플": "apple",
    "테슬라": "tesla",
    "엔비디아": "nvidia",
    "마이크로소프트": "microsoft",
    "구글": "google",
    "알파벳": "alphabet",
    "아마존": "amazon",
    "메타": "meta",
    "페이스북": "meta",
    "네이버": "naver",
    "카카오": "kakao",
    "현대차": "hyundai motor",
    "현대자동차": "hyundai motor",
    "기아": "kia",
    "셀트리온": "celltrion",
    "포스코": "posco",
    "포스코홀딩스": "posco holdings",
}


def parse_symbols(raw: str) -> list[str]:
    return [s.strip() for s in raw.replace("，", ",").split(",") if s.strip()]


def currency_label(currency: str) -> str:
    if currency == "KRW":
        return "원"
    if currency == "USD":
        return "USD ($)"
    return currency or "가격"


def format_money(value, currency: str, signed: bool = False) -> str:
    """통화 단위가 포함된 금액 문자열."""
    if not isinstance(value, (int, float)):
        return str(value)
    sign = "+" if signed and value > 0 else ""
    if currency == "KRW":
        return f"{sign}{value:,.0f}원"
    if currency == "USD":
        return f"{sign}${value:,.2f}"
    code = f" {currency}" if currency else ""
    return f"{sign}{value:,.2f}{code}"


def money_hover(currency: str, label: str = "가격") -> str:
    if currency == "KRW":
        return f"{label}: %{{y:,.0f}}원"
    if currency == "USD":
        return f"{label}: $%{{y:,.2f}}"
    suffix = f" {currency}" if currency else ""
    return f"{label}: %{{y:,.2f}}{suffix}"


def _has_hangul(text: str) -> bool:
    return any("가" <= ch <= "힣" for ch in text)


def _normalize(text: str) -> str:
    return text.lower().replace(" ", "").replace("&", "")


def search_tickers(query: str) -> list[dict]:
    """회사명/코드 검색. 쉼표로 여러 검색어 가능. 한글은 로컬 사전 + 영문 변환 검색."""
    parts = [p.strip() for p in query.replace("，", ",").split(",") if p.strip()]
    if not parts:
        return []

    results: list[dict] = []
    seen = set()

    def add_result(symbol: str, name: str, exchange: str = "", priority: int = 1):
        if not symbol or symbol in seen:
            return
        seen.add(symbol)
        results.append(
            {
                "symbol": symbol,
                "name": name or symbol,
                "exchange": exchange,
                "priority": priority,
            }
        )

    yahoo_queries: list[str] = []

    for part in parts:
        q_norm = _normalize(part)

        # 1) 로컬 사전 매칭 (한글 검색의 핵심)
        for display_name, symbol, aliases in NAME_TICKER_CATALOG:
            alias_norms = [_normalize(display_name), _normalize(symbol)] + [
                _normalize(a) for a in aliases
            ]
            if any(q_norm in alias or alias in q_norm for alias in alias_norms if q_norm):
                add_result(symbol, display_name, "한국/주요종목", priority=0)

        # 2) Yahoo용 영문 쿼리 구성 (한글은 Yahoo에 보내지 않음)
        if _has_hangul(part):
            mapped = ALIAS_TO_YAHOO_QUERY.get(q_norm)
            if not mapped:
                for kor, eng in ALIAS_TO_YAHOO_QUERY.items():
                    if _normalize(kor) in q_norm or q_norm in _normalize(kor):
                        mapped = eng
                        break
            if mapped:
                yahoo_queries.append(mapped)
        else:
            yahoo_queries.append(part)

    for sq in list(dict.fromkeys(yahoo_queries)):
        try:
            search = yf.Search(
                sq,
                max_results=10,
                news_count=0,
                lists_count=0,
                enable_fuzzy_query=True,
            )
            for quote in search.quotes or []:
                if quote.get("quoteType") not in ("EQUITY", "ETF"):
                    continue
                symbol = quote.get("symbol", "")
                name = quote.get("longname") or quote.get("shortname") or symbol
                exchange = quote.get("exchDisp") or quote.get("exchange") or ""
                priority = 0 if symbol.endswith((".KS", ".KQ")) else 1
                add_result(symbol, name, exchange, priority=priority)
        except Exception:
            continue

    results.sort(key=lambda x: (x["priority"], x["symbol"]))
    return results


def _apply_selected_tickers():
    """버튼 콜백: 위젯 렌더 전에 ticker_input을 갱신해야 Streamlit에 반영됨."""
    labels = st.session_state.get("search_multiselect", [])
    options_map = st.session_state.get("search_options_map", {})
    selected = [options_map[label] for label in labels if label in options_map]
    if not selected:
        st.session_state["ticker_apply_msg"] = ("warning", "종목을 하나 이상 선택해주세요.")
        return

    mode = st.session_state.get("ticker_apply_mode", "추가")
    if mode == "교체":
        merged = list(dict.fromkeys(selected))
    else:
        existing = parse_symbols(st.session_state.get("ticker_input", ""))
        merged = list(dict.fromkeys(existing + selected))

    st.session_state["ticker_input"] = ", ".join(merged)
    st.session_state["search_multiselect"] = []
    st.session_state["ticker_apply_msg"] = (
        "success",
        f"종목 코드에 반영했습니다: {st.session_state['ticker_input']}",
    )


if "ticker_input" not in st.session_state:
    st.session_state["ticker_input"] = "005930.KS"

st.subheader("종목 검색")
st.caption("회사명을 입력하세요. 여러 회사는 쉼표로 구분 (예: 삼성전자, 애플)")

with st.form("company_search_form", clear_on_submit=False):
    company_query = st.text_input(
        "회사명 검색",
        placeholder="예: 삼성전자, 애플, samsung",
        label_visibility="collapsed",
    )
    do_search = st.form_submit_button("검색")

if do_search:
    if not company_query.strip():
        st.warning("검색어를 입력해주세요.")
    else:
        with st.spinner("종목을 검색하는 중..."):
            st.session_state["search_results"] = search_tickers(company_query)
            st.session_state["search_multiselect"] = []

search_results = st.session_state.get("search_results", [])
if search_results:
    options = {
        f"{item['name']} ({item['symbol']})"
        + (f" · {item['exchange']}" if item["exchange"] else ""): item["symbol"]
        for item in search_results
    }
    st.session_state["search_options_map"] = options

    st.multiselect(
        "검색 결과에서 종목 선택 (여러 개 가능)",
        options=list(options.keys()),
        key="search_multiselect",
        help="여러 개를 고른 뒤 아래 버튼으로 종목 코드에 반영하세요.",
    )
    st.radio(
        "반영 방식",
        ["추가", "교체"],
        horizontal=True,
        key="ticker_apply_mode",
        help="추가: 기존 코드 뒤에 붙임 / 교체: 선택한 종목만 넣음",
    )
    apply_col, clear_col = st.columns(2)
    with apply_col:
        st.button(
            "종목 코드에 반영",
            on_click=_apply_selected_tickers,
            use_container_width=True,
            type="primary",
        )
    with clear_col:
        if st.button("검색 결과 지우기", use_container_width=True):
            st.session_state["search_results"] = []
            st.session_state["search_multiselect"] = []
            st.rerun()

msg = st.session_state.pop("ticker_apply_msg", None)
if msg:
    level, text = msg
    if level == "success":
        st.success(text)
    else:
        st.warning(text)

ticker_symbol = st.text_input(
    "종목 코드",
    help="직접 입력하거나, 위에서 회사명 검색 후 선택하세요. 여러 종목은 쉼표로 구분.",
    key="ticker_input",
)
current_symbols = parse_symbols(ticker_symbol)
if current_symbols:
    st.caption("현재 선택된 종목: " + " · ".join(current_symbols))
    if len(current_symbols) > MAX_COMPARE_SYMBOLS:
        st.warning(
            f"비교는 최대 {MAX_COMPARE_SYMBOLS}개까지 지원합니다. "
            f"앞의 {MAX_COMPARE_SYMBOLS}개만 조회됩니다."
        )
period_label = st.selectbox("기간 선택", ["1개월", "3개월", "6개월", "1년"])


def fetch_single_stock(symbol: str, display_days: int) -> dict:
    ticker = yf.Ticker(symbol)
    info = ticker.info
    hist_full = ticker.history(period="2y")
    if hist_full.empty:
        raise ValueError(f"{symbol}: 데이터를 가져오지 못했습니다.")

    hist_full["MA20"] = hist_full["Close"].rolling(window=20).mean()
    hist_full["MA60"] = hist_full["Close"].rolling(window=60).mean()

    end_date = hist_full.index.max()
    start_date = end_date - timedelta(days=display_days)
    hist = hist_full.loc[hist_full.index >= start_date].copy()
    if hist.empty:
        raise ValueError(f"{symbol}: 선택한 기간의 데이터가 없습니다.")

    current_price = (
        info.get("currentPrice")
        or info.get("regularMarketPrice")
        or info.get("previousClose")
    )
    # info에 현재가가 없을 때 최근 종가로 대체
    if not isinstance(current_price, (int, float)) and not hist.empty:
        current_price = float(hist["Close"].iloc[-1])

    return {
        "symbol": symbol,
        "hist": hist,
        "hist_full": hist_full,
        "company_name": info.get("longName") or info.get("shortName", symbol),
        "current_price": current_price,
        "change_percent": info.get("regularMarketChangePercent"),
        "currency": info.get("currency", ""),
    }


with st.sidebar:
    st.header("수익률 계산기")
    if "stock_data" not in st.session_state:
        st.info("먼저 본문에서 **데이터 조회**를 해주세요.")
    else:
        data = st.session_state["stock_data"]
        hist_full = data["hist_full"]
        company_name = data["company_name"]
        currency = data.get("currency", "")
        current_price = data.get("current_price")
        # 세션에 현재가가 없으면 최근 종가 사용
        if not isinstance(current_price, (int, float)) and not hist_full.empty:
            current_price = float(hist_full["Close"].iloc[-1])

        st.caption(f"대상 종목: {company_name}")

        hist_dates = hist_full.index.normalize()
        min_date = hist_dates.min().date()
        max_date = hist_dates.max().date()
        default_buy_date = max(min_date, max_date - timedelta(days=90))

        buy_date = st.date_input(
            "매수 날짜",
            value=default_buy_date,
            min_value=min_date,
            max_value=max_date,
        )
        amount_label = "매수 금액 (원)" if currency == "KRW" else (
            "매수 금액 (USD)" if currency == "USD" else f"매수 금액 ({currency or '통화'})"
        )
        default_amount = 1_000_000.0 if currency == "KRW" else 1_000.0
        buy_amount = st.number_input(
            amount_label,
            min_value=0.0,
            value=default_amount,
            step=100_000.0 if currency == "KRW" else 100.0,
            format="%.0f" if currency == "KRW" else "%.2f",
        )

        if buy_amount > 0 and isinstance(current_price, (int, float)):
            buy_ts = hist_full.index[hist_full.index.normalize().date <= buy_date]
            if len(buy_ts) == 0:
                st.warning("선택한 날짜에 거래 데이터가 없습니다.")
            else:
                matched_date = buy_ts[-1]
                buy_price = float(hist_full.loc[matched_date, "Close"])
                shares = buy_amount / buy_price
                current_value = shares * current_price
                profit = current_value - buy_amount
                return_pct = (current_value / buy_amount - 1) * 100
                color = "blue" if profit >= 0 else "red"

                st.markdown(f"매수가: **{format_money(buy_price, currency)}**")
                st.markdown(f"수량: **{shares:,.4f}주**")
                st.markdown(
                    f'현재 가치: <span style="color:{color}; font-weight:bold;">'
                    f"{format_money(current_value, currency)}</span>",
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'수익률: <span style="color:{color}; font-weight:bold;">'
                    f"{return_pct:+.2f}%</span>",
                    unsafe_allow_html=True,
                )
                st.markdown(
                    f'손익: <span style="color:{color}; font-weight:bold;">'
                    f"{format_money(profit, currency, signed=True)}</span>",
                    unsafe_allow_html=True,
                )
        elif buy_amount <= 0:
            st.info("매수 금액을 입력해주세요.")
        else:
            st.warning("현재가 정보가 없어 계산할 수 없습니다. 다시 조회해 주세요.")

if st.button("데이터 조회"):
    symbols = parse_symbols(ticker_symbol)
    if not symbols:
        st.error("종목 코드를 입력해주세요.")
        st.stop()

    if len(symbols) > MAX_COMPARE_SYMBOLS:
        symbols = symbols[:MAX_COMPARE_SYMBOLS]

    try:
        with st.spinner("데이터를 가져오는 중..."):
            display_days = PERIOD_DAYS[period_label]
            primary = fetch_single_stock(symbols[0], display_days)

            compare_series = []
            for symbol in symbols:
                stock = fetch_single_stock(symbol, display_days)
                close = stock["hist"]["Close"].dropna()
                if close.empty:
                    continue
                normalized = (close / close.iloc[0] - 1) * 100
                compare_series.append(
                    {
                        "symbol": symbol,
                        "company_name": stock["company_name"],
                        "normalized": normalized,
                        "hist": stock["hist"],
                        "currency": stock.get("currency", ""),
                    }
                )

            st.session_state["stock_data"] = {
                **primary,
                "symbols": symbols,
                "compare_series": compare_series,
            }
            st.rerun()
    except Exception as e:
        st.error(f"조회 중 오류가 발생했습니다: {e}")
        st.stop()

if "stock_data" not in st.session_state:
    st.info("종목 코드를 입력한 뒤 **데이터 조회**를 누르면 차트와 탭이 표시됩니다.")
else:
    data = st.session_state["stock_data"]
    hist = data["hist"]
    company_name = data["company_name"]
    current_price = data["current_price"]
    change_percent = data["change_percent"]
    currency = data["currency"]
    compare_series = data.get("compare_series", [])
    queried_symbols = data.get("symbols") or [data.get("symbol", "")]

    st.success("데이터 조회가 완료되었습니다!")
    st.write(f"**조회 종목:** {' · '.join(queried_symbols)}")
    st.write(f"**대표 종목(상세 차트):** {company_name}")

    if isinstance(current_price, (int, float)):
        st.write(f"**현재가:** {format_money(current_price, currency)}")
    else:
        st.write(f"**현재가:** {current_price}")

    if isinstance(change_percent, (int, float)):
        st.write(f"**전일 대비 등락률:** {change_percent:+.2f}%")
    else:
        st.write(f"**전일 대비 등락률:** {change_percent}")

    price_axis = currency_label(currency)
    price_hover = money_hover(currency, "가격")
    ma20_hover = money_hover(currency, "MA20")
    ma60_hover = money_hover(currency, "MA60")

    col_ma20, col_ma60 = st.columns(2)
    with col_ma20:
        show_ma20 = st.checkbox("20일 이동평균선", value=True)
    with col_ma60:
        show_ma60 = st.checkbox("60일 이동평균선", value=True)

    tab_names = ["선 차트", "캔들스틱 차트"]
    if len(compare_series) >= 2:
        tab_names.append("종목 비교")
    tabs = st.tabs(tab_names)
    tab_line = tabs[0]
    tab_candle = tabs[1]

    with tab_line:
        fig_line = go.Figure()
        fig_line.add_trace(
            go.Scatter(
                x=hist.index,
                y=hist["Close"],
                mode="lines",
                name="종가",
                hovertemplate=f"날짜: %{{x|%Y-%m-%d}}<br>{price_hover}<extra></extra>",
            )
        )
        if show_ma20:
            fig_line.add_trace(
                go.Scatter(
                    x=hist.index,
                    y=hist["MA20"],
                    mode="lines",
                    name="MA20",
                    line=dict(color="orange", width=1.5),
                    hovertemplate=f"날짜: %{{x|%Y-%m-%d}}<br>{ma20_hover}<extra></extra>",
                )
            )
        if show_ma60:
            fig_line.add_trace(
                go.Scatter(
                    x=hist.index,
                    y=hist["MA60"],
                    mode="lines",
                    name="MA60",
                    line=dict(color="green", width=1.5),
                    hovertemplate=f"날짜: %{{x|%Y-%m-%d}}<br>{ma60_hover}<extra></extra>",
                )
            )
        fig_line.update_layout(
            title=f"{company_name} 주가 추이",
            xaxis_title="날짜",
            yaxis_title=price_axis,
            height=500,
            margin=dict(l=40, r=40, t=60, b=40),
        )
        st.plotly_chart(fig_line, use_container_width=True)

    with tab_candle:
        volume_mean = hist["Volume"].mean()
        volume_colors = []
        for i in range(len(hist)):
            is_up = hist["Close"].iloc[i] >= hist["Open"].iloc[i]
            is_high_volume = hist["Volume"].iloc[i] >= volume_mean
            if is_high_volume:
                volume_colors.append("blue" if is_up else "red")
            else:
                volume_colors.append("rgba(0,0,255,0.3)" if is_up else "rgba(255,0,0,0.3)")

        fig_candle = make_subplots(
            rows=2,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            row_heights=[0.7, 0.3],
            subplot_titles=(f"{company_name} 주가 추이", "거래량"),
        )
        fig_candle.add_trace(
            go.Candlestick(
                x=hist.index,
                open=hist["Open"],
                high=hist["High"],
                low=hist["Low"],
                close=hist["Close"],
                increasing_line_color="blue",
                increasing_fillcolor="blue",
                decreasing_line_color="red",
                decreasing_fillcolor="red",
                name="OHLC",
            ),
            row=1,
            col=1,
        )
        if show_ma20:
            fig_candle.add_trace(
                go.Scatter(
                    x=hist.index,
                    y=hist["MA20"],
                    mode="lines",
                    name="MA20",
                    line=dict(color="orange", width=1.5),
                    hovertemplate=f"날짜: %{{x|%Y-%m-%d}}<br>{ma20_hover}<extra></extra>",
                ),
                row=1,
                col=1,
            )
        if show_ma60:
            fig_candle.add_trace(
                go.Scatter(
                    x=hist.index,
                    y=hist["MA60"],
                    mode="lines",
                    name="MA60",
                    line=dict(color="green", width=1.5),
                    hovertemplate=f"날짜: %{{x|%Y-%m-%d}}<br>{ma60_hover}<extra></extra>",
                ),
                row=1,
                col=1,
            )
        fig_candle.add_trace(
            go.Bar(
                x=hist.index,
                y=hist["Volume"],
                marker_color=volume_colors,
                name="거래량",
                hovertemplate="날짜: %{x|%Y-%m-%d}<br>거래량: %{y:,.0f}<extra></extra>",
            ),
            row=2,
            col=1,
        )
        fig_candle.update_layout(
            height=700,
            margin=dict(l=40, r=40, t=60, b=40),
            xaxis_rangeslider_visible=False,
            showlegend=True,
        )
        fig_candle.update_yaxes(title_text=price_axis, row=1, col=1)
        fig_candle.update_yaxes(title_text="거래량", row=2, col=1)
        fig_candle.update_xaxes(title_text="날짜", row=2, col=1)
        st.plotly_chart(fig_candle, use_container_width=True)

    if len(compare_series) >= 2:
        with tabs[2]:
            st.caption(
                f"최대 {MAX_COMPARE_SYMBOLS}개 종목까지 비교합니다. "
                "위는 수익률 비교, 아래는 종목별 가격·거래량입니다."
            )

            fig_compare = go.Figure()
            for i, series in enumerate(compare_series):
                color = COMPARE_COLORS[i % len(COMPARE_COLORS)]
                name = series["company_name"]
                fig_compare.add_trace(
                    go.Scatter(
                        x=series["normalized"].index,
                        y=series["normalized"],
                        mode="lines",
                        name=name,
                        line=dict(color=color, width=2),
                        hovertemplate=(
                            f"{name}<br>"
                            "날짜: %{x|%Y-%m-%d}<br>"
                            "수익률: %{y:+.2f}%<extra></extra>"
                        ),
                    )
                )
            fig_compare.update_layout(
                title="종목별 수익률 비교 (시작일 기준)",
                xaxis_title="날짜",
                yaxis_title="수익률 (%)",
                height=450,
                margin=dict(l=40, r=40, t=60, b=40),
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
            )
            fig_compare.add_hline(y=0, line_dash="dot", line_color="gray")
            st.plotly_chart(fig_compare, use_container_width=True)

            st.subheader("종목별 가격 · 거래량")
            for i, series in enumerate(compare_series):
                stock_hist = series.get("hist")
                if stock_hist is None or stock_hist.empty:
                    continue

                color = COMPARE_COLORS[i % len(COMPARE_COLORS)]
                name = series["company_name"]
                symbol = series["symbol"]
                series_currency = series.get("currency", "")
                series_axis = currency_label(series_currency)
                series_hover = money_hover(series_currency, "가격")
                volume_mean = stock_hist["Volume"].mean()
                volume_colors = []
                for j in range(len(stock_hist)):
                    is_up = stock_hist["Close"].iloc[j] >= stock_hist["Open"].iloc[j]
                    is_high_volume = stock_hist["Volume"].iloc[j] >= volume_mean
                    if is_high_volume:
                        volume_colors.append(color if is_up else "red")
                    else:
                        volume_colors.append(
                            "rgba(0,0,0,0.25)" if not is_up else f"{color}66"
                        )

                fig_pv = make_subplots(
                    rows=2,
                    cols=1,
                    shared_xaxes=True,
                    vertical_spacing=0.06,
                    row_heights=[0.65, 0.35],
                    subplot_titles=(f"{name} ({symbol}) 종가", "거래량"),
                )
                fig_pv.add_trace(
                    go.Scatter(
                        x=stock_hist.index,
                        y=stock_hist["Close"],
                        mode="lines",
                        name="종가",
                        line=dict(color=color, width=2),
                        hovertemplate=(
                            f"날짜: %{{x|%Y-%m-%d}}<br>{series_hover}<extra></extra>"
                        ),
                    ),
                    row=1,
                    col=1,
                )
                fig_pv.add_trace(
                    go.Bar(
                        x=stock_hist.index,
                        y=stock_hist["Volume"],
                        marker_color=volume_colors,
                        name="거래량",
                        hovertemplate="날짜: %{x|%Y-%m-%d}<br>거래량: %{y:,.0f}<extra></extra>",
                    ),
                    row=2,
                    col=1,
                )
                fig_pv.update_layout(
                    height=420,
                    margin=dict(l=40, r=40, t=50, b=30),
                    showlegend=False,
                )
                fig_pv.update_yaxes(title_text=series_axis, row=1, col=1)
                fig_pv.update_yaxes(title_text="거래량", row=2, col=1)
                fig_pv.update_xaxes(title_text="날짜", row=2, col=1)
                st.plotly_chart(fig_pv, use_container_width=True)

    st.subheader("역사적 데이터")
    st.dataframe(hist, use_container_width=True)
