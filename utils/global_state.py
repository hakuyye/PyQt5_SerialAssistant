# -*- coding: utf-8 -*-
"""
@Time ： 2024/9/26 9:19
@Auth ： 周瑞东 Ryan.Zhou
@File ：global_state.py
"""
import os

import numpy as np
import queue

class Serial:
    def __init__(self):
        self.hex_data=""
        self.receive_box=False
        self.is_serial_open=False
        pass

class Common:
    def __init__(self):
        self.proj_path = os.getcwd()#返回当前 Python 脚本运行时所在的目录路径（字符串形式）
        '''当前工作目录'''
        self.path_config_folder = "\\settings\\"
        self.inspect_is_running = False
        # self.path_database_file_path = "\\database\\frost_db_20241224"

class GlobalState:
    '''定义全局变量，唯一一个'''
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(GlobalState, cls).__new__(cls)

            # 初始化全局状态
            cls._instance.common = Common()
            cls._instance.serial = Serial()

        return cls._instance