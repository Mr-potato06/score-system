# 赋分系统

适用于新高考模式的成绩赋分工具。根据学生在选考科目群体中的排名百分比，自动计算赋分成绩和等级，输出单科成绩表与汇总表。

## 适用场景

新高考"3+1+2"或"3+3"模式下，选考科目（物化生政史地）采用等级赋分制。本工具读取原始成绩表，按排名百分比自动赋分，生成可直接使用的成绩单。

## 快速开始

### 方式一：直接使用可执行文件（推荐）

从 [Releases](https://github.com/Mr-potato06/score-system/releases) 下载对应系统的版本：

| 系统 | 文件名 |
|------|--------|
| **Windows** x86-64 | `赋分系统.exe` （v1.0.2）|
| **Linux** x86-64 | `赋分系统`（v1.0.0） |
| **Linux** ARM64（银河麒麟 / 飞腾 / 鲲鹏） | `赋分系统-linux-arm64` |

**Windows：** 将成绩表命名为 `input.xlsx`，和 `赋分系统.exe` 放同一文件夹，双击运行。

**Linux：** 下载后右键 → 属性 → 权限 → 勾选"可执行"，双击运行。支持银河麒麟、Ubuntu、Deepin 等国产系统。

> **银河麒麟 / 国产 ARM 平台请选用 `赋分系统-linux-arm64`。** 通过 `uname -m` 确认架构：输出 `aarch64` 用 ARM64 版，输出 `x86_64` 用 x86-64 版。用错架构会报 `cannot execute binary file` 或 `Exec format error`。

### 方式二：从源码运行

```bash
pip install pandas openpyxl
python 赋分系统.py
```

## 输入格式

`input.xlsx` 需包含以下列：

| 序号 | 姓名 | 考号 | 班级 | 语文 | 数学 | 英语 | 物理 | 化学 | ... |
|------|------|------|------|------|------|------|------|------|-----|

- 序号、姓名：必填
- 考号、班级：可选
- 各科成绩：未选的科目留空

## 输出文件

| 文件 | 内容 |
|------|------|
| 语文/数学/英语学生赋分结果.xlsx | 排名 + 等级 |
| 物/化/生/政/史/地学生赋分结果.xlsx | 排名 + 赋分成绩 + 等级 |
| **学生成绩汇总表.xlsx** | 六科总分 + 总等级 |

## 赋分规则

| 排名前 | 赋分 | 排名前 | 赋分 |
|--------|------|--------|------|
| 2% | 100 | 55% | 73 |
| 5% | 97 | 61% | 70 |
| 9% | 94 | 67% | 67 |
| 14% | 91 | 73% | 64 |
| 20% | 88 | 79% | 61 |
| 27% | 85 | 85% | 58 |
| 34% | 82 | 90% | 55 |
| 41% | 79 | 94% | 52 |
| 48% | 76 | 97% | 49 |
| — | — | 98% | 46 |
| — | — | 99% | 43 |
| — | — | 其余 | 40 |

等级划分：前 20% = A，20%-50% = B，50%-90% = C，后 10% = D

## 交叉编译 ARM64 版本

在 x86_64 主机上通过 QEMU + Docker 构建 aarch64 可执行文件（银河麒麟、飞腾、鲲鹏等平台）：

```bash
# 1. 注册 QEMU 多架构支持
docker run --rm --privileged multiarch/qemu-user-static --reset -p yes

# 2. 构建镜像（ARM64）
docker build --platform linux/arm64 -t score-system-arm64 -f Dockerfile.arm64 .

# 3. 导出二进制
docker run --rm --platform linux/arm64 --entrypoint cat \
  score-system-arm64 /app/dist/赋分系统 > 赋分系统-linux-arm64
chmod +x 赋分系统-linux-arm64

# 4. 验证架构
file 赋分系统-linux-arm64   # 应显示 ARM aarch64
```

> 基础镜像固定为 `ubuntu:20.04`（而非更新的 Debian），使 `libpython3.8` / `libsqlite3`
> 只依赖到 GLIBC 2.29，避免在国产系统上报 `GLIBC_2.35 not found`。

## 许可

MIT License
