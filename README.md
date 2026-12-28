---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 079f61502d789b14975e6c02a57e3627_40932c09ff9111f1b8f452540038ca45
    ReservedCode1: NCu78bUHkkzsvY6gunWOnx0u6eOA/uX2Cdr0jLZuLIEAaXdmdnPMaZF4FCgkVUew3JNKRe4wOr9117EkwhTvYetp83tmM1pqKy7Ux6grI7jLifVv9cWlzceHDHRlrrsKbM4Mw6u2riKtOZF99WOYtVnOBpwqzSZ9Kpcd1KpN0/xT+v6+KjLv9M/hKwU=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 079f61502d789b14975e6c02a57e3627_40932c09ff9111f1b8f452540038ca45
    ReservedCode2: NCu78bUHkkzsvY6gunWOnx0u6eOA/uX2Cdr0jLZuLIEAaXdmdnPMaZF4FCgkVUew3JNKRe4wOr9117EkwhTvYetp83tmM1pqKy7Ux6grI7jLifVv9cWlzceHDHRlrrsKbM4Mw6u2riKtOZF99WOYtVnOBpwqzSZ9Kpcd1KpN0/xT+v6+KjLv9M/hKwU=
---

# ROJECO Feeder（Home Assistant 自定义集成）

通过局域网直接控制 ROJECO 2L 宠物喂食器（涂鸦 Tuya 协议 **3.4**，TCP **6668**），
不经过涂鸦云，不依赖任何外网服务。本集成由已验证的本地直控脚本
`tuya_feed_ctl.py` 封装而来，把其中的 DP 读写能力映射为标准 Home Assistant 实体。

> **English summary**: A HACS compatible custom integration that talks to a ROJECO
> 2L pet feeder locally over the Tuya 3.4 protocol (TCP 6668) using `tinytuya`.
> All data points are polled through a `DataUpdateCoordinator`; feeding, portion
> count, indicator light and slow feed mode are exposed as entities.

## 功能特性

| 能力 | 说明 |
| --- | --- |
| 本地直连 | 涂鸦 3.4 协议 + AES-128-ECB，直连设备 6668 端口，无云端依赖 |
| 全量轮询 | `DataUpdateCoordinator` 每 30 秒（可在选项里调整）读取全部 DP |
| 断线自愈 | 轮询失败自动丢弃旧 socket 并重连一次，实体可用性随轮询结果变化 |
| 快速喂食 | 按钮一次性完成「设置份数 → 触发喂食」，与脚本 `--feed` 行为一致 |
| 份数设置 | 1–20 份数字实体，写入 DP 3 |
| 状态回读 | 运行状态 / 电量 / 喂食上报 / 故障位图 / 充电状态 |
| 开关控制 | 指示灯 DP 17、慢放喂食 DP 23 |
| 错误可读 | 所有写入操作捕获异常并抛出带原因的 Home Assistant 错误提示 |

## 实体清单

| 平台 | 实体名称（中文） | 读/写 DP | 说明 |
| --- | --- | --- | --- |
| `button` | 快速喂食 | 写 3 + 写 2 | 按当前份数设置喂食一次（先写 DP 3，再置 DP 2 = True） |
| `number` | 喂食份数 | 读/写 3 | 范围 1–20，步长 1 |
| `sensor` | 运行状态 | 读 4 | `standby` / `feeding` / `done`，图标随状态变化 |
| `sensor` | 电量 | 读 10 | 0–100 %，`device_class: battery` |
| `sensor` | 喂食上报 | 读 14 | 设备上报的喂食计数 |
| `sensor` | 故障 | 读 13 | 位图解码为 `food_jam, food_shortages, food_run_out, desiccant, battery_low, device_stuck, bat_powered`；`none` 表示正常，属性中保留 `fault_code` 与 `fault_bits` |
| `binary_sensor` | 充电中 | 读 11 | `device_class: battery_charging` |
| `switch` | 指示灯 | 读/写 17 | 面板指示灯 |
| `switch` | 慢放喂食 | 读/写 23 | 出粮速度放慢 |

DP 1（`meal_plan` 喂食计划字符串）与 DP 24（`factory_reset` 恢复出厂）**未**暴露为实体：
前者是设备侧计划表，后者是高风险一次性动作，均不在本集成目标范围内。

## HACS 安装

