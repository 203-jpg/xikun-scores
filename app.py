import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import numpy as np

# 設定網頁標題與版面
st.set_page_config(page_title="新北市立溪崑國民中學段考成績分析系統", layout="wide", page_icon="🏫")

# --- 核心函數：計算落點分析 ---
def analyze_score(df, subject, score):
    if subject not in df.columns:
        return 0, 0
    # 排序
    scores = df[subject].dropna().sort_values(ascending=False).values
    # 計算排名
    rank = (scores >= score).sum()
    # 計算 PR 值 (擊敗多少人)
    if len(scores) > 0:
        pr = int((scores < score).sum() / len(scores) * 100)
    else:
        pr = 0
    return rank, pr

# --- UI 介面設計 ---
st.title("🏫 新北市立溪崑國民中學 - 段考成績分析系統")
st.markdown("---")

# 側邊欄：管理員專區
st.sidebar.header("⚙️ 管理員設定")
admin_mode = st.sidebar.checkbox("開啟成績更新模式")

if admin_mode:
    password = st.sidebar.text_input("請輸入管理員密碼", type="password")
    if password == "ck203":
        st.sidebar.success("登入成功！")
        uploaded_file = st.sidebar.file_uploader("上傳最新段考成績 (Excel)", type=["xlsx", "xls"])
        
        if uploaded_file is not None:
            try:
                df_new = pd.read_excel(uploaded_file)
                # 檢查必要欄位
                required_cols = ['年級', '國文', '英文', '數學', '自然', '社會']
                if all(col in df_new.columns for col in required_cols):
                    # 將檔案暫存於 Session State (注意：若要永久儲存需連接資料庫或 GitHub)
                    st.session_state['data'] = df_new
                    st.sidebar.success(f"資料更新成功！共匯入 {len(df_new)} 筆資料")
                    st.sidebar.dataframe(df_new.head())
                else:
                    st.sidebar.error(f"Excel 格式錯誤，必須包含以下欄位: {required_cols}")
            except Exception as e:
                st.sidebar.error(f"讀取錯誤: {e}")
    elif password:
        st.sidebar.error("密碼錯誤")
else:
    st.sidebar.info("學生請直接在右側輸入成績進行分析")

# --- 預設資料處理 (若沒有上傳資料，使用範例資料以免報錯) ---
if 'data' not in st.session_state:
    # 這裡建立一個假的空資料結構，避免網站剛打開時壞掉
    data = {
        '年級': ['7', '8', '9'] * 10,
        '國文': np.random.randint(40, 100, 30),
        '英文': np.random.randint(40, 100, 30),
        '數學': np.random.randint(40, 100, 30),
        '自然': np.random.randint(40, 100, 30),
        '社會': np.random.randint(40, 100, 30)
    }
    st.session_state['data'] = pd.DataFrame(data)
    st.warning("⚠️ 目前使用系統預設模擬資料。請管理員登入並上傳最新段考成績 Excel 檔。")

df = st.session_state['data']

# --- 學生輸入區 (主畫面) ---
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("📝 輸入您的成績")
    
    # 選擇年級
    grade_options = sorted(df['年級'].unique().astype(str))
    selected_grade = st.selectbox("選擇年級", grade_options)
    
    # 篩選該年級的母群體資料
    df_grade = df[df['年級'].astype(str) == selected_grade]
    total_students = len(df_grade)
    
    st.info(f"目前 {selected_grade} 年級共有 {total_students} 筆參考樣本")

    # 輸入各科成績
    c_score = st.number_input("國文", 0, 100, 80)
    e_score = st.number_input("英文", 0, 100, 80)
    m_score = st.number_input("數學", 0, 100, 80)
    n_score = st.number_input("自然", 0, 100, 80)
    s_score = st.number_input("社會", 0, 100, 80)
    
    user_scores = {'國文': c_score, '英文': e_score, '數學': m_score, '自然': n_score, '社會': s_score}
    
    analyze_btn = st.button("開始分析", use_container_width=True, type="primary")

# --- 分析結果區 ---
with col2:
    if analyze_btn:
        st.subheader("📊 分析結果與落點")
        
        if total_students == 0:
            st.error("該年級尚無數據，無法分析。")
        else:
            # 1. 計算各科 PR 值與排名
            results = []
            pr_values = []
            subjects = []
            
            for sub, score in user_scores.items():
                rank, pr = analyze_score(df_grade, sub, score)
                results.append([sub, score, rank, f"{pr}%"])
                pr_values.append(pr)
                subjects.append(sub)
            
            # 顯示表格
            res_df = pd.DataFrame(results, columns=['科目', '您的分數', '年級排名(虛擬)', 'PR值 (擊敗比例)'])
            st.table(res_df)
            
            # 2. 繪製雷達圖 (能力分析圖)
            st.subheader("🎯 五力分析雷達圖")
            
            # 為了讓雷達圖封閉，需要將第一個數據重複加到最後
            r_values = pr_values + [pr_values[0]]
            theta_values = subjects + [subjects[0]]
            
            fig = go.Figure()
            fig.add_trace(go.Scatterpolar(
                r=r_values,
                theta=theta_values,
                fill='toself',
                name='我的PR值',
                line_color='#1F77B4'
            ))
            
            fig.update_layout(
                polar=dict(
                    radialaxis=dict(
                        visible=True,
                        range=[0, 100]
                    )),
                showlegend=False
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
            # 3. 總結建議
            avg_pr = sum(pr_values) / len(pr_values)
            if avg_pr >= 85:
                st.success(f"太棒了！您的綜合表現優異 (平均 PR {avg_pr:.1f})，請繼續保持！")
            elif avg_pr >= 60:
                st.info(f"表現不錯 (平均 PR {avg_pr:.1f})，針對弱科 (PR較低者) 再加強會更完美！")
            else:
                st.warning(f"加油 (平均 PR {avg_pr:.1f})，找出落後的科目，設定進步目標！")
