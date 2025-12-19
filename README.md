# 社媒带货混剪系统

基于AI的自动视频剪辑系统,专为社交媒体电商优化。

## 功能特性

- 🎬 **自动视频剪辑**: 基于关键词智能剪辑视频片段
- 🗣️ **语音识别**: 使用Whisper模型进行中文语音转文字
- 🎯 **关键词检测**: 自动定位"待货区"等关键词位置
- 📹 **场景分析**: 智能检测场景切换点,确保剪辑流畅
- ⚡ **并发处理**: 支持5并发视频处理,提高效率
- 🖥️ **GPU加速**: 支持CUDA加速(可选),CPU降级
- ⚙️ **灵活配置**: Whisper模型/GPU/并发数/路径均可配置

## 系统架构

采用5层架构设计:

```
┌─────────────────────────────────────┐
│     1. 用户界面层 (PySide6)          │
├─────────────────────────────────────┤
│     2. 业务逻辑层 (Task/Config)      │
├─────────────────────────────────────┤
│     3. 工作池层 (Worker Pool)        │
├─────────────────────────────────────┤
│  4. 核心处理层 (Whisper/FFmpeg/CV)  │
├─────────────────────────────────────┤
│     5. 数据存储层 (SQLite)           │
└─────────────────────────────────────┘
```

## 快速开始

### 环境要求

- **Python**: 3.11+
- **操作系统**: Windows 10/11 (64位)
- **最低配置**: Intel i5 8代 + 8GB RAM
- **推荐配置**: Intel i7 10代 + 16GB RAM + NVIDIA GPU

### 安装步骤

1. **克隆仓库**
```bash
git clone https://github.com/yourusername/hunjian.git
cd hunjian
```

2. **创建虚拟环境**
```bash
python -m venv venv
venv\Scripts\activate  # Windows
```

3. **安装依赖**
```bash
pip install -r requirements.txt
```

4. **安装FFmpeg**

下载 FFmpeg: https://ffmpeg.org/download.html

解压并将 `bin` 目录添加到系统 PATH

验证安装:
```bash
ffmpeg -version
```

5. **配置系统**

首次运行会自动创建配置文件 `data/config.json`,可手动编辑:

```json
{
  "whisper_model": "base",     # tiny/base/small/medium
  "gpu_enabled": true,         # GPU加速开关
  "worker_count": 5,           # 并发数量(1-10)
  "temp_dir": "temp",          # 临时文件目录
  "output_dir": "output",      # 输出目录
  "ffmpeg_path": "ffmpeg"      # FFmpeg路径
}
```

### 运行应用

```bash
python main.py
```

## 使用指南

### 1. 导入视频

- 点击"导入"按钮或拖拽视频文件到窗口
- 支持格式: MP4, AVI, MOV, MKV, FLV
- 单文件最大 500MB

### 2. 配置参数

点击"设置"按钮配置:

- **Whisper模型**:
  - `tiny`: 速度最快,准确率较低
  - `base`: 推荐,速度与准确率平衡
  - `small`: 准确率高,速度较慢
  - `medium`: 准确率最高,速度慢

- **GPU加速**: 如有NVIDIA GPU可启用,否则自动使用CPU

- **并发数量**: 根据硬件调整(推荐5)

### 3. 开始处理

点击"开始"按钮,系统会自动:

1. 提取音频 (10%)
2. 语音识别 (30%)
3. 场景分析 (20%)
4. 生成剪辑方案 (15%)
5. 执行视频剪辑 (20%)
6. 生成字幕 (5%)

### 4. 查看结果

处理完成后,剪辑视频保存在 `output/` 目录

## 性能基准

基于推荐配置 (i7 10代 + 16GB + GTX1660):

| 视频时长 | 处理时间 | 内存占用 |
|---------|---------|---------|
| 5分钟   | 2-3分钟  | ~3GB    |
| 10分钟  | 4-6分钟  | ~4GB    |
| 30分钟  | 12-18分钟| ~6GB    |

## 项目结构

```
hunjian/
├── src/                    # 源代码
│   ├── ui/                 # 用户界面层
│   ├── business/           # 业务逻辑层
│   ├── workers/            # 工作池层
│   ├── processors/         # 核心处理层
│   ├── data/               # 数据访问层
│   └── utils/              # 工具模块
├── data/                   # 数据目录
├── temp/                   # 临时文件
├── output/                 # 输出目录
├── models/                 # AI模型
├── tests/                  # 测试代码
├── docs/                   # 文档
└── config/                 # 配置文件
```

## 开发指南

### 运行测试

```bash
# 运行所有测试
pytest tests/

# 运行单元测试
pytest tests/unit/

# 生成覆盖率报告
pytest --cov=src tests/
```

### 代码规范

```bash
# 代码格式化
black src/ tests/

# 代码检查
flake8 src/ tests/
```

## 常见问题

### Q: GPU加速不可用?

**A**: 检查NVIDIA驱动和CUDA是否安装:
```bash
nvidia-smi  # 查看GPU状态
```

如果没有GPU,系统会自动切换到CPU模式

### Q: Whisper识别率不高?

**A**: 尝试使用更大的模型:
- 配置中将 `whisper_model` 改为 `small` 或 `medium`
- 更大模型速度更慢但准确率更高

### Q: 内存不足错误?

**A**: 降低并发数量:
- 配置中将 `worker_count` 改为 2-3
- 或处理较短的视频

## 技术栈

- **GUI**: PySide6
- **视频处理**: FFmpeg + OpenCV
- **语音识别**: OpenAI Whisper
- **数据库**: SQLite
- **并发**: Python Threading + QThread

## 许可证

MIT License

## 作者

BMAD Development Team

## 版本历史

- **v1.0.0** (2025-12-19): MVP版本发布
  - 核心视频剪辑功能
  - Whisper语音识别
  - 场景分析引擎
  - 5并发处理
  - GPU加速支持

## 贡献指南

欢迎提交 Issue 和 Pull Request!

开发流程:
1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 打开 Pull Request

## 联系方式

- Issue: https://github.com/yourusername/hunjian/issues
- Email: support@example.com
