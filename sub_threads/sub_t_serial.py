# -*- coding: utf-8 -*-
"""
@Time ： 2024/9/25 11:11
@Auth ： 周瑞东 Ryan.Zhou
@File ：sub_t_monitoring_conn.py
"""
import time


from PyQt5.QtCore import QObject, pyqtSignal, QRunnable, QThread, pyqtSlot
from utils.global_state import GlobalState
from hal.hardware_manager import HardwareManager




class ThreadSerialConn(QObject):
    signal_sensor_data = pyqtSignal(list)
    signal_all_data=pyqtSignal(bytes)
    # signal_receive_data=pyqtSignal()
    finished = pyqtSignal()

    def __init__(self):
        super(ThreadSerialConn, self).__init__()

        self.__gs = GlobalState()
        self.is_paused = True
        self.is_killed = False
        self.is_running = False
        # self.ip_addr_des = ip_addr_des
        # self.ip_addr_src = ip_addr_src

        # self.serial_handler = serial_handler
        # self.list_sensor_data = ["--", "--", "--"]
        self.list_data=["--", "--", "--", "--", "--", "--", "--", "--"]
        self.count=0
                    #   tem  hum   light  press   x    y      z
        self.str_data=""
        self.__hal = HardwareManager()
        print("init........")

    def pause(self):
        self.is_paused = True

    def resume(self):
        self.is_paused = False

    def stop(self):
        self.is_running = False
        self.finished.emit()

    @pyqtSlot()
    def run(self):
        print("run........")
        self.is_running = True

        while self.is_running:

            while self.is_paused:#线程挂起
                time.sleep(0)
            # print("a......")
            # # self.signal_receive_data.emit()
            # print("b......")
            # print("receive.........")
            rcv_byte = self.__hal.serial.read()
            if self.__gs.serial.receive_box==False:
                rcv_data=rcv_byte.decode('utf-8').strip()
            else:
                rcv_data=None


            if rcv_data:
                # if rcv_data.startswith("{"):
                #
                #     pass
                # print(f"++++++++{rcv_data}++++++++++++")
                if rcv_data.startswith("T = "):
                    # 提取温湿度
                    self.temp = float(rcv_data.split("T = ")[1].split(" ℃")[0])
                    self.humi = float(rcv_data.split("H = ")[1].split("%")[0])
                    print(f"Temperature: {self.temp} ℃, Humidity: {self.humi}%")
                    self.list_data[0]=self.temp
                    self.list_data[1] = self.humi
                    # self.ui.textEdit.append(f"Temperature: {self.temp} ℃, Humidity: {self.humi}%")
                elif rcv_data.startswith("acc[x] ="):
                    rate = self.tample_rate()
                    if rate!=None:
                        self.list_data[7] = rate
                    self.x = float(rcv_data.split("acc[x] = ")[1].split(",")[0])
                    self.y = float(rcv_data.split("acc[y] = ")[1].split(",")[0])
                    self.z = float(rcv_data.split("acc[z] = ")[1].split(",")[0])
                    print(f"acc[x] = {self.x} , acc[y] = {self.y} , acc[z] = {self.z}")
                    self.list_data[4] = self.x
                    self.list_data[5] = self.y
                    self.list_data[6] = self.z

                    # self.ui.textEdit.append(f"acc[x] = {self.x} , acc[y] = {self.y} , acc[z] = {self.z}")
                elif rcv_data.startswith("light = "):
                    self.light = float(rcv_data.split("light = ")[1].split("lux")[0])
                    print(f"light = {self.light}lux")
                    self.list_data[2] = self.light
                    # self.ui.textEdit.append(f"light = {self.light}lux")
                elif rcv_data.startswith("Pressure = "):
                    self.press = float(rcv_data.split("Pressure = ")[1].split("hPa")[0])
                    print(f"press = {self.press}hPa")
                    self.list_data[3] = self.press
                    # self.ui.textEdit.append(f"press = {self.press}hPa")
                # elif "msh >" or "i2cDrv" in rcv_data:
                #     print(f"{rcv_data}  ============================================0k")
                #     pass

                    # self.ui.textEdit.append(f"R-->：{rcv_data}")
                self.signal_sensor_data.emit(self.list_data)
                self.list_data = ["--" for _ in self.list_data]#发送之后将数据初始化
            if rcv_byte:
                # print(f"{rcv_byte}  ============================================0k")
                self.signal_all_data.emit(rcv_byte)
                pass
            QThread.msleep(5)  # 使用 QThread.msleep 延时 2 秒

        self.finished.emit()
    def tample_rate(self):
        print(self.count)
        if self.count==0:
            self.last_time=time.perf_counter()
        self.count+=1

        if self.count==5:
            self.cur_time = time.perf_counter()
            rate=round(5/(self.cur_time -self.last_time),4)
            print("================================",rate)
            self.count=0
            return rate
        return None
        pass

