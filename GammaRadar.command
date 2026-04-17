#!/usr/bin/env bash
# Gamma Squeeze Radar - macOS / Linux 启动器
# 在 macOS 上双击即可运行 (Finder 会用 Terminal 打开)

cd "$(dirname "$0")"

if [ ! -f ".installed" ]; then
  echo "========================================"
  echo "  首次使用 - 安装依赖"
  echo "========================================"
  python3 -m pip install --upgrade pip
  python3 -m pip install -r requirements.txt || { echo "安装失败"; read -p "按回车退出"; exit 1; }
  touch .installed
fi

# 启动桌面应用
python3 desktop_app.py &
disown
exit 0
