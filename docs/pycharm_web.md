# PhotoElevate · Phase 8A

1. 在 PyCharm 用 File → Open 打开 E:\pycharm projects\final project。解释器选择项目的 .venv\Scripts\python.exe。
2. 在右上角选择 PhotoElevate Web，点击绿色 Run。若未列出，打开 Run → Edit Configurations → + → Python。Name 填 PhotoElevate Web，Script path 选择 scripts\run_web.py，Working directory 选择项目根目录，Parameters 留空。点击 Apply → OK。
3. 保持 Run 窗口运行，在 Edge 或 Chrome 打开 http://127.0.0.1:8000/ 。端口被占用时先停止自己之前启动的实例。也可以在项目根目录执行 .\.venv\Scripts\python.exe scripts\run_web.py 。
4. 首页拖动分隔线。Try sample 使用生成的山湖示例，Upload photo 或拖放打开本机 PNG、JPEG、WebP。建议使用不超过 2500 万像素、单边 12000 像素以内的照片。
5. Editor 中切换 Strength 和比例，Compare 左侧是原图，右侧是预览。Reset changes 关闭两项处理，Auto Optimize 恢复演示默认值。Export 保存处理后的 PNG。点击左上角标志返回首页，再点 Technology 查看离线实验结果。
6. 文件仅在浏览器内存中处理，刷新前请导出。结束时点击 PyCharm 红色 Stop。

演示只使用浏览器亮度与饱和度滤镜、固定比例居中裁剪。Auto 保留全图。首页 Before 是加暗降饱和的演示。未连接模型。

