# NTE_AutoSign

> 🎯 异环塔吉多每日签到助手
>
> 每天自动点一下，不用手动签到！适合配合 cron、systemd timer 等定时工具使用。

## ✨ 功能

- 🔐 **账号自动登录** — 支持账号密码登录
- 🔄 **智能刷新** — 自动获取并缓存签到接口 token，refresh token 失效自动降级重新登录
- 🎯 **自动签到** — 首次运行自动查询绑定角色，每次签到前检查状态（已签到直接退出）
- 📋 **配置管理** — 自动保存 token 和角色 ID
- 🌍 **易于集成** — 简洁的中文输出，完美兼容日志、读屏、通知转发等场景

## 🚀 快速上手

### 1️⃣ 安装依赖

```bash
cd /path/to/NTE_AutoSign
python -m pip install -r requirements.txt
```

或者安装为命令行工具（推荐）：

```bash
python -m pip install -e .
```

### 2️⃣ 创建配置文件

新建配置目录：

```bash
mkdir -p data/tajiduo
```

创建配置文件 `data/tajiduo/friend.env`，填入账号密码：

```text
TAJIDUO_USERNAME=你的账号
TAJIDUO_PASSWORD=你的密码
```

**可选：** 如果要固定设备标识：

```text
TAJIDUO_DEVICE_ID=固定设备标识
```

不填会自动生成稳定的伪设备号。

### 3️⃣ 开始签到

如果安装了命令行工具：

```bash
nte-autosign sign --profile friend
```

或者用模块方式运行：

```bash
python -m nte_autosign sign --profile friend
```

看到这样的输出就成功了：

```
签到成功
```

或者已经签过了：

```
今日已签到
```

> 💡 **提示** — 首次运行后，工具会自动保存 `TAJIDUO_ACCESS_TOKEN`、`TAJIDUO_REFRESH_TOKEN` 和 `TAJIDUO_ROLE_ID` 到配置文件，下次就不需要重新登录了。

## ⏰ 定时执行

使用 cron 每天早上 09:10 自动签到：

```bash
10 9 * * * cd /path/to/NTE_AutoSign && /usr/bin/env python -m nte_autosign sign --profile friend >> .local/tajiduo-signin.log 2>&1
```

或者用 pyenv 管理的 Python：

```bash
10 9 * * * cd /path/to/NTE_AutoSign && ~/.pyenv/shims/python -m nte_autosign sign --profile friend >> .local/tajiduo-signin.log 2>&1
```

## 🔧 配置字段说明

| 字段                    | 必需   | 说明                            |
| ----------------------- | ------ | ------------------------------- |
| `TAJIDUO_USERNAME`      | ✅ 必需 | 塔吉多账号                      |
| `TAJIDUO_PASSWORD`      | ✅ 必需 | 塔吉多密码                      |
| `TAJIDUO_DEVICE_ID`     | ❌ 可选 | 固定设备标识（不填自动生成）    |
| `TAJIDUO_GAME_ID`       | ❌ 可选 | 游戏 ID，默认 `1289`            |
| `TAJIDUO_ROLE_ID`       | 📝 自动 | 绑定角色 ID，首次登录后自动查询 |
| `TAJIDUO_ACCESS_TOKEN`  | 📝 自动 | 签到接口 token                  |
| `TAJIDUO_REFRESH_TOKEN` | 📝 自动 | refresh token                   |

## 👨‍💻 开发

### 运行测试

```bash
python -m unittest
```

### 代码检查

```bash
python -m compileall -q nte_autosign tests
```

### 提交前检查

确认没有误跟踪密钥文件：

```bash
git ls-files 'data/**/*.env' '*.session.json'
```

## ⚠️ 免责声明与风险提示

> [!Important]
>
> **本项目是第三方开源工具，与《异环》、塔吉多 APP 及其发行、运营、开发主体完全无关。**
>
> 本项目仅模拟塔吉多 APP 的常规网络操作（登录、查询、签到），**不涉及游戏客户端，不修改任何游戏文件或数据**，不会破坏游戏平衡或提供不公平优势。

### 重要提示

- 🔒 **仅在自己的账号上使用** — 请确保账号持有人明确同意
- 📋 **了解风险** — 使用本工具可能触发风控策略，账号、奖励等后果由使用者自行承担
- 🚫 **禁止商业使用** — 不得用于商业、批量运营、薅取资源或规避平台规则

**您应充分了解并自愿承担使用本工具可能带来的所有风险。**

## 📝 许可证

本项目使用 MIT License 开源。

## 🙏 致谢

灵感来自 [MaaNTE](https://github.com/1bananachicken/MaaNTE)。
