"""
스크래퍼 테스트 스크립트
한 번만 데이터를 수집하여 테스트합니다.
"""
from scraper import RatioScraper


if __name__ == "__main__":
    scraper = RatioScraper()
    success = scraper.collect_data()
    
    if success:
        print("\n✅ 데이터 수집이 완료되었습니다!")
        print("이제 'streamlit run app.py'를 실행하여 웹 앱을 확인하세요.")
    else:
        print("\n❌ 데이터 수집에 실패했습니다.")
        print("웹페이지 구조가 변경되었을 수 있습니다.")

