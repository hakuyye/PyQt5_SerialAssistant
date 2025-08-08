# -*- coding: utf-8 -*-
"""
@Time ： 2024/12/11 16:19
@Auth ： 周瑞东 Ryan.Zhou
@File ：page_inspect.py
"""
import re

from fontTools.pens.basePen import NullPen
import time
from PyQt5 import QtCore
from PyQt5.QtCore import QObject, pyqtSignal, QThread, Qt, pyqtSlot, QTimer, QRunnable, pyqtSignal, QThreadPool
from PyQt5.QtWidgets import QWidget, QVBoxLayout, QGraphicsRectItem, QFileDialog, QMessageBox, QGridLayout
from ui.page_uart import Ui_Form
from utils.global_state import GlobalState
import serial.tools.list_ports
from hal.hardware_manager import HardwareManager
import pyqtgraph as pg
import numpy as np
from html import escape



#跨模块信号
class SignalsUart(QObject):
    # test = pyqtSignal(str)
    data_send = pyqtSignal()#开启线程的信号量
    receive_serial_data=pyqtSignal()
    stop_thread = pyqtSignal()
    stop_send_thread = pyqtSignal()

#调用UI
class PageUartUI(QWidget, Ui_Form):
    def __init__(self):
        # 使用 uic 动态加载 .ui 文件
        super().__init__()
        self.setupUi(self)


