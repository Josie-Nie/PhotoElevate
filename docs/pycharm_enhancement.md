# PhotoElevate · PyCharm 操作手册

## Phase 5A 只做检查

1. 用 File → Open 打开 E:\pycharm projects\final project，确认左侧能看到 scripts、configs、src。
2. 按 Ctrl+Alt+S，在设置里搜索 Python Interpreter。选择现有本地解释器 E:\pycharm projects\final project\.venv\Scripts\python.exe。如果未列出，选择 Add Interpreter → Add Local Interpreter → Existing，浏览到该文件，点击 Apply 和 OK。
3. 在 Run → Edit Configurations 中点 +，选 Python。配置名填 PhotoElevate Check。选择 Script path，浏览到项目中的 scripts\train_enhancement.py。Working directory 指向项目根目录，解释器选择项目 .venv。
4. Parameters 或 Script parameters 留空。若该栏隐藏，从 Modify options 展开。点击 Apply 和 OK。运行前再次核对右上角选择的是 PhotoElevate Check。
5. 点击绿色三角。Run 面板会显示解释器路径、GPU 名称、参数量 1796643 和两种通过检查的尺寸。以 CHECK ONLY 开头且退出码为 0 表示通过。不会读取训练集、训练或写入项目权重。

## Phase 5B 获得训练授权后才执行

保留 Check 配置不动，复制为两个独立配置。除名称和 Parameters 外，其他字段相同。按顺序运行，等第一组结束再启动第二组。

| 名称 | Parameters |
|---|---|
| FiveK L1 | `--train --loss l1 --run fivek_l1` |
| FiveK L1 SSIM | `--train --loss l1_ssim --run fivek_l1_ssim` |

使用右上角的 Run，避免右键另建无参数配置。运行前接电，关闭占用显存的程序，确认磁盘有空间。看到 GPU 名称、Epoch 1/15 和 Batch 1/500 后开始记录运行情况。任务管理器 → 性能 → GPU 可查看专用显存和 CUDA 或 Compute 活动。保持电脑唤醒。

每个 epoch 包含 4000 对训练照片的随机配对裁剪和 500 对原尺寸验证照片。训练时每 50 批、验证时每 100 张打印一次进度。打开 checkpoints/enhancement/对应运行名/ 下的 metrics.csv、curves.svg 查看曲线。best.pt 按验证集平均 PSNR 选择，last.pt 用于续训。两种损失的数值尺度不同，应使用共同的 PSNR、SSIM 和 MAE 比较。

### 暂停与恢复

等控制台输出本轮完整指标且 last.pt 已写入后再点击红色停止按钮。中断的 epoch 需要重跑。复制该训练配置，在原参数末尾加空格和 `--resume`，仅从可信的本机 last.pt 恢复。首次验证尚未完成就停止时，没有可用的恢复点，请使用新运行名从头开始。新运行不会覆盖同名目录。

如果显存不足，停止运行，在 configs/enhancement.toml 将 batch 从 8 改为 4，并使用新运行名。两组实验应使用相同 batch。恢复时配置和 CSV 文件必须与原实验一致。若 CUDA 不可用，先核对解释器并运行 scripts/check_environment.py。
