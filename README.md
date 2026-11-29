# 주식 데이터 분석기

Streamlit + yfinance + Plotly로 만든 주식 데이터 조회·비교 웹앱입니다.

## 주요 기능

- 종목 코드 또는 **회사명 검색**으로 데이터 조회
- 기간 선택: 1개월 / 3개월 / 6개월 / 1년
- 선 차트, 캔들스틱 + 거래량 차트
- 20일·60일 이동평균선 (표시/숨김)
- 여러 종목 **수익률 비교** (최대 5개) + 종목별 가격·거래량
- 사이드바 **수익률 계산기** (매수일·매수금액 기준)

## 요구 사항

- Python 3.9+
- 인터넷 연결 (Yahoo Finance 데이터)

## 설치 및 실행

```bash
# 저장소 클론 후 이동
cd stock_analyzer

# 가상환경 생성 및 활성화
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt

# 앱 실행
streamlit run app.py
```

브라우저에서 `http://localhost:8501` 로 접속합니다.

## 사용 방법

1. 회사명으로 검색하거나 종목 코드를 직접 입력합니다.
   - 예: `005930.KS`, `AAPL`
   - 여러 종목: `005930.KS, 000660.KS`
2. 기간을 선택한 뒤 **데이터 조회**를 누릅니다.
3. 선 차트 / 캔들스틱 차트 탭에서 추이를 확인합니다.
4. 종목이 2개 이상이면 **종목 비교** 탭에서 수익률·가격·거래량을 비교합니다.
5. 왼쪽 사이드바에서 매수일·금액 기준 수익률을 계산할 수 있습니다.

## 프로젝트 구조

```
stock_analyzer/
├── app.py              # Streamlit 메인 앱
├── test_yfinance.py    # yfinance 연결 테스트 스크립트
├── requirements.txt
├── README.md
└── .gitignore
```

## 참고

- 데이터 제공: [Yahoo Finance](https://finance.yahoo.com) (`yfinance`)
- 한국 종목은 보통 `.KS`(코스피) / `.KQ`(코스닥) 접미사를 사용합니다.
- 투자 조언이 아닌 학습·분석용 도구입니다.
