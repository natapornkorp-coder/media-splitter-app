import streamlit as st
from moviepy.editor import VideoFileClip, AudioFileClip
import os
import math
import zipfile
import tempfile

st.set_page_config(page_title="Media Splitter App", page_icon="✂️")

st.title("✂️ Webapp ตัดแบ่งไฟล์ Video / Audio")
st.write("อัปโหลดไฟล์ของคุณ และกำหนดความยาว (นาที) ของแต่ละส่วนที่ต้องการแบ่ง")

# 1. ส่วนรับไฟล์จากผู้ใช้
uploaded_file = st.file_uploader("เลือกไฟล์ Video หรือ Audio (รองรับ mp4, mp3, wav)", type=['mp4', 'mp3', 'wav'])

# 2. ส่วนกำหนดค่าการตัด
split_duration_minutes = st.number_input("ต้องการแบ่งความยาวส่วนละกี่นาที?", min_value=1.0, value=5.0, step=1.0)

if uploaded_file is not None:
    st.success(f"อัปโหลดไฟล์ {uploaded_file.name} สำเร็จ!")
    
    if st.button("เริ่มทำการตัดแบ่งไฟล์"):
        with st.spinner('กำลังประมวลผล... อาจใช้เวลาสักครู่ขึ้นอยู่กับขนาดไฟล์'):
            try:
                # บันทึกไฟล์ที่อัปโหลดลง temp folder ก่อน
                tfile = tempfile.NamedTemporaryFile(delete=False) 
                tfile.write(uploaded_file.read())
                
                # ตรวจสอบว่าเป็นไฟล์วิดีโอหรือเสียง
                is_audio = uploaded_file.name.lower().endswith(('.mp3', '.wav'))
                
                if is_audio:
                    clip = AudioFileClip(tfile.name)
                else:
                    clip = VideoFileClip(tfile.name)

                total_duration = clip.duration # วินาที
                split_duration_seconds = split_duration_minutes * 60
                
                # คำนวณจำนวนไฟล์ทั้งหมด
                num_parts = math.ceil(total_duration / split_duration_seconds)
                
                # สร้างที่เก็บไฟล์ ZIP
                zip_path = "splitted_files.zip"
                with zipfile.ZipFile(zip_path, 'w') as zipf:
                    for i in range(num_parts):
                        start_time = i * split_duration_seconds
                        end_time = min((i + 1) * split_duration_seconds, total_duration)
                        
                        # ตัดไฟล์
                        subclip = clip.subclip(start_time, end_time)
                        
                        # ตั้งชื่อไฟล์ใหม่
                        ext = os.path.splitext(uploaded_file.name)[1]
                        base_name = os.path.splitext(uploaded_file.name)[0]
                        part_filename = f"{base_name}_part{i+1}{ext}"
                        
                        # บันทึกไฟล์ย่อย
                        if is_audio:
                            subclip.write_audiofile(part_filename, logger=None)
                        else:
                            subclip.write_videofile(part_filename, codec="libx264", audio_codec="aac", logger=None)
                            
                        # นำไฟล์ย่อยใส่ใน ZIP
                        zipf.write(part_filename)
                        
                        # ลบไฟล์ย่อยออกจากระบบเพื่อประหยัดพื้นที่
                        os.remove(part_filename)

                clip.close()
                os.remove(tfile.name) # ลบไฟล์ต้นฉบับใน temp

                st.success("🎉 ตัดแบ่งไฟล์เสร็จสมบูรณ์!")
                
                # 3. สร้างปุ่มดาวน์โหลดไฟล์ ZIP
                with open(zip_path, "rb") as fp:
                    st.download_button(
                        label="⬇️ ดาวน์โหลดไฟล์ทั้งหมด (ZIP)",
                        data=fp,
                        file_name="splitted_files.zip",
                        mime="application/zip"
                    )
                    
            except Exception as e:
                st.error(f"เกิดข้อผิดพลาด: {e}")