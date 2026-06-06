from playwright.sync_api import sync_playwright
import time

OUTPUT_FILE = "urls.txt"
m3u8_results = []
seen_m3u8 = set()  # 用来去重，防止同一个视频发两次请求


def run_sniffer():
    with sync_playwright() as p:
        print("🔗 正在接管本地 Chrome 浏览器...")
        # 连上我们刚才开放了 9222 端口的 Chrome
        browser = p.chromium.connect_over_cdp("http://localhost:9222")

        # 获取当前的标签页
        context = browser.contexts[0]
        main_page = context.pages[0]
        print(f"✅ 成功锁定页面: {main_page.title()}")

        # 定义网络拦截器（网卡级监听）
        def intercept_m3u8(response):
            # 只要后缀是 .m3u8 且之前没抓过，就存起来
            if ".m3u8" in response.url and response.url not in seen_m3u8:
                print(f"   🎉 捕获到视频流: {response.url[:70]}...")
                m3u8_results.append(response.url)
                seen_m3u8.add(response.url)

        # 把监听器挂载到当前页面上
        main_page.on("response", intercept_m3u8)

        print("🔍 正在扫描左侧课程列表...")
        # 根据你截图里的 class 提取所有的课程点击块
        lesson_items = main_page.locator(".teachingCalendarItem").all()

        if not lesson_items:
            print("❌ 找不到课程列表，请确认你停留在截图中的页面，且左侧列表已加载！")
            return

        print(f"🎯 发现 {len(lesson_items)} 节课程，开始全自动模拟点击嗅探...")

        # 循环点击每一个课程块
        for index, item in enumerate(lesson_items, start=1):
            print(f"⏳ 正在点击并嗅探第 {index}/{len(lesson_items)} 节...")
            try:
                # 模拟鼠标物理点击
                item.click()
                # 暂停 4 秒，等待网页执行 JS 并向服务器请求 m3u8 视频流
                time.sleep(4)
            except Exception as e:
                print(f"   ⚠️ 点击第 {index} 节时出错: {e}")

        print("\n💾 嗅探完毕，正在写入文件...")
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            for m3u8 in m3u8_results:
                f.write(m3u8 + "\n")

        print(f"✨ 大功告成！成功提取 {len(m3u8_results)} 条 m3u8 链接，已保存至 {OUTPUT_FILE}")


if __name__ == "__main__":
    run_sniffer()