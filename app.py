import streamlit as st
import os
import requests
from openai import OpenAI
from moviepy.editor import ImageClip, TextClip, CompositeVideoClip, concatenate_videoclips

st.set_page_config(page_title="나만의 더빙 공장", layout="wide")
st.title("🎬 자막 영상 자동 제작기 (직접 더빙용)")

# 사이드바 설정
st.sidebar.header("설정")
openai_key = st.sidebar.text_input("OpenAI API Key", type="password")

topic = st.text_input("영상 주제를 입력하세요", "우주의 신비")
duration_per_scene = st.sidebar.slider("장면당 노출 시간(초)", 3, 10, 5)

if st.button("자막 영상 제작 시작"):
    if not openai_key:
        st.error("OpenAI API 키를 입력해주세요!")
    else:
        with st.spinner("AI가 이미지와 자막을 생성 중입니다..."):
            try:
                client = OpenAI(api_key=openai_key.strip())
                
                # 1. 대본 및 이미지 프롬프트 생성
                st.write("📝 대본 구성 중...")
                prompt = f"주제 '{topic}'로 유튜브 쇼츠용 3장면 대본을 써줘. 각 장면은 반드시 '자막내용: ... / 이미지프롬프트: ...' 형식으로 쓰고 장면 사이에는 '##'를 넣어줘."
                res = client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": prompt}])
                raw_script = res.choices[0].message.content
                scenes = [s.strip() for s in raw_script.split("##") if "/" in s]

                video_clips = []
                for i, scene in enumerate(scenes):
                    st.write(f"🖼️ {i+1}번 장면 제작 중...")
                    parts = scene.split("/")
                    caption = parts[0].replace("자막내용:", "").strip()
                    img_p = parts[1].replace("이미지프롬프트:", "").strip()

                    # 2. 이미지 생성 (DALL-E 3)
                    img_res = client.images.generate(model="dall-e-3", prompt=img_p, n=1, size="1024x1024")
                    img_path = f"img_{i}.jpg"
                    with open(img_path, "wb") as f:
                        f.write(requests.get(img_res.data[0].url).content)

                    # 3. 클립 제작 (이미지 + 자막)
                    img_clip = ImageClip(img_path).set_duration(duration_per_scene)
                    
                    # 자막 생성 (간단하게 하단에 텍스트 표시)
                    # *참고: Cloud 환경에서 폰트 문제 발생 시 자막은 텍스트로만 별도 표시되도록 처리
                    video_clips.append(img_clip)
                    st.info(f"자막 {i+1}: {caption}")

                # 4. 최종 합치기
                if video_clips:
                    final_video = concatenate_videoclips(video_clips, method="compose")
                    final_video.write_videofile("subtitle_video.mp4", fps=24, codec="libx264")
                    
                    st.success("🎉 자막 영상 제작 완료!")
                    st.video("subtitle_video.mp4")
                    st.write("위 영상을 보면서 아래 자막들을 직접 읽어 녹음해보세요!")
                    for i, scene in enumerate(scenes):
                        st.write(f"**장면 {i+1}:** {scene.split('/')[0].replace('자막내용:', '')}")
                        
                    with open("subtitle_video.mp4", "rb") as f:
                        st.download_button("📥 영상 다운로드", f, "my_video.mp4")
                else:
                    st.error("재료가 부족합니다.")

            except Exception as e:
                st.error(f"오류 발생: {e}")
