import os
import time
import subprocess
from faster_whisper import WhisperModel

# ================= 配置区 =================
URL_FILE = "urls.txt"  # 刚才清洗好的 12 个链接存放的文件
COURSE_NAME = "古代诗歌鉴赏_复习"  # 最终生成的音频和笔记文件的前缀
# ==========================================

print("🤖 正在唤醒显卡，从本地硬盘加载 large-v3 大模型...")
# 纯离线加载 large-v3，启用 GPU 加速和 float16 半精度节省显存
model = WhisperModel("./models/large-v3", device="cuda", compute_type="float16")

if not os.path.exists(URL_FILE):
    print(f"❌ 找不到 {URL_FILE} 文件，请确认文件是否存在！")
    exit()

with open(URL_FILE, "r", encoding="utf-8") as f:
    # 读取链接并自动过滤掉空行
    urls = [line.strip() for line in f if line.strip()]

print(f"🎯 成功读取到 {len(urls)} 节课程链接，全自动流水线启动！\n")

for index, m3u8_url in enumerate(urls, start=1):
    print("=" * 50)
    print(f"▶️ 正在处理第 {index}/{len(urls)} 节课...")

    audio_file = f"{COURSE_NAME}_第{index}节.mp3"
    note_file = f"{COURSE_NAME}_第{index}节_笔记.md"
    # audio_file = f"{COURSE_NAME}_第{index}节.mp3"
    # note_file = f"{COURSE_NAME}_第{index}节_笔记.md"

    # ➕ 新增：断点续传智能检测
    if os.path.exists(note_file):
        print(f"⏭️ 检测到笔记 {note_file} 已存在，自动跳过第 {index} 节...")
        continue
    # ---------------- 阶段一：FFmpeg 极速下载纯音频 ----------------
    print(f"📥 阶段 1: FFmpeg 介入，开始抽离并下载纯音频 (丢弃视频画面)...")
    ffmpeg_cmd = [
        "ffmpeg",
        "-i", m3u8_url,
        "-vn",  # 核心参数：不要视频，只要声音
        "-c:a", "libmp3lame",  # 编码为 mp3 格式
        "-y",  # 如果同名文件已存在则自动覆盖
        audio_file
    ]

    try:
        # 调用命令行执行下载，隐藏乱七八糟的底层日志
        subprocess.run(ffmpeg_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        print(f"✅ 音频下载完成: {audio_file}")
    except subprocess.CalledProcessError:
        print(f"❌ 第 {index} 节课下载失败，可能是链接失效或网络抖动，自动跳过处理。")
        continue

        # ---------------- 阶段二：Whisper 文科高精度转录 ----------------
    print(f"📝 阶段 2: 正在调用 GPU 进行文科高精度纯离线识别...")
    start_time = time.time()

    try:
        segments, info = model.transcribe(
            audio_file,
            language="zh",
            beam_size=5,
            vad_filter=True,  # 物理级人声检测，过滤无声片段，防幻觉
            condition_on_previous_text=False,  # 关闭强制上下文，防止“谢谢大家”死循环

            # ⬇️ 核心引擎微调：注入中国古代文学专属提示词 ⬇️
            initial_prompt="以下是大学课程《中国古代诗歌鉴赏》的课堂录音。包含关键术语：诗经、楚辞、唐诗、宋词、乐府、绝句、律诗、平仄、押韵、意象、意境、赋比兴、浪漫主义、现实主义，以及李白、杜甫、苏轼等诗人的生平介绍与诗词原文赏析。"
        )

        with open(note_file, "w", encoding="utf-8") as nf:
            nf.write(f"# {COURSE_NAME} - 第 {index} 节课语音笔记\n\n")
            for segment in segments:
                # 换算标准的时间戳格式 [HH:MM:SS]
                start_min, start_sec = divmod(int(segment.start), 60)
                start_hour, start_min = divmod(start_min, 60)
                timestamp = f"[{start_hour:02d}:{start_min:02d}:{start_sec:02d}]"

                line = f"{timestamp} {segment.text}"
                nf.write(line + "\n\n")

        print(f"✨ 第 {index} 节识别搞定！耗时: {time.time() - start_time:.1f} 秒。已保存为 {note_file}")

    except Exception as e:
        print(f"❌ 第 {index} 节课转录时发生意外错误: {e}")

    print("=" * 50 + "\n")

print("🎉🎉 恭喜震宇！这门课程已全部流水线处理完毕，快去目录里验收 Markdown 笔记吧！")