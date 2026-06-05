# NTE_AutoSign

> 🎯 异环塔吉多每日签到助手 | 每天自动点一下，不用手动签到！

> 异环设置密码：游戏客户端内设置 - 账号 - 用户中心（点击跳转）- 修改密码

## ✨ 功能

- 🔐 **自动登录**
- 🔄 **智能刷新**
- 🎯 **自动签到**
- 📋 **配置管理**

## 🚀 快速开始

### 1️⃣ 安装

可以在 GitHub Release 下载对应系统的可执行文件；也可以用 Python 直接运行：

```bash
pip install -r requirements.txt
```

### 2️⃣ 配置账号

创建 `data/friend.env`：

> 异环设置密码：游戏客户端内设置 - 账号 - 用户中心（点击跳转）- 修改密码
> 第一次运行时如果没有 `data` 文件夹，会自动创建 `data/example.env` 样板。

```env
TAJIDUO_USERNAME=你的账号
TAJIDUO_PASSWORD=你的密码
```

### 3️⃣ 开始签到

```bash
python -m nte_autosign sign --profile friend
```

看到 `签到成功` 或 `今日已签到` 就是成功了！

> 💡 首次运行后会自动保存 token 和角色 ID，下次无需重新登录

### 4️⃣ 多账号管理

为不同账号创建不同的配置文件：

```bash
# 小号配置
data/alt.env

# 大号配置
data/main.env
```

然后分别执行：

```bash
nte-autosign sign --profile alt
nte-autosign sign --profile main
```

## ⚙️ 开发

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
git ls-files 'data/**/*.env' '*.har' '*.session.json'
```

## ⚠️ 免责声明与风险提示

> [!Important]
>
> 本项目是第三方开源工具，与《异环》、塔吉多 APP 及其发行、运营、开发主体没有从属或官方关联。
>
> 本工具只模拟塔吉多 APP 已有的登录、查询、签到网络步骤，不启动、不读取、不修改《异环》游戏客户端数据。源码完全开源，可审计。
>
> 请只在你拥有合法使用权、且已取得账号持有人明确同意的账号上使用本工具。

> [!Caution]
>
> 使用本工具可能违反相关服务条款或触发风控策略。官方可能识别为异常登录并采取措施。
> 
> 配置文件包含账号密码，务必妥善保管。
>
> 本项目仅供学习、研究和个人自动化使用。不得用于商业用途、账号批量运营或其他不当用途。
>
> 账号、奖励、数据或其他后果由使用者自行承担。您应充分了解并自愿承担使用本工具可能带来的所有风险。

## 📝 许可证

本项目使用 MIT License 开源。

## 🙏 致谢

灵感来自 [MaaNTE](https://github.com/1bananachicken/MaaNTE)。
