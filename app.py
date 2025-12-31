"""
Streamlit 웹 애플리케이션
학과 선택 및 시간별 경쟁률 그래프 표시
"""
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime
import os


# 페이지 설정
st.set_page_config(
    page_title="대학 입시 경쟁률 모니터링",
    page_icon="📊",
    layout="wide"
)

DB_PATH = "ratio_data.db"


@st.cache_data
def get_departments():
    """데이터베이스에서 학과 목록 가져오기"""
    if not os.path.exists(DB_PATH):
        return []
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT DISTINCT category, department, major
        FROM ratio_data
        ORDER BY category, department, major
    ''')
    
    results = cursor.fetchall()
    conn.close()
    
    return results


@st.cache_data
def get_ratio_history(category, department, major):
    """특정 학과의 시간별 경쟁률 데이터 가져오기"""
    if not os.path.exists(DB_PATH):
        return pd.DataFrame()
    
    conn = sqlite3.connect(DB_PATH)
    
    query = '''
        SELECT timestamp, quota, applicants, ratio
        FROM ratio_data
        WHERE category = ? AND department = ?
    '''
    params = [category, department]
    
    if major:
        query += ' AND major = ?'
        params.append(major)
    else:
        query += ' AND (major IS NULL OR major = "")'
    
    query += ' ORDER BY timestamp'
    
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    
    if not df.empty:
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')
    
    return df


def main():
    st.title("📊 대학 입시 경쟁률 모니터링")
    st.markdown("---")
    
    # 데이터베이스 확인
    if not os.path.exists(DB_PATH):
        st.warning("⚠️ 데이터베이스가 없습니다. 먼저 스케줄러를 실행하여 데이터를 수집해주세요.")
        st.code("python scheduler.py", language="bash")
        return
    
    # 학과 목록 가져오기
    departments = get_departments()
    
    if not departments:
        st.warning("⚠️ 수집된 데이터가 없습니다. 스케줄러가 실행 중인지 확인해주세요.")
        return
    
    # 사이드바 - 필터
    with st.sidebar:
        st.header("필터")
        
        # 카테고리 선택
        categories = sorted(set([d[0] for d in departments]))
        selected_category = st.selectbox(
            "전형 선택",
            categories,
            index=0 if categories else None
        )
        
        # 선택된 카테고리의 학과 목록
        filtered_depts = [
            d for d in departments 
            if d[0] == selected_category
        ]
        
        if not filtered_depts:
            st.info("선택한 전형에 데이터가 없습니다.")
            return
        
        # 학과 선택
        dept_options = {}
        for cat, dept, major in filtered_depts:
            key = f"{dept}"
            if major:
                key += f" - {major}"
            
            if key not in dept_options:
                dept_options[key] = (dept, major)
        
        selected_dept_key = st.selectbox(
            "학과 선택",
            list(dept_options.keys()),
            index=0
        )
        
        selected_dept, selected_major = dept_options[selected_dept_key]
    
    # 메인 영역
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.subheader(f"📈 {selected_dept_key} - 시간별 경쟁률 변동")
    
    with col2:
        # 최신 데이터 표시
        latest_data = get_ratio_history(selected_category, selected_dept, selected_major)
        if not latest_data.empty:
            latest = latest_data.iloc[-1]
            st.metric(
                "현재 경쟁률",
                f"{latest['ratio']:.2f} : 1",
                delta=f"{latest['applicants']}명 지원"
            )
    
    # 그래프 표시
    df = get_ratio_history(selected_category, selected_dept, selected_major)
    
    if df.empty:
        st.info("선택한 학과에 대한 데이터가 없습니다.")
        return
    
    # 경쟁률 그래프
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=df['timestamp'],
        y=df['ratio'],
        mode='lines+markers',
        name='경쟁률',
        line=dict(color='#1f77b4', width=2),
        marker=dict(size=6),
        hovertemplate='<b>시간:</b> %{x}<br>' +
                      '<b>경쟁률:</b> %{y:.2f} : 1<br>' +
                      '<extra></extra>'
    ))
    
    fig.update_layout(
        title=f"{selected_dept_key} 경쟁률 변동 추이",
        xaxis_title="시간",
        yaxis_title="경쟁률 (대비)",
        hovermode='x unified',
        template='plotly_white',
        height=500,
        showlegend=False
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # 추가 정보
    col3, col4, col5 = st.columns(3)
    
    with col3:
        st.metric("최고 경쟁률", f"{df['ratio'].max():.2f} : 1")
    
    with col4:
        st.metric("최저 경쟁률", f"{df['ratio'].min():.2f} : 1")
    
    with col5:
        st.metric("평균 경쟁률", f"{df['ratio'].mean():.2f} : 1")
    
    # 데이터 테이블
    with st.expander("📋 상세 데이터 보기"):
        display_df = df.copy()
        display_df['timestamp'] = display_df['timestamp'].dt.strftime('%Y-%m-%d %H:%M:%S')
        display_df.columns = ['시간', '모집인원', '지원자수', '경쟁률']
        st.dataframe(display_df, use_container_width=True)
    
    # 통계 정보
    st.markdown("---")
    st.subheader("📊 통계 정보")
    
    col6, col7 = st.columns(2)
    
    with col6:
        st.write("**시간대별 경쟁률 분포**")
        fig_hist = px.histogram(
            df, 
            x='ratio',
            nbins=20,
            title="경쟁률 분포",
            labels={'ratio': '경쟁률', 'count': '빈도'}
        )
        st.plotly_chart(fig_hist, use_container_width=True)
    
    with col7:
        st.write("**지원자 수 추이**")
        fig_applicants = go.Figure()
        fig_applicants.add_trace(go.Scatter(
            x=df['timestamp'],
            y=df['applicants'],
            mode='lines+markers',
            name='지원자 수',
            line=dict(color='#ff7f0e', width=2),
            marker=dict(size=6)
        ))
        fig_applicants.update_layout(
            title="지원자 수 변동",
            xaxis_title="시간",
            yaxis_title="지원자 수",
            template='plotly_white',
            height=300
        )
        st.plotly_chart(fig_applicants, use_container_width=True)


if __name__ == "__main__":
    main()

