# 个人工作台

本目录是独立的空白发行版，不包含原项目的数据库、备份、账号、成员、项目、个人笔记、日历、审计记录、登录会话、日志或 Git 历史。

## 环境要求

- Windows 10/11
- Python 3.12 或更高版本
- 首次安装依赖时需要访问 Python 软件包源

## 首次安装

在本目录打开 PowerShell，依次执行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install_personal.ps1
.\create_admin.ps1
```

管理员账号由使用者本人创建，安装包不提供默认账号或默认密码。

## 日常启动

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\start_personal.ps1
```

浏览器访问：<http://127.0.0.1:8000/accounts/login/>

个人工作台只监听本机地址，局域网其他电脑不能访问。每份安装会生成独立密钥，数据保存在本目录的 `data` 中，备份保存在 `backup` 中。

## 数据说明

- 不要把 `data`、`backup` 或 `.personal-config.ps1` 分享给别人。
- 重新分发时应从干净发行包复制，不要压缩已经使用过的个人工作台目录。
- 如需重新安装，请先自行备份 `data` 和 `backup`。
