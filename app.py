import io
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="품질 분석 대시보드", page_icon="📊", layout="wide")

st.title("📊 단말 품질 분석 대시보드")
st.caption("엑셀/CSV 파일을 업로드하면 불량률과 주요 인사이트를 자동 분석합니다.")

COLUMN_ALIASES = {
    "date": ["date", "일자", "검수일", "입고일", "처리일", "등록일", "월", "년월"],
    "model": ["model", "모델", "단말모델", "모델명", "device_model"],
    "category": ["category", "구분", "업무구분", "해지_as", "해지/as", "업무"],
    "condition": ["condition", "신품리퍼", "신품/리퍼", "제품구분", "상태", "grade"],
    "defect_type": ["defect_type", "불량유형", "불량 타입", "불량", "판정", "결과", "유형"],
    "qty_total": ["qty_total", "총수량", "검수수량", "입고수량", "생산수량", "total", "수량"],
    "qty_defect": ["qty_defect", "불량수량", "불량건수", "defect", "defect_qty", "불량개수"],
    "receipt_count": ["receipt_count", "입고횟수", "입고 횟수", "회차", "lot", "차수"],
}

DEFECT_NORMAL_MAP = {
    "정상": "정상",
    "양품": "정상",
    "ok": "정상",
    "pass": "정상",
    "정상처리": "정상",
    "기능불량": "기능불량",
    "기능 이상": "기능불량",
    "기능": "기능불량",
    "외관불량": "외관불량",
    "외관 이상": "외관불량",
    "외관": "외관불량",
    "파손": "외관불량",
    "해지": "해지",
    "as": "AS",
    "a/s": "AS",
    "수리": "AS",
}

def find_column(df, aliases):
    lowered = {str(c).strip().lower(): c for c in df.columns}
    for alias in aliases:
        if alias.lower() in lowered:
            return lowered[alias.lower()]
    # contains match
    for c in df.columns:
        c_str = str(c).strip().lower()
        for alias in aliases:
            if alias.lower() in c_str:
                return c
    return None

def auto_map_columns(df):
    result = {}
    for key, aliases in COLUMN_ALIASES.items():
        result[key] = find_column(df, aliases)
    return result

def normalize_defect_type(value):
    if pd.isna(value):
        return "미분류"
    text = str(value).strip()
    low = text.lower()
    return DEFECT_NORMAL_MAP.get(low, DEFECT_NORMAL_MAP.get(text, text))

def prep_dataframe(df_raw):
    df = df_raw.copy()
    df.columns = [str(c).strip() for c in df.columns]
    mapped = auto_map_columns(df)

    # qty_total required; qty_defect optional if defect_type exists
    if mapped["qty_total"] is None:
        raise ValueError("총수량(예: 총수량, 검수수량, 입고수량) 컬럼을 찾지 못했습니다.")

    renamed = {}
    for std_col, original in mapped.items():
        if original is not None:
            renamed[original] = std_col
    df = df.rename(columns=renamed)

    if "qty_total" in df.columns:
        df["qty_total"] = pd.to_numeric(df["qty_total"], errors="coerce").fillna(0)

    if "qty_defect" in df.columns:
        df["qty_defect"] = pd.to_numeric(df["qty_defect"], errors="coerce").fillna(0)
    else:
        if "defect_type" in df.columns:
            defect_temp = df["defect_type"].apply(normalize_defect_type)
            df["qty_defect"] = defect_temp.apply(lambda x: 0 if x == "정상" else 1)
        else:
            raise ValueError("불량수량 또는 불량유형 컬럼 중 하나는 있어야 합니다.")

    if "defect_type" in df.columns:
        df["defect_type"] = df["defect_type"].apply(normalize_defect_type)
    else:
        df["defect_type"] = df["qty_defect"].apply(lambda x: "정상" if x == 0 else "불량")

    for optional in ["model", "category", "condition", "receipt_count"]:
        if optional not in df.columns:
            df[optional] = "미입력"

    if "date" in df.columns:
        parsed = pd.to_datetime(df["date"], errors="coerce")
        # if month strings like 2026-04
        if parsed.isna().all():
            parsed = pd.to_datetime(df["date"].astype(str) + "-01", errors="coerce")
        df["date"] = parsed
        df["month"] = df["date"].dt.to_period("M").astype(str)
    else:
        df["month"] = "미입력"

    df["defect_rate"] = df["qty_defect"] / df["qty_total"].replace(0, pd.NA)
    df["defect_rate"] = df["defect_rate"].fillna(0)
    return df

