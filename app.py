import streamlit as st
import os
import requests
from openai import OpenAI
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

st.set_page_config(page_title="자동 영상 공장 v3", layout="wide")
st.title("🎬 AI 자동 제작 프로그램 (오류 수정판)")

# 사이드바 설정
st.sidebar.header("설정")
openai_key = st.sidebar.text_input("OpenAI API Key", type="password")
eleven_key = st.sidebar.text_input("ElevenLabs API Key", type="password")

topic = st.text_input("영상 주제를 입력하세요", "알려지지 않은 심해 생명체")

if st.button("영상 제작 시작"):
    if not openai_key or not eleven_key:
        st.error("두 가지 API 키를 모두 입력해주세요!")
    else:
        with st.spinner("이미지와 음성을 생성 중입니다..."):
            try:
                client = OpenAI(api_key=openai_key.strip())
                
                # 1. 대본 생성 (더 명확한 지시)
                prompt = f"주제 '{topic}'로 2장면의 짧은 쇼츠 대본을 써줘. 형식은 반드시 '대사: 내용 / 프롬프트: 영어묘사'로 지켜주고 각 장면 사이엔 '##'를 넣어줘."
                res = client.chat.completions.create(
                    model="gpt-4o", 
                    messages=[{"role": "system", "content": "너는 영상 제작자야."}, {"role": "user", "content": prompt}]
                )
                raw_script = res.choices[0].message.content
                scenes = [s.strip() for s in raw_script.split("##") if "/" in s or ":" in s]

                video_clips = []
                for i, scene in enumerate(scenes):
                    st.write(f"🎞️ {i+1}번 장면 처리 중...")
                    
                    # 텍스트 추출 로직 강화
                    if "/" in scene:
                        line = scene.split("/")[0].split(":")[-1].strip()
                        img_p = scene.split("/")[-1].split(":")[-1].strip()
                    else:
                        line = scene[:30]
                        img_p = scene[:50]

                    # 2. 이미지 생성 (DALL-E 3)
                    img_res = client.images.generate(model="dall-e-3", prompt=f"Cinematic, high quality, {img_p}", n=1, size="1024x1024")
                    img_path = f"img_{i}.jpg"
                    with open(img_path, "wb") as f:
                        f.write(requests.get(img_res.data[0].url).content)

                    # 3. 음성 생성 (ElevenLabs)
                    v_url = f"https://api.elevenlabs.io/v1/text-to-speech/pNInz6obpgDQGcFmaJgB"
                    v_res = requests.post(v_url, json={"text": line, "model_id": "eleven_multilingual_v2"}, headers={"xi-api-key": eleven_key.strip()})
                    
                    if v_res.status_code == 200:
                        audio_path = f"audio_{i}.mp3"
                        with open(audio_path, "wb") as f:
                            f.write(v_res.content)
                        
                        # 4. 합성
                        audio = AudioFileClip(audio_path)
                        clip = ImageClip(img_path).set_duration(audio.duration).set_audio(audio)
                        video_clips.append(clip)
                    else:
                        st.warning(f"{i+1}번 음성 생성 실패 (ElevenLabs 잔액 확인 필요)")

                if video_clips:
                    final_video = concatenate_videoclips(video_clips, method="compose")
                    final_video.write_videofile("final_video.mp4", fps=24, codec="libx264")
                    st.success("🎉 제작 완료!")
                    st.video("final_video.mp4")
                    with open("final_video.mp4", "rb") as f:
                        st.download_button("다운로드", f, "result.mp4")
                else:
                    st.error("영상을 합칠 소스가 없습니다. ElevenLabs 잔액을 확인해보세요.")

            except Exception as e:
                st.error(f"오류: {e}")
