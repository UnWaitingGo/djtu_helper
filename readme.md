# DJTU Helper - 大连交通大学教务系统辅助工具

## 项目介绍

DJTU Helper 是一个基于 Flask 开发的大连交通大学教务系统辅助工具，旨在提供更加友好和便捷的教务信息查询体验。通过本工具，学生可以方便地查看自己的课程表、成绩和考试安排等信息。

## 功能特点

- 教务系统自动登录（含验证码识别）
- 课程表查询与可视化展示
- 成绩查询与统计
- 考试安排查询
- 简洁直观的 Web 界面

## 项目结构

```
djtu_helper/
├── app.py            # Flask 应用主入口
├── login.py          # 登录相关功能模块
├── scrape.py         # 数据爬取与解析模块
├── timetable.py      # 课程表处理与API蓝图
├── requirements.txt  # 项目依赖清单
├── readme.md         # 项目说明文档
└── templates/        # HTML模板目录
    ├── dashboard.html  # 仪表盘页面
    ├── login.html      # 登录页面
    └── timetable.html  # 课程表页面
```

## 安装与使用

### 环境要求

- Python 3.9+
- pip 包管理工具

### 安装步骤

#### 第一步：进入项目目录

首先，你需要使用 cd 命令进入你存放代码的文件夹。
假设你的文件夹在桌面的 djtu_helper：

- **Windows**:

  ```
  cd Desktop\djtu_helper
  ```

- **Mac/Linux**:

  ```
  cd ~/Desktop/djtu_helper
  ```

#### 第二步：创建 Conda 环境（推荐）

我们将创建一个名为 djtu_helper 的环境，并指定 Python 版本为 3.9（这是一个非常稳定且兼容性好的版本）。

运行以下命令：

```
conda create -n djtu_helper python=3.9
```

*(中间会提示 Proceed ([y]/n)?，输入 y 并回车确认)*

#### 第三步：激活环境

环境创建好后，需要激活它。激活成功后，你的命令行前面会出现 (djtu_helper) 的字样。

运行以下命令：

```
conda activate djtu_helper
```

#### 第四步：安装依赖

现在，利用 requirements.txt 一键安装所有库。**请确保你当前已经激活了环境（即命令行前有圆括号显示的名称）**。

运行以下命令：

```
pip install -r requirements.txt
```

#### 第五步：运行程序

依赖安装完成后，就可以启动 Flask 网站了。

运行以下命令：

```
python app.py
```

如果一切顺利，你将看到类似下面的输出：

```
* Serving Flask app 'app'
 * Debug mode: on
 * Running on http://127.0.0.1:5000
```

现在，打开浏览器访问 **http://127.0.0.1:5000** 即可看到教务系统登录界面。

## 使用说明

1. 在登录页面输入你的教务系统账号、密码和验证码
2. 登录成功后，你将进入仪表盘页面
3. 在仪表盘页面，你可以选择查看课程表、成绩或考试安排
4. 对于成绩和考试安排，你可以选择不同的学年和学期进行查询

## 注意事项

- 本工具仅用于学习和辅助，所有数据均来自教务系统
- 使用过程中遇到问题，请尝试重新登录或重启程序
- 如有任何建议或 Bug 反馈，欢迎联系开发者

## 技术栈

- **后端**：Flask
- **数据处理**：Requests, BeautifulSoup4
- **前端**：HTML, JavaScript
- **环境管理**：Conda / pip