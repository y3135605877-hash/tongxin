# client_manager.py

import socket
import threading
import time
import queue
import select

from tool.message import Message
from tool import DataProto_pb2

class ClientManager:
    def __init__(self, app_face, host, port, reconnect_interval=3):
        self.app_face = app_face
        self.host = host
        self.port = port
        self.reconnect_interval = reconnect_interval

        self.sock = None
        self.lock = threading.Lock()
        self.connected = False
        self.send_queue = queue.Queue()
        self.message_parser = Message()

        self._stop_event = threading.Event()
        self._stop_recv_event = threading.Event()

        self._connect_thread = threading.Thread(target=self._maintain_connection, daemon=True)
        self._send_thread = threading.Thread(target=self._send_loop, daemon=True)
        self._recv_thread = None

    def on_init(self):
        self._connect_thread.start()
        self._send_thread.start()

    def on_destroy(self):
        self._stop_event.set()
        self._stop_recv_event.set()
        if self._connect_thread.is_alive():
            self._connect_thread.join()
        if self._send_thread.is_alive():
            self._send_thread.join()
        if self._recv_thread and self._recv_thread.is_alive():
            self._recv_thread.join()
        self._handle_disconnect()

    def send(self, pack):
        if not self.connected:
            print("[ClientManager] 未连接，发送中止")
            return
        self.send_queue.put(pack)

    def _maintain_connection(self):
        print("***** 机器鱼客户端已启动 开始连接服务器 *****")
        retry_count = 0
        max_retry = 9999
        while not self._stop_event.is_set():
            if not self.connected:
                if retry_count != 0:
                    print(f"[重连] 第 {retry_count} 次尝试…")
                retry_count += 1
                success = self._connect()  # 返回 True/False
                if success:
                    retry_count = 0
                else:
                    wait_time = self.reconnect_interval
                    print(f"[重连失败] 继续重试")
                    time.sleep(wait_time)
                    if retry_count >= max_retry:
                        print("[重连] 超过最大重试次数，停止重连")
                        self._stop_event.set()
            else:
                time.sleep(1)

    def _connect(self) -> bool:
        # 新建 socket，不在锁内操作可能阻塞的 connect
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        try:
            sock.connect((self.host, self.port))
        except Exception as e:
            print(f"[ClientManager] _connect() 连接异常: {e}")
            try:
                sock.close()
            except:
                pass
            # 在锁内清理旧状态
            with self.lock:
                self.connected = False
                if self.sock:
                    try:
                        self.sock.close()
                    except:
                        pass
                    self.sock = None
                self._stop_recv_event.set()
            return False

        # 连接成功，再在锁内设置状态并启动接收线程
        with self.lock:
            # 关闭旧 socket（如果有的话）
            if self.sock:
                try:
                    self.sock.close()
                except:
                    pass

            self.sock = sock
            self.connected = True
            self._stop_recv_event.clear()
            self.sock.settimeout(1)

            # 启动接收线程
            self._recv_thread = threading.Thread(target=self._recv_loop, daemon=True)
            self._recv_thread.start()

        # 发送初始化包不需要持锁
        self._send_init_pack()
        print(f"[ClientManager] 成功连接到服务器 {self.host}:{self.port}")
        return True

    def _handle_disconnect(self):
        with self.lock:
            if self.sock:
                try:
                    self.sock.shutdown(socket.SHUT_RDWR)
                    self.sock.close()
                except Exception:
                    pass
                self.sock = None
            self.connected = False
            self._stop_recv_event.set()
            print("[ClientManager] 连接已关闭")

    def _recv_loop(self):
        while not self._stop_recv_event.is_set():
            try:
                with self.lock:
                    if not self.sock or not self.connected:
                        break
                r, _, _ = select.select([self.sock], [], [], 0.5)
                if r:
                    with self.lock:
                        if not self.sock:
                            break
                        data = self.sock.recv(4096)
                    if not data:
                        raise ConnectionError("连接已关闭")
                    self.message_parser.read_buffer(data, self._on_packet_received)
            except (socket.timeout, BlockingIOError):
                continue
            except (ConnectionResetError, BrokenPipeError, OSError) as e:
                print(f"[接收错误] {e}")
                self._handle_disconnect()
                break
            except Exception as e:
                print(f"[接收异常] {e}")
                self._handle_disconnect()
                break

    def _on_packet_received(self, pack):
        """当收到完整包后，传给 AppFace 处理"""
        self.app_face.handle_response(pack)

    def _send_loop(self):
        while not self._stop_event.is_set():
            try:
                pack = self.send_queue.get(timeout=0.1)
                with self.lock:
                    if not self.sock or not self.connected:
                        print("[发送中止] 连接未就绪")
                        continue
                    self.sock.settimeout(5)
                    self.sock.sendall(Message.pack_data(pack))
            except socket.timeout:
                print("[发送超时] 服务端未响应")
                self._handle_disconnect()
            except (BrokenPipeError, ConnectionResetError) as e:
                print(f"[发送错误] {e}")
                self._handle_disconnect()
            except queue.Empty:
                continue
            except Exception as e:
                print(f"[发送异常] {e}")
                self._handle_disconnect()

    def _send_init_pack(self):
        pack = DataProto_pb2.MainPack()
        pack.requestCode = DataProto_pb2.RequestCode.Value("Fish")
        pack.actionCode = DataProto_pb2.ActionCode.Value("SetID")
        self.send(pack)
