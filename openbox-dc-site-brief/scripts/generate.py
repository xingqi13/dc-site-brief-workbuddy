"""Generate a requirements register. No bundled design criteria."""
from decimal import ROUND_CEILING
from local_book import Book, D, MISSING, dec, fields, md, num, require, rows, run, txt

ASK = {
    "规划与交付": "提供可使用范围、交付日期、产权及改造限制。",
    "建筑与搬运": "标明楼层、净高、有效面积、运输净宽和设备吊装路径。",
    "结构与承重": "提供设备荷载资料、楼板与运输路径的结构复核依据。",
    "供电": "明确供电界面、可用容量、备用电源及检修运行方式。",
    "暖通与排热": "明确散热形式、冷源、排热场地及液冷接口。",
    "网络与存储": "提供网络带宽、路由条件、存储规模及配套柜需求。",
    "消防与给排水": "明确消防验收范围、水源、排水路径和防漏水措施。",
    "防雷与接地": "提供接地系统图、接入位置和检测记录。",
    "电磁与安防": "确认屏蔽需求、隔离边界和人员出入管理要求。",
    "运维与扩容": "确认设备检修空间、值守条件、分期及扩容边界。"
}


def build(d, title, source):
    fields(d, ["项目", "虚构示例", "依据"], ["柜型", "算力", "场地", "专项"])
    require(("柜型" in d) != ("算力" in d), "柜型和算力必须且只能填写一种")
    specs = fields(d.get("专项", {}), [], list(ASK))
    data = []
    note = "按各类机柜数量与单柜 IT 功率相乘后汇总。"
    if "算力" in d:
        cfg = fields(d["算力"], ["目标P", "每柜P", "单柜kW", "精度口径"], ["配套柜"])
        goal, per = num(cfg["目标P"], "目标P"), num(cfg["每柜P"], "每柜P")
        basis = txt(cfg["精度口径"], "精度口径", 30)
        count = int((goal / per).to_integral_value(rounding=ROUND_CEILING))
        note = f"按{basis}，目标 {dec(goal)} P ÷ 每柜 {dec(per)} P，向上取整为 {count} 柜。"
        items = [{"名称": "计算柜", "数量": count, "单柜kW": cfg["单柜kW"]}]
        items += rows(cfg.get("配套柜", []), "配套柜", 0, 49)
        if len(items) == 1:
            note += " 未列配套柜，请复核网络与存储范围。"
    else:
        items = rows(d["柜型"], "柜型", 1, 50)
    b = Book(title)
    main = b.sheet("场地对照", "依据：" + source + "。仅比较同口径数值，供现场复核。",
                   ["检查项", "单位", "比较", "要求值", "现状值", "对照结果", "现状凭据"],
                   [25, 12, 12, 18, 18, 18, 39])
    racks = b.sheet("机柜负荷", note, ["柜型", "数量（柜）", "单柜 IT（kW）", "合计 IT（kW）"],
                    [36, 24, 28, 28])
    total = D(0)
    cabinets = D(0)
    seen = set()
    for r, it in enumerate(items, 4):
        fields(it, ["名称", "数量", "单柜kW"])
        name = txt(it["名称"], "名称", 20)
        require(name not in seen, "柜型重复，请合并或区分")
        seen.add(name)
        n, p = num(it["数量"], "数量", 0, maximum=999999), num(it["单柜kW"], "单柜kW", maximum=99999)
        total += n*p
        cabinets += n
        b.put(racks, r, [name, n, p, (f"=ROUND(B{r}*C{r},4)", n*p, "result")])
        data.append(f"- {md(name)}共 {int(n)} 柜，每柜 {dec(p)} kW，合计 {dec(n*p)} kW。")
    require(total < 10**9, "IT 功率合计超出计算范围")
    end = len(items)+4
    b.put(racks, end, ["合计", (f"=SUM(B4:B{end-1})", cabinets, "result"), None,
                       (f"=SUM(D4:D{end-1})", total, "result")])
    text = [f"# {md(title)} · 数据中心场地需求书", "", "依据为" + md(source) + "。", "",
            "## 机柜及负荷", "", md(note), "", *data, "",
            f"共 {int(cabinets)} 柜，IT 功率合计 **{dec(total)} kW**。未推算市电容量、配电冗余或制冷设备选型。",
            "", "## 场地数值对照", ""]
    checks = rows(d.get("场地", []), "场地", 0)
    if not checks:
        checks = [{"项目": "可供IT有功功率", "单位": "kW", "比较": "下限", "要求": "IT合计"}]
        text.append("尚无现场门槛，暂列 IT 功率对照项，需确认供电界面和同时使用条件。\n")
    seen.clear()
    for r, it in enumerate(checks, 4):
        fields(it, ["项目", "单位", "比较", "要求"], ["现状", "凭据"])
        name, unit = txt(it["项目"], "项目", 24), txt(it["单位"], "单位", 8)
        op = it["比较"]
        require(op in ("下限", "上限") and (name, op) not in seen, "同一检查项须使用唯一的上限或下限")
        seen.add((name, op))
        link = it["要求"] == "IT合计"
        require(not link or unit == "kW" and op == "下限", "IT合计仅可用于 kW 下限")
        need = total if link else num(it["要求"], "要求", zero=True)
        actual = num(it["现状"], "现状", zero=True) if "现状" in it else None
        evidence = txt(it.get("凭据", MISSING), "凭据", 48)
        test, fail = ("<", "低于需求") if op == "下限" else (">", "高于上限")
        status = MISSING if actual is None else fail if (actual < need if op == "下限" else actual > need) else "需补证" if evidence == MISSING else "数值满足"
        formula = f'=IF(E{r}="","待确认",IF(E{r}{test}D{r},"{fail}",IF(OR(G{r}="",G{r}="待确认"),"需补证","数值满足")))'
        b.put(main, r, [name, unit, op, (f"='机柜负荷'!D{end}", need, "result") if link else need,
                        actual, (formula, status, "text" if status == "数值满足" else "warn"), evidence], 70)
        current = MISSING if actual is None else dec(actual) + " " + md(unit)
        text.append(f"- **{status}**　{md(name)}{op} {dec(need)} {md(unit)}，现状{current}，凭据为{md(evidence)}。")
    main.autofilter(2, 0, 2+len(checks), 6)
    req = b.sheet("专项提资", "已给要求按原口径列示，未给项请向业主或现场核实。",
                  ["专业", "已给要求", "需核实的资料"], [25, 55, 58])
    text.extend(["", "## 专项要求及待核资料", ""])
    for r, (name, prompt) in enumerate(ASK.items(), 4):
        value = txt(specs.get(name, MISSING), name)
        b.put(req, r, [name, value, prompt], 84)
        text.append(f"- **{name}**　{md(value)}。{prompt}")
    text.extend(["", "数值满足仅表示输入值符合指定比较条件。应逐项复核原始记录、适用范围和专业审查意见，不能据此判定场地合规或安全。", ""])
    return b.finish(), "\n".join(text)


if __name__ == "__main__":
    run(build, "数据中心场地需求书")
