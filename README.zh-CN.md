# WiFi Weatherglass

WiFi Weatherglass 将当前已连接网络的指标转换成规则透明、可审计的“无线天气”报告。
项目默认本地运行，支持确定性 CSV 分析，不枚举附近设备。

首个公开版本为 `v0.1.0`。

## 开发

需要 Python 3.12。

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m mypy src
python -m pytest -q
```

完整用户指南、真实截图和可运行样例会随产品里程碑维护，并在发布前统一验收。

## 隐私边界

WiFi Weatherglass 只观察当前连接或用户主动提供的 CSV，不扫描局域网客户端、不探测端口、
不读取密码，也不上传报告。

## 许可证

[MIT](LICENSE)

