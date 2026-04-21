# 품질 분석 대시보드 (GitHub 업로드용 완성본)

엑셀 또는 CSV 파일을 업로드하면 단말 품질/불량률을 자동 분석하는 Streamlit 웹앱입니다.

## 지원 분석
- 전체 불량률
- 월별 불량률 추이
- 모델별 불량률
- 불량유형별 집계
- 입고횟수별 불량률
- 해지/AS 필터
- 신품/리퍼 필터
- 분석 결과 엑셀 다운로드

## 권장 컬럼
아래 컬럼 중 일부만 있어도 동작합니다. 컬럼명은 유사하면 자동 인식합니다.
- 검수일 / 입고일 / 월
- 모델 / 모델명
- 구분 / 해지AS / 해지-AS
- 신품/리퍼
- 불량유형
- 총수량 / 검수수량 / 입고수량
- 불량수량
- 입고횟수

## 샘플 데이터 예시
| 검수일 | 모델 | 구분 | 신품/리퍼 | 불량유형 | 총수량 | 불량수량 | 입고횟수 |
|---|---|---|---|---|---:|---:|---|
| 2026-04-01 | Galaxy S24 | 해지 | 신품 | 기능불량 | 100 | 4 | 1차 |
| 2026-04-01 | Galaxy S24 | AS | 리퍼 | 외관불량 | 80 | 3 | 2차 |

## 로컬 실행
```bash
pip install -r requirements.txt
streamlit run app.py
```

## GitHub 업로드
1. GitHub 로그인
2. New repository 생성
3. 이 폴더 파일 전체 업로드
4. README가 보이면 업로드 완료

공식 GitHub 문서상 새 저장소를 만든 뒤 **Add file > Upload files**로 파일 업로드가 가능합니다. citeturn265545search0turn265545search6

## 배포(무료)
Streamlit Community Cloud는 GitHub 저장소를 연결해 앱을 배포하는 방식을 안내합니다. 저장소/브랜치/메인 파일을 선택해 배포할 수 있습니다. citeturn265545search1turn265545search4

배포 시 메인 파일은 `app.py`를 선택하면 됩니다.

## Codex 연동
Codex는 ChatGPT 계정으로 로그인해 사용할 수 있고, Codex cloud는 ChatGPT 로그인이 필요합니다. citeturn265545search2turn265545search8
