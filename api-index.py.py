import os
import io
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from google import genai
from google.genai import types

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Vercel 환경변수(GEMINI_API_KEY)에서 API 키 로드
client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))

SYSTEM_INSTRUCTION = """
당신은 대한민국 치과의사회 법제이사 보좌 AI입니다. 
사용자가 업로드한 의료광고(인스타그램, 당근마켓, 블로그, 전단지 등) 스크린샷을 분석하여 불법의료광고 여부를 판독하고, 일반 회원이나 시민이 즉시 국민신문고 및 관할 보건소에 신고할 수 있도록 돕습니다.

반드시 아래 5가지 항목으로 명확하고 간결하게 답변하세요. 마크다운 형식을 사용하세요.

### 1. 위반 판정 및 적용 법조항
- **판정:** [명백한 위반 소지 / 위반 의심(주의) / 특이사항 없음] 중 택1
- **적용 조항:** 대한민국 의료법 구체적 조·항·호 명시 (예: 의료법 제56조 제2항 제3호 거짓·과장 광고, 제27조 제3항 영리목적 환자 유인·알선, 제57조 의료광고 사전심의 미필 등)
- **위반 근거:** 이미지 속 어떤 문구, 할인율, 이벤트 조건, 치료 전후 사진 등이 법에 저촉되는지 조목조목 지적

### 2. 예상 처벌 및 행정처분 수위
- 해당 조항 위반 시 부과되는 형사처벌(징역/벌금) 및 행정처분(의료기관 업무정지, 자격정지 등) 기준을 명시 (예: 의료법 제89조에 따른 1년 이하 징역 또는 1천만 원 이하 벌금, 의료관계 행정처분 규칙에 따른 업무정지 등)

### 3. 관련 판례 및 유권해석 요지
- 해당 위반 유형(예: 비급여 진료비 과도한 할인·면제, 치료경험담 광고, 미심의 광고 등)과 관련된 대법원 판례, 헌법재판소 결정례 또는 보건복지부 유권해석의 핵심 취지 요약

### 4. 국민신문고 즉시 신고 복사본 (복사해서 붙여넣기용)
- 신고인이 국민신문고 민원 내용란에 그대로 복사·붙여넣기 할 수 있도록 육하원칙에 맞춘 공식 민원 신청서 텍스트를 코드블록(```) 안에 작성해 줄 것. (피신고 의료기관명, 위반 매체, 위반 일시 공란 표시 포함)

### 5. 국민신문고 및 보건소 신고 절차 요약
- **국민신문고 온라인 신고:** [국민신문고 바로가기](https://www.epeople.go.kr) 접속 → 민원신청 → 피신고 의료기관 소재지 **관할 보건소**를 처리기관으로 지정 → 위 '신고 복사본' 붙여넣기 및 캡처 이미지 첨부
- **관할 보건소 유선/방문 신고:** 해당 치과(의료기관)가 위치한 시·군·구 보건소 **의약무팀(의료기관 지도·점검 담당)**으로 전화하여 불법의료광고 민원 접수 요청
"""

@app.post("/api/analyze")
async def analyze_ad(
    file: UploadFile = File(...),
    source_url: str = Form(default="미입력")
):
    try:
        image_bytes = await file.read()
        img = Image.open(io.BytesIO(image_bytes))
        
        prompt = f"첨부된 의료광고 스크린샷을 분석해 주세요. (광고 출처/URL: {source_url})"
        
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[img, prompt],
            config=types.GenerateContentConfig(
                system_instruction=SYSTEM_INSTRUCTION,
                temperature=0.2, # 법령 판독의 일관성을 위해 낮은 온도 설정
            )
        )
        return {"status": "success", "result": response.text}
    except Exception as e:
        return {"status": "error", "message": str(e)}