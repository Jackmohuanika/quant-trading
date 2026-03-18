"""
数据获取模块
负责从 akshare 拉取A股日线数据并做基础清洗
支持本地缓存和离线回退
"""

import os
import time
import akshare as ak
import pandas as pd
import numpy as np


CACHE_DIR = os.path.join(os.path.dirname(__file__), "data_cache")


def fetch_stock_data(symbol="000001", start_date="20230101", end_date="20251231", max_retries=3):
    """
    获取单只股票的日线数据（带重试和缓存）

    参数：
        symbol: 股票代码，如 "000001"（平安银行）,"600519"（贵州茅台）
        start_date: 开始日期，格式 "YYYYMMDD"
        end_date: 结束日期，格式 "YYYYMMDD"
        max_retries: 最大重试次数

    返回：
        DataFrame，列名为英文，日期为索引
    """
    # 尝试从缓存加载
    cache_file = os.path.join(CACHE_DIR, f"{symbol}_{start_date}_{end_date}.csv")
    if os.path.exists(cache_file):
        print(f"从本地缓存加载 {symbol} 数据...")
        df = pd.read_csv(cache_file, index_col="date", parse_dates=True)
        print(f"加载完成，共 {len(df)} 条数据，时间范围：{df.index[0].date()} ~ {df.index[-1].date()}")
        return df

    # 在线获取（带重试）
    print(f"正在获取 {symbol} 从 {start_date} 到 {end_date} 的日线数据...")

    for attempt in range(1, max_retries + 1):
        try:
            df = ak.stock_zh_a_hist(
                symbol=symbol,
                period="daily",
                start_date=start_date,
                end_date=end_date,
                adjust="qfq"
            )
            break
        except Exception as e:
            if attempt < max_retries:
                wait = attempt * 3
                print(f"  第 {attempt} 次请求失败，{wait}秒后重试... ({e.__class__.__name__})")
                time.sleep(wait)
            else:
                print(f"  {max_retries} 次请求均失败，使用模拟数据回退。")
                return _generate_mock_data(symbol, start_date, end_date)

    # 重命名为英文列名
    df = df.rename(columns={
        "日期": "date",
        "开盘": "open",
        "收盘": "close",
        "最高": "high",
        "最低": "low",
        "成交量": "volume",
        "成交额": "amount",
        "振幅": "amplitude",
        "涨跌幅": "pct_change",
        "涨跌额": "price_change",
        "换手率": "turnover",
    })

    # 只保留核心列
    keep_cols = ["date", "open", "close", "high", "low", "volume", "amount", "pct_change", "turnover"]
    df = df[[c for c in keep_cols if c in df.columns]].copy()

    # 日期处理
    df["date"] = pd.to_datetime(df["date"])
    df = df.set_index("date")
    df = df.sort_index()

    # 保存到缓存
    os.makedirs(CACHE_DIR, exist_ok=True)
    df.to_csv(cache_file)
    print(f"数据已缓存到 {cache_file}")

    print(f"获取完成，共 {len(df)} 条数据，时间范围：{df.index[0].date()} ~ {df.index[-1].date()}")
    return df


def _generate_mock_data(symbol, start_date, end_date):
    """
    生成模拟股票数据（网络不可用时的回退方案）
    使用几何布朗运动模拟，参数参考A股银行股特征
    """
    print(f"生成 {symbol} 的模拟数据（仅用于策略验证，非真实行情）...")

    dates = pd.bdate_range(start=start_date, end=end_date)
    n = len(dates)

    # 用股票代码生成不同的随机种子，让不同股票的模拟数据有差异
    seed = sum(ord(c) for c in symbol) * 100
    np.random.seed(seed)

    # 根据股票代码设置不同的模拟参数
    stock_params = {
        "002371": {"mu": 0.30, "sigma": 0.35, "price": 300.0, "name": "北方华创"},
        "300308": {"mu": 0.50, "sigma": 0.45, "price": 40.0, "name": "中际旭创"},
        "601899": {"mu": 0.25, "sigma": 0.30, "price": 13.0, "name": "紫金矿业"},
        "002594": {"mu": 0.15, "sigma": 0.35, "price": 260.0, "name": "比亚迪"},
    }
    params = stock_params.get(symbol, {"mu": 0.05, "sigma": 0.25, "price": 12.0})
    mu = params["mu"] / 252
    sigma = params["sigma"] / np.sqrt(252)

    # 几何布朗运动
    returns = np.random.normal(mu, sigma, n)
    price = params["price"]
    closes = [price]
    for r in returns[1:]:
        closes.append(closes[-1] * (1 + r))
    closes = np.array(closes)

    df = pd.DataFrame({
        "open": closes * (1 + np.random.uniform(-0.005, 0.005, n)),
        "close": closes,
        "high": closes * (1 + np.abs(np.random.normal(0, 0.01, n))),
        "low": closes * (1 - np.abs(np.random.normal(0, 0.01, n))),
        "volume": np.random.randint(500000, 5000000, n),
        "amount": closes * np.random.randint(500000, 5000000, n),
        "pct_change": np.concatenate([[0], np.diff(closes) / closes[:-1] * 100]),
        "turnover": np.random.uniform(0.3, 2.0, n),
    }, index=dates[:n])

    df.index.name = "date"

    print(f"模拟数据生成完成，共 {len(df)} 条，时间范围：{df.index[0].date()} ~ {df.index[-1].date()}")
    print("  注意：这是模拟数据，回测结果仅供验证策略逻辑，不代表真实表现！")
    return df


if __name__ == "__main__":
    df = fetch_stock_data("000001", "20230101", "20251231")
    print(df.tail())
    print(f"\n字段：{list(df.columns)}")