def load_uploaded_file(uploaded_file):
    suffix = Path(uploaded_file.name).suffix.lower()
    if suffix in [".xlsx", ".xls"]:
        return pd.read_excel(uploaded_file)
    elif suffix == ".csv":
        return pd.read_csv(uploaded_file)
    else:
        raise ValueError("지원 형식은 xlsx, xls, csv 입니다.")

def summarize_group(df, group_cols):
    result = df.groupby(group_cols, dropna=False, as_index=False).agg(
        total_qty=("qty_total", "sum"),
        defect_qty=("qty_defect", "sum"),
    )
    result["defect_rate"] = (result["defect_qty"] / result["total_qty"].replace(0, pd.NA)).fillna(0)
    return result.sort_values("defect_rate", ascending=False)

def make_insights(df):
    total_qty = float(df["qty_total"].sum())
    defect_qty = float(df["qty_defect"].sum())
    rate = (defect_qty / total_qty) if total_qty else 0

    insights = []
    insights.append(f"전체 검수 {int(total_qty):,}대 중 불량 {int(defect_qty):,}대로 전체 불량률은 {rate:.2%} 입니다.")

    by_model = summarize_group(df, ["model"])
    by_model = by_model[by_model["total_qty"] > 0]
    if not by_model.empty:
        top_model = by_model.iloc[0]
        insights.append(
            f"모델 기준 최고 불량률은 {top_model['model']}이며 {top_model['defect_rate']:.2%} "
            f"(불량 {int(top_model['defect_qty']):,} / 총 {int(top_model['total_qty']):,}) 입니다."
        )

    by_type = summarize_group(df[df["defect_type"] != "정상"], ["defect_type"])
    if not by_type.empty:
        top_type = by_type.sort_values("defect_qty", ascending=False).iloc[0]
        insights.append(
            f"가장 많은 불량유형은 {top_type['defect_type']}이며 {int(top_type['defect_qty']):,}건입니다."
        )

    by_month = summarize_group(df, ["month"])
    by_month = by_month[by_month["month"] != "미입력"]
    if len(by_month) >= 2:
        recent = by_month.sort_values("month").iloc[-1]
        prev = by_month.sort_values("month").iloc[-2]
        diff = recent["defect_rate"] - prev["defect_rate"]
        direction = "상승" if diff > 0 else "개선"
        insights.append(
            f"최근 월({recent['month']}) 불량률은 {recent['defect_rate']:.2%}로 직전 월 대비 {abs(diff):.2%} {direction}했습니다."
        )
    return insights

with st.sidebar:
    st.header("업로드")
    uploaded_file = st.file_uploader("엑셀 또는 CSV 업로드", type=["xlsx", "xls", "csv"])
    st.markdown("**권장 컬럼**")
    st.markdown("""
- 검수일 또는 월
- 모델
- 해지/AS 구분
- 신품/리퍼 구분
- 불량유형
- 총수량
- 불량수량
- 입고횟수
""")
    st.divider()
    st.header("샘플 형식")
    st.caption("컬럼명은 완전히 같지 않아도 유사하면 자동 인식합니다.")

if uploaded_file is None:
    st.info("왼쪽에서 파일을 업로드해 주세요. 샘플 데이터 형식은 README를 참고하세요.")
    st.stop()

try:
    df_raw = load_uploaded_file(uploaded_file)
    df = prep_dataframe(df_raw)
except Exception as e:
    st.error(f"파일 처리 중 오류가 발생했습니다: {e}")
    st.stop()

