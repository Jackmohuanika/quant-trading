"""
批量回测 - 同一策略在不同股票上的表现对比

选股逻辑：挑选 2023-2025 年期间有明确上涨趋势的股票
- 北方华创 002371（半导体设备龙头，国产替代主线）
- 中际旭创 300308（光模块/AI算力，2024年大牛股）
- 紫金矿业 601899（黄金铜矿，资源品上涨周期）
- 比亚迪   002594（新能源车龙头）
- 平安银行 000001（对照组：弱势股）
"""

import sys
import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from data_fetcher import fetch_stock_data
from strategy import generate_signals, calculate_returns


# ============================================================
# 配置：要回测的股票列表
# ============================================================
STOCKS = [
    {"symbol": "002371", "name": "北方华创", "tag": "半导体设备"},
    {"symbol": "300308", "name": "中际旭创", "tag": "AI光模块"},
    {"symbol": "601899", "name": "紫金矿业", "tag": "黄金资源"},
    {"symbol": "002594", "name": "比亚迪",   "tag": "新能源车"},
    {"symbol": "000001", "name": "平安银行", "tag": "对照-弱势"},
]

# 回测参数
START_DATE = "20230101"
END_DATE = "20251231"
SHORT_WINDOW = 5
LONG_WINDOW = 20
INITIAL_CAPITAL = 30000


def run_batch_backtest():
    """对所有股票运行回测，收集结果"""
    results = []

    for stock in STOCKS:
        print(f"\n{'='*50}")
        print(f"回测 {stock['name']}（{stock['symbol']}）- {stock['tag']}")
        print(f"{'='*50}")

        try:
            # 获取数据
            df = fetch_stock_data(stock["symbol"], START_DATE, END_DATE)

            if len(df) < LONG_WINDOW + 10:
                print(f"  {stock['name']} 数据不足，跳过")
                continue

            # 生成信号
            data = generate_signals(df, SHORT_WINDOW, LONG_WINDOW)

            # 计算收益
            data, stats = calculate_returns(data, INITIAL_CAPITAL)

            # 保存结果
            results.append({
                "symbol": stock["symbol"],
                "name": stock["name"],
                "tag": stock["tag"],
                "data": data,
                "stats": stats,
            })

            print(f"  策略收益：{stats['total_return_strategy']:.2f}%")
            print(f"  买入持有：{stats['total_return_market']:.2f}%")
            print(f"  最大回撤：{stats['max_drawdown_strategy']:.2f}%")
            print(f"  夏普比率：{stats['sharpe_ratio']:.2f}")
            print(f"  胜率：    {stats['win_rate']:.1f}%")

        except Exception as e:
            print(f"  {stock['name']} 回测失败：{e}")
            continue

    return results


