# 管理连接
# 初始化只创建会话，需主动调用 isConnect() 探测连接；支持 with 自动关闭。
import os

import requests
import requests.exceptions


class HttpConnection:
    def __init__(self, baseurl, timeout=30):
        # 1. 服务器 URL
        # 使用 rstrip('/') 去除末尾斜杠，防止拼接路径时出现双斜杠
        self.baseurl = baseurl.rstrip("/")
        # 2. 超时设计
        self.timeout = timeout
        # 3. 会话对象
        self.session = requests.Session()
        # 请求头配置
        default_header = {"User-Agent": "HSI-Analysis-Client/1.0", "Accept": "application/json"}
        self.session.headers.update(default_header)
        # 4. 关闭标志，关闭后禁止再发请求
        self._closed = False

    def _ensure_open(self):
        """关闭后禁止继续使用。"""
        if self._closed:
            raise RuntimeError("连接已关闭，无法继续使用")

    # 测试连接
    def isConnect(self):
        self._ensure_open()
        try:
            print(f"Connecting to {self.baseurl}")
            response=self.session.head(self.baseurl,timeout=self.timeout)
            if response.ok:
                print("Connection established")
                return True
            else:
                print("Connection failed")
                return False
        except requests.exceptions.ConnectionError:
            print("Connection failed")
            return False
        except requests.exceptions.Timeout:
            print("Connection timed out")
            return False
        except requests.exceptions.TooManyRedirects:
            print("Too many redirects")
            return False
    # 定义上传图片接口
    '''
     headers = 表示请求头
     endpoint: 表示请求的端点
    '''
    def uploadImage(self, image_path, additions=None, headers=None, endpoint=None, field_name="file"):
        self._ensure_open()
        # 先判断路径是否存在
        if not os.path.exists(image_path):
            print("File does not exist")
            return None
        if endpoint is None:
            print("endpoint 不能为空")
            return None
        # 拼接完整的 url，并处理 / 防止出现 //
        target_url = f"{self.baseurl.rstrip('/')}/{endpoint.lstrip('/')}"
        # 获取文件名称，用于构建表单数据
        filename = os.path.basename(image_path)
        # 当次请求的额外请求头（与 session 默认头合并）
        req_headers = dict(headers) if headers else None
        # 额外表单字段，如 type、id 等
        data = dict(additions) if additions else None

        try:
            # 打开文件并发送请求
            print(f"Uploading {target_url}")
            with open(image_path, 'rb') as f:
                # files 参数会自动将请求头 Content-Type 设置为 multipart/form-data
                files = {field_name: (filename, f)}
                # 发送 post 请求，可带 data（additions）和 headers
                response = self.session.post(
                    target_url, files=files, data=data, headers=req_headers, timeout=self.timeout
                )
                # 响应的请求状态
                response.raise_for_status()
                # 尝试返回 json 数据，如果服务器返回非 json（纯文本），则返回文本
                try:
                    return response.json()
                except ValueError:
                    return response.text
        except requests.exceptions.RequestException as e:
            print(f"网络请求错误: {e}")
            return None
        except Exception as e:
            print(f"表示发生了未知的错误: {e}")
            return None

    # 向后兼容：保留旧方法名
    uploadImange = uploadImage

    def get(self, path="", params=None, headers=None):
        """GET 请求。path 为相对 baseurl 的路径，params 为查询参数。"""
        self._ensure_open()
        url = self.baseurl if not path else f"{self.baseurl.rstrip('/')}/{path.lstrip('/')}"
        req_headers = dict(headers) if headers else None
        try:
            response = self.session.get(url, params=params, headers=req_headers, timeout=self.timeout)
            response.raise_for_status()
            try:
                return response.json()
            except ValueError:
                return response.text
        except requests.exceptions.RequestException as e:
            print(f"GET 请求错误: {e}")
            return None

    def post(self, path="", json=None, data=None, headers=None):
        """POST 请求。path 为相对 baseurl 的路径；json/data 二选一或同时传。"""
        self._ensure_open()
        url = self.baseurl if not path else f"{self.baseurl.rstrip('/')}/{path.lstrip('/')}"
        req_headers = dict(headers) if headers else None
        try:
            response = self.session.post(
                url, json=json, data=data, headers=req_headers, timeout=self.timeout
            )
            response.raise_for_status()
            try:
                return response.json()
            except ValueError:
                return response.text
        except requests.exceptions.RequestException as e:
            print(f"POST 请求错误: {e}")
            return None

    def close(self):
        """关闭连接，关闭后不可再使用。"""
        if not self._closed:
            self.session.close()
            self._closed = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False






