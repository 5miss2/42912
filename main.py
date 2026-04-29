#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
共享雨伞系统 - 主程序入口
"""

from ui.cli import CLI

def main():
    """主函数"""
    cli = CLI()
    cli.run()

if __name__ == "__main__":
    main()