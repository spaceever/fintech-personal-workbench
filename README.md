# 金融科技个人工作台

一个面向个人使用的本地金融科技项目管理工作台，基于 Django 开发。项目包含项目台账、待办事项、风险问题、变更申请、个人笔记、日历与报告生成等功能。

本仓库是空白发行版，不包含原始数据库、备份、账号、成员、项目、个人笔记、日历、审计记录、登录会话、日志或 Git 历史。

## 运行环境

- Windows 10/11
- Python 3.12 或更高版本
- 首次安装依赖时需要访问 Python 软件包源

## 快速开始

在项目目录打开 PowerShell：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\install_personal.ps1
.\create_admin.ps1
.\start_personal.ps1
```

浏览器访问：<http://127.0.0.1:8000/accounts/login/>

安装程序会生成独立的 Django 密钥，管理员账号由使用者本人创建。本项目不提供默认账号或默认密码。

## 数据与安全

- 服务默认只监听 `127.0.0.1`，不向局域网或公网开放。
- 运行数据默认保存在 `data`，备份保存在 `backup`。
- `.env`、`.personal-config.ps1`、运行数据和备份均已加入 `.gitignore`。
- 不要提交或分享已经使用过的 `data`、`backup` 或 `.personal-config.ps1`。
- 若需要重新分发，请始终从干净仓库构建，不要上传使用中的工作目录。

## 技术栈

- Django 5.2
- SQLite
- Waitress
- openpyxl
- python-docx

## 许可证

本项目采用 [MIT License](LICENSE) 开源。