1. 确认 Home Assistant 版本 ≥ 2024.4（`hacs.json` 的 `homeassistant` 字段即此下限），且已安装 [HACS](https://hacs.xyz/docs/setup/download)。
2. 将本仓库推送（或 fork 后推送）到你自己的 GitHub 仓库，
   仓库根目录必须能看到 `hacs.json` 与 `custom_components/rojeco_feeder/`。
   > `manifest.json` 中的 `documentation`、`issue_tracker` 与 `codeowners`（`@songjingcn`）是占位值，
   > 发布前请改成你自己的仓库地址与 GitHub 用户名，否则 HACS 校验会提示仓库信息不匹配。
3. HACS → 右上角菜单 → **自定义存储库**：
   - 存储库：`https://github.com/<你的用户名>/rojeco_feeder`
   - 类别：`集成（Integration）`
   - 点击「添加」。
4. HACS → 集成 → 搜索 **ROJECO Feeder** → 下载。
5. **重启 Home Assistant**（下载后必须重启，否则新集成不会被加载）。

### 手动安装（不使用 HACS）

把 `custom_components/rojeco_feeder` 整个目录复制到 Home Assistant 配置目录下的
`custom_components/` 中，得到：

```
/config/custom_components/rojeco_feeder/__init__.py
/config/custom_components/rojeco_feeder/manifest.json
...
```

然后重启 Home Assistant。

### 依赖

集成通过 `manifest.json` 自动安装 `tinytuya`（`requirements: ["tinytuya>=1.13.1"]`）。
若你的环境禁止自动安装依赖，请手动执行：

```bash
pip install "tinytuya>=1.13.1"
```

## 配置步骤

1. 设置 → 设备与服务 → **添加集成** → 搜索 **ROJECO Feeder**。
2. 填写连接参数（本仓库不内置任何凭据，下列值需你自己填写）：

   | 字段 | 示例 | 说明 |
   | --- | --- | --- |
   | IP 地址 | `192.168.1.100` | 喂食器在局域网中的地址，需可达 6668 端口 |
   | 设备 ID | 20 位字符串 | 涂鸦 devId，从涂鸦 IoT 平台或 `tinytuya wizard` 获取 |
   | Local Key | 16 位字符串 | 设备密钥（AES-128-ECB），需与你自己的设备对应 |
   | 协议版本 | `3.4` | 2L 喂食器使用 3.4；仅当无法解密 DP 时才尝试 3.3 |

   > 安全提示：Local Key 等同于设备控制权。请勿把它提交到公开仓库，也不要粘贴进 issue。
   > 本集成只把它保存在 Home Assistant 的 config entry（`.storage`）中。

3. 提交时会先建立一次真实连接并读取 DP 做校验：
   - 连不上 → `无法连接喂食器`；
   - Local Key 错误（如 `Error 904`）→ `设备拒绝了该 Local Key`。
4. 校验通过后创建设备，实体立即出现。设备唯一标识使用 `deviceId` 作为
   `unique_id`，**同一台设备重复添加会被拒绝**（已配置提示）。
5. 调整轮询：设备页面 → 配置 → 修改「轮询间隔（秒）」，范围 5–600，默认 30。

### 获取 Local Key

- 涂鸦 IoT 平台（Tuya IoT Platform）→ 设备详情 → Local Key；
- 或在局域网内运行 `python -m tinytuya wizard`，按提示选择设备；
- 设备重置 / 重新配网后 Local Key 会变化，需要在集成中删除条目后重新添加。

## 故障排查

| 现象 | 排查方向 |
| --- | --- |
| 添加时提示无法连接 | 确认 IP 未变、手机 App 与 HA 在同一网段、路由器未开启 AP 隔离、6668 端口可达 |
| 数据点读不到 / 解密失败 | 协议版本改为 `3.3` 再试；确认 Local Key 与当前固件一致 |
| 实体变为「不可用」 | 轮询连续失败，查看日志中 `tinytuya` 相关行；设备离线或被 App 占用连接时也会出现 |
| 喂食按钮无反应 | 先确认 `运行状态` 能正常刷新；出粮瞬间电流较大，电池供电且电量低时会拒绝执行 |
| 出现 `fault` 非 `none` | 参照 `fault_bits` 属性：`food_run_out` 缺粮、`food_jam` 卡粮、`desiccant` 干燥剂到期等 |

日志排查：先开启 `tinytuya` 调试日志

```yaml
logger:
  logs:
    tinytuya: debug
    custom_components.rojeco_feeder: debug
```

## 目录结构

```
rojeco_feeder/
├── hacs.json
├── README.md
└── custom_components/
    └── rojeco_feeder/
        ├── __init__.py
        ├── manifest.json
        ├── const.py
        ├── config_flow.py
        ├── coordinator.py
        ├── entity.py
        ├── button.py
        ├── number.py
        ├── sensor.py
        ├── binary_sensor.py
        ├── switch.py
        ├── translations/
        │   ├── en.json
        │   └── zh-Hans.json
        └── brand/
            ├── icon.png      # 256 × 256
            └── logo.png      # 512 × 512
```

## 免责说明

- 本项目为非官方第三方集成，与 ROJECO、涂鸦智能（Tuya）均无任何隶属或背书关系。
- 本地直控意味着 **绕过厂商 App 的云端逻辑**，设备固件升级、重新配网、DP 定义变更都可能导致
  集成失效；请自行承担使用风险。
- 喂食属于**物理动作**：份数设置错误、多端同时下发（App 与本集成）都可能造成重复出粮。
  请在首次运行时人在设备旁观察一次完整出粮过程，确认份数与行为符合预期。
- 电量不足、卡粮、干燥剂到期等故障由设备自行上报，本集成只做展示，不构成对宠物健康的保障。
- 本项目按「现状」提供，不附带任何明示或暗示的担保；因使用本集成导致的数据丢失、设备异常或
  宠物喂养事故，作者不承担责任。
*（内容由AI生成，仅供参考）*

## License

本项目采用 [MIT License](LICENSE)。

## 贡献

欢迎提交 issue 与 pull request。请注意：

- 不要在 issue / PR 中粘贴你的 Local Key、设备 ID 或任何内网地址；
- 提交前请确认 `python -m py_compile` 通过，且未引入新的第三方依赖而不更新 `manifest.json` 的 `requirements`。
