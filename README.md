# 数据中心场地需求书生成器

开箱工场 · WorkBuddy · 1.0.0

输入柜型或算力参数，汇总机柜与 IT 功率，对照场地要求和现状，生成 Excel 与 Markdown 需求书及专项提资清单。需本机 Python 和 XlsxWriter。

[下载原版技能 ZIP](https://github.com/xingqi13/dc-site-brief-workbuddy/releases/download/v1.0.0/openbox-dc-site-brief-workbuddy-1.0.0.zip) · [版本说明](https://github.com/xingqi13/dc-site-brief-workbuddy/releases/tag/v1.0.0) · [运行指南](openbox-dc-site-brief/SKILL.md)

## 在 WorkBuddy 中使用

在本地导入上面的技能 ZIP，保留其单层技能目录。也可以从技能市场搜索「数据中心场地需求书生成器」，上架状态以客户端为准。使用前备好 Python 3.10 或更高版本及相应依赖。

- 按计算柜和网络柜清单汇总机柜与 IT 功率，生成场地需求书。
- 按目标算力和同口径单柜算力向上取整，另加配套柜，再算总功率。
- 对照可供功率、设备区净高和交付周期，标出差距与缺少的现场凭据。

## 用示例试跑

在源码根目录打开终端，建议先激活独立的 Python 虚拟环境。以下命令使用随包虚构数据。重复运行时请使用新的输出位置。

~~~shell
python -m pip install -r requirements.txt
python -B -X utf8 openbox-dc-site-brief/scripts/generate.py openbox-dc-site-brief/examples/sample.json --out output/demo
~~~

随包混合柜示例汇总出 22 柜、240 kW，另有 compute.json 算力示例，可生成 15 柜、242 kW 的需求书。

## 适用范围

容量换算和现场对照均使用输入资料，未给定的数据应补充核实。结果供需求沟通，不替代专业选型、合规审查或设计。

请保留原件，只处理有权使用的输入。源码和安装包公开供查阅和下载，权利说明见 [LICENSE](LICENSE)。

## 下载校验

SHA-256 · d0df71af7286dad94af51d0cee753f3b4e7a62e8c4fc9adcd8e91c1aaf4ee64f
