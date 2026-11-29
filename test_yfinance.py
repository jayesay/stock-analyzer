"""yfinance로 애플(AAPL) 주식 데이터를 가져오는 테스트 코드"""

import yfinance as yf


def main():
    ticker = yf.Ticker("AAPL")
    info = ticker.info

    # 기본 정보
    company_name = info.get("longName") or info.get("shortName", "N/A")
    current_price = info.get("currentPrice") or info.get("regularMarketPrice", "N/A")
    change_percent = info.get("regularMarketChangePercent")

    print("=" * 40)
    print(f"회사명      : {company_name}")
    print(f"현재가      : ${current_price:,.2f}" if isinstance(current_price, (int, float)) else f"현재가      : {current_price}")
    if isinstance(change_percent, (int, float)):
        print(f"전일 대비   : {change_percent:+.2f}%")
    else:
        print(f"전일 대비   : {change_percent}")
    print("=" * 40)

    # 최근 1개월 역사적 데이터
    hist = ticker.history(period="1mo")
    print("\n[최근 1개월 역사적 데이터 - 처음 5개 행]")
    print(hist.head())


if __name__ == "__main__":
    main()