def plot_comparison_report(results, save_path="comparison_report.png"):
    """生成多股票对比报告"""

    n = len(results)
    if n == 0:
        print("没有可用的回测结果")
        return

    # 设置中文字体
    plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    fig = plt.figure(figsize=(18, 22))
    fig.suptitle("双均线策略 - 多股票对比回测报告", fontsize=20, fontweight="bold", y=0.98)

    # ==================== 上半部分：各股票资金曲线 ====================
    ax_curves = fig.add_axes([0.06, 0.55, 0.88, 0.38])

    colors = ["#E85D24", "#1D9E75", "#534AB7", "#D85A30", "#888888"]

    for i, r in enumerate(results):
        color = colors[i % len(colors)]
        label = f"{r['name']}（{r['stats']['total_return_strategy']:+.1f}%）"
        ax_curves.plot(
            r["data"].index,
            r["data"]["capital_strategy"],
            label=label,
            color=color,
            linewidth=1.8 if r["tag"] != "对照-弱势" else 1.2,
            linestyle="-" if r["tag"] != "对照-弱势" else "--",
        )

    ax_curves.axhline(y=INITIAL_CAPITAL, color="#333333", linewidth=0.8, linestyle=":", alpha=0.5)
    ax_curves.set_title("各股票策略资金曲线对比", fontsize=14, pad=10)
    ax_curves.set_ylabel("资金（元）", fontsize=12)
    ax_curves.legend(loc="upper left", fontsize=11, framealpha=0.9)
    ax_curves.grid(True, alpha=0.3)
    import matplotlib.dates as mdates
    ax_curves.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))

    # ==================== 下半部分：指标对比表格 ====================
    ax_table = fig.add_axes([0.06, 0.05, 0.88, 0.42])
    ax_table.axis("off")

    # 构建表格数据
    headers = ["股票", "标签", "策略收益", "持有收益", "策略年化", "最大回撤", "夏普", "胜率", "交易轮数", "最终资金"]

    table_data = [headers]
    for r in results:
        s = r["stats"]
        row = [
            r["name"],
            r["tag"],
            f"{s['total_return_strategy']:+.2f}%",
            f"{s['total_return_market']:+.2f}%",
            f"{s['annual_return_strategy']:+.2f}%",
            f"{s['max_drawdown_strategy']:.2f}%",
            f"{s['sharpe_ratio']:.2f}",
            f"{s['win_rate']:.1f}%",
            f"{s['total_rounds']}",
            f"¥{s['final_capital_strategy']:,.0f}",
        ]
        table_data.append(row)

    table = ax_table.table(
        cellText=table_data,
        cellLoc="center",
        loc="upper center",
        colWidths=[0.09, 0.09, 0.09, 0.09, 0.09, 0.09, 0.07, 0.07, 0.08, 0.1],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(11)
    table.scale(1, 1.8)

    # 表头样式
    for j in range(len(headers)):
        table[0, j].set_facecolor("#333333")
        table[0, j].set_text_props(color="white", fontweight="bold")

    # 数据行样式：盈利标绿、亏损标红
    for i in range(1, len(table_data)):
        s = results[i - 1]["stats"]
        for j in range(len(headers)):
            if i % 2 == 0:
                table[i, j].set_facecolor("#F5F5F5")
            else:
                table[i, j].set_facecolor("#FFFFFF")

        # 策略收益列上色
        if s["total_return_strategy"] > 0:
            table[i, 2].set_text_props(color="#1D9E75", fontweight="bold")
        else:
            table[i, 2].set_text_props(color="#E24B4A")

        # 最大回撤超过20%标红
        if s["max_drawdown_strategy"] < -20:
            table[i, 5].set_text_props(color="#E24B4A", fontweight="bold")

    # ==================== 添加分析总结 ====================
    # 找出表现最好和最差的
    best = max(results, key=lambda r: r["stats"]["total_return_strategy"])
    worst = min(results, key=lambda r: r["stats"]["total_return_strategy"])

    summary_lines = [
        f"最佳标的：{best['name']}（{best['tag']}），策略收益 {best['stats']['total_return_strategy']:+.2f}%",
        f"最差标的：{worst['name']}（{worst['tag']}），策略收益 {worst['stats']['total_return_strategy']:+.2f}%",
    ]

    # 策略 vs 买入持有的对比
    strategy_wins = sum(1 for r in results
                       if r["stats"]["total_return_strategy"] > r["stats"]["total_return_market"])
    summary_lines.append(
        f"策略跑赢买入持有：{strategy_wins}/{n} 只股票"
    )

    # 回撤控制
    within_limit = sum(1 for r in results if r["stats"]["max_drawdown_strategy"] > -20)
    summary_lines.append(
        f"回撤控制在20%以内：{within_limit}/{n} 只股票"
    )

    summary_text = "\n".join(summary_lines)
    ax_table.text(
        0.5, 0.15, summary_text,
        transform=ax_table.transAxes,
        fontsize=13,
        ha="center",
        va="top",
        bbox=dict(boxstyle="round,pad=0.5", facecolor="#FFF8E1", edgecolor="#EF9F27", alpha=0.8),
        linespacing=1.8,
    )

    plt.savefig(save_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"\n对比报告已保存到：{save_path}")


def print_final_summary(results):
    """打印最终总结"""
    print("\n" + "=" * 70)
    print("  多股票对比回测 - 最终总结")
    print("=" * 70)

    for r in results:
        s = r["stats"]
        flag = "+" if s["total_return_strategy"] > 0 else "-"
        beat = "跑赢" if s["total_return_strategy"] > s["total_return_market"] else "跑输"
        print(f"  [{flag}] {r['name']:<6} | 策略 {s['total_return_strategy']:>+8.2f}% | 持有 {s['total_return_market']:>+8.2f}% | {beat} | 回撤 {s['max_drawdown_strategy']:>7.2f}%")

    print("=" * 70)
    print("\n核心结论：")
    print("  -> 如果强势股上策略盈利、弱势股上策略亏损，说明策略逻辑有效，问题在选股")
    print("  -> 如果策略在大部分股票上跑赢买入持有，说明均线的避险/择时有价值")
    print("  -> 下一步：加入选股模块，让程序自动找出强势股")


if __name__ == "__main__":
    # 运行批量回测
    results = run_batch_backtest()

    if results:
        # 生成对比报告
        plot_comparison_report(results)

        # 打印总结
        print_final_summary(results)
    else:
        print("所有回测都失败了，请检查网络连接")
