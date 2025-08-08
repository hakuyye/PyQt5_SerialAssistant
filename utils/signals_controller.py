# -*- coding: utf-8 -*-
"""
@Time ： 2024/9/26 10:19
@Auth ： 周瑞东 Ryan.Zhou
@File ：signals_controller.py
"""

from typing import Dict, Union

from pages.page_home import PageHome
from pages.page_serial import PageUart
from controllers.controller_core import ControllerCore


# 使用 Union 来定义 XI与Y的联合类型
PageType = Union[PageHome,PageUart]

ControllerType = Union[ControllerCore]


class SignalsController:
    def __init__(self,
                 pages:  Dict[str, PageType],
                 controllers: Dict[str, ControllerType]):
        self.pages = pages
        self.controllers = controllers

    def connect_signals(self):
        self.controllers["ctrl_core"].t_monitor_conn.update_navi_time.connect(self.controllers["ctrl_core"].on_sig_update_time)#每隔一秒接收一次信号

        self.pages["page_uart"].signals.data_send.connect(self.controllers["ctrl_core"].start_send)
        self.pages["page_uart"].signals.receive_serial_data.connect(self.controllers["ctrl_core"].start_receive)

        self.pages["page_uart"].signals.stop_thread.connect(self.controllers["ctrl_core"].stop_receive)
        self.pages["page_uart"].signals.stop_send_thread.connect(self.controllers["ctrl_core"].stop_send)

        self.controllers["ctrl_core"].t_receive_conn.signal_sensor_data.connect(self.pages["page_uart"].deiplay_data)
        self.controllers["ctrl_core"].t_receive_conn.signal_all_data.connect(self.pages["page_uart"].deiplay_all_data)

