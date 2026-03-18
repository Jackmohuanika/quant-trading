import akshare as ak
import pandas as pd

# 获取平安银行（000001）日线数据
df = ak.stock_zh_a_hist(
    symbol="000001",
    period="daily",
    start_date="20240101",
    end_date="20241231",
    adjust="qfq"  # 前复权
)

print(f"获取到 {len(df)} 条数据")
print(f"字段: {list(df.columns)}")
print(f"\n最近5条数据:")
print(df.tail())
print("\n✅ 数据获取测试通过！")
