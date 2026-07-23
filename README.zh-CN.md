# WiFi Weatherglass

[![CI](https://github.com/KanadeK/wifi-weatherglass/actions/workflows/ci.yml/badge.svg)](https://github.com/KanadeK/wifi-weatherglass/actions/workflows/ci.yml)
[![Security](https://github.com/KanadeK/wifi-weatherglass/actions/workflows/security.yml/badge.svg)](https://github.com/KanadeK/wifi-weatherglass/actions/workflows/security.yml)
[![Release](https://img.shields.io/github/v/release/KanadeK/wifi-weatherglass)](https://github.com/KanadeK/wifi-weatherglass/releases/latest)
[![License: MIT](https://img.shields.io/badge/License-MIT-0f766e.svg)](LICENSE)

[English](README.md) · [静态演示](https://kanadek.github.io/wifi-weatherglass/) ·
[版本记录](CHANGELOG.md)

把当前正在使用的 Wi-Fi 连接指标，转换成直观、可审计的“无线天气”报告。WiFi
Weatherglass 会综合信号稳定性、延迟、抖动、丢包、信道拥塞与漫游，但不会扫描附近设备，
也不会上传数据。

![WiFi Weatherglass 使用仓库内拥塞 CSV 生成的真实 Cloudy 报告](docs/assets/dashboard.png)

- **看懂连接质量：** 透明的 `0–100` 分映射为 Clear、Fair、Cloudy 或 Storm。
- **保持窄边界：** 只分析本地 CSV 或当前连接，不枚举附近客户端。
- **完全离线复现：** 三套 CC0 样例同时驱动 CLI、API、界面、测试与演示。

当前状态：**v0.1.0**。公开仓库抽样检索未发现同名且高度同构的活跃项目，详见
[带日期的竞品扫描](docs/COMPETITOR_SCAN.md)。这不是“全球唯一”的声明。

## 立即开始

需要 Python 3.12。

```bash
git clone https://github.com/KanadeK/wifi-weatherglass.git
cd wifi-weatherglass
python -m venv .venv
python -m pip install -e .
wifi-weatherglass serve
```

打开 `http://127.0.0.1:8501`，选择样例或上传 CSV，再点击 **Analyze connection**。如果只想
快速验证核心流程，不需要启动服务器：

```bash
wifi-weatherglass analyze examples/stable.csv --format markdown
```

仓库中的真实输入会得到：

| 场景 | 样本数 | 天气 | 分数 |
| --- | ---: | --- | ---: |
| 稳定基线 | 12 | Clear | 94.62 |
| 晚间拥塞 | 12 | Cloudy | 52.48 |
| 漫游不稳定 | 12 | Storm | 16.59 |

这些结果由当前领域代码计算，不是写在样例里的预设标签。

## 功能

- 严格导入 UTF-8 CSV，要求带时区时间戳，并限制文件大小与行数。
- 在 Windows（`netsh`）、Linux（`iw`）或 macOS（`airport`）读取当前已连接接口，并对一个
  明确目标执行有上限的 `ping`。
- 计算平均/最低信号、信号稳定性、平均/P95 延迟、抖动、丢包、信道利用率和接入点切换。
- 生成按日、ISO 周或全部输入聚合的报告与阈值异常时间线。
- 展示天气评分的每个原始分量和加权贡献。
- 导出已假名化的 JSON、Markdown 和 CSV。
- CLI、FastAPI、Streamlit 与确定性静态演示共享同一领域核心。

## 明确不做什么

WiFi Weatherglass 不是频谱分析器、抓包器、局域网资产清单、测速服务、路由器配置器或云端
监控平台。它不会开启监听模式，不扫描邻近 SSID，不检查数据载荷，不发现客户端或端口，
不修改无线设置，也不承诺诊断所有运营商网络问题。

## CLI

查看离线样例：

```bash
wifi-weatherglass samples
```

分析文件并选择时间聚合：

```bash
wifi-weatherglass analyze measurements.csv --period daily --format json --output report.json
```

生成三套确定性演示报告：

```bash
wifi-weatherglass demo --output-dir demo-output
```

采集当前连接，并探测一个由你控制或信任的目标：

```bash
wifi-weatherglass collect \
  --probe-target 192.168.1.1 \
  --count 12 \
  --interval 5 \
  --output current-link.csv
```

采集只读取当前连接。探测目标只接受主机名或 IP 形状的值，并以参数数组传给操作系统，不经过
shell。

## Streamlit 界面

```bash
wifi-weatherglass serve --host 127.0.0.1 --port 8501
```

界面支持内置样例、CSV 上传、全部/每日/每周聚合、Plotly 时间线、异常表格、可审计评分以及
JSON/Markdown 下载。也可以在本机分享一个确定性状态：

```text
http://127.0.0.1:8501/?sample=congested&period=all&autorun=1
```

小屏幕会自动收起侧栏；控件有可见键盘焦点，并尊重“减少动态效果”偏好。

## API

```bash
wifi-weatherglass api --host 127.0.0.1 --port 8000
```

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| `GET` | `/health` | 带版本的进程健康状态 |
| `GET` | `/api/v1/samples` | 实时计算的样例摘要 |
| `GET` | `/api/v1/samples/{name}?period=weekly` | 完整样例分析 |
| `POST` | `/api/v1/analyze?period=all` | 分析请求体中的 UTF-8 CSV |

示例：

```bash
curl --data-binary @examples/stable.csv \
  -H "Content-Type: text/csv" \
  "http://127.0.0.1:8000/api/v1/analyze?period=all"
```

API 不持久化请求体。

## CSV 格式

```csv
timestamp,signal_dbm,latency_ms,packet_loss_pct,channel_utilization_pct,channel,network_id,access_point_id,interface_name
2026-01-15T08:00:00Z,-50,12,0,18,36,Home WiFi,00:11:22:33:44:55,wlan0
```

九列都必须存在；`channel_utilization_pct` 与 `channel` 可以为空。时间戳必须带时区。信号单位
为 dBm，延迟为毫秒，丢包/利用率为百分比。一份报告不能混入多个网络标识。

仓库样例均为合成数据，不包含家庭或办公室测量，并采用
[CC0 1.0](examples/DATA_LICENSE.md)。

## 评分如何计算

最终分数是七个有界分量之和：

```text
20% 信号 + 20% 稳定性 + 15% 延迟 + 15% 抖动
+ 15% 丢包 + 10% 拥塞 + 5% 漫游
```

阈值为 `Clear ≥ 85`、`Fair ≥ 70`、`Cloudy ≥ 50`、`Storm < 50`。无法获得信道利用率时，
拥塞分量采用文档明确说明的中性 `70/100`，不会从其他指标伪造。精确变换、建议阈值和异常
规则见[架构文档](docs/ARCHITECTURE.md)。

## 架构

```text
CSV / 当前连接命令
          │
       适配器
          │
       分析服务
          │
指标 → 天气 → 异常 → 隐私处理
          │
CLI / FastAPI / Streamlit / 静态报告
```

领域包不导入 UI、子进程、文件系统、网络或墙上时钟。适配器负责副作用，服务层负责编排，
用户入口保持轻薄。依赖规则与平台行为见[架构文档](docs/ARCHITECTURE.md)。

## 隐私与安全

- 原始 SSID/网络标识和 BSSID/接入点标识会在序列化前替换为带盐、截断的 SHA-256 标签。
- CSV 分析不需要管理员权限，也不发出外部请求。
- 当前连接采集使用有超时的参数数组命令，只 `ping` 一个明确目标。
- 输入上限为 5 MiB、100,000 行，并经过严格 Pydantic 校验。
- 文本报告会清理常见凭据、Bearer Token、MAC 地址和 IPv4 形状。
- 项目没有遥测、账户、数据库、Cookie 或云端留存层。

假名化不等于加密：知道盐和候选标识的人仍可以验证猜测。需要跨报告关联时请使用自己的私密
盐，不要公开敏感原始输入。请阅读完整的[隐私与威胁模型](docs/PRIVACY_AND_SECURITY.md)；
安全问题报告方式见 [SECURITY.md](SECURITY.md)。

## 开发与验收

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python -m pytest -q --cov=src --cov-report=term-missing --cov-fail-under=80
python -m build
```

有 `make` 的系统：

```bash
make verify
make demo
make package
make release-check
```

Windows 等价入口位于 `scripts/*.ps1`。测试包含领域单元测试、真实文件集成测试、
CLI/API/Streamlit E2E、隐私/错误分支和回归场景。性能结果见
[BENCHMARK.md](docs/BENCHMARK.md)。

重新生成公开演示资产：

```bash
python scripts/generate_demo.py
python scripts/capture_screenshot.py --scenario congested
```

截图脚本会等待真实天气结果和 Plotly 图表可见后再截图，使用已安装的 Chrome、Edge 或
Chromium，不会用概念图冒充产品。

## 路线图

下一里程碑可考虑加入可选的本地历史存储、用户选择时间窗之间的对比以及可配置的本地通知。
这些不属于 v0.1.0；当前版本刻意不包含后台常驻进程或云同步。

## 贡献

请先阅读 [CONTRIBUTING.md](CONTRIBUTING.md)，提交范围清晰的 Issue，并明确隐私边界。
Pull Request 必须通过格式、lint、严格类型、全部测试、覆盖率、构建、依赖审计和 secret 扫描。

## 常见问题

### 会扫描附近 Wi-Fi 或客户端吗？

不会。系统适配器只读取当前已经连接的接口；CSV 模式甚至不需要访问无线网卡。

### 为什么信道利用率有时不可用？

常见的当前连接命令无法跨平台可靠提供利用率。项目会明确标记不可用，并采用文档中的中性
分量。

### 需要管理员权限吗？

完整的 CSV、样例、CLI、API 和 Streamlit 流程不需要。系统采集只要求当前用户可以正常调用
对应平台命令。

### 天气分数等于网速分数吗？

不等于。它总结输入中的 Wi-Fi/连接观测以及延迟探测。吞吐量、上游路由、DNS 和远端服务
仍可能影响体验，却不一定反映在这些指标里。

### 可以跨报告比较标识吗？

可以，但必须使用同一个私密盐。默认盐适合本地报告，不应被视为秘密。

## 许可证

源代码采用 [MIT](LICENSE)；内置合成 CSV 采用
[CC0 1.0](examples/DATA_LICENSE.md)。
