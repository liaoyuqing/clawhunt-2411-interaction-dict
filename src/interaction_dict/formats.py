"""数值格式化：把 Decimal 权重渲染成稳定的字符串。

权重在字典里是 Decimal（避免浮点误差），但 JSON 序列化成字符串时要稳定：
整数权重统一写成一位小数（3 -> "3.0"），其余按原值（2.5 -> "2.5"），0 -> "0.0"。
这样接口返回值与文档表格里的写法一致，不会出现 "3" 和 "3.0" 两种写法。
数值在接口里一律以字符串返回（对应「金额/权重以最小单位或定点小数保存，不走浮点」的约定），
避免前端拿到 2.5 与 2.50 两种浮点表示。
"""

from __future__ import annotations

from decimal import Decimal


def fmt_decimal(value: Decimal | int | float | str) -> str:
    """把数值格式化成稳定字符串（整数补一位小数）。"""
    dec = value if isinstance(value, Decimal) else Decimal(str(value))
    if dec == dec.to_integral_value():
        return str(dec.quantize(Decimal("0.0")))
    return str(dec.normalize())


def fmt_weight(value: Decimal | int | float | str) -> str:
    """权重专用格式化：固定两位小数（3 -> "3.00"，2.5 -> "2.50"，0 -> "0.00"）。"""
    dec = value if isinstance(value, Decimal) else Decimal(str(value))
    return format(dec.quantize(Decimal("0.01")), "f")
