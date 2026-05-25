# 售罄组装拆分计算工具

一个用于处理商品库存组装拆分的计算工具，支持命令行和Web两种运行方式。

## ✨ 功能特点

- 匹配商品资料、组装拆分规则和门店商品数据
- 智能处理库存逻辑（精确补足到至少1个库存）
- 支持逐级组装和拆分操作
- 命令行版本和Web版本双支持

## 📁 文件结构

```
.
├── streamlit_app.py      # Streamlit Web应用版本
├── 售罄组装拆分脚本.py    # 命令行版本
├── requirements.txt      # 依赖包列表
└── README.md             # 项目说明文档
```

## 🚀 快速开始

### 命令行版本

```bash
python 售罄组装拆分脚本.py
```

### Web版本（Streamlit）

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
streamlit run streamlit_app.py
```

## 📋 输入文件要求

需要准备以下三个Excel文件：

| 文件名称 | 必需列 | 说明 |
|---------|-------|------|
| 商品资料.xlsx | 条码、名称（必填）、分类（必填）、库存量 | 商品基础信息 |
| 组装拆分.xlsx | 大件商品条码、小件商品条码 | 组装拆分关系 |
| 门店商品导出.xlsx | 商品条码 | 门店在售商品 |

## 📊 输出结果

| 列名 | 说明 |
|-----|------|
| 基础名称 | 去除倍数后的商品名称 |
| 名称 | 完整商品名称 |
| 条码 | 商品条码 |
| 分类 | 商品分类 |
| 倍数 | 包装倍数 |
| 库存量 | 当前库存数量 |
| 最小单位库存 | 库存量 × 倍数 |
| 总最小单位库存 | 该商品所有规格的最小单位库存总和 |
| 状态 | 处理状态（需组装/可拆分/异常） |
| 组装/拆分条码 | 关联的组装或拆分条码 |

## 🔧 部署到 Streamlit Community Cloud

1. Fork 本仓库到你的 GitHub 账号
2. 访问 [Streamlit Community Cloud](https://share.streamlit.io/)
3. 点击 "New app"
4. 选择你的仓库
5. 设置 `Main file path` 为 `streamlit_app.py`
6. 点击 "Deploy"

## 📦 依赖

- Python 3.8+
- pandas
- streamlit
- openpyxl

## 📄 License

MIT License
