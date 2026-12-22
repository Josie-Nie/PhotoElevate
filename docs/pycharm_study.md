# Phase 7 · PyCharm 本地盲选指南

## 第一次练习

1. 用 File → Open 打开 E:\pycharm projects\final project，选择项目 .venv。素材已经生成，不需要重新提取、训练或生成图片。
2. 从右上角选择 Study Practice，点击绿色 Run。出现独立窗口后点练习，点击四张照片中喜欢的一张，再点 Next。可选择 Skip 后点 Next，也可以 Back 返回修改。完成 12 组或直接关闭。练习不会保存回答。
3. 如果新配置没有显示，在 Run → Edit Configurations → + → Python 中新建，脚本选下表所列文件。Working directory 选项目根目录，解释器选 .venv/Scripts/python.exe。

| 运行名 | Script path | Parameters |
|---|---|---|
| Study Practice | scripts/preference_study.py | 留空 |
| Study Collect | scripts/preference_study.py | --collect |
| Study Summary | scripts/summarize_preferences.py | 留空 |

## 正式收集

- 建议预先确定方便邀请的 5–10 名自愿参与者，实际报告人数。每人独立完成一次，尽量使用相同的屏幕、尺寸与亮度。不要提前展示标注版对比图、方法名称或你希望看到的结果。
- 每人单独启动一次 Study Collect，确认窗口没有练习标记。参与者阅读说明并同意后自行选择。中途退出不保存。最后一组点击 Submit 并确认才写入一个随机文件名的 JSON。程序不收集姓名或账号，不自动识别同一人重复答题。
- 所有记录仅在 results/preferences/ 本地。不要上传个人记录。素材和协议的摘要随回答保存。收集期间不要重新生成素材。不要把练习当成真实数据。
- 完成后启动 Study Summary，控制台显示匹配的提交次数、有效选择、跳过次数和其他版本次数。有效选择大于 0 时，在打印的版本子目录里生成 summary.csv 与 preferences.png。练习和汇总均不需要 GPU。

## 解读

12 张源图通过固定种子 5910 抽取。每组展示原图、仅裁剪、仅增强、先裁剪再增强四种版本，增强强度固定为 80%。每次会话重新打乱照片顺序，四个版本分别在每个位置出现三次。只隐藏方法名称，裁剪和颜色变化本身仍然可见。跳过不计入偏好比例。汇总按有效选择计数，重复选择来自同一参与者和同一照片，不能当成相互独立的参与者。问卷不比较两种处理顺序。

## 复现

在项目根目录依次运行 scripts/run_combined.py、scripts/plot_combined.py 和 scripts/order_example.py。前者会重新生成素材，需有本地权重与 FiveK 输入。后两项生成带标签的研究图，避免在盲选前给参与者看。
