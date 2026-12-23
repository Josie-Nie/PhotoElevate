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

## Phase 8C-1B · AI Recompose

1. 在 PyCharm 停止旧网站。选择 PhotoElevate Web → Run，等待控制台显示 CUDA 和网址，访问 http://127.0.0.1:8000/ 并按 Ctrl+F5。
2. 在 Home 上传照片，进入 Editor。先关闭 AI Enhancement，仅观察裁剪。打开 Smart Cropping，在 Mode 选择 AI Recompose，勾选 Subject protection。先试 Auto，再试 3:4。
3. Compare 查看原图与裁剪。Auto Optimize 在二次构图模式下保留当前比例和保护开关并启用 80% 增强。Export 导出 PNG。Reset changes 回到 Smart Crop 并关闭处理。替换照片后需重新选择 AI Recompose。
4. No subject detected 表示自动使用保守裁剪。No safe crop 表示无合适框，保留原图，可能无法满足指定比例。多人场景不能指定人物。保护以检测框为准。
5. 此电脑已安装权重。新环境除原有模型外需先右键 scripts/download_detector.py → Run。可选运行 scripts/check_recompose.py 复现验证集抽样，依赖本地 GAIC val 图片。

## Phase 8C-1B-2 · Image Clarity

在 PyCharm 停止旧的 PhotoElevate Web，重新运行并等待网址出现。浏览器打开 http://127.0.0.1:8000/ 后按 Ctrl+F5。进入 Editor，向下滚动右侧面板，在 Aspect ratio 下找到 Image Clarity。

Original 保留当前编辑结果的原始分辨率。Enhanced 在裁剪和色彩处理之后执行。长边不足 2048 px 时使用 Lanczos 插值，最大放大至两倍。所有尺寸均进行自适应亮度锐化。原始细节无法凭空恢复。无需额外模型。点击 Export 保存当前结果，切换回 Original 可取消清晰度处理。更换照片或 Reset changes 后恢复默认值。

## Phase 8C-1C · 点选主体与三种构图

1. 在 PyCharm 停止旧网站，选择 PhotoElevate Web → Run。等控制台显示网址，打开 http://127.0.0.1:8000/ 并按 Ctrl+F5。
2. Upload photo 或 Try sample → Editor → Smart Cropping → Mode → AI Recompose。打开 Subject protection。初次自动选择主体。
3. 点击 Select subject，在完整原图上点击人物或物体内部。点击黑色留边无效。Esc 或 Cancel selection 取消。再次选择用 Change subject，旁边的 Auto 清除点选。下方 Aspect ratio 的 Auto 只控制比例。
4. Detected subject 表示匹配检测框，重叠时优先较小的框。Focus point 表示未识别物体，围绕点击位置取景。若可用候选有限，可能少于三张。无安全裁剪时保留原图。
5. 点击 01、02、03 查看。百分数代表原图面积保留率。缩略图仅预览取景，主画面包括增强与锐化。调整比例或保护开关会重新推荐。Auto Optimize 会恢复 80% 增强，保留当前二次构图方案。Export 下载当前结果。Reset changes 或换图会清除选点。
