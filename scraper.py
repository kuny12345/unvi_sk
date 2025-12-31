"""
대학 입시 경쟁률 데이터 스크래퍼
10분마다 데이터를 수집하여 저장합니다.
"""
import requests
from bs4 import BeautifulSoup
import re
import json
from datetime import datetime
from typing import List, Dict
import sqlite3
import os


class RatioScraper:
    def __init__(self, db_path: str = "ratio_data.db"):
        self.url = "https://ratio.uwayapply.com/Sl5KOlc5SnJXOi9KLWZUZg=="
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """데이터베이스 초기화"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # 경쟁률 데이터 테이블
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ratio_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                category TEXT NOT NULL,
                department TEXT NOT NULL,
                major TEXT,
                quota INTEGER,
                applicants INTEGER,
                ratio REAL,
                UNIQUE(timestamp, category, department, major)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def fetch_data(self) -> Dict:
        """웹페이지에서 데이터 가져오기"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
            }
            response = requests.get(self.url, headers=headers, timeout=30)
            response.encoding = 'utf-8'
            
            if response.status_code == 200:
                return {'success': True, 'html': response.text}
            else:
                return {'success': False, 'error': f'HTTP {response.status_code}'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def parse_ratio_table(self, table, category: str) -> List[Dict]:
        """경쟁률 테이블 파싱"""
        data = []
        
        # 테이블 헤더 찾기
        header_row = table.find('tr')
        if not header_row:
            return data
        
        headers = [th.get_text(strip=True) for th in header_row.find_all(['th', 'td'])]
        
        # 컬럼 인덱스 찾기
        quota_idx = None
        applicants_idx = None
        ratio_idx = None
        dept_idx = None
        major_idx = None
        
        for i, header in enumerate(headers):
            if '모집' in header or '정원' in header:
                quota_idx = i
            elif '지원' in header or '지원자' in header:
                applicants_idx = i
            elif '경쟁률' in header or '경쟁' in header:
                ratio_idx = i
            elif '학과' in header or '전공' in header or '과' in header:
                if dept_idx is None:
                    dept_idx = i
                else:
                    major_idx = i
            elif dept_idx is None and header and not re.match(r'^[\d.,:\s]+$', header):
                dept_idx = i
        
        # 데이터 행 파싱
        rows = table.find_all('tr')[1:]  # 헤더 제외
        
        for row in rows:
            cells = row.find_all(['td', 'th'])
            if len(cells) < 3:
                continue
            
            try:
                cell_texts = [cell.get_text(strip=True) for cell in cells]
                
                # 경쟁률 추출
                ratio = None
                if ratio_idx is not None and ratio_idx < len(cell_texts):
                    ratio_text = cell_texts[ratio_idx]
                    ratio_match = re.search(r'([\d.]+)\s*:\s*1', ratio_text)
                    if ratio_match:
                        ratio = float(ratio_match.group(1))
                
                # 모집인원 추출
                quota = None
                if quota_idx is not None and quota_idx < len(cell_texts):
                    quota_text = cell_texts[quota_idx]
                    numbers = re.findall(r'[\d,]+', quota_text)
                    if numbers:
                        quota = int(numbers[0].replace(',', ''))
                
                # 지원자수 추출
                applicants = None
                if applicants_idx is not None and applicants_idx < len(cell_texts):
                    applicants_text = cell_texts[applicants_idx]
                    numbers = re.findall(r'[\d,]+', applicants_text)
                    if numbers:
                        applicants = int(numbers[0].replace(',', ''))
                
                # 학과명 추출
                department = None
                if dept_idx is not None and dept_idx < len(cell_texts):
                    department = cell_texts[dept_idx]
                
                # 전공명 추출
                major = None
                if major_idx is not None and major_idx < len(cell_texts):
                    major = cell_texts[major_idx]
                
                # 경쟁률이 없으면 계산 시도
                if ratio is None and quota and applicants and quota > 0:
                    ratio = applicants / quota
                
                # 데이터가 유효한 경우만 추가
                if ratio is not None and department:
                    data.append({
                        'category': category,
                        'department': department,
                        'major': major or '',
                        'quota': quota,
                        'applicants': applicants,
                        'ratio': ratio
                    })
            except Exception as e:
                continue
        
        return data
    
    def parse_html(self, html: str) -> List[Dict]:
        """HTML 파싱하여 경쟁률 데이터 추출"""
        soup = BeautifulSoup(html, 'html.parser')
        all_data = []
        
        # 모든 테이블 찾기
        tables = soup.find_all('table')
        
        for table in tables:
            # 테이블 앞의 텍스트로 카테고리 판단
            category = '일반전형'
            
            # 테이블 앞의 헤딩이나 텍스트 찾기
            prev_elements = []
            current = table.find_previous()
            for _ in range(5):  # 최대 5단계 앞까지 확인
                if current is None:
                    break
                prev_elements.append(current)
                current = current.find_previous()
            
            # 카테고리 판단
            for elem in prev_elements:
                text = elem.get_text()
                if '수시' in text or '일반' in text:
                    if '특별' in text:
                        category = '특별전형'
                    elif '정시' in text:
                        category = '정시전형'
                    else:
                        category = '일반전형'
                    break
                elif '특별' in text:
                    category = '특별전형'
                    break
                elif '정시' in text:
                    category = '정시전형'
                    break
            
            # 테이블 파싱
            table_data = self.parse_ratio_table(table, category)
            all_data.extend(table_data)
        
        # 중복 제거 (같은 학과, 같은 시간대)
        seen = set()
        unique_data = []
        for item in all_data:
            key = (item['category'], item['department'], item.get('major', ''))
            if key not in seen:
                seen.add(key)
                unique_data.append(item)
        
        return unique_data
    
    def save_to_database(self, data: List[Dict]):
        """데이터베이스에 저장"""
        if not data:
            return
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        timestamp = datetime.now().isoformat()
        
        for item in data:
            try:
                cursor.execute('''
                    INSERT OR REPLACE INTO ratio_data 
                    (timestamp, category, department, major, quota, applicants, ratio)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    timestamp,
                    item.get('category', ''),
                    item.get('department', ''),
                    item.get('major', ''),
                    item.get('quota'),
                    item.get('applicants'),
                    item.get('ratio')
                ))
            except Exception as e:
                print(f"데이터 저장 오류: {e}")
        
        conn.commit()
        conn.close()
        print(f"{len(data)}개의 경쟁률 데이터가 저장되었습니다. (시간: {timestamp})")
    
    def collect_data(self):
        """데이터 수집 및 저장"""
        print(f"[{datetime.now()}] 데이터 수집 시작...")
        result = self.fetch_data()
        
        if result['success']:
            data = self.parse_html(result['html'])
            if data:
                self.save_to_database(data)
                return True
            else:
                print("파싱된 데이터가 없습니다.")
                return False
        else:
            print(f"데이터 수집 실패: {result.get('error')}")
            return False

