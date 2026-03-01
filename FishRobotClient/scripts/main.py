#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import rospy
from network.app_face import AppFace

from subscriber.sensor_data_sub import SensorSubscriber

# ---------------------------
# 配置参数
# ---------------------------
SERVER_IP = "47.95.5.98"        # 192.168.50.201   47.95.5.98
SERVER_PORT = 8899

# ---------------------------
# 主函数
# ---------------------------
def main():
    rospy.init_node("main_node", anonymous=False)

    # 初始化ROS订阅数据
    sensor_subscriber = SensorSubscriber()

    # 创建核心 AppFace
    app = AppFace(SERVER_IP, SERVER_PORT)
    app.start()

    rospy.spin()

    app.destroy()

if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        print("[Main] ROS Interrupted. Shutdown initiated.")
