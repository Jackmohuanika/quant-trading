import sys

print(f"Python 版本: {sys.version}")

libs = {
    "pandas": "pandas",
    "numpy": "numpy",
    "matplotlib": "matplotlib",
    "akshare": "akshare",
    "backtrader": "backtrader",
    "ta": "ta",
}

success = []
failed = []

for name, module in libs.items():
    try:
        mod = __import__(module)
        version = getattr(mod, "__version__", "已安装(版本号未知)")
        success.append(f"  ✅ {name}: {version}")
    except ImportError:
        failed.append(f"  ❌ {name}: 未安装")

print("\n安装成功:")
print("\n".join(success))

if failed:
    print("\n安装失败:")
    print("\n".join(failed))
else:
    print("\n🎉 所有依赖安装成功，环境准备就绪！")
