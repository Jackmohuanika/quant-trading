"""
双均线交叉策略

核心逻辑：
- 短期均线（默认5日）上穿长期均线（默认20日）→ 买入信号
- 短期均线下穿长期均线 → 卖出信号

为什么用均线：
- 均线本质是对过去N天收盘价取平均，它平滑了每天的价格波动
- 短期均线反映近期趋势，长期均线反映中期趋势
- 当短期趋势向上突破中期趋势（金叉），大概率意味着一波上涨开始
- 反之（死叉），大概率意味着上涨结束

A股注意事项：
- T+1 制度：今天买的股票，明天才能卖
- 涨跌停：普通股票每天涨跌幅限制 ±10%
- 交易时间：周一至周五 9:30-11:30, 13:00-15:00
"""

import pandas as pd
import numpy as np


def generate_signals(df, short_window=5, long_window=20):
    """
    根据双均线交叉生成买卖信号

    参数：
        df: 包含 close 列的 DataFrame
        short_window: 短期均线天数（默认5）
        long_window: 长期均线天数（默认20）

    返回：
        DataFrame，增加了 ma_short, ma_long, signal, position 列

    信号说明：
        signal =  1 → 金叉，买入
        signal = -1 → 死叉，卖出
        signal =  0 → 无操作
    """
    data = df.copy()

    # 计算均线
    data["ma_short"] = data["close"].rolling(window=short_window).mean()
    data["ma_long"] = data["close"].rolling(window=long_window).mean()

    # 生成持仓信号：短期均线在长期均线上方 → 持仓（1），否则 → 空仓（0）
    data["position"] = 0
    data.loc[data["ma_short"] > data["ma_long"], "position"] = 1

    # 生成交易信号：持仓状态发生变化的那一天
    # signal = 1 表示从空仓变为持仓（买入）
    # signal = -1 表示从持仓变为空仓（卖出）
    data["signal"] = data["position"].diff()

    # 模拟 T+1：信号产生当天收盘才能确认，实际买入/卖出要在下一个交易日
    # 所以收益从信号产生的下下个交易日开始算
    data["position_actual"] = data["position"].shift(1)  # 实际持仓延迟一天

    # 去掉均线还没算出来的行（前 long_window 天没有均线值）
    data = data.dropna(subset=["ma_long"])

    return data


def calculate_returns(data, initial_capital=30000, commission_rate=0.001):
    """
    计算策略收益

    参数：
        data: generate_signals 的输出
        initial_capital: 初始资金（默认3万，你的资金区间中位数）
        commission_rate: 单边手续费率（默认万分之十，包含佣金+印花税的近似值）

    返回：
        data: 增加了收益相关列
        stats: 策略统计指标字典
    """
    data = data.copy()

    # 每日收益率
    data["daily_return"] = data["close"].pct_change()

    # 策略每日收益率 = 持仓状态 × 当日涨跌幅
    data["strategy_return"] = data["position_actual"] * data["daily_return"]

    # 扣除交易成本：每次买入或卖出都有手续费
    # signal != 0 的那天发生了交易
    trade_days = data["signal"].fillna(0) != 0
    data["trade_cost"] = 0.0
    data.loc[trade_days, "trade_cost"] = commission_rate

    data["strategy_return_after_cost"] = data["strategy_return"] - data["trade_cost"]

    # 累计收益曲线
    data["cumulative_market"] = (1 + data["daily_return"]).cumprod()  # 基准：买入持有
    data["cumulative_strategy"] = (1 + data["strategy_return_after_cost"]).cumprod()  # 策略

    # 资金曲线
    data["capital_market"] = initial_capital * data["cumulative_market"]
    data["capital_strategy"] = initial_capital * data["cumulative_strategy"]

    # ==================== 计算统计指标 ====================
    stats = {}

    # 总收益率
    stats["total_return_market"] = (data["cumulative_market"].iloc[-1] - 1) * 100
    stats["total_return_strategy"] = (data["cumulative_strategy"].iloc[-1] - 1) * 100

    # 年化收益率（假设一年约 244 个交易日）
    trading_days = len(data)
    years = trading_days / 244
    stats["annual_return_market"] = ((data["cumulative_market"].iloc[-1]) ** (1 / years) - 1) * 100
    stats["annual_return_strategy"] = ((data["cumulative_strategy"].iloc[-1]) ** (1 / years) - 1) * 100

    # 最大回撤
    cummax_market = data["cumulative_market"].cummax()
    drawdown_market = (data["cumulative_market"] - cummax_market) / cummax_market
    stats["max_drawdown_market"] = drawdown_market.min() * 100

    cummax_strategy = data["cumulative_strategy"].cummax()
    drawdown_strategy = (data["cumulative_strategy"] - cummax_strategy) / cummax_strategy
    stats["max_drawdown_strategy"] = drawdown_strategy.min() * 100
    data["drawdown_strategy"] = drawdown_strategy * 100  # 保存回撤序列用于画图

    # 夏普比率（无风险利率按年化2%算）
    risk_free_daily = 0.02 / 244
    excess_return = data["strategy_return_after_cost"] - risk_free_daily
    if excess_return.std() != 0:
        stats["sharpe_ratio"] = (excess_return.mean() / excess_return.std()) * np.sqrt(244)
    else:
        stats["sharpe_ratio"] = 0

    # 交易统计
    trades = data[data["signal"] != 0].copy()
    buy_signals = trades[trades["signal"] == 1]
    sell_signals = trades[trades["signal"] == -1]
    stats["total_trades"] = len(buy_signals) + len(sell_signals)
    stats["buy_count"] = len(buy_signals)
    stats["sell_count"] = len(sell_signals)

    # 胜率（简化计算：每次卖出时看这轮持仓是否盈利）
    if len(sell_signals) > 0 and len(buy_signals) > 0:
        wins = 0
        total_rounds = 0
        buy_list = buy_signals.index.tolist()
        sell_list = sell_signals.index.tolist()

        for sell_date in sell_list:
            # 找到这次卖出之前最近的一次买入
            prev_buys = [b for b in buy_list if b < sell_date]
            if prev_buys:
                buy_date = prev_buys[-1]
                buy_price = data.loc[buy_date, "close"]
                sell_price = data.loc[sell_date, "close"]
                if sell_price > buy_price:
                    wins += 1
                total_rounds += 1

        stats["win_rate"] = (wins / total_rounds * 100) if total_rounds > 0 else 0
        stats["total_rounds"] = total_rounds
    else:
        stats["win_rate"] = 0
        stats["total_rounds"] = 0

    # 最终资金
    stats["final_capital_market"] = data["capital_market"].iloc[-1]
    stats["final_capital_strategy"] = data["capital_strategy"].iloc[-1]
    stats["initial_capital"] = initial_capital

    return data, stats
