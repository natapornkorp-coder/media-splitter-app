import streamlit as st
from moviepy.editor import VideoFileClip, AudioFileClip
import os
import math
import zipfile
import tempfile

st.set_page_config(page_title="Media Splitter App", page_icon="✂️")

st.title("✂️ Webapp ตัดแบ่งไฟล์ Video / Audio ตามขนาด (MB)")
st.write("อัปโหลดไฟล์ของคุณ และเลือกขนาด (MB) ของแต่ละส่วนที่ต้องการแบ่ง")

# แจ้งเตือนผู้ใช้เกี่ยวกับการคำนวณขนาดไฟล์
st.info("💡 หมายเหตุ: การตัดแบ่งตามขนาดไฟล์ (MB) เป็นการคำนวณเวลาโดยประมาณจากขนาดไฟล์ต้นฉบับ ขนาดไฟล์ที่ตัดออกมาอาจจะมีค่ามากหรือน้อยกว่าที่เลือกไว้เล็กน้อย ขึ้นอยู่กับ Bitrate ของวิดีโอครับ")

# 1. ส่วนรับไฟล์จากผู้ใช้
uploaded_file = st.file_uploader("เลือกไฟล์ Video หรือ Audio (รองรับ mp4, mp3, wav)", type=['mp4', 'mp3', 'wav'])

# 2. ส่วนกำหนดค่าการตัด (เปลี่ยนเป็น Dropdown List 100-200 MB เพิ่มทีละ 10)
# สร้าง list ตัวเลข [100, 110, 120, ..., 200]
size_options = list(range(100, 210, 10)) 
target_size_mb = st.selectbox("ต้องการแบ่งไฟล์ขนาดประมาณส่วนละกี่ MB?", options=size_options, index=0)

if uploaded_file is not None:
    # คำนวณขนาดไฟล์ต้นฉบับที่อัปโหลดเข้ามาเป็น MB
    total_size_mb = uploaded_file.size / (1024 * 1024)
    st.success(f"อัปโหลดไฟล์ {uploaded_file.name} สำเร็จ! (ขนาดไฟล์ต้นฉบับ: {total_size_mb:.2f} MB)")
    
    if st.button("เริ่มทำการตัดแบ่งไฟล์"):
        with st.spinner('กำลังประมวลผล... อาจใช้เวลาสักครู่ขึ้นอยู่กับขนาดไฟล์'):
            try:
                # บันทึกไฟล์ที่อัปโหลดลง temp folder ก่อน
                tfile = tempfile.NamedTemporaryFile(delete=False) 
                tfile.write(uploaded_file.read())
                tfile.close() # ปิดไฟล์ก่อนให้ moviepy เรียกใช้งาน
                
                # ตรวจสอบว่าเป็นไฟล์วิดีโอหรือเสียง
                is_audio = uploaded_file.name.lower().endswith(('.mp3', '.wav'))
                
                if is_audio:
                    clip = AudioFileClip(tfile.name)
                else:
                    clip = VideoFileClip(tfile.name)

                total_duration = clip.duration # วินาที
                
                # ตรวจสอบว่าไฟล์เล็กกว่าที่ต้องการแบ่งหรือไม่
                if total_size_mb <= target_size_mb:
                    split_duration_seconds = total_duration
                    num_parts = 1
                    st.warning("ขนาดไฟล์ต้นฉบับเล็กกว่าหรือเท่ากับขนาดที่ต้องการแบ่ง ระบบจะสร้างไฟล์เดียวครับ")
                else:
                    # คำนวณความยาวของเวลา (วินาที) ในแต่ละ Part ตามสัดส่วนของขนาดไฟล์
                    # เช่น ถ้าต้องการ 100MB จากไฟล์เต็ม 500MB = ตัดเวลาทีละ 1/5 ของความยาวทั้งหมด
                    split_duration_seconds = total_duration * (target_size_mb / total_size_mb)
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
