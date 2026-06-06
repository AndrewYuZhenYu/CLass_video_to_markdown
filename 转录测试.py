import time
from faster_whisper import WhisperModel

audio_file = "概统B_0601_纯音频.mp3"

print("🤖 正在从本地硬盘加载大模型...")
# 纯离线读取本地模型，彻底告别网络报错
model = WhisperModel("./models/large-v3", device="cuda", compute_type="float16")

print("📝 开始高精度纯离线识别 (已开启 VAD 防治幻觉)...")
start_time = time.time()

# 核心听写逻辑
segments, info = model.transcribe(
    audio_file,
    language="zh",
    beam_size=5,
    vad_filter=True,                   # 核心修复 1：开启 VAD 人声检测，自动切掉无声和底噪片段
    condition_on_previous_text=False,  # 核心修复 2：关闭强制上下文关联，彻底斩断“谢谢大家”的死循环
    initial_prompt="以下是大学《概率论与数理统计B》关于假设检验的课堂录音。包含关键术语：总体均值 mu，样本均值 X bar，标准差 sigma，双侧检验，单侧检验，拒绝域，临界点，t分布，卡方分布，显著性水平 alpha 等推导过程。"
)

# 写入 Markdown 笔记
with open("概统B_高精度笔记.md", "w", encoding="utf-8") as f:
    f.write(f"# 概率论与数理统计 语音笔记\n\n")
    for segment in segments:
        # 时间戳格式化转换
        start_min, start_sec = divmod(int(segment.start), 60)
        start_hour, start_min = divmod(start_min, 60)
        timestamp = f"[{start_hour:02d}:{start_min:02d}:{start_sec:02d}]"

        line = f"{timestamp} {segment.text}"
        print(line)
        f.write(line + "\n\n")

print(f"✨ 识别完成！耗时: {time.time() - start_time:.1f} 秒。")