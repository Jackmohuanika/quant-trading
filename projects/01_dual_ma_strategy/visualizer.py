"""
可视化模块
生成策略分析图表
"""

import matplotlib
matplotlib.use("Agg")  # 非交互式后端，适合服务器/脚本环境
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

# 设置中文字体
plt.rcParams["font.sans-serif"] = ["Arial Unicode MS", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def plot_strategy_report(data, stats, symbol="000001", save_path="report.png"):
    """
    生成完整的策略分析报告图

    包含4个子图：
    1. K线 + 均线 + 买卖信号
    2. 资金曲线对比（策略 vs 买入持有）
    3. 回撤曲线
    4. 统计指标摘要
    """
    fig, axes = plt.subplots(4, 1, figsize=(16, 20), gridspec_kw={"height_ratios": [3, 2, 1.5, 1.5]})
    fig.suptitle(f"双均线策略回测报告 - {symbol}", fontsize=18, fontweight="bold", y=0.98)

    # ==================== 图1：价格 + 均线 + 买卖点 ====================
    ax1 = axes[0]
    ax1.plot(data.index, data["close"], label="收盘价", color="#333333", linewidth=0.8, alpha=0.7)
    ax1.plot(data.index, data["ma_short"], label="MA短期", color="#E85D24", linewidth=1.2)
    ax1.plot(data.index, data["ma_long"], label="MA长期", color="#1D9E75", linewidth=1.2)

    # 标记买入点（金叉）
    buy_points = data[data["signal"] == 1]
    ax1.scatter(buy_points.index, buy_points["close"], marker="^", color="#E24B4A", s=80, zorder=5, label="买入（金叉）")

    # 标记卖出点（死叉）
    sell_points = data[data["signal"] == -1]
    ax1.scatter(sell_points.index, sell_points["close"], marker="v", color="#185FA5", s=80, zorder=5, label="卖出（死叉）")

    ax1.set_title("价格走势 + 均线 + 买卖信号", fontsize=14)
    ax1.legend(loc="upper left", fontsize=10)
    ax1.set_ylabel("价格（元）")
    ax1.grid(True, alpha=0.3)
    ax1.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))

    # ==================== 图2：资金曲线对比 ====================
    ax2 = axes[1]
    ax2.plot(data.index, data["capital_market"], label="买入持有", color="#888888", linewidth=1.5, linestyle="--")
    ax2.plot(data.index, data["capital_strategy"], label="双均线策略", color="#E85D24", linewidth=1.8)
    ax2.axhline(y=stats["initial_capital"], color="#333333", linewidth=0.8, linestyle=":", alpha=0.5, label="初始资金")

    ax2.set_title("资金曲线对比", fontsize=14)
    ax2.legend(loc="upper left", fontsize=10)
    ax2.set_ylabel("资金（元）")
    ax2.grid(True, alpha=0.3)
    ax2.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))

    # ==================== 图3：回撤曲线 ====================
    ax3 = axes[2]
    ax3.fill_between(data.index, data["drawdown_strategy"], 0, color="#E24B4A", alpha=0.3)
    ax3.plot(data.index, data["drawdown_strategy"], color="#E24B4A", linewidth=1)
    ax3.axhline(y=-20, color="#E24B4A", linewidth=1, linestyle="--", alpha=0.7, label="你的止损线 (-20%)")

    ax3.set_title("策略回撤", fontsize=14)
    ax3.legend(loc="lower left", fontsize=10)
    ax3.set_ylabel("回撤 (%)")
    ax3.grid(True, alpha=0.3)
    ax3.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))

    # ==================== 图4：统计指标 ====================
    ax4 = axes[3]
    ax4.axis("off")

    # 构建指标表格
    table_data = [
        ["指标", "策略", "买入持有"],
        ["总收益率", f"{stats['total_return_strategy']:.2f}%", f"{stats['total_return_market']:.2f}%"],
        ["年化收益率", f"{stats['annual_return_strategy']:.2f}%", f"{stats['annual_return_market']:.2f}%"],
        ["最大回撤", f"{stats['max_drawdown_strategy']:.2f}%", f"{stats['max_drawdown_market']:.2f}%"],
        ["夏普比率", f"{stats['sharpe_ratio']:.2f}", "-"],
        ["总交易次数", f"{stats['total_trades']}", "-"],
        ["完整交易轮数", f"{stats['total_rounds']}", "-"],
        ["胜率", f"{stats['win_rate']:.1f}%", "-"],
        ["最终资金", f"¥{stats['final_capital_strategy']:,.0f}", f"¥{stats['final_capital_market']:,.0f}"],
    ]

    table = ax4.table(
        cellText=table_data,
        cellLoc="center",
        loc="center",
        colWidths=[0.3, 0.25, 0.25],
    )
    table.auto_set_font_size(False)
    table.set_fontsize(12)
    table.scale(1, 1.6)

    # 表头样式
    for j in range(3):
        table[0, j].set_facecolor("#333333")
        table[0, j].set_text_props(color="white", fontweight="bold")

    # 交替行颜色
    for i in range(1, len(table_data)):
        for j in range(3):
            if i % 2 == 0:
                table[i, j].set_facecolor("#F5F5F5")
            else:
                table[i, j].set_facecolor("#FFFFFF")

    plt.tight_layout(rect=[0, 0, 1, 0.96])
    plt.savefig(save_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"报告已保存到：{save_path}")
