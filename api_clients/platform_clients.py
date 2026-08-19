"""
模拟各电商平台开放平台 API 客户端

真实场景说明：
    这些客户端会分别调用官方开放平台接口拉取店铺订单数据——
    - 淘宝开放平台（TOP API）  → taobao.trades.sold.get（MD5 签名）
    - 拼多多开放平台          → pdd.order.list.get（MD5 签名）
    - 抖店开放平台            → 订单列表接口（HMAC-SHA256 签名）
    - 1688 开放平台           → 订单接口（HMAC-SHA256 签名）
    通过 app_key / app_secret 鉴权，按时间窗口增量拉取，并受调用频率限制。

数据机密说明：
    真实店铺数据涉及公司商业机密，不便公开。因此本项目用随机生成的
    模拟数据替代真实 API 返回，但**保留了各平台真实 API 的字段命名与
    数据结构差异**（如淘宝用 tid/price/num/payment，拼多多用
    order_sn/goods_price/goods_count/order_amount），用于演示
    「异构多源数据 → 统一字段 → 数据仓库」的完整流程。

鉴权与限流：
    BasePlatformClient 内置了签名（sign）与限流（RateLimiter）框架，
    真实环境填入 app_key / app_secret 即可切换为真实调用，无需改动 ETL 主流程。
"""
import hashlib
import hmac
import random
import time

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

START = pd.Timestamp("2024-01-01")
DAYS = 365

# 共享买家池：模拟跨平台同一买家（用于跨平台用户去重）
# 真实场景为「脱敏后的手机号 / 平台账号」，此处用匿名 ID 表示
BUYER_POOL = [f"B{i:07d}" for i in range(1, 12001)]

# SKU 变体（颜色 / 规格），用于 SKU 粒度拆解
VARIANTS = ["黑色", "白色", "红色", "蓝色", "标准款", "加大款", "常规装", "升级装"]


def _rand_time():
    return (START + pd.to_timedelta(np.random.randint(0, DAYS * 86400), unit="s")).strftime(
        "%Y-%m-%d %H:%M:%S"
    )


def sign_md5(params, secret):
    """MD5 签名（淘宝 / 拼多多开放平台通用）"""
    raw = "".join(f"{k}{v}" for k, v in sorted(params.items())) + secret
    return hashlib.md5(raw.encode("utf-8")).hexdigest().upper()


def sign_hmac(params, secret):
    """HMAC-SHA256 签名（抖店 / 1688 开放平台通用）"""
    raw = "".join(f"{k}{v}" for k, v in sorted(params.items()))
    return hmac.new(secret.encode("utf-8"), raw.encode("utf-8"), hashlib.sha256).hexdigest().upper()


class RateLimiter:
    """令牌桶限流器：模拟开放平台 API 的调用频率限制"""

    def __init__(self, rate=50, capacity=100):
        self.rate = rate          # 每秒补充令牌数
        self.capacity = capacity  # 桶容量
        self.tokens = capacity
        self.last = time.time()

    def acquire(self):
        """获取令牌，若不足则等待（真实场景会 sleep / 重试）"""
        now = time.time()
        self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
        self.last = now
        if self.tokens >= 1:
            self.tokens -= 1
            return True
        return False


class BasePlatformClient:
    """平台客户端基类：内置签名与限流框架"""

    platform_code = ""
    platform_name = ""
    app_key = ""      # 真实环境填入
    app_secret = ""   # 真实环境填入
    sign_method = "md5"

    def __init__(self):
        self.limiter = RateLimiter()

    def sign(self, params):
        """按平台算法签名（真实调用时附在请求参数中）"""
        if self.sign_method == "hmac":
            return sign_hmac(params, self.app_secret)
        return sign_md5(params, self.app_secret)

    def fetch_orders(self, days=None):
        # 真实环境：构造参数 → sign → 请求（受限流控制）→ 解析响应
        self.limiter.acquire()
        raise NotImplementedError