class PageUart(QWidget):

    def __init__(self):
        super(PageUart, self).__init__()

        self.__init_instance_var()
        #恢复保存用户设置参数
        self.__restore_settings()
        # self.init_page_state()
        self.__connect()
        self.thread=None

    def init_page_state(self):
        baud_rates = ["9600", "19200", "38400", "57600", "115200"]
        parity_options = ['None', 'Even', 'Odd', 'Mark', 'Space']
        self.ui.comboBox_2.addItems(baud_rates)
        self.ui.comboBox_3.addItems(parity_options)
        self.ui.comboBox.addItem("")

        self.timer=QTimer(self)#周期性检查
        self.timer.timeout.connect(self.on_timer)#绑定超时事件处理函数
        self.timer.start(500)#每500ms触发一次

        self.serial_port=None
        # self.timer.timeout.connect(self.receive_serial)
        self.pre_tem = "--"
        self.pre_hum = "--"
        self.pre_light = "--"
        self.pre_press = "--"
        self.pre_x = "--"
        self.pre_y= "--"
        self.pre_z = "--"
        self.pre_rate="--"
        self.picture_display()
        self.acc_z_display()
        self.sensor_data = {
            'Y_tem' : [],
            'Y_hum' : [],
            'Y_light' : [],
            'Y_press' : [],
            'Y_z' : []

        }
        self.sensor_data_X = {
            'X_tem': [],
            'X_hum': [],
            'X_light': [],
            'X_press': [],
            'X_z': []

        }

        self.count = 0
        # self.threadpool = QThreadPool()

        # 获取所有可用的串口列表
        # port=self.__hal.serial.find_target_port()
        # if port:
        #     self.ui.comboBox.addItem(port)

        # self.receive_serial()
        pass
    def on_timer(self):

        port_name = self.__hal.serial.monitor_connection()
        if port_name:
            index=self.ui.comboBox.findText(port_name)
            print(f"串口已连接:[{port_name}]")
            # self.receive_serial()
            if index == -1:
                self.ui.comboBox.addItem(port_name)
                print(f"添加项: {port_name}")
        else:
            print("串口未连接")

        pass

    def __init_instance_var(self):
        self.__gs = GlobalState()
        self.ui = PageUartUI()
        self.signals = SignalsUart()
        self.__hal=HardwareManager()#'__hal'两个下划线，表示私有化实例变量，只有在本类中才能使用

    def __restore_settings(self):
        pass

    def __connect(self):
        self.ui.pushButton_3.clicked.connect(self.open_serial)#当按下按键，开始接收数据

        self.ui.pushButton.clicked.connect(self.close_serial)
        self.ui.pushButton_4.clicked.connect(self.send_serial)
        self.ui.pushButton_2.clicked.connect(self.clear_2)
        self.ui.pushButton_6.clicked.connect(self.clear_6)
        self.ui.pushButton_tem.clicked.connect(self.collect_tem)
        self.ui.pushButton_light.clicked.connect(self.collect_light)
        self.ui.pushButton_press.clicked.connect(self.collect_press)
        self.ui.pushButton_acc.clicked.connect(self.collect_posture)
        self.ui.pushButton_thread.clicked.connect(self.start_thread)

        self.ui.checkBox.toggled.connect(self.on_checkbox_toggled)

        pass

    def open_serial(self):
        # print(self.ui.comboBox.currentText())
        # print(self.ui.comboBox_2.currentText())
        # print(self.ui.comboBox_3.currentText())
        parity_pyserial=['N','E','O','M','S']
        index = self.ui.comboBox_3.currentIndex()
        parity_name = parity_pyserial[index]
        port_name=self.ui.comboBox.currentText()
        baudrate_name=self.ui.comboBox_2.currentText()

        if not port_name or port_name== "":
            self.show_warning_message("没用可用串口")
            return

        self.serial_port=self.__hal.serial.open(port_name,baudrate_name,parity_name)
        if self.serial_port!=None:
            print("ok----------open")
            self.signals.receive_serial_data.emit()
            # self.signals.start_thread.emit(self.serial_port)
            # self.worker = Worker(self.serial_port)#串口打开之后，创建线程
            # self.worker.signals.signal_sensor_data.connect(self.on_signal_sensor_data)
            self.__gs.serial.is_serial_open=True
            self.ui.textEdit.append("串口打开成功")
        else:
            self.ui.textEdit.append("串口打开失败")

        pass
    def close_serial(self):
        self.signals.stop_thread.emit()
        self.signals.stop_send_thread.emit()
        self.__hal.serial.close()
        self.serial_port=None
        if self.serial_port == None:
            self.__gs.serial.is_serial_open = False
            self.ui.textEdit.append("串口关闭成功")

        else:
            self.ui.textEdit.append("串口关闭失败")

        pass
    def send_serial(self):
        if self.__gs.serial.is_serial_open:
            text = self.ui.textEdit_2.toPlainText()
            print("text", text)
            if self.ui.checkBox_2.isChecked():
                if self.is_valid_multi_hex(text):
                    #符合要求，提取十六进制
                    self.__gs.serial.hex_data=self.hex_string_to_bytes(text)
                    self.__hal.serial.write(self.__gs.serial.hex_data)

                    # self.ui.textEdit.append(f"T<--: {self.__gs.serial.hex_data}")
                    pass
                else:
                    #不符合要求，

                    pass
            else:
                self.__hal.serial.write(f"{text}\r\n".encode())
                #直接发送

            self.ui.textEdit.append(f"T<--: {text}")
    # def receive_serial(self):
    #     print("receive.........")
    #     rcv_data = self.__hal.serial.read()
    #
    #     if rcv_data:
    #         if rcv_data.startswith("T = "):
    #             # 提取温湿度
    #             self.temp = float(rcv_data.split("T = ")[1].split(" ℃")[0])
    #             self.humi = float(rcv_data.split("H = ")[1].split("%")[0])
    #             print(f"Temperature: {self.temp} ℃, Humidity: {self.humi}%")
    #
    #             self.ui.textEdit.append(f"Temperature: {self.temp} ℃, Humidity: {self.humi}%")
    #         elif rcv_data.startswith("acc[x] ="):
    #             self.x = float(rcv_data.split("acc[x] = ")[1].split(",")[0])
    #             self.y = float(rcv_data.split("acc[y] = ")[1].split(",")[0])
    #             self.z = float(rcv_data.split("acc[z] = ")[1].split(",")[0])
    #             print(f"acc[x] = {self.x} , acc[y] = {self.y} , acc[z] = {self.z}")
    #             self.ui.textEdit.append(f"acc[x] = {self.x} , acc[y] = {self.y} , acc[z] = {self.z}")
    #         elif rcv_data.startswith("Light = "):
    #             self.light = float(rcv_data.split("light = ")[1].split("lux")[0])
    #             print(f"light = {self.light}lux")
    #             self.ui.textEdit.append(f"light = {self.light}lux")
    #         elif rcv_data.startswith("Pressure = "):
    #             self.press = float(rcv_data.split("Pressure = ")[1].split("hPa")[0])
    #             print(f"press = {self.press}hPa")
    #             self.ui.textEdit.append(f"press = {self.press}hPa")
    #         elif "msh >" or "i2cDrv" in rcv_data:
    #             pass
    #         else:
    #             self.ui.textEdit.append(f"R-->：{rcv_data}")
    #
    #     pass


    def is_valid_multi_hex(self,input_str):#判断是否为十六进制
        # 定义分隔符（空格、逗号、分号等）
        separators = r"[\s,;]+"
        # 分割字符串并过滤空字符串
        hex_parts = [part for part in re.split(separators, input_str) if part]

        for part in hex_parts:
            # 移除 `0x`/`0X` 前缀（如果存在）
            clean_part = re.sub(r"(?i)^0x", "", part)
            # 检查剩余部分是否纯十六进制
            if not re.fullmatch(r"^[0-9a-fA-F]{2}$", clean_part):
                return False
        return True

    def hex_string_to_bytes(self,hex_str):
        # 移除所有空格、逗号、分号等分隔符
        clean_str = re.sub(r'[\s,;]+', '', hex_str)
        # 移除所有的0x和0X前缀（不区分大小写）
        clean_str = re.sub(r'(?i)0x', '', clean_str)
        # 转换为bytes对象
        byte_data=bytes.fromhex(clean_str+"\r\n")
        return byte_data

    def on_checkbox_toggled(self,checked):
        if checked:
            # print("^^^^^^^^^^^^^^   HEX  ^^^^^^^^^^^^^^^^^")
            self.__gs.serial.receive_box=True
        else:
            # print("^^^^^^^^^^^^^^   TEXT  ^^^^^^^^^^^^^^^^^")
            self.__gs.serial.receive_box = False
        pass

    def clear_2(self):
        self.ui.textEdit.clear()
        pass
    def clear_6(self):
        self.ui.textEdit_2.clear()
        pass
    def show_warning_message(self, message):
        # 弹出错误对话框
        QMessageBox.critical(self, "警告", message)

    def collect_tem(self):
        # temprature,humidity=self.__hal.serial.poll_temp()
        self.__hal.serial.poll_temp()#发送指令
        # if temprature!=None and humidity!=None:
        #     self.ui.textEdit.append(f"R-->：temprature = {temprature}humidity = {humidity}")

        pass
    def collect_posture(self):
        # x,y,z = self.__hal.serial.poll_acc()
        self.__hal.serial.poll_acc()
        # if x != None and y != None and z!=None:
        #     self.ui.textEdit.append(f"R-->：x = {x}y = {y}z = {z}")
        pass
    def collect_light(self):
        # light = self.__hal.serial.poll_light()
        self.__hal.serial.poll_light()
        # if light != None :
        #     self.ui.textEdit.append(f"R-->：light = {light}")
        pass
    def collect_press(self):
        # press = self.__hal.serial.poll_press()
        self.__hal.serial.poll_press()
        # if press != None :
        #     self.ui.textEdit.append(f"R-->：press = {press}")
        pass
    def start_thread(self):
        print("start zi thread")
        self.signals.data_send.emit()#

        pass

    def update_attitude(self, x, y, z):
        """通过字符串替换更新值"""
        current_html = self.ui.textBrowser_acc.toHtml()

        # 分步骤替换每个值（注意保持span样式）
        updated_html = current_html \
            .replace(
            f'>x:</span><span style=" font-family:\'JetBrains Mono\',\'monospace\'; font-size:12pt; font-weight:600; color:#000000;">{self.pre_x}<',
            f'>x:</span><span style=" font-family:\'JetBrains Mono\',\'monospace\'; font-size:12pt; font-weight:600; color:#000000;">{x}<') \
            .replace(
            f'> y:</span><span style=" font-family:\'JetBrains Mono\',\'monospace\'; font-size:12pt; font-weight:600; color:#000000;">{self.pre_y}<',
            f'> y:</span><span style=" font-family:\'JetBrains Mono\',\'monospace\'; font-size:12pt; font-weight:600; color:#000000;">{y}<') \
            .replace(
            f'> z:</span><span style=" font-family:\'JetBrains Mono\',\'monospace\'; font-size:12pt; font-weight:600; color:#000000;">{self.pre_z}<',
            f'> z:</span><span style=" font-family:\'JetBrains Mono\',\'monospace\'; font-size:12pt; font-weight:600; color:#000000;">{z}<')
        self.pre_x=x
        self.pre_y=y
        self.pre_z=z
        self.ui.textBrowser_acc.setHtml(updated_html)
    def deiplay_data(self,receive_datas):
        print("------------------receive_datas--------------")
        x,y,z=1111,2222,3333
        for index,item in enumerate(receive_datas):
            if item!="--":
                if index==0:
                    self.ui.textEdit.append(f"Temperature: {item} ℃")
                    current_html = self.ui.textBrowser_tem.toHtml()
                    updated_html = current_html \
                        .replace(f'">{self.pre_tem}<', f'">{item}<')
                    self.ui.textBrowser_tem.setHtml(updated_html)
                    self.pre_tem=item
                    self.sensor_data_X['X_tem'].append(len(self.sensor_data_X['X_tem']))
                    self.sensor_data['Y_tem'].append(item)
                    self.plot_tem.setData(self.sensor_data_X['X_tem'],self.sensor_data['Y_tem'])
                    pass

                elif index==1:
                    self.ui.textEdit.append(f"Humidity: {item} %")
                    current_html = self.ui.textBrowser_hum.toHtml()
                    updated_html = current_html \
                        .replace(f'">{self.pre_hum}<', f'">{item}<')
                    self.ui.textBrowser_hum.setHtml(updated_html)
                    self.pre_hum = item
                    self.sensor_data_X['X_hum'].append(len(self.sensor_data_X['X_hum']))
                    self.sensor_data['Y_hum'].append(item)
                    self.plot_hum.setData(self.sensor_data_X['X_hum'], self.sensor_data['Y_hum'])
                    pass

                elif index==2:
                    self.ui.textEdit.append(f"Light: {item} lux")
                    current_html = self.ui.textBrowser_light.toHtml()
                    updated_html = current_html \
                        .replace(f'">{self.pre_light}<', f'">{item}<')
                    self.ui.textBrowser_light.setHtml(updated_html)
                    self.pre_light = item
                    self.sensor_data_X['X_light'].append(len(self.sensor_data_X['X_light']))
                    self.sensor_data['Y_light'].append(item)
                    self.plot_light.setData(self.sensor_data_X['X_light'], self.sensor_data['Y_light'])
                    pass
                elif index==3:
                    self.ui.textEdit.append(f"Pressure: {item} hPa")
                    current_html = self.ui.textBrowser_press.toHtml()
                    updated_html = current_html \
                        .replace(f'">{self.pre_press}<', f'">{item}<')
                    self.ui.textBrowser_press.setHtml(updated_html)
                    self.pre_press = item
                    self.sensor_data_X['X_press'].append(len(self.sensor_data_X['X_press']))
                    self.sensor_data['Y_press'].append(item)
                    self.plot_press.setData(self.sensor_data_X['X_press'], self.sensor_data['Y_press'])
                    pass

                elif index==4:
                    self.ui.textEdit.append(f"x: {item} ")
                    x=item
                    pass
                elif index==5:
                    self.ui.textEdit.append(f"y: {item} ")
                    y=item
                    pass
                elif index==6:
                    self.ui.textEdit.append(f"z: {item} ")
                    self.sensor_data_X['X_z'].append(len(self.sensor_data_X['X_z']))
                    self.sensor_data['Y_z'].append(item)
                    self.plot_z.setData(self.sensor_data_X['X_z'], self.sensor_data['Y_z'])
                    z=item
                    pass
                elif index==7:
                    current_html = self.ui.textBrowser_yang.toHtml()
                    updated_html = current_html \
                        .replace(f'">{self.pre_rate} Hz<', f'">{item} Hz<')
                    self.ui.textBrowser_yang.setHtml(updated_html)
                    self.pre_rate = item
        if x!=1111:
            self.update_attitude(x,y,z)
            #如果接收到信号开始存入数据库


    def deiplay_all_data(self,rcv_data):
        # if self.ui.checkBox.isChecked():
        if self.__gs.serial.is_serial_open:
            #
            rcv_data = rcv_data.replace(b"\r\n", b"")
            # self.ui.textEdit.append(f"{rcv_data}")
            if self.__gs.serial.receive_box:
                hex_str_with_space = rcv_data.hex(' ')
                self.ui.textEdit.append(f"R-H->：{hex_str_with_space}")
            else:
                hex_str_with_space = rcv_data.decode('utf-8').strip()
                self.ui.textEdit.append(f"R-->：{hex_str_with_space}")
        pass

    def picture_display(self):
        layout=QGridLayout()
        self.graphWidget=pg.PlotWidget()

        # 基本配置
        self.graphWidget.setBackground('w')
        self.graphWidget.setTitle("数据监控", color='k')
        self.graphWidget.showGrid(x=True, y=True)
        self.graphWidget.setLabel('left', 'Y值')
        self.graphWidget.setLabel('bottom', 'X值')
        # 假设数据范围
        x_min, x_max = 0, 300
        y_min, y_max = -300, 1500

        # 设置视图范围
        self.graphWidget.setLimits(
            xMin=x_min, xMax=x_max,
            yMin=y_min, yMax=y_max
        )
        self.graphWidget.setRange(xRange=(x_min, x_max), yRange=(y_min, y_max))

        # 添加曲线示例
        self.plot_tem = self.graphWidget.plot(pen=pg.mkPen('b', width=2),name='tem')
        self.plot_hum = self.graphWidget.plot(pen=pg.mkPen('g', width=2),name='hum')
        self.plot_light = self.graphWidget.plot(pen=pg.mkPen('y', width=2),name='light')
        self.plot_press = self.graphWidget.plot(pen=pg.mkPen('r', width=2),name='press')

        # 应用到界面
        layout.addWidget(self.graphWidget)
        self.ui.frame_picture.setLayout(layout)
        pass

    def acc_z_display(self):
        layout_z=QGridLayout()
        self.graphWidget_z=pg.PlotWidget()

        # 基本配置
        self.graphWidget_z.setBackground('w')
        self.graphWidget_z.setTitle("重力加速度数据监控", color='k')
        self.graphWidget_z.showGrid(x=True, y=True)
        self.graphWidget_z.setLabel('left', 'Y值')
        self.graphWidget_z.setLabel('bottom', 'X值')
        # 假设数据范围
        x_min, x_max = 0, 300
        y_min, y_max = -15, 15

        # 设置视图范围
        self.graphWidget_z.setLimits(
            xMin=x_min, xMax=x_max,
            yMin=y_min, yMax=y_max
        )
        self.graphWidget_z.setRange(xRange=(x_min, x_max), yRange=(y_min, y_max))

        # 添加曲线示例
        self.plot_z = self.graphWidget_z.plot(pen=pg.mkPen('b', width=2),name='z 加速度')

        # 应用到界面
        layout_z.addWidget(self.graphWidget_z)
        self.ui.frame_z.setLayout(layout_z)
        pass

    def update_plot(self):
        """动态更新曲线数据"""
        self.X.append(len(self.X))  # x 轴按 0,1,2,... 递增
        self.Y.append(self.pre_tem)
        self.plot_tem.setData(self.X, self.Y)
