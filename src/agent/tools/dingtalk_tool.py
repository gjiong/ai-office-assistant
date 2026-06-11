"""
钉钉消息推送工具

提供向钉钉群发送消息的功能
"""
import hashlib
import hmac
import base64
import time
from typing import Any, Dict, Optional
from datetime import datetime

from .base_tool import BaseTool


class DingTalkTool(BaseTool):
    """
    钉钉消息推送工具

    支持的消息类型：
    - text: 文本消息
    - markdown: Markdown消息
    - action_card: ActionCard消息（卡片消息）
    - feed_card: FeedCard消息
    """

    REQUIRED_DEPENDENCIES = ["requests"]

    def __init__(self):
        """初始化钉钉工具"""
        super().__init__()
        from ..config import get_config
        self.config = get_config()
        self.webhook = self.config.dingtalk_webhook
        self.secret = self.config.dingtalk_secret

    @property
    def description(self) -> str:
        """工具描述"""
        return (
            "钉钉消息推送工具，支持向钉钉群发送文本、Markdown、卡片等消息。"
            "消息类型: text(文本), markdown(Markdown), action_card(卡片), feed_card(Feed卡片)"
        )

    @property
    def parameters_schema(self) -> Dict[str, Any]:
        """工具参数Schema"""
        return {
            "type": "object",
            "properties": {
                "message_type": {
                    "type": "string",
                    "enum": ["text", "markdown", "action_card", "feed_card", "link_card"],
                    "description": "消息类型"
                },
                "content": {
                    "type": "string",
                    "description": "消息内容"
                },
                "title": {
                    "type": "string",
                    "description": "消息标题"
                },
                "at_mobiles": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "@的手机号列表"
                },
                "is_at_all": {
                    "type": "boolean",
                    "description": "是否@所有人"
                },
                "btn_orientation": {
                    "type": "integer",
                    "description": "按钮方向（0:竖直，1:横向）"
                },
                "single_title": {
                    "type": "string",
                    "description": "单个按钮标题"
                },
                "single_url": {
                    "type": "string",
                    "description": "单个按钮链接"
                },
                "btns": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "action_url": {"type": "string"}
                        }
                    },
                    "description": "多个按钮列表"
                },
                "links": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "message_url": {"type": "string"},
                            "pic_url": {"type": "string"}
                        }
                    },
                    "description": "FeedCard链接列表"
                },
                "link": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string"},
                        "text": {"type": "string"},
                        "message_url": {"type": "string"},
                        "pic_url": {"type": "string"}
                    },
                    "description": "LinkCard链接信息"
                }
            },
            "required": ["message_type", "content"]
        }

    def batch_send_messages(self, messages: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        批量发送钉钉消息

        Args:
            messages: 消息列表，每个元素包含message_type和content等

        Returns:
            批量发送结果
        """
        results = []
        success_count = 0
        error_count = 0

        for i, message in enumerate(messages):
            try:
                result = self.execute(**message)
                results.append({
                    "index": i,
                    "success": result.get("success", False),
                    "message": result.get("message", ""),
                    "error": result.get("error", "")
                })
                if result.get("success"):
                    success_count += 1
                else:
                    error_count += 1
            except Exception as e:
                results.append({
                    "index": i,
                    "success": False,
                    "message": "",
                    "error": str(e)
                })
                error_count += 1

        return {
            "success": error_count == 0,
            "total": len(messages),
            "success_count": success_count,
            "error_count": error_count,
            "results": results,
            "message": f"批量完成：成功 {success_count}，失败 {error_count}"
        }

    def execute(self, **kwargs) -> Dict[str, Any]:
        """
        发送钉钉消息

        Args:
            message_type: 消息类型
            content: 消息内容
            title: 消息标题
            at_mobiles: @的手机号列表
            is_at_all: 是否@所有人

        Returns:
            执行结果
        """
        message_type = kwargs.get("message_type", "text")

        try:
            if message_type == "text":
                return self._send_text_message(**kwargs)
            elif message_type == "markdown":
                return self._send_markdown_message(**kwargs)
            elif message_type == "action_card":
                return self._send_action_card_message(**kwargs)
            elif message_type == "feed_card":
                return self._send_feed_card_message(**kwargs)
            elif message_type == "link_card":
                return self._send_link_card_message(**kwargs)
            else:
                return {
                    "success": False,
                    "error": f"不支持的消息类型: {message_type}"
                }
        except Exception as e:
            return {
                "success": False,
                "error": f"发送钉钉消息失败: {str(e)}"
            }

    def _get_webhook_with_sign(self) -> str:
        """
        获取带签名的Webhook URL

        Returns:
            带签名的完整URL
        """
        if not self.webhook:
            raise ValueError("未配置钉钉Webhook")

        if not self.secret:
            return self.webhook

        # 生成签名
        timestamp = str(round(time.time() * 1000))
        secret_enc = self.secret.encode('utf-8')
        string_to_sign = f'{timestamp}\n{self.secret}'
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = base64.b64encode(hmac_code).decode('utf-8')

        # 构建带签名的URL
        return f"{self.webhook}&timestamp={timestamp}&sign={sign}"

    def _send_text_message(self, **kwargs) -> Dict[str, Any]:
        """
        发送文本消息

        Args:
            content: 消息内容
            at_mobiles: @的手机号列表
            is_at_all: 是否@所有人

        Returns:
            执行结果
        """
        content = kwargs.get("content", "")
        at_mobiles = kwargs.get("at_mobiles", [])
        is_at_all = kwargs.get("is_at_all", False)

        data = {
            "msgtype": "text",
            "text": {
                "content": content
            }
        }

        # 添加@信息
        if at_mobiles or is_at_all:
            data["at"] = {
                "atMobiles": at_mobiles,
                "isAtAll": is_at_all
            }

        return self._send_request(data)

    def _send_markdown_message(self, **kwargs) -> Dict[str, Any]:
        """
        发送Markdown消息

        Args:
            title: 消息标题
            content: Markdown内容
            at_mobiles: @的手机号列表
            is_at_all: 是否@所有人

        Returns:
            执行结果
        """
        title = kwargs.get("title", "消息")
        content = kwargs.get("content", "")
        at_mobiles = kwargs.get("at_mobiles", [])
        is_at_all = kwargs.get("is_at_all", False)

        data = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": content
            }
        }

        # 添加@信息
        if at_mobiles or is_at_all:
            data["at"] = {
                "atMobiles": at_mobiles,
                "isAtAll": is_at_all
            }

        return self._send_request(data)

    def _send_action_card_message(self, **kwargs) -> Dict[str, Any]:
        """
        发送ActionCard消息

        Args:
            title: 消息标题
            content: 消息内容
            btn_orientation: 按钮方向（0:竖直，1:横向）
            single_title: 单个按钮标题
            single_url: 单个按钮链接
            btns: 多个按钮列表

        Returns:
            执行结果
        """
        title = kwargs.get("title", "消息")
        content = kwargs.get("content", "")
        btn_orientation = kwargs.get("btn_orientation", 0)

        data = {
            "msgtype": "actionCard",
            "actionCard": {
                "title": title,
                "text": content,
                "btnOrientation": btn_orientation
            }
        }

        # 添加按钮
        single_title = kwargs.get("single_title")
        single_url = kwargs.get("single_url")
        if single_title and single_url:
            data["actionCard"]["singleTitle"] = single_title
            data["actionCard"]["singleURL"] = single_url

        btns = kwargs.get("btns")
        if btns:
            data["actionCard"]["btns"] = btns

        return self._send_request(data)

    def _send_feed_card_message(self, **kwargs) -> Dict[str, Any]:
        """
        发送FeedCard消息

        Args:
            links: 链接列表，每个元素包含title, messageURL, picURL

        Returns:
            执行结果
        """
        links = kwargs.get("links", [])

        data = {
            "msgtype": "feedCard",
            "feedCard": {
                "links": links
            }
        }

        return self._send_request(data)

    def _send_link_card_message(self, **kwargs) -> Dict[str, Any]:
        """
        发送LinkCard消息（单链接卡片）

        Args:
            title: 卡片标题
            text: 卡片内容
            message_url: 点击后跳转的地址
            pic_url: 图片链接

        Returns:
            执行结果
        """
        title = kwargs.get("title", "消息")
        text = kwargs.get("content", "")
        message_url = kwargs.get("message_url")
        pic_url = kwargs.get("pic_url")

        data = {
            "msgtype": "actionCard",
            "actionCard": {
                "title": title,
                "text": text,
                "btnOrientation": 0,
                "singleTitle": "详情",
                "singleURL": message_url or ""
            }
        }

        # 添加图片
        if pic_url:
            data["actionCard"]["picUrl"] = pic_url

        return self._send_request(data)

    def _send_request(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        发送HTTP请求到钉钉

        Args:
            data: 请求数据

        Returns:
            执行结果
        """
        if not self.webhook:
            return {
                "success": False,
                "error": "未配置钉钉Webhook，请在.env中设置DINGTALK_WEBHOOK"
            }

        try:
            import requests

            url = self._get_webhook_with_sign()
            headers = {"Content-Type": "application/json;charset=utf-8"}

            response = requests.post(url, json=data, headers=headers, timeout=10)
            result = response.json()

            if result.get("errcode") == 0:
                return {
                    "success": True,
                    "result": {
                        "message_id": result.get("msgid"),
                        "message_type": data.get("msgtype")
                    },
                    "message": "消息发送成功"
                }
            else:
                return {
                    "success": False,
                    "error": f"钉钉返回错误: {result.get('errmsg', '未知错误')}"
                }

        except ImportError:
            return {
                "success": False,
                "error": "requests 未安装，请运行: pip install requests"
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"发送请求失败: {str(e)}"
            }

    def test_connection(self) -> Dict[str, Any]:
        """
        测试钉钉连接

        Returns:
            测试结果
        """
        test_data = {
            "msgtype": "text",
            "text": {
                "content": f"🤖 AI职场办公助手连接测试\n时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            }
        }

        result = self._send_request(test_data)

        if result["success"]:
            return {
                "success": True,
                "message": "钉钉连接测试成功"
            }
        else:
            return {
                "success": False,
                "message": f"钉钉连接测试失败: {result.get('error', '未知错误')}"
            }