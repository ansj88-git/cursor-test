#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from datetime import datetime

# Hello World 출력
print("Hello World")

# 현재 시간 출력
current_time = datetime.now()
print(f"현재 시간: {current_time.strftime('%Y-%m-%d %H:%M:%S')}")
