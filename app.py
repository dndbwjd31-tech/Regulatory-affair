import os
from google import genai
import streamlit as st
from PIL import Image
import io
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(
    page_title="인스타 콘텐츠 마케팅 AI",
    page_icon="📱",
    layout="wide",
)

st.title("📱 인스타 콘텐츠 마케팅 AI")
st.caption("상품 정보를 입력하면 바이럴 전략 · 영상 스크립트 · 캡션 · 해시태그를 자동으로 생성합니다.")

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    st.error("❌ GEMINI_API_KEY가 설정되지 않았습니다. `.env` 파일에 API 키를 입력해주세요.")
    st.stop()

client = genai.Client(api_key=api_key)


def build_prompt(product_desc: str, target_customer: str) -> str:
    return f"""당신은 인스타그램/틱톡 마케팅 전문가입니다.

[입력 정보]
- 상품 설명: {product_desc}
- 타겟 고객: {target_customer}

[요청]
1. 이 상품이 바이럴될 수 있는 이유를 3~5줄로 분석하세요.
2. 20~30초 인스타 릴스 영상 스크립트를 작성하세요. (자막 포함, 오프닝 훅 → 상품 소개 → CTA 구조)
3. 인스타 피드 게시글용 캡션을 작성하세요. (150~300자, 감정+정보+신뢰도 포함)
4. 타겟 고객이 검색할 법한 해시태그를 15~30개 제시하세요.

[출력 형식 — 아래 형식을 정확히 지켜주세요]
---
## 바이럴 전략
(분석 내용)

## 영상 스크립트
(스크립트 — 00초 형식으로 타임스탬프 포함)

## 캡션
(캡션 텍스트)

## 해시태그
#해시태그1 #해시태그2 ...
---"""


def call_gemini(image_bytes: bytes | None, product_desc: str, target_customer: str) -> str:
    prompt = build_prompt(product_desc, target_customer)

    if image_bytes:
        img = Image.open(io.BytesIO(image_bytes))
        contents = [prompt, img]
    else:
        contents = prompt

    response = client.models.generate_content(
        model="gemini-2.0-flash",
        contents=contents,
    )
    return response.text


def parse_sections(raw: str) -> dict:
    sections = {"바이럴 전략": "", "영상 스크립트": "", "캡션": "", "해시태그": ""}
    current = None
    for line in raw.splitlines():
        stripped = line.strip()
        if stripped.startswith("## "):
            heading = stripped[3:].strip()
            current = heading if heading in sections else None
        elif current:
            sections[current] += line + "\n"
    return {k: v.strip() for k, v in sections.items()}


st.divider()
st.subheader("1️⃣ 상품 정보 입력")

col1, col2 = st.columns([1, 2])

with col1:
    uploaded_file = st.file_uploader(
        "상품 사진 업로드 (JPG / PNG, 최대 5MB)",
        type=["jpg", "jpeg", "png"],
    )
    if uploaded_file:
        if uploaded_file.size > 5 * 1024 * 1024:
            st.warning("파일 크기가 5MB를 초과합니다. 더 작은 이미지를 사용해주세요.")
            uploaded_file = None
        else:
            st.image(uploaded_file, use_container_width=True)

with col2:
    product_desc = st.text_area(
        "상품 설명 *",
        height=140,
        placeholder="상품명, 주요 특징, 가격대, 차별점 등을 입력하세요.\n예) 프리미엄 유기농 초콜릿, 카카오 70%, 방부제 없음, 1만원대",
    )
    target_customer = st.text_area(
        "타겟 고객 정보 *",
        height=100,
        placeholder="연령대, 성별, 관심사, 구매 동기 등을 입력하세요.\n예) 30대 직장 여성, 건강식 관심, SNS 활동 활발",
    )

generate_clicked = st.button("✨ 콘텐츠 생성하기", type="primary", use_container_width=True)

if generate_clicked:
    errors = []
    if not product_desc.strip():
        errors.append("상품 설명을 입력해주세요.")
    if not target_customer.strip():
        errors.append("타겟 고객 정보를 입력해주세요.")

    if errors:
        for e in errors:
            st.warning(f"⚠️ {e}")
    else:
        image_bytes = None
        if uploaded_file:
            image_bytes = uploaded_file.read()

        try:
            with st.spinner("🤖 콘텐츠를 생성 중입니다... (약 10~20초 소요)"):
                raw_result = call_gemini(image_bytes, product_desc, target_customer)
            st.session_state["result"] = raw_result
            st.session_state["sections"] = parse_sections(raw_result)
        except Exception as e:
            st.error(f"❌ 오류가 발생했습니다: {e}")

if "sections" in st.session_state:
    sections = st.session_state["sections"]
    raw_result = st.session_state["result"]

    st.divider()
    st.subheader("2️⃣ 생성 결과")

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["📊 바이럴 전략", "🎬 영상 스크립트", "✍️ 캡션", "#️⃣ 해시태그", "📋 전체 복사"]
    )

    with tab1:
        st.markdown("### 바이럴 전략 분석")
        st.code(sections["바이럴 전략"], language=None)

    with tab2:
        st.markdown("### 영상 스크립트 (20~30초)")
        st.code(sections["영상 스크립트"], language=None)

    with tab3:
        st.markdown("### 인스타 캡션")
        st.code(sections["캡션"], language=None)

    with tab4:
        st.markdown("### 해시태그")
        st.code(sections["해시태그"], language=None)

    with tab5:
        st.markdown("### 전체 결과 복사")
        st.info("아래 텍스트를 선택한 뒤 Ctrl+C로 복사하거나, 우측 상단 복사 버튼을 사용하세요.")
        st.code(raw_result, language=None)

    if st.button("🔄 다시 생성", use_container_width=True):
        del st.session_state["result"]
        del st.session_state["sections"]
        st.rerun()
