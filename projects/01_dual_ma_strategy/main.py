"""
双均线策略 - 主运行文件

运行方式：
    python main.py

默认参数：
    股票：000001（平安银行）
    时间范围：2023-01-01 至 2025-12-31
    短期均线：5日
    长期均线：20日
    初始资金：30000元
"""

from data_fetcher import fetch_stock_data
from strategy import generate_signals, calculate_returns
from visualizer import plot_strategy_report


def run_backtest(
    symbol="000001",
    start_date="20230101",
    end_date="20251231",
    short_window=5,
    long_window=20,
    initial_capital=30000,
):
    """运行完整回测流程"""

    print("=" * 60)
    print(f"  双均线交叉策略回测")
    print(f"  股票代码：{symbol}")
    print(f"  回测区间：{start_date} ~ {end_date}")
    print(f"  均线参数：MA{short_window} / MA{long_window}")
    print(f"  初始资金：¥{initial_capital:,}")
    print("=" * 60)

    # 第一步：获取数据
    print("\n[1/4] 获取数据...")
    df = fetch_stock_data(symbol, start_date, end_date)

    # 第二步：生成信号
    print("\n[2/4] 生成交易信号...")
    data = generate_signals(df, short_window, long_window)
    buy_count = len(data[data["signal"] == 1])
    sell_count = len(data[data["signal"] == -1])
    print(f"信号生成完成：{buy_count} 次买入，{sell_count} 次卖出")

    # 第三步：计算收益
    print("\n[3/4] 计算收益...")
    data, stats = calculate_returns(data, initial_capital)

    # 打印核心指标
    print("\n" + "=" * 60)
    print("  回测结果摘要")
    print("=" * 60)
    print(f"  策略总收益率：  {stats['total_return_strategy']:>8.2f}%")
    print(f"  买入持有收益率：{stats['total_return_market']:>8.2f}%")
    print(f"  策略年化收益率：{stats['annual_return_strategy']:>8.2f}%")
    print(f"  最大回撤：      {stats['max_drawdown_strategy']:>8.2f}%")
    print(f"  夏普比率：      {stats['sharpe_ratio']:>8.2f}")
    print(f"  胜率：          {stats['win_rate']:>8.1f}%")
    print(f"  交易轮数：      {stats['total_rounds']:>8d}")
    print(f"  最终资金：      ¥{stats['final_capital_strategy']:>10,.0f}")
    print(f"  买入持有最终：  ¥{stats['final_capital_market']:>10,.0f}")
    print("=" * 60)

    # 风控检查
    if stats["max_drawdown_strategy"] < -20:
        print("\n  警告：最大回撤超过了你的 20% 止损线！")
        print("   后续阶段会加入自动止损机制来解决这个问题。")
    else:
        print(f"\n  最大回撤 {stats['max_drawdown_strategy']:.2f}% 在你的 20% 容忍范围内。")

    # 第四步：生成报告
    print("\n[4/4] 生成可视化报告...")
    report_path = f"report_{symbol}.png"
    plot_strategy_report(data, stats, symbol, report_path)

    print(f"\n  回测完成！查看报告：{report_path}")

    return data, stats


if __name__ == "__main__":
    # 运行回测
    data, stats = run_backtest(
        symbol="000001",       # 平安银行（银行股，波动适中，适合入门验证）
        start_date="20230101",
        end_date="20251231",
        short_window=5,        # 5日均线
        long_window=20,        # 20日均线
        initial_capital=30000, # 3万初始资金
    )
