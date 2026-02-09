import streamlit as st
import os
import requests
from openai import OpenAI
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="AI 유튜브 공장", layout="wide")

st.title("🎬 AI 유튜브 자동 제작 프로그램")
st.sidebar.header("설정")

# 사용자가 직접 API 키를 입력하게 하여 보안 유지
openai_key = st.sidebar.text_input("OpenAI API Key", type="password")
eleven_key = st.sidebar.text_input("ElevenLabs API Key", type="password")

topic = st.text_input("만들고 싶은 영상의 주제를 입력하세요", "예: 조선시대의 기이한 사건")

if st.button("영상 제작 시작"):
    if not openai_key or not eleven_key:
        st.error("API 키를 먼저 입력해주세요!")
    else:
        with st.spinner("AI가 열일 중입니다... 잠시만 기다려주세요."):
            try:
                client = OpenAI(api_key=openai_key)
                
                # 1. 대본 생성
                res = client.chat.completions.create(
                    model="gpt-4o",
                    messages=[{"role": "user", "content": f"주제 '{topic}'로 2장면의 짧은 유튜브 대본을 써줘. 각 장면은 '대사'와 '영어 이미지 프롬프트'로 구성하고 각 장면 끝에 '##'를 붙여줘."}]
                )
                scenes = res.choices[0].message.content.split("##")[:2]
                
                clips = []
                for i, scene in enumerate(scenes):
                    st.write(f"🎨 {i+1}번 장면 생성 중...")
                    # 이미지 생성
                    img_res = client.images.generate(model="dall-e-3", prompt=scene, n=1, size="1024x1024")
                    img_path = f"img_{i}.jpg"
                    with open(img_path, "wb") as f: f.write(requests.get(img_res.data[0].url).content)
                    
                    # 음성 생성
                    v_url = "https://api.elevenlabs.io/v1/text-to-speech/pNInz6obpgDQGcFmaJgB"
                    v_res = requests.post(v_url, json={"text": scene[:100]}, headers={"xi-api-key": eleven_key})
                    audio_path = f"audio_{i}.mp3"
                    with open(audio_path, "wb") as f: f.write(v_res.content)
                    
                    # 클립 합치기
                    audio = AudioFileClip(audio_path)
                    clip = ImageClip(img_path).set_duration(audio.duration).set_audio(audio)
                    clips.append(clip)
                
                # 최종 영상 합치기
                final = concatenate_videoclips(clips, method="compose")
                final.write_videofile("result.mp4", fps=24, codec="libx264")
                
                # 결과물 출력 및 다운로드
                st.success("✅ 제작 완료!")
                st.video("result.mp4")
                with open("result.mp4", "rb") as file:
                    st.download_button("영상 내 폰/PC로 다운로드", file, "my_video.mp4")
                    
            except Exception as e:
                st.error(f"오류 발생: {e}")
