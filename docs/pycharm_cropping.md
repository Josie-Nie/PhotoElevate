# Smart Cropping · PyCharm 操作指南

## Phase 6A 仅检查

1. File → Open 打开 E:\pycharm projects\final project。按 Ctrl+Alt+S 搜索 Python Interpreter，检查路径为 E:\pycharm projects\final project\.venv\Scripts\python.exe。
2. 顶部运行配置选择 GAIC Check。若未显示，重新打开项目或在 Run → Edit Configurations → + → Python 手动添加同名配置。
3. Script path 选 scripts\train_cropping.py，Working directory 选项目根目录，Interpreter 选项目 .venv，Parameters 留空。点击 Apply → OK。
4. 选中 GAIC Check 后点击绿色 Run。检查 GPU 名称、visual 512、geometry 517 和 CHECK ONLY。输出为每个候选框一个分数，没有训练或真实数据提取。若显示 cpu，请核对解释器并运行 scripts/check_environment.py。
5. 当前机器已下载预训练权重。其他电脑若缺少文件，先运行 scripts/download_resnet18.py，约 45 MB。完整校验值在 src/photoelevate/cropping.py。

## Phase 6B 授权后再操作

复制检查配置，分别设置以下脚本参数。按顺序执行，每次等上一项完成。保留原检查配置为空参数。

| 名称 | Parameters | 输出 |
|---|---|---|
| GAIC Extract | `--extract` | data/processed/gaic_resnet18 下的 train.pt 和 val.pt |
| GAIC Visual | `--train visual` | checkpoints/cropping/visual |
| GAIC Geometry | `--train geometry` | checkpoints/cropping/geometry |

训练前预留至少 1 GB 磁盘。冻结的网络每 100 个批次打印一次提取进度。完整缓存约 478 MiB。中断时已完成的 split 会复用，未完成的 split 重新提取。换原始图片后需要重新创建缓存，签名仅校验清单、读取代码和主干版本。两次训练共享特征。配置中 feature_batch 控制图片批次，batch 控制特征批次。

每轮后查看 metrics.csv 中的 train_loss、mae、srcc、undefined、hit5、hit10 和 mos。best.pt 按验证集平均选中 MOS 选择，平分时比较 SRCC。查看 GPU 使用率可在 Terminal 运行 nvidia-smi -l 2。续训只在对应 last.pt 已存在时给原训练参数追加 --resume。恢复时使用相同配置。没有完成第一轮时，保留旧目录备份后再重新开始。测试集留给 Phase 6C。
