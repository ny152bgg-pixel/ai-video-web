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

topic = st.text_input("만들고 싶은 영상의 주제를 입력하세요", "우주의 신비")

if st.button("영상 제작 시작"):
    if not openai_key or not eleven_key:
        st.error("사이드바에 API 키를 먼저 입력해주세요!")
    else:
        with st.spinner("AI가 영상을 굽고 있습니다... (약 1~2분 소요)"):
            try:
                client = OpenAI(api_key=openai_key.strip()) # 공백 제거
                
                # 1. 대본 생성
                prompt = f"주제 '{topic}'로 2장면의 짧은 유튜브 쇼츠 대본을 써줘. 각 장면은 '대사: ... / 프롬프트: ...' 형식으로 쓰고 장면 사이에 '##'를 넣어줘."
                res = client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": prompt}])
                raw_script = res.choices[0].message.content
                scenes = [s.strip() for s in raw_script.split("##") if "/" in s]

                video_clips = []
                for i, scene in enumerate(scenes):
                    st.write(f"🎞️ {i+1}번 장면 작업 중...")
                    
                    # 정보 추출
                    parts = scene.split("/")
                    line = parts[0].replace("대사:", "").strip()
                    img_p = parts[1].replace("프롬프트:", "").strip()

                    # 2. 이미지 생성 (DALL-E 3)
                    img_res = client.images.generate(model="dall-e-3", prompt=img_p, n=1, size="1024x1024")
                    img_data = requests.get(img_res.data[0].url).content
                    img_path = f"img_{i}.jpg"
                    with open(img_path, "wb") as f: f.write(img_data)

                    # 3. 음성 생성 (ElevenLabs) - 에러 방어 로직 추가
                    v_url = "https://api.elevenlabs.io/v1/text-to-speech/pNInz6obpgDQGcFmaJgB"
                    headers = {"xi-api-key": eleven_key.strip()}
                    v_res = requests.post(v_url, json={"text": line, "model_id": "eleven_multilingual_v2"}, headers=headers)
                    
                    audio_path = f"audio_{i}.mp3"
                    if v_res.status_code == 200:
                        with open(audio_path, "wb") as f: f.write(v_res.content)
                        # 파일이 정상적인지 크기 확인 (최소 1KB 이상)
                        if os.path.getsize(audio_path) > 100:
                            try:
                                audio_clip = AudioFileClip(audio_path)
                                img_clip = ImageClip(img_path).set_duration(audio_clip.duration).set_audio(audio_clip)
                                video_clips.append(img_clip)
                            except:
                                st.warning(f"{i+1}번 음성 파일 분석 실패. 이미지만 사용합니다.")
                        else:
                             st.warning(f"{i+1}번 음성이 비어있습니다.")
                    else:
                        st.error(f"ElevenLabs 에러: {v_res.text}")

                # 4. 최종 결과물 제작
                if video_clips:
                    final_video = concatenate_videoclips(video_clips, method="compose")
                    final_video.write_videofile("final_out.mp4", fps=24, codec="libx264")
                    st.success("🎉 영상 제작 완료!")
                    st.video("final_out.mp4")
                    with open("final_out.mp4", "rb") as f:
                        st.download_button("영상 다운로드", f, "video.mp4")
                else:
                    st.error("영상을 합칠 소스가 부족합니다. API 키의 잔액이나 설정을 확인해주세요.")

            except Exception as e:
                st.error(f"치명적 오류 발생: {e}")
