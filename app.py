import streamlit as st
import os
import requests
from openai import OpenAI
from moviepy.editor import ImageClip, concatenate_videoclips

st.set_page_config(page_title="셀프 더빙 영상 공장", layout="wide")
st.title("🎤 에러 해결용 영상 제작기 (직접 더빙)")

st.sidebar.header("설정")
openai_key = st.sidebar.text_input("OpenAI API Key", type="password")
scene_duration = st.sidebar.slider("한 장면당 재생 시간(초)", 3, 10, 5)

topic = st.text_input("영상 주제를 입력하세요", "우주의 신비")

if st.button("영상 제작 시작"):
    if not openai_key:
        st.error("OpenAI API 키를 입력해주세요!")
    else:
        with st.spinner("AI가 작업 중입니다..."):
            try:
                # 1. API 클라이언트 설정 및 키 확인
                client = OpenAI(api_key=openai_key.strip())
                
                # 2. 대본 생성 테스트
                st.write("📝 1단계: 대본을 생성 중입니다...")
                script_res = client.chat.completions.create(
                    model="gpt-4o", 
                    messages=[{"role": "user", "content": f"주제 '{topic}'로 쇼츠 대본 2장면만 써줘. 형식은 '자막:내용 / 프롬프트:영어묘사'이고 장면 사이엔 ##를 넣어."}]
                )
                raw_script = script_res.choices[0].message.content
                scenes = [s.strip() for s in raw_script.split("##") if "/" in s]

                if not scenes:
                    st.error(f"대본 형식 오류! AI 답변: {raw_script}")
                    st.stop()

                video_clips = []
                captions = []

                # 3. 이미지 생성 및 클립 제작
                for i, scene in enumerate(scenes):
                    parts = scene.split("/")
                    caption = parts[0].replace("자막:", "").strip()
                    img_p = parts[1].replace("프롬프트:", "").strip()
                    
                    st.write(f"🖼️ 2단계: {i+1}번 이미지를 그리는 중... (DALL-E 3)")
                    
                    try:
                        # 여기가 핵심! 4달러가 있어도 여기서 에러가 나면 이유를 출력합니다.
                        img_res = client.images.generate(
                            model="dall-e-3", 
                            prompt=f"Cinematic realistic, {img_p}", 
                            n=1, size="1024x1024"
                        )
                        img_url = img_res.data[0].url
                        img_path = f"img_{i}.jpg"
                        with open(img_path, "wb") as f:
                            f.write(requests.get(img_url).content)
                        
                        clip = ImageClip(img_path).set_duration(scene_duration)
                        video_clips.append(clip)
                        captions.append(caption)
                        st.write(f"✅ {i+1}번 장면 생성 성공!")

                    except Exception as img_err:
                        # 4달러 충전에도 안 되는 진짜 이유를 여기서 보여줍니다.
                        st.error(f"❌ {i+1}번 이미지 생성 실패! 상세이유: {img_err}")

                # 4. 최종 합치기
                if video_clips:
                    final = concatenate_videoclips(video_clips, method="compose")
                    final.write_videofile("dub_video.mp4", fps=24, codec="libx264")
                    st.success("🎉 영상이 완성되었습니다!")
                    st.video("dub_video.mp4")
                    for c in captions: st.info(f"더빙 자막: {c}")
                else:
                    st.error("합칠 이미지가 하나도 생성되지 않았습니다. 위쪽 에러 메시지를 확인하세요.")

            except Exception as e:
                st.error(f"🔥 전체 프로세스 오류: {e}")
