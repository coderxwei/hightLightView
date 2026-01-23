HighLight 安装包制作说明
============================

本目录包含使用 Inno Setup 创建 Windows 安装包的脚本。

前置条件
--------
1. 安装 Inno Setup 6.x
   下载地址: https://jrsoftware.org/isdl.php

2. 确保已使用 PyInstaller 构建了程序
   运行: python build_windows.py
   构建输出应在: dist/HighLight/

制作安装包
----------
方法1: 使用 Inno Setup GUI
   1. 打开 Inno Setup Compiler
   2. 打开 setup.iss 文件
   3. 点击 "Build" -> "Compile"
   4. 输出文件: dist/HighLight_Setup_x.x.x.exe

方法2: 使用命令行
   iscc setup.iss

安装包说明
----------
- 安装包大小: 约 500MB - 2GB (取决于PyTorch版本)
- 默认安装路径: C:\Program Files\HighLight
- 支持创建桌面快捷方式
- 支持开始菜单快捷方式
- 包含卸载程序

自定义设置
----------
编辑 setup.iss 文件可以修改:
- 应用名称和版本
- 发布者信息
- 安装图标
- 默认安装路径
- 压缩设置

注意事项
--------
1. 确保 dist/HighLight 目录存在且包含所有必要文件
2. 如果修改了 assets/icon.ico，需要重新编译
3. 首次安装可能需要管理员权限
