#!/usr/bin/env python3
import rospy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge, CvBridgeError
import threading, queue, time
import gi

gi.require_version('Gst', '1.0')
from gi.repository import Gst, GObject

class ZLMediaKitStreamer:
    def __init__(self):
        rospy.init_node('ZLMediaKit_node', anonymous=False)
        # 参数读取
        self.server_ip   = rospy.get_param('~server_ip', '47.95.5.98')
        self.stream_name = rospy.get_param('~stream_name', 'test')
        self.server_port = rospy.get_param('~server_port', 554)
        self.width       = rospy.get_param('~image_width', 640)
        self.height      = rospy.get_param('~image_height', 480)
        self.fps         = rospy.get_param('~fps', 30)
        # 注意：x264enc 接受的 bitrate 单位为 bps
        self.bitrate     = rospy.get_param('~bitrate', '1000000')

        # 初始化 GStreamer
        Gst.init(None)
        self._build_pipeline()

        # 帧队列与线程
        self.frame_queue = queue.Queue(maxsize=10)
        self.shutdown_flag = threading.Event()
        self.worker = threading.Thread(target=self._stream_loop, daemon=True)
        self.worker.start()

        # 订阅 ROS 图像
        self.bridge = CvBridge()
        rospy.Subscriber('/usb_cam/image_raw', Image,
                         self.image_callback,
                         queue_size=1, buff_size=2**24)
        rospy.on_shutdown(self.shutdown)
        rospy.loginfo(f"[Streamer] RTSP client → rtsp://{self.server_ip}:{self.server_port}/live/{self.stream_name}")

    def _build_pipeline(self):
        """构建并启动 GStreamer 推流管道（软件 H.264 编码）"""
        pipeline_desc = (
            'appsrc name=src is-live=true block=true format=GST_FORMAT_TIME '
            f'caps=video/x-raw,format=BGR,width={self.width},height={self.height},framerate={self.fps}/1 '
            '! videoconvert '
            '! video/x-raw,format=I420 '
            # 软件编码器：x264enc（ultrafast, zerolatency）
            '! x264enc bitrate={bitrate} speed-preset=ultrafast tune=zerolatency byte-stream=true '
            '! h264parse '
            '! rtph264pay config-interval=1 pt=96 '
            f'! rtspclientsink location=rtsp://{self.server_ip}:{self.server_port}/live/{self.stream_name} sync=false'
        ).format(bitrate=self.bitrate)
        self.pipeline = Gst.parse_launch(pipeline_desc)
        self.appsrc = self.pipeline.get_by_name('src')
        self.pipeline.set_state(Gst.State.PLAYING)
        rospy.loginfo("[Streamer] GStreamer pipeline started with software H.264 encoder")

    def image_callback(self, msg):
        if self.shutdown_flag.is_set():
            return
        try:
            frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            data = frame.tobytes()
            if self.frame_queue.full():
                self.frame_queue.get_nowait()
            self.frame_queue.put(data, block=False)
        except CvBridgeError as e:
            rospy.logerr(f"[Streamer] CvBridge error: {e}")

    def _stream_loop(self):
        gst_pts = 0
        duration = Gst.util_uint64_scale_int(1, Gst.SECOND, self.fps)
        while not self.shutdown_flag.is_set() and not rospy.is_shutdown():
            try:
                data = self.frame_queue.get(timeout=0.1)
            except queue.Empty:
                continue

            buf = Gst.Buffer.new_allocate(None, len(data), None)
            buf.fill(0, data)
            buf.duration = duration
            buf.pts = gst_pts
            buf.dts = gst_pts
            gst_pts += duration

            ret = self.appsrc.emit('push-buffer', buf)
            if ret != Gst.FlowReturn.OK:
                rospy.logerr(f"[Streamer] push-buffer failed: {ret}")
                time.sleep(0.01)

    def shutdown(self):
        rospy.loginfo("[Streamer] Shutting down...")
        self.shutdown_flag.set()
        self.pipeline.send_event(Gst.Event.new_eos())
        self.pipeline.set_state(Gst.State.NULL)
        if self.worker.is_alive():
            self.worker.join(timeout=1)
        rospy.loginfo("[Streamer] Stopped.")

    def run(self):
        rospy.spin()

if __name__ == '__main__':
    streamer = ZLMediaKitStreamer()
    streamer.run()
