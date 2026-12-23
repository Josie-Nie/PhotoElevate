# PhotoElevate · Phase 8B

1. PyCharm → File → Open，选择 E:\pycharm projects\final project。保留 .venv\Scripts\python.exe 解释器。
2. 如果旧的 PhotoElevate Web 还在运行，先按红色 Stop。右上角选择 PhotoElevate Web，点击绿色 Run。若找不到配置，在 Run → Edit Configurations → + → Python 中新建。Script path 选 scripts\run_web.py，Working directory 选项目根目录，Parameters 留空。
3. 等待控制台出现 PhotoElevate CUDA http://127.0.0.1:8000/ 。若出现 CPU，检查解释器和驱动。另开 Terminal 输入 nvidia-smi -l 1 查看显存和 GPU 利用率，Ctrl+C 结束监控。模型启动时加载一次，空闲时仍占用部分显存。
4. 在 Edge 或 Chrome 打开 http://127.0.0.1:8000/ 。使用此 IP 地址，旧页面按 Ctrl+F5 刷新。首页展示增强前后对比，保持原构图。Try sample 或上传图片后，编辑器默认先自动构图再增强 80%。Auto Optimize 随时恢复这组设置。
5. 关闭 Smart Cropping 可以只增强，关闭 AI Enhancement 可以只构图。Auto 自动选框，其余比例限定候选框。调整强度后稍停，等待 Processing locally… 变为设备、处理耗时和分辨率。耗时不含请求传输及 PNG 编码。Side by side 左原右新，Export 导出处理后的 PNG。Reset changes 关闭两项处理。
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

## Phase 8C-2 · 对比与手动裁剪

1. 在 PyCharm 停止旧的 PhotoElevate Web 实例并重新 Run。看到网址后打开 http://127.0.0.1:8000/ 并按 Ctrl+F5。
2. 在 Editor 点 Compare，拖动白线，或用 Tab 选中滑块后按左右键。左侧是相同裁剪范围的原始内容，右侧是处理结果。仅裁剪时两侧应相同。点 Side by side 查看完整原图及最终构图。
3. 等处理完成后，在 Aspect ratio 下点 Adjust Crop。拖框内移动，拖四角缩放。选中框后方向键每次移动 1 个原图像素，Shift + 方向键每次移动 10 个。Grid 切换九宫格。Lock ratio 锁定当前框比例，原来选择固定比例时默认开启。
4. AI crop 恢复之前的推荐框。Full frame 选中全图并解除锁定。Cancel 或 Esc 放弃本次调整。Apply Crop 应用后仍可调整增强和清晰度。再次更改自动构图选项或比例会重新计算构图并清除手动框。
5. Export 保存当前处理后的 PNG，滑块、网格和遮罩不会导出。

## Phase 8C-3 · 自适应修图

1. 在 PyCharm 中停止原 PhotoElevate Web，再点击绿色 Run。等控制台显示网址，打开 http://127.0.0.1:8000/ 并按 Ctrl+F5。
2. 上传一张照片，先关闭 Smart Cropping，Image Clarity 选择 Original。打开 AI Enhancement，选择 Balanced (80%)。点 Compare 并左右拖动白线。
3. Subtle (40%) 调整更轻，Full (100%) 最强。0% 或关闭 AI Enhancement 可停用模型和自适应处理。独立的裁剪与 Image Clarity 开关不受影响。
4. 选择构图和清晰度后导出。Enhanced 会接管细节锐化，避免重复锐化。
5. 无需重新训练或重新验证。如需复现实验，右键 scripts/validate_adaptive.py → Run，使用项目 .venv 和本地 FiveK 验证图像。结果在 results/adaptive_val。

## Phase 8C-4 · Photo style

1. 在 PyCharm 停止旧服务，选择 PhotoElevate Web，点击 Run。看到网址后打开 http://127.0.0.1:8000/ 并按 Ctrl+F5。
2. 点击 Upload photo 或 Try sample，打开 AI Enhancement，在 Photo style 中切换 Natural、Vivid、Cinematic、Portrait、Landscape、Night。默认 Natural 保留上一版效果。
3. 建议先关闭 Smart Cropping，选择 Original 清晰度和 Balanced 80%。在 Compare 中滑动对比原图和当前风格。Strength 同时控制模型增强与风格。关闭 AI Enhancement 或设为 0% 将停用调色。更换图片或 Reset changes 恢复 Natural。
4. 使用 Export 保存当前效果。需要同图六种风格并排时，可右键 scripts/preview_styles.py → Run，默认示例在 results/styles/alpine-80.png。也可在该脚本的 Run Configuration 的 Parameters 填带双引号的原始照片路径。结果按文件名写入 results/styles，不覆盖原图。

## Phase 8C-5 · 性能验证

停止旧的 PhotoElevate Web 后重新 Run，等控制台显示 CUDA 和网址。打开 http://127.0.0.1:8000/ 后按 Ctrl+F5。选择同一张图片，保持构图设置，连续切换风格、强度或清晰度。网页显示的是处理时间，不含完整传输与编码耗时。

可选复测时停止网站，右键 scripts/benchmark_web.py → Run。四轮结束后打开 results/web_bench/local.csv。右键 scripts/check_web_quality.py → Run 可复测 CUDA 各模块和真实验证图。运行期间可在 Terminal 输入 nvidia-smi -l 1，按 Ctrl+C 停止监控。该命令显示整卡占用，与 PyTorch 分配量口径不同。
