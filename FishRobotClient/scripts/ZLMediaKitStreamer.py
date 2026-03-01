#!/usr/bin/env python3
import rospy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
import subprocess, threading, queue, time

class ZLMediaKitStreamer:
    def __init__(self):
        # 从参数服务器读取
        self.server_ip   = rospy.get_param('~server_ip',   '47.95.5.98')
        self.stream_name = rospy.get_param('~stream_name', 'test')
        self.server_port = rospy.get_param('~server_port', 554)
        self.width       = rospy.get_param('~image_width',  640)
        self.height      = rospy.get_param('~image_height', 480)
        self.fps         = rospy.get_param('~fps',          30)
        self.bitrate     = rospy.get_param('~bitrate',    '1000k')

        # 用队列缓存帧
        self.frame_queue = queue.Queue(maxsize=10)
        self.shutdown_flag = threading.Event()

        # 初始化 CvBridge
        self.bridge = CvBridge()

        # 启动初次推流
        self._start_stream_process()

        # 启动推流线程
        self.worker = threading.Thread(target=self._stream_loop, daemon=True)
        self.worker.start()

        # 订阅图像
        rospy.Subscriber('/usb_cam/image_raw', Image,
                         self.image_callback,
                         queue_size=1, buff_size=2**24)

        rospy.on_shutdown(self.shutdown)
        rospy.loginfo(f"[Streamer] Started, target rtsp://{self.server_ip}:{self.server_port}/live/{self.stream_name}")

    def _start_stream_process(self):
        """启动或重启 FFmpeg 推流进程"""
        cmd = [
            'ffmpeg', '-y',
            '-f', 'rawvideo', '-pix_fmt', 'bgr24',
            '-s', f'{self.width}x{self.height}', '-framerate', str(self.fps),
            '-i', 'pipe:0',
            '-c:v', 'libx264', '-preset', 'ultrafast', '-tune', 'zerolatency',
            '-b:v', self.bitrate,
            '-f', 'rtsp', '-rtsp_transport', 'udp',
            '-bf', '0', '-flush_packets', '1', '-muxdelay', '0.01',
            '-x264-params', 'keyint=15:min-keyint=5:no-scenecut=1:sync-lookahead=0',
            f'rtsp://{self.server_ip}:{self.server_port}/live/{self.stream_name}'
        ]
        # 如果已有进程，先清理
        if hasattr(self, 'process') and self.process:
            try:
                self.process.stdin.close()
                self.process.wait(timeout=2)
            except Exception:
                self.process.kill()
        # 启动新进程
        self.process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        rospy.loginfo("[Streamer] FFmpeg process started (PID=%d)", self.process.pid)

    def image_callback(self, msg):
        if self.shutdown_flag.is_set():
            return
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            # 保证不阻塞：满了就丢最旧
            if self.frame_queue.full():
                self.frame_queue.get_nowait()
            self.frame_queue.put(frame.tobytes(), block=False)
        except CvBridgeError as e:
            rospy.logerr("[Streamer] CvBridge error: %s", e)

    def _stream_loop(self):
        """不断从队列读帧并写入 FFmpeg stdin；遇错重连"""
        retry_delay = 1.0
        while not self.shutdown_flag.is_set():
            try:
                data = self.frame_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            try:
                # 写入可能抛 BrokenPipeError
                self.process.stdin.write(data)
                # 写成功后，重置重连延迟
                retry_delay = 1.0
            except (BrokenPipeError, IOError) as e:
                rospy.logerr("[Streamer] Broken pipe, restarting FFmpeg: %s", e)
                # 重试前稍作等待，指数退避
                time.sleep(retry_delay)
                retry_delay = min(retry_delay * 2, 16)
                self._start_stream_process()
            except Exception as e:
                rospy.logerr("[Streamer] Unexpected error: %s", e)
                break

    def shutdown(self):
        rospy.loginfo("[Streamer] Shutting down...")
        self.shutdown_flag.set()
        if self.worker.is_alive():
            self.worker.join(timeout=1)
        if hasattr(self, 'process') and self.process:
            try:
                self.process.stdin.close()
                self.process.wait(timeout=2)
            except Exception:
                self.process.kill()
        rospy.loginfo("[Streamer] Stopped.")

    def run(self):
        rospy.spin()


if __name__ == '__main__':
    rospy.init_node('ZLMediaKit_node', anonymous=False)
    streamer = ZLMediaKitStreamer()
    streamer.run()
