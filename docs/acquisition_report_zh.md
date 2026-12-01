# 第一批数据处理验收（2026-12-01）

本报告为实际运行结果，覆盖下载、解压、解码、参考数值转换与产物读取。物理速度精度尚未验收。

- 原始文件：22 个，合计 1,438,976,886 bytes；全部通过源站 MD5。
- 视频：23 个（城市 9、合成 14），实际解码 170,663 帧。
- 验收检查：126 项通过；Python 编译检查通过；恶意 ZIP 路径测试已拒绝。
- 合成参考：400 个源文件记录（包含两份数据包中的同源参考），保留来源路径及原始点序；不计为 400 个独立实验。
- 两套数据的原站元数据许可均为 CC BY 4.0。

## 视频记录

| 视频 | 实际帧数 | 容器声明帧数 | 容器 FPS |
| --- | ---: | ---: | ---: |
| data/extracted/bodart/00_article_cases/00_article_cases/01_mesh.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/00_article_cases/00_article_cases/01_particles.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/00_article_cases/00_article_cases/02_cloudy.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/00_article_cases/00_article_cases/02_forest.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/00_article_cases/00_article_cases/02_mesh.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/00_article_cases/00_article_cases/02_sunny.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/02_dataset/02_dataset/01_bridge00/bridge00.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/02_dataset/02_dataset/02_bridge01/bridge01.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/02_dataset/02_dataset/03_side00/side00.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/02_dataset/02_dataset/04_side01/side01.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/02_dataset/02_dataset/05_drone00/drone00.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/02_dataset/02_dataset/06_drone01/drone01.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/02_dataset/02_dataset/07_oblique00/oblique00.mp4 | 201 | 201 | 30.0 |
| data/extracted/bodart/02_dataset/02_dataset/08_oblique01/oblique01.mp4 | 201 | 201 | 30.0 |
| data/raw/leitao/E1_Cam1.avi | 14950 | 15548 | 26.0 |
| data/raw/leitao/E1_Cam2.avi | 34473 | 35882 | 26.0 |
| data/raw/leitao/E2_Cam1.avi | 17973 | 18722 | 26.0 |
| data/raw/leitao/E3_Cam1.avi | 38973 | 40562 | 26.0 |
| data/raw/leitao/E4_Cam1.avi | 16473 | 17162 | 26.0 |
| data/raw/leitao/E4_Cam2.avi | 14973 | 15602 | 26.0 |
| data/raw/leitao/E5_Cam1.avi | 15000 | 15600 | 26.0 |
| data/raw/leitao/E6_Cam1.avi | 7484 | 7800 | 13.0 |
| data/raw/leitao/E7_Cam1.avi | 7550 | 7852 | 13.0 |

## 城市视频时间链审计

9 个城市视频均存在容器计数与实际解码数差异。不能把差额直接作为真实丢帧数量。以下 gaps 以相邻可读时间戳间隔大于容器名义间隔的 1.5 倍统计，仅为筛查。

| 序列 | 缺失时间戳 | 时间间隔异常 | 非递增时间戳 |
| --- | ---: | ---: | ---: |
| E1_Cam1_95f6f54e3b | 1 | 298 | 0 |
| E1_Cam2_7e57151a23 | 2 | 689 | 0 |
| E2_Cam1_225218fd9d | 2 | 359 | 0 |
| E3_Cam1_1b0765305d | 2 | 779 | 0 |
| E4_Cam1_856178c59b | 2 | 329 | 0 |
| E4_Cam2_dd9bd1d0ac | 2 | 299 | 0 |
| E5_Cam1_034d4fcfd8 | 1 | 299 | 0 |
| E6_Cam1_1796fe3634 | 2 | 150 | 0 |
| E7_Cam1_68e009bfcd | 1 | 150 | 0 |

## 尚未通过的科研验收

`physical_validation_passed=false`。真实尺度映射、雷达空间支持、参考与视频的时间偏移、合成参考索引到视频时间的配对均未冻结。本次没有生成具有物理验证结论的新增二维水面速度场。不能将当前产物作为已完成的 Pilot A/B 或投稿数据集。

环境：Windows、Python 3.14.5、FFmpeg/FFprobe 6.1.1；Python 库版本见 requirements-lock.txt。完整检查结果见本地 outputs/verification.json。
