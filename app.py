import streamlit as st
import os
import requests
import re
from openai import OpenAI
from moviepy.editor import ImageClip, concatenate_videoclips

st.set_page_config(page_title="셀프 더빙 영상 공장", layout="wide")
st.title("🎬 진짜 완성되는 AI 영상 제작기")

st.sidebar.header("설정")
openai_key = st.sidebar.text_input("OpenAI API Key", type="password")
scene_duration = st.sidebar.slider("장면당 시간(초)", 3, 15, 7)

topic = st.text_input("영상 주제를 입력하세요", "블랙홀의 비밀")

if st.button("영상 제작 시작"):
    if not openai_key:
        st.error("OpenAI API 키를 입력해주세요!")
    else:
        with st.spinner("AI가 영상을 생성 중입니다..."):
            try:
                client = OpenAI(api_key=openai_key.strip())
                
                # 1. 대본 생성 (더 강력한 지시어 사용)
                prompt = f"주제 '{topic}'로 쇼츠 대본 2장면을 써줘. 각 장면은 반드시 '자막: ...'으로 시작하고 바로 다음 줄에 '프롬프트: (영어묘사)'를 써줘. 장면 사이에는 반드시 ##를 넣어줘."
                res = client.chat.completions.create(
                    model="gpt-4o", 
                    messages=[{"role": "system", "content": "너는 정확한 형식을 지키는 영상 제작 AI야."}, {"role": "user", "content": prompt}]
                )
                raw_text = res.choices[0].message.content
                st.write("📝 대본 생성 완료!")

                # 2. 대본 해석 (정규 표현식으로 유연하게 추출)
                # ##가 없어도 '자막:' 이라는 단어를 기준으로 장면을 나눕니다.
                raw_scenes = re.split(r'##|자막:', raw_text)
                scenes = []
                for s in raw_scenes:
                    if '프롬프트:' in s:
                        parts = s.split('프롬프트:')
                        cap = parts[0].replace(':', '').strip()
                        pmp = parts[1].strip()
                        scenes.append({'caption': cap, 'prompt': pmp})

                if not scenes:
                    st.error("대본 해석 실패. AI 답변 형식이 맞지 않습니다. 다시 시도해 주세요.")
                    st.text_area("AI 답변 내용", raw_text)
                    st.stop()

                video_clips = []
                final_captions = []

                # 3. 이미지 생성 및 합성
                for i, s in enumerate(scenes[:2]): # 안전하게 2장면만 처리
                    st.write(f"🖼️ {i+1}번 장면 이미지 생성 중...")
                    try:
                        img_res = client.images.generate(
                            model="dall-e-3",
                            prompt=f"Cinematic photo of {s['prompt']}",
                            n=1, size="1024x1024"
                        )
                        img_url = img_res.data[0].url
                        img_path = f"img_{i}.jpg"
                        with open(img_path, "wb") as f:
                            f.write(requests.get(img_url).content)
                        
                        clip = ImageClip(img_path).set_duration(scene_duration)
                        video_clips.append(clip)
                        final_captions.append(s['caption'])
                        st.write(f"✅ {i+1}번 장면 준비 완료")
                    except Exception as e:
                        st.error(f"{i+1}번 이미지 생성 중 오류: {e}")

                # 4. 최종 결과물
                if video_clips:
                    final_video = concatenate_videoclips(video_clips, method="compose")
                    final_video.write_videofile("final_dub.mp4", fps=24, codec="libx264")
                    st.success("🎉 영상 제작 성공!")
                    st.video("final_dub.mp4")
                    for c in final_captions:
                        st.info(f"🎤 읽을 자막: {c}")
                    with open("final_dub.mp4", "rb") as f:
                        st.download_button("📥 영상 다운로드", f, "video.mp4")

            except Exception as e:
                st.error(f"오류 발생: {e}")
