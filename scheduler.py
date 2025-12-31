"""
10분마다 자동으로 데이터를 수집하는 스케줄러
"""
import schedule
import time
from scraper import RatioScraper
from datetime import datetime


def run_scheduler():
    """스케줄러 실행"""
    scraper = RatioScraper()
    
    # 첫 수집 즉시 실행
    print(f"[{datetime.now()}] 첫 데이터 수집을 시작합니다...")
    scraper.collect_data()
    
    # 10분마다 수집
    schedule.every(10).minutes.do(scraper.collect_data)
    
    print("스케줄러가 시작되었습니다. 10분마다 데이터를 수집합니다.")
    print("종료하려면 Ctrl+C를 누르세요.\n")
    
    try:
        while True:
            schedule.run_pending()
            time.sleep(60)  # 1분마다 체크
    except KeyboardInterrupt:
        print("\n스케줄러가 종료되었습니다.")


if __name__ == "__main__":
    run_scheduler()

