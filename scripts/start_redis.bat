@echo off
chcp 65001 >nul
title Redis - Project 1 Chatroom
echo ============================================================
echo  Redis 5.0.14 - Project 1 Chatroom
echo  保持此窗口开启；关闭窗口即停止 Redis。
echo ============================================================
cd /d "C:\Users\潇潇\.workbuddy\binaries\redis"
"redis-server.exe" "redis-project1.conf"
pause