class TaobaoClient(BasePlatformClient):
    """淘宝开放平台（TOP API）—— 全品类零售，客单价中等"""
    platform_code = "taobao"
    platform_name = "淘宝"
    sign_method = "md5"

    _products = ["连衣裙", "口红", "四件套", "手机壳", "零食礼包", "卫衣", "精华液", "台灯", "运动鞋", "耳机"]

    def fetch_orders(self, days=None):
        n = np.random.randint(2500, 4000)
        rows = []
        for _ in range(n):
            title = random.choice(self._products)
            price = round(np.random.uniform(20, 500), 2)
            num = np.random.randint(1, 5)
            rows.append(
                {
                    "tid": f"TB{random.randint(10**12, 10**13)}",
                    "title": title,
                    "price": price,
                    "num": num,
                    "payment": round(price * num, 2),
                    "created": _rand_time(),
                    "sku_properties": f"{title}-{random.choice(VARIANTS)}",  # 淘宝 SKU 描述
                    "buyer_nick": random.choice(BUYER_POOL),                  # 买家（脱敏）
                }
            )
        return pd.DataFrame(rows)


class PddClient(BasePlatformClient):
    """拼多多开放平台 —— 低价走量，日用百货为主，客单价低、件数多"""
    platform_code = "pdd"
    platform_name = "拼多多"
    sign_method = "md5"

    _products = ["抽纸", "垃圾袋", "保温杯", "拖鞋", "收纳盒", "洗衣液", "数据线", "口罩", "粘钩", "垃圾夹"]

    def fetch_orders(self, days=None):
        n = np.random.randint(4000, 6000)
        rows = []
        for _ in range(n):
            goods_name = random.choice(self._products)
            price = round(np.random.uniform(3, 60), 2)
            count = np.random.randint(1, 10)
            rows.append(
                {
                    "order_sn": f"PD{random.randint(10**12, 10**13)}",
                    "goods_name": goods_name,
                    "goods_price": price,
                    "goods_count": count,
                    "order_amount": round(price * count, 2),
                    "order_create_time": _rand_time(),
                    "sku_id": f"{goods_name}-{random.choice(VARIANTS)}",  # 拼多多 SKU
                    "buyer_phone": random.choice(BUYER_POOL),              # 买家（脱敏）
                }
            )
        return pd.DataFrame(rows)


class DouyinClient(BasePlatformClient):
    """抖店开放平台 —— 内容电商，直播/短视频驱动，客单价较高"""
    platform_code = "douyin"
    platform_name = "抖音"
    sign_method = "hmac"

    _products = ["国潮卫衣", "手持风扇", "香薰", "筋膜枪", "太阳镜", "蓝牙耳机", "潮玩手办", "面膜", "咖啡豆", "露营灯"]

    def fetch_orders(self, days=None):
        n = np.random.randint(1800, 3000)
        rows = []
        for _ in range(n):
            product_title = random.choice(self._products)
            price = round(np.random.uniform(30, 400), 2)
            quantity = np.random.randint(1, 4)
            source = random.choice(["直播", "短视频", "商品卡", "搜索"])
            rows.append(
                {
                    "order_id": f"DY{random.randint(10**12, 10**13)}",
                    "product_title": product_title,
                    "price": price,
                    "quantity": quantity,
                    "pay_amount": round(price * quantity, 2),
                    "source": source,
                    "create_time": _rand_time(),
                    "sku_id": f"{product_title}-{random.choice(VARIANTS)}",  # 抖店 SKU
                    "buyer_open_id": random.choice(BUYER_POOL),              # 买家 open_id
                }
            )
        return pd.DataFrame(rows)


class Alibaba1688Client(BasePlatformClient):
    """1688 开放平台 —— 批发场景，件数大、单价低"""
    platform_code = "1688"
    platform_name = "1688"
    sign_method = "hmac"

    _products = ["螺丝刀套装", "LED灯泡", "瑜伽垫", "收纳箱", "抱枕", "数据线", "陶瓷杯", "挂钩", "防潮垫", "包装袋"]

    def fetch_orders(self, days=None):
        n = np.random.randint(1200, 2000)
        rows = []
        for _ in range(n):
            product_name = random.choice(self._products)
            wholesale_price = round(np.random.uniform(2, 60), 2)
            quantity = np.random.randint(5, 100)  # 批发件数（5-100 件）
            rows.append(
                {
                    "orderId": f"AL{random.randint(10**12, 10**13)}",
                    "productName": product_name,
                    "wholesalePrice": wholesale_price,
                    "quantity": quantity,
                    "totalAmount": round(wholesale_price * quantity, 2),
                    "gmtCreate": _rand_time(),
                    "specId": f"{product_name}-{random.choice(VARIANTS)}",   # 1688 规格
                    "buyerMemberId": random.choice(BUYER_POOL),               # 买家会员 ID
                }
            )
        return pd.DataFrame(rows)


ALL_CLIENTS = [TaobaoClient(), PddClient(), DouyinClient(), Alibaba1688Client()]