with st.expander("원본 데이터 미리보기", expanded=False):
    st.dataframe(df_raw.head(20), use_container_width=True)

# Filters
st.subheader("필터")
c1, c2, c3, c4 = st.columns(4)
model_list = ["전체"] + sorted([str(x) for x in df["model"].dropna().unique().tolist()])
category_list = ["전체"] + sorted([str(x) for x in df["category"].dropna().unique().tolist()])
condition_list = ["전체"] + sorted([str(x) for x in df["condition"].dropna().unique().tolist()])
month_list = ["전체"] + sorted([str(x) for x in df["month"].dropna().unique().tolist()])

selected_model = c1.selectbox("모델", model_list)
selected_category = c2.selectbox("해지/AS 구분", category_list)
selected_condition = c3.selectbox("신품/리퍼 구분", condition_list)
selected_month = c4.selectbox("월", month_list)

df_view = df.copy()
if selected_model != "전체":
    df_view = df_view[df_view["model"].astype(str) == selected_model]
if selected_category != "전체":
    df_view = df_view[df_view["category"].astype(str) == selected_category]
if selected_condition != "전체":
    df_view = df_view[df_view["condition"].astype(str) == selected_condition]
if selected_month != "전체":
    df_view = df_view[df_view["month"].astype(str) == selected_month]

total_qty = int(df_view["qty_total"].sum())
defect_qty = int(df_view["qty_defect"].sum())
defect_rate = defect_qty / total_qty if total_qty else 0
normal_qty = total_qty - defect_qty

m1, m2, m3, m4 = st.columns(4)
m1.metric("총수량", f"{total_qty:,}")
m2.metric("불량수량", f"{defect_qty:,}")
m3.metric("정상수량", f"{normal_qty:,}")
m4.metric("불량률", f"{defect_rate:.2%}")

st.subheader("자동 인사이트")
for i, insight in enumerate(make_insights(df_view), start=1):
    st.write(f"{i}. {insight}")

tab1, tab2, tab3, tab4, tab5 = st.tabs(
    ["월별 추이", "모델별", "불량유형별", "입고횟수별", "상세 데이터"]
)

with tab1:
    month_df = summarize_group(df_view, ["month"]).sort_values("month")
    st.dataframe(month_df, use_container_width=True)
    st.line_chart(month_df.set_index("month")["defect_rate"])

with tab2:
    model_df = summarize_group(df_view, ["model"])
    st.dataframe(model_df, use_container_width=True)
    st.bar_chart(model_df.set_index("model")["defect_rate"])

with tab3:
    defect_df = summarize_group(df_view[df_view["defect_type"] != "정상"], ["defect_type"])
    if defect_df.empty:
        st.info("불량유형 데이터가 없습니다.")
    else:
        st.dataframe(defect_df, use_container_width=True)
        st.bar_chart(defect_df.set_index("defect_type")["defect_qty"])

with tab4:
    receipt_df = summarize_group(df_view, ["receipt_count"])
    st.dataframe(receipt_df, use_container_width=True)
    st.bar_chart(receipt_df.set_index("receipt_count")["defect_rate"])

with tab5:
    st.dataframe(df_view, use_container_width=True)

# Download
excel_buffer = io.BytesIO()
with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
    summarize_group(df_view, ["month"]).to_excel(writer, sheet_name="월별", index=False)
    summarize_group(df_view, ["model"]).to_excel(writer, sheet_name="모델별", index=False)
    summarize_group(df_view[df_view["defect_type"] != "정상"], ["defect_type"]).to_excel(writer, sheet_name="불량유형별", index=False)
    summarize_group(df_view, ["receipt_count"]).to_excel(writer, sheet_name="입고횟수별", index=False)
    df_view.to_excel(writer, sheet_name="상세데이터", index=False)

st.download_button(
    label="분석 결과 엑셀 다운로드",
    data=excel_buffer.getvalue(),
    file_name="quality_analysis_result.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
)
