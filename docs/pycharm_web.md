# PhotoElevate · Phase 8B

1. PyCharm → File → Open，选择 E:\pycharm projects\final project。保留 .venv\Scripts\python.exe 解释器。
2. 如果旧的 PhotoElevate Web 还在运行，先按红色 Stop。右上角选择 PhotoElevate Web，点击绿色 Run。若找不到配置，在 Run → Edit Configurations → + → Python 中新建。Script path 选 scripts\run_web.py，Working directory 选项目根目录，Parameters 留空。
3. 等待控制台出现 PhotoElevate CUDA http://127.0.0.1:8000/ 。若出现 CPU，检查解释器和驱动。另开 Terminal 输入 nvidia-smi -l 1 查看显存和 GPU 利用率，Ctrl+C 结束监控。模型启动时加载一次，空闲时仍占用部分显存。
4. 在 Edge 或 Chrome 打开 http://127.0.0.1:8000/ 。使用此 IP 地址，旧页面按 Ctrl+F5 刷新。首页展示增强前后对比，保持原构图。Try sample 或上传图片后，编辑器默认先自动构图再增强 80%。Auto Optimize 随时恢复这组设置。
5. 关闭 Smart Cropping 可以只增强，关闭 AI Enhancement 可以只构图。Auto 自动选框，其余比例限定候选框。调整强度后稍停，等待 Processing locally… 变为设备、处理耗时和分辨率。耗时不含请求传输及 PNG 编码。Compare 左原右新，Export 导出处理后的 PNG。Reset changes 关闭两项处理。
6. 上传仅发送到本机 Python 进程，不写入项目目录。支持 JPEG、PNG、WebP，最大 48 MiB、2500 万像素，每边 32 至 12000 像素。模型输出 RGB，不保留透明通道和 EXIF。刷新前请导出，结束时点击 Stop。
7. 如果启动提示找不到权重，请检查 README 中列出的三个文件。端口 8000 已占用时，先停止旧的本项目实例。

## Phase 8C-1

重启 PhotoElevate Web 并按 Ctrl+F5。Smart Cropping 下的 Crop style 默认 Conservative。可选 Balanced 或 Bold。Subject protection 使用显著性保护，关闭后仍保留面积限制和自动保留原图逻辑。Auto 可保留原图，固定比例优先满足指定比例。Auto Optimize 恢复保守模式和保护开关。

验证已完成。可选复现时先停止网站，在项目根目录的 Terminal 依次运行以下两条命令。

```powershell
.\.venv\Scripts\python.exe scripts\validate_crop.py
.\.venv\Scripts\python.exe scripts\report_crop_val.py
```

结果在 results\crop_val，验证说明见 crop_validation.md。
