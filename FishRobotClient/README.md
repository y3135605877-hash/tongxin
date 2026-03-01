# 机器鱼数据上传程序

## 简介
本项目旨在实现读取机器鱼的传感器数据和图像数据的 **ROS话题** 并上传到 **服务端** 。

### 程序运行

# 第一步：执行一次即可永久生效，不再重复
chmod +x main.py
chmod +x ZLMediaKitStreamer.py

# 第二步：启动USB摄像头
roslaunch usb_cam usb_cam-test.launch

# 第三步：运行主程序
roslaunch FishRobotClient FRC.launch


## 依赖环境
- Python 3.x
  - `opencv-python`
  - `cv_bridge`
  - `protobuf`
  - `numpy`
  
### 阿里云服务器开启服务端程序

# 先到程序所在路径
cd /home/admin/RobotFishSever/
# 连接终端会话
screen -r fish
# 启动主程序
./linux-x64/RobotFishServer

