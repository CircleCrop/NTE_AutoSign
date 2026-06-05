# NTE_AutoSign

异环塔吉多每日签到助手。它用于自动完成塔吉多 APP 内“异环区每日签到”的重复操作，适合放到 cron、systemd timer 或其他本地自动化里每天执行一次。

本项目和游戏自动化工具不同：它不启动、不读取、不修改《异环》游戏客户端，也不修改任何游戏文件或游戏数据。它只模拟塔吉多 APP 已有的登录、查询签到状态、执行签到这组网络步骤。

## 功能

- 账号密码自动登录塔吉多账号。
- 自动获取并缓存签到接口 token。
- 首次运行自动查询绑定角色 `roleId`。
- 每日签到前先检查状态，已签到时直接成功退出。
- refresh token 失效后自动回退到账号密码登录。
- 保留 HAR/token 导入命令，供旧配置迁移和接口字段参考。
- 默认输出简短中文文本，适合日志、读屏和通知转发。

## 快速上手

### 1. 安装依赖

```bash
cd /path/to/NTE_AutoSign
python -m pip install -r requirements.txt
```

也可以以可编辑模式安装命令行入口：

```bash
python -m pip install -e .
```

### 2. 创建 profile

每个账号一个配置文件：

```bash
mkdir -p data/tajiduo
```

创建 `data/tajiduo/friend.env`：

```text
TAJIDUO_USERNAME=你的账号
TAJIDUO_PASSWORD=你的密码
```

可选固定设备标识：

```text
TAJIDUO_DEVICE_ID=固定设备标识
```

不填时会按账号生成稳定伪设备号。旧配置里的 `TAJIDUO_ANDROID_DEVICE_ID` 仍可读取，但新写回只使用 `TAJIDUO_DEVICE_ID`。

### 3. 执行签到

未安装命令行入口时：

```bash
python -m nte_autosign sign --profile friend
```

已安装 `-e .` 后：

```bash
nte-autosign sign --profile friend
```

输出示例：

```text
签到成功
```

或：

```text
今日已签到
```

首次运行后，工具会把 `TAJIDUO_ACCESS_TOKEN`、`TAJIDUO_REFRESH_TOKEN` 和 `TAJIDUO_ROLE_ID` 写回对应 env，用于后续减少重复登录。

## 定时执行

每天 09:10 执行一次：

```cron
10 9 * * * cd /path/to/NTE_AutoSign && /usr/bin/env python -m nte_autosign sign --profile friend >> .local/tajiduo-signin.log 2>&1
```

如果使用 `~/.pyenv/shims/python`：

```cron
10 9 * * * cd /path/to/NTE_AutoSign && ~/.pyenv/shims/python -m nte_autosign sign --profile friend >> .local/tajiduo-signin.log 2>&1
```

## HAR 兼容模式

账号密码登录是推荐方式。HAR 仅作为旧配置迁移或接口字段参考。

从已登录 HAR 导出 token 配置：

```bash
python -m nte_autosign export /path/to/capture.har --profile friend
```

从包含 `secureLogin` 的 HAR 导入旧式登录模板：

```bash
python -m nte_autosign import-login /path/to/login.har --profile friend
```

HAR 和 env 都可能包含敏感登录材料，不要提交到 Git。

## 配置字段

| 字段 | 必需 | 说明 |
| --- | --- | --- |
| `TAJIDUO_USERNAME` | 推荐 | 塔吉多账号。账号密码登录主路径需要。 |
| `TAJIDUO_PASSWORD` | 推荐 | 塔吉多密码。账号密码登录主路径需要。 |
| `TAJIDUO_DEVICE_ID` | 可选 | 固定设备标识。不填会自动生成。 |
| `TAJIDUO_GAME_ID` | 可选 | 默认 `1289`。 |
| `TAJIDUO_ROLE_ID` | 自动写回 | 绑定角色 ID。首次登录后自动查询。 |
| `TAJIDUO_ACCESS_TOKEN` | 自动写回 | 签到接口 token。 |
| `TAJIDUO_REFRESH_TOKEN` | 自动写回 | refresh token。 |
| `TAJIDUO_SECURE_LOGIN_FORM` | 兼容 | 从旧登录 HAR 导入的可重放登录表单。 |

## 开发

运行测试：

```bash
python -m unittest
```

编译检查：

```bash
python -m compileall -q nte_autosign tests
```

提交前建议确认没有误跟踪本地密钥：

```bash
git ls-files 'data/**/*.env' '*.har' '*.session.json'
```

## 免责声明与风险提示

本项目是第三方开源工具，与《异环》、塔吉多 APP 及其发行、运营、开发主体没有从属或官方关联。

本项目只模拟塔吉多 APP 中“进入异环区每日签到并点击当日奖品”所对应的常规网络步骤，不涉及游戏客户端，不会破坏游戏平衡或提供不公平优势，也绝不会修改任何游戏文件或游戏数据。

请只在你拥有合法使用权、且已取得账号持有人明确同意的账号上使用本工具。使用本工具可能违反相关服务条款或触发风控策略，账号、奖励、数据或其他后果由使用者自行承担。

本项目仅供学习、研究和个人自动化使用，不得用于商业用途、账号批量运营、薅取活动资源、规避平台规则或其他不当用途。

## 许可

本项目使用 MIT License 开源。

## 致谢

README 的组织方式参考了 [MaaNTE](https://github.com/1bananachicken/MaaNTE) 对功能、快速入口和免责声明的呈现方式。本项目的功能边界与 MaaNTE 不同：NTE_AutoSign 不做游戏画面识别，也不执行游戏内自动化。
