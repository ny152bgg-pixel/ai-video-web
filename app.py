import streamlit as st
import os
import requests
from openai import OpenAI
from moviepy.editor import ImageClip, concatenate_videoclips

st.set_page_config(page_title="셀프 더빙 영상 공장", layout="wide")
st.title("🎤 직접 더빙하는 AI 영상 제작기")

# 사이드바 설정
st.sidebar.header("설정")
openai_key = st.sidebar.text_input("OpenAI API Key", type="password")

# 더빙하기 편하게 한 장면당 시간을 조절할 수 있게 했습니다.
scene_duration = st.sidebar.slider("한 장면당 재생 시간(초)", 3, 10, 5)

topic = st.text_input("영상 주제를 입력하세요", "우주에서 가장 맛있는 음식 TOP 3")

if st.button("영상 제작 시작"):
    if not openai_key:
        st.error("OpenAI API 키를 입력해주세요!")
    else:
        with st.spinner("이미지를 생성하고 영상을 구성 중입니다..."):
            try:
                client = OpenAI(api_key=openai_key.strip())
                
                # 1. 대본 및 이미지 묘사 생성
                st.write("📝 대본과 이미지 프롬프트 구성 중...")
                prompt = f"주제 '{topic}'로 3장면의 짧은 쇼츠 대본을 써줘. 각 장면은 '자막: ... / 이미지프롬프트: (영어)' 형식으로 쓰고 장면 사이에는 '##'를 넣어줘."
                res = client.chat.completions.create(
                    model="gpt-4o", 
                    messages=[{"role": "user", "content": prompt}]
                )
                raw_script = res.choices[0].message.content
                scenes = [s.strip() for s in raw_script.split("##") if "/" in s]

                video_clips = []
                captions_to_read = [] # 나중에 화면에 보여줄 자막 리스트

                for i, scene in enumerate(scenes):
                    st.write(f"🖼️ {i+1}번 장면 이미지 생성 중...")
                    parts = scene.split("/")
                    caption = parts[0].replace("자막:", "").strip()
                    img_p = parts[1].replace("이미지프롬프트:", "").strip()
                    captions_to_read.append(caption)

                    # 2. 이미지 생성 (DALL-E 3) - 충전된 4달러를 여기서 사용합니다.
                    img_res = client.images.generate(
                        model="dall-e-3", 
                        prompt=f"Cinematic realistic, {img_p}", 
                        n=1, size="1024x1024"
                    )
                    img_path = f"img_{i}.jpg"
                    with open(img_path, "wb") as f:
                        f.write(requests.get(img_res.data[0].url).content)

                    # 3. 클립 제작 (소리 없이 이미지로만 구성)
                    img_clip = ImageClip(img_path).set_duration(scene_duration)
                    video_clips.append(img_clip)

                # 4. 최종 영상 합치기
                if video_clips:
                    final_video = concatenate_videoclips(video_clips, method="compose")
                    final_video.write_videofile("dubbing_ready.mp4", fps=24, codec="libx264")
                    
                    st.success("🎉 영상 제작 완료! 이제 더빙할 준비를 하세요.")
                    st.video("dubbing_ready.mp4")
                    
                    # 5. 더빙 가이드 자막 표시
                    st.subheader("📋 아래 자막을 보면서 더빙하세요!")
                    for idx, text in enumerate(captions_to_read):
                        st.info(f"장면 {idx+1}: {text}")
                    
                    with open("dubbing_ready.mp4", "rb") as f:
                        st.download_button("📥 영상 다운로드", f, "my_video.mp4")
                else:
                    st.error("영상을 합칠 재료가 생성되지 않았습니다.")

            except Exception as e:
                st.error(f"오류 발생: {e}")
