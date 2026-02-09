import streamlit as st
import os
import requests
from openai import OpenAI
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="AI 유튜브 공장", layout="wide")
st.title("🎬 AI 유튜브 자동 제작 프로그램")

# 사이드바 설정
st.sidebar.header("설정")
openai_key = st.sidebar.text_input("OpenAI API Key", type="password")
eleven_key = st.sidebar.text_input("ElevenLabs API Key", type="password")

topic = st.text_input("만들고 싶은 영상의 주제를 입력하세요", "블랙홀의 비밀")

if st.button("영상 제작 시작"):
    if not openai_key or not eleven_key:
        st.error("API 키를 사이드바에 먼저 입력해주세요!")
    else:
        with st.spinner("AI가 대본과 영상을 생성 중입니다..."):
            try:
                client = OpenAI(api_key=openai_key)
                
                # 1. 대본 생성 (장면 구분을 더 명확하게 요청)
                prompt = f"주제 '{topic}'로 유튜브 쇼츠용 2장면 대본을 써줘. 각 장면은 반드시 '대사: ... / 프롬프트: ...' 형식을 지켜주고, 장면 사이에는 '##'를 넣어줘."
                res = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": prompt}]
                )
                raw_script = res.choices[0].message.content
                # 빈 칸 제거 및 정확한 분리
                scenes = [s.strip() for s in raw_script.split("##") if len(s.strip()) > 10]
                
                clips = []
                for i, scene in enumerate(scenes):
                    st.write(f"🎨 {i+1}번 장면 생성 중...")
                    
                    # 대사와 프롬프트 추출
                    parts = scene.split("/")
                    line = parts[0].replace("대사:", "").strip()
                    img_prompt = parts[1].replace("프롬프트:", "").strip() if len(parts) > 1 else line

                    # 2. 이미지 생성
                    img_res = client.images.generate(
                        model="dall-e-3",
                        prompt=f"Cinematic realistic style, {img_prompt}",
                        n=1, size="1024x1024"
                    )
                    img_path = f"img_{i}.jpg"
                    with open(img_path, "wb") as f:
                        f.write(requests.get(img_res.data[0].url).content)
                    
                    # 3. 음성 생성 (ElevenLabs)
                    v_url = "https://api.elevenlabs.io/v1/text-to-speech/pNInz6obpgDQGcFmaJgB"
                    headers = {"xi-api-key": eleven_key, "Content-Type": "application/json"}
                    v_res = requests.post(v_url, json={"text": line, "model_id": "eleven_multilingual_v2"}, headers=headers)
                    audio_path = f"audio_{i}.mp3"
                    with open(audio_path, "wb") as f:
                        f.write(v_res.content)
                    
                    # 4. 클립 합치기
                    audio = AudioFileClip(audio_path)
                    clip = ImageClip(img_path).set_duration(audio.duration).set_audio(audio)
                    clips.append(clip)
                
                # 5. 최종 렌더링
                final = concatenate_videoclips(clips, method="compose")
                final.write_videofile("result.mp4", fps=24, codec="libx264")
                
                st.success("✅ 제작 완료!")
                st.video("result.mp4")
                with open("result.mp4", "rb") as file:
                    st.download_button("내 폰/PC로 다운로드", file, "my_video.mp4")
                    
            except Exception as e:
                st.error(f"오류 발생: {e}")
